"""GitHub event boundary. No model, PIE solver, or PR execution implemented here.
The runtime command is an explicitly bound, operator-owned integration port.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PROJECT = "pie-dev-repo-v1"
REQUEST = "pie-github-event-v0.1"
RESULT = "pie-github-runtime-result-v0.1"
REPORT = "pie-github-status-v0.1"
HEX = re.compile(r"[0-9a-f]{64}\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
LOGIN = re.compile(r"[A-Za-z0-9-]{1,39}\Z")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
COMMAND = re.compile(r"/pie (run|review|cancel|recover)(?: ([0-9a-f]{64}))?\Z")
MARKER = "<!-- pie-agent-report:v1 "
MAX_INPUT = 2 * 1024 * 1024
MAX_RETURN = 4 * 1024 * 1024
BUDGETS = {"seconds": (600, 900), "model_tokens": (2048, 8192), "tool_steps": (12, 32), "candidates": (2, 4)}
ACTIVE = {"RUNNING", "INTERRUPTED"}
OK = {"EXECUTED", "RECOVERED_EXECUTED", "CANCEL_REQUESTED", "RECOVERED_CANCELLED"}
STATUSES = OK | {"FAILED", "BLOCKED", "INTERRUPTED", "BUSY", "RECOVERY_OPEN", "CANCELLED", "DUPLICATE", "JOB_INCOMPLETE", "BUDGET_EXHAUSTED"}

class Refusal(Exception):
    def __init__(self, reason, disposition="BLOCKED"):
        super().__init__(reason)
        self.reason, self.disposition = reason, disposition


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path, limit=MAX_RETURN):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise Refusal("FILE_ABSENT_OR_OUTSIDE_SIZE_LIMIT")
    return path.read_bytes()


def read_json(path, limit=MAX_RETURN):
    try:
        return json.loads(read_bytes(path, limit))
    except (ValueError, UnicodeError) as e:
        raise Refusal("MALFORMED_JSON") from e


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_bytes(encoded(value))
    os.replace(tmp, path)


def require(condition, reason, disposition="BLOCKED"):
    if not condition:
        raise Refusal(reason, disposition)


def positive(value, reason):
    require(isinstance(value, (str, int)) and not isinstance(value, bool) and re.fullmatch(r"[1-9][0-9]{0,18}", str(value)), reason)
    return int(value)


def event_key(parts):
    return sha(encoded(parts))


def parse_command(body):
    if not isinstance(body, str) or MARKER in body:
        return None
    first = body.splitlines()[0].strip() if body.splitlines() else ""
    m = COMMAND.fullmatch(first)
    if not m:
        return None
    op, key = m.groups()
    if (op in {"cancel", "recover"}) != (key is not None):
        return None
    return op, key


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Refusal("API_REDIRECT_REFUSED")


class GitHub:
    def __init__(self, token, repository):
        require(bool(token) and bool(REPO.fullmatch(repository)), "GITHUB_API_BINDING_MISSING")
        self.token, self.repo = token, repository
        self.opener = urllib.request.build_opener(NoRedirect())

    def api(self, path, method="GET", body=None):
        base = "/repos/" + self.repo
        require((path == base and method == "GET") or path.startswith(base + "/"), "API_PATH_OUTSIDE_REPO")
        req = urllib.request.Request("https://api.github.com" + path, method=method,
            headers={"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "pie-github-adapter", "Content-Type": "application/json"},
            data=None if body is None else encoded(body))
        try:
            with self.opener.open(req, timeout=20) as res:
                data = res.read(MAX_RETURN + 1)
                require(len(data) <= MAX_RETURN, "API_RESPONSE_TOO_LARGE")
                return json.loads(data)
        except (urllib.error.URLError, ValueError, TimeoutError) as e:
            raise Refusal("GITHUB_API_UNAVAILABLE") from e

    def permission(self, actor):
        require(bool(LOGIN.fullmatch(actor)), "BOT_OR_INVALID_ACTOR", "DENIED")
        value = self.api(f"/repos/{self.repo}/collaborators/{urllib.parse.quote(actor, safe='')}/permission")
        return value.get("permission")

    def target(self, kind, number):
        return self.api(f"/repos/{self.repo}/{'pulls' if kind == 'pr' else 'issues'}/{number}")

    def authority(self):
        """Refresh the original source repository, not a contributor's fork."""
        repository = self.api(f"/repos/{self.repo}")
        original = repository.get("source") or repository.get("parent") if repository.get("fork") else repository
        name = original.get("full_name", "")
        require(bool(REPO.fullmatch(name)), "ORIGINAL_AUTHOR_REPOSITORY_UNBOUND")
        owner_client = self
        if name != repository.get("full_name"):
            owner_client = GitHub(self.token, name)
            original = owner_client.api(f"/repos/{name}")
        branch = original.get("default_branch", "")
        require(bool(branch), "AUTHOR_BRANCH_UNBOUND")
        head = owner_client.api(f"/repos/{name}/git/ref/heads/{urllib.parse.quote(branch, safe='')}")
        revision = (head.get("object") or {}).get("sha", "")
        require(bool(SHA.fullmatch(revision)), "AUTHOR_CURRENT_HEAD_UNBOUND")
        return {"schema": "pie-original-repo-authority-v0.1", "repository": name,
                "repository_id": original["id"], "branch": branch, "revision": revision,
                "source": "GITHUB_API_CURRENT_HEAD", "observed_at_unix": time.time()}


def authorize_event(raw, ctx, github):
    """Normalize a GitHub-produced payload. Authorization is NOT inferred from author_association."""
    require(len(raw) <= MAX_INPUT, "EVENT_TOO_LARGE")
    try:
        event = json.loads(raw)
    except (ValueError, UnicodeError) as e:
        raise Refusal("MALFORMED_EVENT") from e
    require(isinstance(event, dict), "MALFORMED_EVENT")
    repo = event.get("repository") or {}
    repository = ctx.get("repository", "")
    require(bool(REPO.fullmatch(repository)), "INVALID_REPOSITORY")
    rid = positive(ctx.get("repository_id"), "REPOSITORY_ID_UNBOUND")
    require(repo.get("id") == rid and repo.get("full_name", "").lower() == repository.lower(), "REPOSITORY_ID_MISMATCH", "DENIED")
    default = repo.get("default_branch")
    require(isinstance(default, str) and bool(default) and ctx.get("ref") == "refs/heads/" + default, "UNTRUSTED_CONTROL_REF", "DENIED")
    trusted_sha = ctx.get("sha", "")
    require(bool(SHA.fullmatch(trusted_sha)), "TRUSTED_SHA_UNBOUND")
    require(ctx.get("enabled") is True, "AUTOMATION_DISABLED", "IGNORED")
    name = ctx.get("event_name")
    action = event.get("action")
    sender = event.get("sender") or {}
    actor = ctx.get("actor", "")
    trigger = ctx.get("triggering_actor") or actor
    issue = event.get("issue") or {}
    pr = event.get("pull_request") or {}
    comment = event.get("comment") or {}
    kind = "repository"; number = 0; prior = None; operation = None; source = None
    run_id = positive(ctx.get("run_id"), "RUN_ID_UNBOUND")
    if name == "schedule":
        require(ctx.get("dream_enabled") is True, "DREAMING_DISABLED", "IGNORED")
        operation = "dream"; identity = ["schedule", run_id]
    elif name == "workflow_dispatch":
        inputs = event.get("inputs") or {}
        operation = inputs.get("operation")
        kind = inputs.get("kind", "repository")
        require(operation in {"run", "review", "dream", "cancel", "recover"}, "INVALID_MANUAL_OPERATION", "DENIED")
        require(kind in {"issue", "pr", "repository"}, "INVALID_TARGET", "DENIED")
        if kind != "repository": number = positive(inputs.get("number"), "INVALID_TARGET_NUMBER")
        else: require(str(inputs.get("number", "0")) in {"", "0"}, "INVALID_REPOSITORY_TARGET")
        prior = inputs.get("event_key") or None
        identity = ["manual", run_id]
    elif name in {"issues", "pull_request_target"}:
        require(action in {"opened", "labeled"}, "UNSUPPORTED_ACTION", "IGNORED")
        kind, source = ("issue", issue) if name == "issues" else ("pr", pr)
        number = positive(source.get("number"), "INVALID_TARGET_NUMBER")
        expected = "run" if kind == "issue" else "review"
        if action == "opened":
            parsed = parse_command(source.get("body"))
            require(parsed == (expected, None), "NO_EXPLICIT_COMMAND", "IGNORED")
            identity = [name, "opened", positive(source.get("id"), "SOURCE_ID_UNBOUND")]
        else:
            label = (event.get("label") or {}).get("name")
            require(label == "pie:" + expected, "NO_EXPLICIT_LABEL", "IGNORED")
            # GitHub event payload has no delivery ID; retain the label-event timestamp.
            stamp = source.get("updated_at")
            require(isinstance(stamp, str) and bool(stamp), "LABEL_TIMESTAMP_UNBOUND")
            identity = [name, "labeled", positive(source.get("id"), "SOURCE_ID_UNBOUND"), label, stamp]
        operation = expected
    elif name == "issue_comment":
        require(action == "created", "UNSUPPORTED_ACTION", "IGNORED")
        kind = "pr" if "pull_request" in issue else "issue"
        number = positive(issue.get("number"), "INVALID_TARGET_NUMBER")
        parsed = parse_command(comment.get("body"))
        require(parsed is not None, "NO_EXPLICIT_COMMAND", "IGNORED")
        operation, prior = parsed
        require((comment.get("user") or {}).get("login", "").lower() == actor.lower() and (comment.get("user") or {}).get("type") == "User", "BOT_OR_SENDER_MISMATCH", "DENIED")
        identity = [name, positive(comment.get("id"), "COMMENT_ID_UNBOUND")]
        source = issue if kind == "issue" else None
    else:
        raise Refusal("UNSUPPORTED_EVENT", "IGNORED")
    if operation == "dream":
        require(kind == "repository" and ctx.get("dream_enabled") is True, "DREAMING_DISABLED_OR_WRONG_TARGET", "DENIED")
    elif operation == "run": require(kind == "issue" or (name == "workflow_dispatch" and kind == "repository"), "RUN_REQUIRES_ISSUE", "DENIED")
    elif operation == "review": require(kind == "pr" or (name == "workflow_dispatch" and kind == "repository"), "REVIEW_REQUIRES_PR", "DENIED")
    if operation in {"cancel", "recover"}:
        require(isinstance(prior, str) and bool(HEX.fullmatch(prior)), "EXACT_PRIOR_EVENT_KEY_REQUIRED", "DENIED")
    else: require(prior is None, "UNEXPECTED_PRIOR_EVENT_KEY", "DENIED")
    # Scheduled work is separately opted in; its actor can be the schedule owner.
    if name != "schedule":
        denied = {str(x).lower() for x in ctx.get("agent_logins", [])}
        require(sender.get("type") == "User" and sender.get("login", "").lower() == actor.lower(), "BOT_OR_SENDER_MISMATCH", "DENIED")
        for who in dict.fromkeys([actor, trigger]):
            require(bool(LOGIN.fullmatch(who)) and who.lower() not in denied, "BOT_OR_AGENT_REFUSED", "DENIED")
            require(github.permission(who) in {"admin", "maintain", "write"}, "INSUFFICIENT_REPOSITORY_PERMISSION", "DENIED")
    if kind != "repository" and source is None:
        source = github.target(kind, number)
    source_ref = None
    if kind != "repository":
        require(isinstance(source, dict) and source.get("number") == number and source.get("id"), "TARGET_SOURCE_UNBOUND")
        require(kind != "issue" or "pull_request" not in source, "TARGET_KIND_MISMATCH", "DENIED")
        source_ref = {"id": source["id"], "number": number, "title": source.get("title"), "body": source.get("body"), "updated_at": source.get("updated_at")}
    if kind == "pr":
        head, base = source.get("head") or {}, source.get("base") or {}
        hr, br = head.get("repo") or {}, base.get("repo") or {}
        require(br.get("id") == rid and base.get("ref") == default, "UNTRUSTED_PR_BASE", "DENIED")
        require(bool(SHA.fullmatch(head.get("sha", ""))) and bool(SHA.fullmatch(base.get("sha", ""))) and bool(REPO.fullmatch(hr.get("full_name", ""))) and bool(hr.get("id")), "PR_HEAD_SOURCE_UNBOUND")
        source_ref.update(head_sha=head["sha"], head_repository=hr["full_name"], head_repository_id=hr["id"], base_sha=base["sha"])
    budget = {}
    for key, (default_value, cap) in BUDGETS.items():
        value = positive((ctx.get("budget") or {}).get(key) or default_value, "INVALID_BUDGET")
        require(value <= cap, "BUDGET_EXCEEDS_ADAPTER_CAP")
        budget[key] = value
    target = f"{rid}:{kind}:{number}"
    key = event_key([PROJECT, rid, *identity])
    return {"schema": REQUEST, "project_id": PROJECT, "event_key": key, "event_sha256": sha(raw),
        "repository": repository, "repository_id": rid, "event_name": name, "run_id": run_id,
        "trusted_sha": trusted_sha, "default_branch": default, "target": target, "kind": kind, "number": number,
        "operation": operation, "prior_event_key": prior, "actor": actor, "triggering_actor": trigger,
        "source": source_ref, "comment_body": comment.get("body") if name == "issue_comment" else None,
        "budget": budget, "authorization": "SCHEDULE_OPT_IN" if name == "schedule" else "CURRENT_GITHUB_WRITE_PERMISSION",
        "proposal_only": operation == "dream", "publish_authorized": False,
        "untrusted_source_policy": "DATA_ONLY; isolated execution required; no host credential access",
        "authority": github.authority()}


def status_report(req, status, reason, **extra):
    require(status in STATUSES, "INVALID_STATUS")
    return {"schema": REPORT, "event_key": req["event_key"], "target": req["target"],
            "repository_id": req["repository_id"], "kind": req["kind"], "number": req["number"],
            "operation": req["operation"], "status": status, "reason": reason,
            "authority": req.get("authority"), **extra}


class Ledger:
    """Local duplicate/correlation ledger, NOT a PIE engine/model lease."""
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = self.root / "events.sqlite3"
        with self.connection() as c:
            c.execute("CREATE TABLE IF NOT EXISTS events (key TEXT PRIMARY KEY, target TEXT NOT NULL, operation TEXT NOT NULL, request BLOB NOT NULL, raw_event BLOB NOT NULL, state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, result BLOB, cancel_requested INTEGER NOT NULL DEFAULT 0)")

    @contextmanager
    def connection(self):
        c = sqlite3.connect(self.db, timeout=20)
        try:
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("PRAGMA busy_timeout=20000")
            with c:
                yield c
        finally:
            c.close()

    def get(self, key):
        with self.connection() as c:
            return c.execute("SELECT * FROM events WHERE key=?", (key,)).fetchone()

    def reserve(self, req, raw, now=None):
        now = time.time() if now is None else now
        key = req["event_key"]
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            old = c.execute("SELECT * FROM events WHERE key=?", (key,)).fetchone()
            if old:
                original = json.loads(old["request"])
                state = old["state"]
                if state == "RUNNING" and now > old["created"] + original["budget"]["seconds"] + 90:
                    state = "INTERRUPTED"
                    report = status_report(original, state, "NO_TERMINAL_RECEIPT_AFTER_DEADLINE")
                    c.execute("UPDATE events SET state=?,updated=?,result=? WHERE key=?", (state, now, encoded(report), key))
                else:
                    report = json.loads(old["result"]) if old["result"] else None
                return False, status_report(req, "DUPLICATE", "EXISTING_EVENT_NOT_REEXECUTED", original_status=state,
                    original_report=report, original_request_sha256=sha(old["request"]), request_changed=old["request"] != encoded(req))
            c.execute("INSERT INTO events(key,target,operation,request,raw_event,state,created,updated) VALUES(?,?,?,?,?,?,?,?)",
                      (key, req["target"], req["operation"], encoded(req), raw, "RUNNING", now, now))
            def terminal(state, reason, **kw):
                report = status_report(req, state, reason, **kw)
                c.execute("UPDATE events SET state=?,result=?,updated=? WHERE key=?", (state, encoded(report), now, key))
                return False, report
            if req["operation"] in {"cancel", "recover"}:
                prior = c.execute("SELECT * FROM events WHERE key=?", (req["prior_event_key"],)).fetchone()
                if not prior or prior["target"] != req["target"] or prior["operation"] not in {"run", "review", "dream"}:
                    return terminal("BLOCKED", "PRIOR_EVENT_NOT_BOUND_TO_TARGET")
                if req["operation"] == "cancel":
                    if prior["state"] not in ACTIVE:
                        return terminal("BLOCKED", "PRIOR_EVENT_NOT_ACTIVE")
                    c.execute("UPDATE events SET cancel_requested=1 WHERE key=?", (prior["key"],))
            else:
                active = c.execute("SELECT key FROM events WHERE target=? AND key<>? AND operation IN ('run','review','dream') AND state IN ('RUNNING','INTERRUPTED') LIMIT 1", (req["target"], key)).fetchone()
                if active:
                    return terminal("BUSY", "TARGET_ALREADY_HAS_UNRESOLVED_WORK", active_event_key=active["key"])
                if req["operation"] == "dream" and req["event_name"] == "schedule":
                    day = int(now // 86400) * 86400
                    prior = c.execute("SELECT key FROM events WHERE target=? AND key<>? AND operation='dream' AND created>=? AND state NOT IN ('BUSY','BUDGET_EXHAUSTED') LIMIT 1", (req["target"], key, day)).fetchone()
                    if prior: return terminal("BUDGET_EXHAUSTED", "ONE_SCHEDULED_DREAM_PER_UTC_DAY", active_event_key=prior["key"])
            return True, None

    def finish(self, req, report, recovered_prior=None):
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            # Preserve the original unresolved receipt; recovery is a separate event.
            if recovered_prior is not None:
                prior = c.execute("SELECT * FROM events WHERE key=?", (req["prior_event_key"],)).fetchone()
                if prior and prior["state"] in ACTIVE:
                    c.execute("UPDATE events SET state=?,updated=?,result=? WHERE key=?", (recovered_prior["status"], time.time(), encoded(recovered_prior), prior["key"]))
            c.execute("UPDATE events SET state=?,result=?,updated=? WHERE key=? AND state='RUNNING'", (report["status"], encoded(report), time.time(), req["event_key"]))


def bound_ref(ref, roots, limit=MAX_RETURN):
    require(isinstance(ref, dict) and isinstance(ref.get("path"), str) and isinstance(ref.get("sha256"), str) and bool(HEX.fullmatch(ref["sha256"])), "RECEIPT_REFERENCE_UNBOUND")
    p = Path(ref["path"])
    require(p.is_absolute() and not p.is_symlink(), "RECEIPT_PATH_UNBOUND")
    p = p.resolve()
    require(any(p.is_relative_to(r) for r in roots), "RECEIPT_PATH_OUTSIDE_BOUND_ROOTS")
    data = read_bytes(p, limit)
    require(sha(data) == ref["sha256"], "RECEIPT_HASH_MISMATCH")
    return data


def load_binding(path, checkout, req):
    """The actual runtime lane must fill this port; a sample cannot authorize execution."""
    require(path is not None and Path(path).is_absolute(), "RUNTIME_BINDING_PATH_MISSING")
    p = Path(path).resolve()
    require(not p.is_relative_to(Path(checkout).resolve()), "RUNTIME_BINDING_MUST_BE_HOST_OWNED")
    c = read_json(p)
    require(c.get("schema") == "pie-github-runtime-binding-v0.1" and c.get("bound") is True and c.get("project_id") == PROJECT, "RUNTIME_ENTRYPOINT_UNBOUND")
    require(positive(c.get("repository_id"), "RUNTIME_REPOSITORY_UNBOUND") == req["repository_id"], "RUNTIME_REPOSITORY_MISMATCH")
    require(all(isinstance(c.get(k), str) and bool(c[k]) for k in ("workspace_file", "session_id", "lease_interface", "isolation_interface")), "WORKSPACE_SESSION_LEASE_OR_ISOLATION_UNBOUND")
    workspace = Path(c["workspace_file"])
    require(workspace.is_absolute() and workspace.is_file(), "RECEIVER_WORKSPACE_UNBOUND")
    args = c.get("argv")
    require(isinstance(args, list) and all(isinstance(a, str) and bool(a) for a in args) and args.count("{request}") == 1 and args.count("{result}") == 1 and Path(args[0]).is_absolute(), "RUNTIME_ARGV_UNBOUND")
    sources = c.get("sources") or []
    require(isinstance(sources, list) and len(sources) >= 1, "RUNTIME_SOURCE_HASHES_UNBOUND")
    verified = set()
    for ref in sources:
        path = Path(ref.get("path", ""))
        require(path.is_absolute() and not path.is_symlink() and path.is_file() and not path.resolve().is_relative_to(Path(checkout).resolve()), "RUNTIME_SOURCE_NOT_HOST_OWNED")
        with path.open("rb") as source_file:
            actual_digest = hashlib.file_digest(source_file, "sha256").hexdigest()
        require(bool(HEX.fullmatch(ref.get("sha256", ""))) and actual_digest == ref["sha256"], "RUNTIME_SOURCE_STALE")
        verified.add(path.resolve())
    require(Path(args[0]).resolve() in verified, "RUNTIME_EXECUTABLE_NOT_PINNED")
    for a in args[1:]:
        if Path(a).is_absolute() and Path(a).is_file():
            require(Path(a).resolve() in verified, "RUNTIME_ARGUMENT_FILE_NOT_PINNED")
    roots = [Path(x).resolve() for x in c.get("receipt_roots", []) if isinstance(x, str) and Path(x).is_absolute()]
    require(bool(roots) and all(r.is_dir() for r in roots), "RUNTIME_RECEIPT_ROOT_UNBOUND")
    for key in BUDGETS:
        require(isinstance(c.get("budget_caps", {}).get(key), int) and 0 < req["budget"][key] <= c["budget_caps"][key], "RUNTIME_BUDGET_CAP_MISSING_OR_EXCEEDED")
    return c, roots


def kill_own_process(process):
    if process.poll() is not None: return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False)
    else:
        try: os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError: pass
    try: process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            try: os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError: pass
        else: process.kill()
        process.wait(timeout=5)


def execute_child(config, request_file, result_file, run_dir, seconds):
    args = [str(request_file) if x == "{request}" else str(result_file) if x == "{result}" else x for x in config["argv"]]
    # Never forward GitHub or publishing credentials to the runtime process.
    env = {k: v for k, v in os.environ.items() if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "LANG", "LC_ALL", "COMSPEC", "PATHEXT"}}
    env["PYTHONUTF8"] = "1"
    flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    with (run_dir / "stdout.log").open("xb") as stdout, (run_dir / "stderr.log").open("xb") as stderr:
        p = subprocess.Popen(args, cwd=run_dir, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, shell=False, **flags)
        try: return p.wait(timeout=seconds)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            kill_own_process(p)
            raise Refusal("RUNTIME_INTERRUPTED_RECOVER_NATIVE_RECEIPT", "INTERRUPTED")


def validate_runtime_result(req, native, roots):
    require(isinstance(native, dict) and native.get("schema") == RESULT and native.get("event_key") == req["event_key"], "RUNTIME_RESULT_IDENTITY_MISMATCH")
    status = native.get("status")
    require(status in {"EXECUTED", "FAILED", "BLOCKED", "INTERRUPTED", "CANCEL_REQUESTED", "CANCELLED", "RECOVERED_EXECUTED", "RECOVERED_CANCELLED", "RECOVERY_OPEN"}, "RUNTIME_RESULT_NOT_ACTUAL")
    if req["operation"] == "cancel": require(status in {"CANCEL_REQUESTED", "FAILED", "BLOCKED", "INTERRUPTED"}, "CANCEL_RESULT_MISMATCH")
    if req["operation"] == "recover": require(status in {"RECOVERED_EXECUTED", "RECOVERED_CANCELLED", "RECOVERY_OPEN", "FAILED", "BLOCKED", "INTERRUPTED"}, "RECOVERY_RESULT_MISMATCH")
    if req["operation"] in {"run", "review", "dream"}: require(status in {"EXECUTED", "FAILED", "BLOCKED", "INTERRUPTED", "CANCELLED"}, "WORK_RESULT_MISMATCH")
    if req["operation"] in {"cancel", "recover"}: require(native.get("prior_event_key") == req["prior_event_key"], "PRIOR_EVENT_RESULT_MISMATCH")
    result = {"status": status, "steps": 0, "witness_sha256": None}
    if status in OK or status == "CANCELLED":
        result.update(validate_execution_receipt(req, native, roots))
        if status in {"RECOVERED_EXECUTED", "RECOVERED_CANCELLED"}:
            # The recovery action is not the earlier execution. Bind both.
            previous = req.get("prior_request") or {}
            recovered = native.get("recovered") or {}
            require(recovered.get("event_key") == req["prior_event_key"] and recovered.get("request_sha256") == req.get("prior_request_sha256") and recovered.get("request_sha256") == sha(encoded(previous)), "RECOVERED_ORIGINAL_BINDING_MISMATCH")
            require(recovered.get("status") == ("EXECUTED" if status == "RECOVERED_EXECUTED" else "CANCELLED"), "RECOVERED_ORIGINAL_STATUS_MISMATCH")
            result["recovered_execution"] = validate_execution_receipt(previous, recovered, roots)
    elif status == "FAILED" and native.get("actual_consequence"):
        c = native["actual_consequence"]
        if c.get("execution_witness"):
            bound_ref(c["execution_witness"], roots)
            result["witness_sha256"] = c["execution_witness"]["sha256"]
            steps = c.get("executed_step_count")
            if isinstance(steps, int) and not isinstance(steps, bool) and 0 <= steps <= req["budget"]["tool_steps"]:
                result["steps"] = steps
    return result


def validate_execution_receipt(req, native, roots):
    if native.get("status") in {"EXECUTED", "RECOVERED_EXECUTED"}:
        import importlib.util
        path = Path(__file__).resolve().parents[2] / "runtime/coupled_review.py"
        spec = importlib.util.spec_from_file_location("pie_adapter_coupled_review", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        receipt = json.loads(bound_ref(native.get("coupled_review"), roots))
        require(module.closure_ready(receipt), "COUPLED_REVIEW_REQUIRED")
        bound_ref(native.get("method_uptake"), roots)
    c = native.get("actual_consequence") or {}
    require(c.get("passed") is True and isinstance(c.get("executed_step_count"), int) and not isinstance(c.get("executed_step_count"), bool) and 0 < c["executed_step_count"] <= req["budget"]["tool_steps"] and bool(c.get("contract_identity")), "PASSED_EXECUTION_RECEIPT_REQUIRED")
    # Byte binding is not semantic certification; these receipts must come from the trusted runtime.
    bound_ref(c.get("execution_witness"), roots)
    bound_ref(native.get("lease_witness"), roots)
    bound_ref(native.get("isolation_witness"), roots)
    usage = native.get("budget_usage") or {}
    for k in BUDGETS:
        require(isinstance(usage.get(k), int) and not isinstance(usage[k], bool) and 0 <= usage[k] <= req["budget"][k], "ACTUAL_BUDGET_USAGE_UNBOUND_OR_EXCEEDED")
    if req["operation"] == "dream": require(native.get("proposal_only") is True, "DREAM_PROPOSAL_BOUNDARY_UNBOUND")
    return {"steps": c["executed_step_count"], "witness_sha256": c["execution_witness"]["sha256"]}


def run_event(req, raw, request_digest, ledger, binding_path, checkout, export_dir):
    require(req.get("schema") == REQUEST and req.get("project_id") == PROJECT and bool(HEX.fullmatch(req.get("event_key", ""))), "EVENT_REQUEST_UNBOUND")
    require(sha(encoded(req)) == request_digest and sha(raw) == req.get("event_sha256"), "GATE_ARTIFACT_HASH_MISMATCH")
    require(req.get("publish_authorized") is False and req.get("authorization") in {"CURRENT_GITHUB_WRITE_PERMISSION", "SCHEDULE_OPT_IN"}, "GATE_AUTHORITY_MISSING")
    new, duplicate = ledger.reserve(req, raw)
    if not new: return duplicate
    key = req["event_key"]
    run_dir = ledger.root / "runs" / key
    recovered = None
    phase = "PRE_EXECUTION"
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
        (run_dir / "event.json").write_bytes(raw)
        (run_dir / "gate-request.json").write_bytes(encoded(req))
        config, roots = load_binding(binding_path, checkout, req)
        runtime_request = dict(req, runtime_binding={"workspace_file": config["workspace_file"], "session_id": config["session_id"], "lease_interface": config["lease_interface"], "isolation_interface": config["isolation_interface"]})
        if req["prior_event_key"]:
            prior = ledger.get(req["prior_event_key"])
            runtime_request["prior_request_sha256"] = sha(prior["request"])
            runtime_request["prior_request"] = json.loads(prior["request"])
        request_file = run_dir / "request.json"
        result_file = run_dir / "result.json"
        write_json(request_file, runtime_request)
        phase = "MAY_HAVE_EXECUTED"
        code = execute_child(config, request_file, result_file, run_dir, req["budget"]["seconds"])
        native = read_json(result_file)
        valid = validate_runtime_result(runtime_request, native, roots)
        status = valid["status"]
        if code != 0 and status in OK:
            raise Refusal("NONZERO_EXIT_WITH_SUCCESS_CLAIM", "INTERRUPTED")
        artifacts, export_failures = [], []
        # Raw runtime return remains local. Public artifacts require separate review-export authority.
        refs = native.get("artifacts", [])
        if not isinstance(refs, list):
            refs = []
            export_failures.append({"reason": "INVALID_ARTIFACT_LIST"})
        if len(refs) > 16: export_failures.append({"reason": "ARTIFACT_COUNT_LIMIT"})
        for i, ref in enumerate(refs[:16]):
            if not isinstance(ref, dict):
                export_failures.append({"index": i, "reason": "INVALID_ARTIFACT_REFERENCE"})
                continue
            if ref.get("role") != "review_patch": continue
            if config.get("allow_review_artifacts") is not True or ref.get("export_safe") is not True:
                export_failures.append({"index": i, "reason": "LOCAL_ONLY_EXPORT_AUTHORITY_MISSING"})
                continue
            try:
                data = bound_ref(ref, roots, limit=2 * 1024 * 1024)
                name = f"patch-{i:02d}.diff"
                export_dir.mkdir(parents=True, exist_ok=True)
                with (export_dir / name).open("xb") as patch_file: patch_file.write(data)
                artifacts.append({"name": name, "sha256": sha(data), "size": len(data)})
            except (Refusal, OSError) as exc:
                export_failures.append({"index": i, "reason": exc.reason if isinstance(exc, Refusal) else "PATCH_EXPORT_IO_FAILURE"})
        report = status_report(req, status, "ACTUAL_RUNTIME_RETURN", steps=valid["steps"], witness_sha256=valid["witness_sha256"], runtime_exit=code, patches=artifacts, export_failures=export_failures, native_result_sha256=sha(read_bytes(result_file)))
        if status in {"RECOVERED_EXECUTED", "RECOVERED_CANCELLED"}:
            prior = runtime_request["prior_request"]
            original = valid["recovered_execution"]
            recovered = status_report(prior, "EXECUTED" if status == "RECOVERED_EXECUTED" else "CANCELLED", "NATIVE_RECEIPT_RECOVERED", recovery_event_key=key, steps=original["steps"], witness_sha256=original["witness_sha256"])
            report["recovered_execution"] = recovered
    except (Refusal, OSError, ValueError, TypeError, KeyError) as e:
        reason = e.reason if isinstance(e, Refusal) else "RUNTIME_BINDING_OR_IO_FAILURE"
        # An absent/invalid receipt after launch is NOT permission to replay.
        status = "INTERRUPTED" if phase == "MAY_HAVE_EXECUTED" else "BLOCKED"
        report = status_report(req, status, reason)
        # Local detailed diagnostic only; not interpolated into GitHub comments.
        if run_dir.is_dir(): write_json(run_dir / "failure.json", {"reason": reason, "type": type(e).__name__, "phase": phase})
    ledger.finish(req, report, recovered)
    if run_dir.is_dir(): write_json(run_dir / "adapter-report.json", report)
    return report


def effective_success(report):
    if report.get("status") == "DUPLICATE":
        return report.get("original_status") in OK and not (report.get("original_report") or {}).get("export_failures")
    return report.get("status") in OK and not report.get("export_failures")


def publication_body(report, key, job_result, repository, run_id):
    """Only fixed labels and validated scalars, never model or contribution text."""
    require(bool(HEX.fullmatch(key)) and bool(REPO.fullmatch(repository)), "PUBLISH_TARGET_UNBOUND")
    if not isinstance(report, dict) or report.get("schema") != REPORT or report.get("event_key") != key or report.get("status") not in STATUSES:
        report = {"status": "JOB_INCOMPLETE"}
    status = report["status"]
    if status == "DUPLICATE":
        original = report.get("original_status")
        status_text = f"DUPLICATE (original: {original})" if original in STATUSES | ACTIVE else "DUPLICATE"
        actual = report.get("original_report") or {}
    else: status_text, actual = status, report
    lines = [f"{MARKER}event={key} -->", f"### PIE: {status_text}", "", f"Event: `{key}`", f"Run: https://github.com/{repository}/actions/runs/{positive(run_id, 'INVALID_RUN_ID')}"]
    if job_result in {"success", "failure", "cancelled", "skipped"}: lines.append(f"Runtime job: `{job_result}`")
    if isinstance(actual.get("steps"), int) and 0 <= actual["steps"] <= 32: lines.append(f"Reported executed steps: {actual['steps']}")
    witness = actual.get("witness_sha256")
    if isinstance(witness, str) and HEX.fullmatch(witness): lines.append(f"Execution witness SHA-256: `{witness}`")
    if status in {"INTERRUPTED", "JOB_INCOMPLETE", "RECOVERY_OPEN"} or (status == "DUPLICATE" and report.get("original_status") == "INTERRUPTED"):
        lines.append("No replay is authorized. Recover the exact event receipt before further work.")
    elif status in {"BLOCKED", "BUSY", "FAILED", "BUDGET_EXHAUSTED"}: lines.append("Work did not complete; inspect the retained report and evidence artifacts.")
    if actual.get("export_failures"): lines.append("Review artifact export is incomplete; the actual runtime return is retained locally.")
    lines.extend(["", "Reviewable patches, if present, are run artifacts, not applied changes. This report does not certify, approve, merge, or close the contribution."])
    return "\n".join(lines) + "\n"


def upsert_comment(github, number, key, body):
    number = positive(number, "INVALID_COMMENT_TARGET")
    require(bool(HEX.fullmatch(key)) and body.startswith(f"{MARKER}event={key} -->\n"), "REPORT_MARKER_MISMATCH")
    base = f"/repos/{github.repo}/issues/{number}/comments"
    # Fail closed if pagination is incomplete rather than spam duplicate comments.
    matches = []
    for page in range(1, 21):
        rows = github.api(base + f"?per_page=100&page={page}")
        require(isinstance(rows, list), "COMMENT_LOOKUP_INVALID")
        for row in rows:
            user = row.get("user") or {}
            if user.get("type") == "Bot" and user.get("login") == "github-actions[bot]" and user.get("id") == 41898282 and str(row.get("body", "")).startswith(f"{MARKER}event={key} -->\n"):
                matches.append(positive(row.get("id"), "COMMENT_ID_UNBOUND"))
        if len(rows) < 100: break
    else: raise Refusal("COMMENT_PAGINATION_INCOMPLETE")
    require(len(matches) <= 1, "AMBIGUOUS_EXISTING_STATUS_COMMENTS")
    if matches:
        return github.api(f"/repos/{github.repo}/issues/comments/{matches[0]}", "PATCH", {"body": body})
    return github.api(base, "POST", {"body": body})


def output(name, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f: f.write(f"{name}={value}\n")


def summary(text):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f: f.write(text + "\n")
    else: print(text)


def context_env():
    e = os.environ
    return {"repository": e.get("GITHUB_REPOSITORY", ""), "repository_id": e.get("PIE_REPOSITORY_ID"), "ref": e.get("GITHUB_REF"), "sha": e.get("GITHUB_SHA", ""), "event_name": e.get("GITHUB_EVENT_NAME"), "actor": e.get("GITHUB_ACTOR", ""), "triggering_actor": e.get("PIE_TRIGGERING_ACTOR", ""), "run_id": e.get("GITHUB_RUN_ID"), "enabled": e.get("PIE_AUTOMATION_ENABLED") == "true", "dream_enabled": e.get("PIE_DREAM_ENABLED") == "true", "agent_logins": e.get("PIE_AGENT_LOGINS", "").split(), "budget": {k: e.get("PIE_MAX_" + k.upper()) for k in BUDGETS}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    gate = sub.add_parser("gate"); gate.add_argument("--out", type=Path, required=True)
    run = sub.add_parser("run"); run.add_argument("--input", type=Path, required=True); run.add_argument("--out", type=Path, required=True)
    publish = sub.add_parser("publish"); publish.add_argument("--report", type=Path, required=True)
    args = p.parse_args(); e = os.environ
    try:
        if args.action == "gate":
            try:
                raw = read_bytes(e["GITHUB_EVENT_PATH"], MAX_INPUT)
                req = authorize_event(raw, context_env(), GitHub(e.get("GH_TOKEN"), e.get("GITHUB_REPOSITORY", "")))
            except Refusal as r:
                print(json.dumps({"admission": r.disposition, "reason": r.reason}))
                output("accepted", "false"); summary(f"PIE intake: {r.disposition} / {r.reason}")
                return 1 if r.disposition == "BLOCKED" else 0
            args.out.mkdir(parents=True, exist_ok=True)
            write_json(args.out / "request.json", req); (args.out / "event.json").write_bytes(raw)
            for k, v in {"accepted": "true", "event_key": req["event_key"], "target": req["target"], "kind": req["kind"], "number": req["number"], "trusted_sha": req["trusted_sha"], "request_digest": sha(encoded(req)), "operation": req["operation"]}.items(): output(k, v)
            summary(f"PIE intake: AUTHORIZED / `{req['event_key']}` (not executed)"); return 0
        if args.action == "run":
            req = read_json(args.input / "request.json", MAX_INPUT)
            raw = read_bytes(args.input / "event.json", MAX_INPUT)
            args.out.mkdir(parents=True, exist_ok=True)
            root = e.get("PIE_LEDGER_ROOT")
            require(root and Path(root).is_absolute() and not Path(root).resolve().is_relative_to(Path(e.get("GITHUB_WORKSPACE", ".")).resolve()), "DURABLE_LEDGER_ROOT_UNBOUND")
            report = run_event(req, raw, e.get("PIE_REQUEST_DIGEST"), Ledger(root), e.get("PIE_RUNTIME_CONFIG"), e.get("GITHUB_WORKSPACE", "."), args.out / "patches")
            write_json(args.out / "report.json", report)
            summary(f"PIE runtime: {report['status']} / {report['reason']}")
            return 0 if effective_success(report) else 1
        key, repository, job_result = e["PIE_EVENT_KEY"], e["GITHUB_REPOSITORY"], e["PIE_JOB_RESULT"]
        try: report = read_json(args.report, 128 * 1024)
        except (Refusal, OSError): report = None
        kind, number = e["PIE_TARGET_KIND"], int(e["PIE_TARGET_NUMBER"])
        expected_target = f"{e['PIE_REPOSITORY_ID']}:{kind}:{number}"
        if report and (report.get("target") != expected_target or report.get("kind") != kind or report.get("number") != number): report = None
        if report and report.get("status") in OK:
            authority = report.get("authority") or {}
            require(authority.get("source") == "GITHUB_API_CURRENT_HEAD", "PUBLICATION_AUTHORITY_NOT_CURRENT_API_OBSERVATION")
            refreshed = GitHub(e.get("GH_TOKEN"), authority["repository"]).authority()
            if any(authority.get(k) != refreshed.get(k) for k in ("repository_id", "repository", "branch", "revision")):
                summary("PIE publication: REVALIDATION_REQUIRED / original author's repository advanced; prior experiment retained.")
                return 1
        body = publication_body(report, key, job_result, repository, e["GITHUB_RUN_ID"])
        summary(body)
        if kind in {"issue", "pr"}: upsert_comment(GitHub(e.get("GH_TOKEN"), repository), number, key, body)
        return 0
    except (Refusal, OSError, ValueError, KeyError) as err:
        summary("PIE boundary: " + (err.reason if isinstance(err, Refusal) else "CONFIGURATION_OR_IO_FAILURE"))
        return 1


if __name__ == "__main__":
    sys.exit(main())

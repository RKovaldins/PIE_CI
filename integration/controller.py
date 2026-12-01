"""Trusted event-to-PIE controller. Host policy supplies the native requests.

No event body becomes code or an authorization. Results and dispatches are
retained before reporting, so recovery can reuse a witnessed consequence.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HEX = re.compile(r"[0-9a-f]{64}\Z")
RESULT = "pie-github-runtime-result-v0.1"


def encoded(value):
    # Match the GitHub adapter's canonical bytes, including its final newline.
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ref(path):
    return {"path": str(Path(path).resolve()), "sha256": sha(path)}


def new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))
        stream.flush()
        os.fsync(stream.fileno())


def bound(source):
    path = Path(source["path"]).resolve(strict=True)
    if not HEX.fullmatch(source.get("sha256", "")) or sha(path) != source["sha256"]:
        raise ValueError("SOURCE_BINDING_STALE")
    return read(path)


def clean_env():
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME",
               "USERPROFILE", "LOCALAPPDATA", "APPDATA", "LANG", "LC_ALL", "COMSPEC", "PATHEXT"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def evidence_manifest(path, artifacts, dependencies=()):
    new(path, {"schema": "pie-lane-exchange-v0.1", "artifacts": [ref(x) for x in artifacts],
               "parents": [], "dependencies": [ref(x) for x in dependencies]})
    return {"question": "CheckEvidenceManifest", "scope": "pie-ci-recover-retained-consequence",
            "context": {"execution_authorized": True,
                        "intake": {"schema_id": "pie.intake.evidence_manifest",
                                   "values": {"manifest_source": ref(path)}}}}


@contextmanager
def lease(config, work):
    path = Path(config["lease_file"])
    owner = {"schema": "pie-owned-execution-lease-v0.1", "pid": os.getpid(),
             "session_id": config["session_id"], "work": str(work.resolve()),
             "created_unix": time.time()}
    try:
        new(path, owner)
    except FileExistsError:
        raise ValueError("SHARED_RUNTIME_LEASE_OCCUPIED")
    new(work / "lease-acquired.json", owner)
    try:
        yield ref(work / "lease-acquired.json")
    finally:
        # Release only the exact lease acquired by this invocation.
        if path.exists() and read(path) == owner:
            path.unlink()
            new(work / "lease-released.json", {"owner": owner, "released": True})


def native_call(config, native_request, work, seconds):
    work.mkdir(parents=True, exist_ok=False)
    if native_request.get("context", {}).get("execution_authorized") is not True:
        raise ValueError("NATIVE_EXECUTION_GRANT_MISSING")
    new(work / "native-request.json", native_request)
    isolation = {"schema": "pie-trusted-operation-boundary-v0.1",
                 "workspace_file": ref(config["workspace_file"]),
                 "working_directory": str(work.resolve()),
                 "runtime_runner": ref(config["runner_script"]),
                 "publishing_credentials_forwarded": False,
                 "contributor_checkout_executed": False,
                 "mechanism": "HOST_PINNED_NATIVE_REQUEST_AND_CREDENTIAL_FILTERED_CHILD",
                 "scope": "TRUSTED_OPERATION_BOUNDARY; NOT_AN_OS_SANDBOX"}
    new(work / "isolation.json", isolation)
    argv = [config["python"], config["runner_script"], "--plugin", config["plugin"],
            "--receipt", str(work / "native-return.json"), "--timeout", str(seconds),
            "execute", "--request", str(work / "native-request.json"), "--authorize"]
    with lease(config, work) as lease_ref:
        started = time.monotonic()
        with (work / "stdout.log").open("xb") as stdout, (work / "stderr.log").open("xb") as stderr:
            process = subprocess.Popen(argv, cwd=work, env=clean_env(), stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, shell=False)
            new(work / "dispatch.json", {"argv": argv, "pid": process.pid,
                                         "request_sha256": digest(encoded(native_request))})
            try:
                code = process.wait(timeout=seconds + 15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise ValueError("NATIVE_DISPATCH_INTERRUPTED_RECONCILIATION_REQUIRED")
        raw = read(work / "native-return.json")
        reply = raw.get("reply", {})
        consequence = reply.get("routed_action", {}).get("actual_consequence")
        if not isinstance(consequence, dict) or not consequence.get("execution_witness"):
            raise ValueError("NO_ACTUAL_NATIVE_CONSEQUENCE")
        bound(consequence["execution_witness"])
        if code != 0 or consequence.get("passed") is not True:
            raise ValueError("NATIVE_OPERATION_FAILED")
        return {"actual_consequence": consequence, "lease_witness": lease_ref,
                "isolation_witness": ref(work / "isolation.json"),
                "native_return_ref": ref(work / "native-return.json"),
                "seconds": max(1, math.ceil(time.monotonic() - started))}


def base_request(req):
    return {k: v for k, v in req.items() if k not in {
        "runtime_binding", "prior_request", "prior_request_sha256"}}


def execute_event(config, req, fault_after_native=False):
    key = req.get("event_key", "")
    if not HEX.fullmatch(key) or req.get("repository_id") != config["repository_id"]:
        raise ValueError("EVENT_OR_REPOSITORY_UNBOUND")
    if req.get("project_id") != config["project_id"]:
        raise ValueError("PROJECT_MISMATCH")
    runtime_binding = req.get("runtime_binding", {})
    if runtime_binding.get("session_id") != config["session_id"]:
        raise ValueError("RUNTIME_SESSION_MISMATCH")
    work = Path(config["journal_root"]) / key
    work.mkdir(parents=True, exist_ok=True)
    request_path = work / "request.json"
    if request_path.exists():
        if read(request_path) != req:
            raise ValueError("EVENT_INPUT_CONFLICT")
    else:
        new(request_path, req)
    done = work / "result.json"
    if done.exists():
        return read(done)
    recorded = work / "executed.json"
    if recorded.exists():
        result = read(recorded)
        new(done, result)
        return result
    if (work / "operation").exists():
        raise ValueError("AMBIGUOUS_DISPATCH_REQUIRES_EXPLICIT_RECOVERY")
    operation = req.get("operation")
    if operation == "cancel":
        result = {"schema": RESULT, "event_key": key, "status": "CANCEL_REQUESTED",
                  "prior_event_key": req.get("prior_event_key"), "request_sha256": digest(encoded(base_request(req)))}
        new(work / "cancel-request.json", result)
        new(done, result)
        return result
    recovered = None
    if operation == "recover":
        prior_key = req.get("prior_event_key", "")
        if not HEX.fullmatch(prior_key):
            raise ValueError("RECOVERY_TARGET_UNBOUND")
        prior = Path(config["journal_root"]) / prior_key
        original = prior / "executed.json"
        if not original.exists():
            result = {"schema": RESULT, "event_key": key, "status": "RECOVERY_OPEN",
                      "prior_event_key": prior_key, "reason": "NO_RETAINED_EXECUTION; ORIGINAL_NOT_REPLAYED"}
            new(done, result)
            return result
        recovered = read(original)
        if recovered["request_sha256"] != req.get("prior_request_sha256"):
            raise ValueError("RECOVERY_ORIGINAL_REQUEST_MISMATCH")
        bound(recovered["actual_consequence"]["execution_witness"])
        native_request = evidence_manifest(work / "recovery-manifest.json",
                                           [original, prior / "operation/native-return.json"])
    else:
        route = config.get("routes", {}).get(operation)
        if not route:
            raise ValueError("NEEDS_BINDINGS: APPROVED_OPERATION_ROUTE")
        native_request = bound(route["request_source"])
    actual = native_call(config, native_request, work / "operation", req["budget"]["seconds"])
    usage = {"seconds": actual.pop("seconds"), "tool_steps": actual["actual_consequence"]["executed_step_count"],
             "model_tokens": 0, "candidates": 0}
    # Model-free audit routes have exact zero model use. Generator routes bind
    # their own measured token/candidate counters rather than inventing them.
    if operation == "dream":
        full = bound(actual["actual_consequence"]["execution_witness"])
        workers = [row["worker_return"] for row in full.get("actual_results", []) if "worker_return" in row]
        if not workers:
            raise ValueError("GENERATOR_ACCOUNTING_NEEDS_BINDINGS")
        usage.update(model_tokens=sum(row.get("provenance", {}).get("generated_token_count", 0) for row in workers),
                     candidates=sum(row.get("candidate") is not None for row in workers))
    result = {"schema": RESULT, "event_key": key,
              "status": "RECOVERED_EXECUTED" if recovered else "EXECUTED",
              "request_sha256": digest(encoded(base_request(req))), "budget_usage": usage,
              "artifacts": [], **actual}
    if recovered:
        result.update(prior_event_key=req["prior_event_key"], recovered=recovered)
    if operation == "dream":
        result["proposal_only"] = True
    new(recorded, result)
    if fault_after_native:
        # Explicit adversarial trial: the actual consequence is durable, but
        # this process dies before delivering the caller's result file.
        os._exit(71)
    new(done, result)
    return result


def verification_packet(config, packet):
    check_id = packet["check_id"]
    answer = {"packet_sha256": packet["packet_sha256"], "executed": True}
    work = Path(config["verification_root"]) / packet["packet_sha256"]
    if packet["kind"] == "software":
        argv = config.get("software_checks", {}).get(check_id)
        if not argv:
            raise ValueError("UNBOUND_TRUSTED_SOFTWARE_CHECK")
        work.mkdir(parents=True, exist_ok=False)
        process = subprocess.run(argv, cwd=config["checkout"], env=clean_env(),
                                 capture_output=True, text=True, timeout=packet["check"]["timeout_seconds"])
        answer.update(exit_code=process.returncode, stdout=process.stdout, stderr=process.stderr)
    else:
        expected = config.get("native_checks", {}).get(check_id)
        native_request = packet["native_request"]
        if not expected or encoded(bound(expected)) != encoded(native_request):
            raise ValueError("UNBOUND_TRUSTED_NATIVE_CHECK")
        actual = native_call(config, native_request, work, packet["check"]["timeout_seconds"])
        answer["native_return"] = bound(actual["native_return_ref"])["reply"]
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--verification-stdin", action="store_true")
    parser.add_argument("--fault-after-native", action="store_true")
    args = parser.parse_args(argv)
    config = read(args.config)
    if args.verification_stdin:
        packet = json.load(sys.stdin)
        result = verification_packet(config, packet)
        print(json.dumps(result))
        return 0
    if not args.request or not args.result:
        parser.error("--request and --result are required")
    req = read(args.request)
    try:
        result = execute_event(config, req, args.fault_after_native)
    except Exception as error:
        uncertain = (Path(config["journal_root"]) / req.get("event_key", "") / "operation").exists()
        result = {"schema": RESULT, "event_key": req.get("event_key"), "status": "INTERRUPTED" if uncertain else "BLOCKED",
                  "reason": str(error)}
        if req.get("operation") in {"recover", "cancel"}:
            result["prior_event_key"] = req.get("prior_event_key")
    new(args.result, result)
    print(json.dumps({"status": result["status"], "event_key": result["event_key"]}))
    return 0 if result["status"] in {"EXECUTED", "RECOVERED_EXECUTED", "CANCEL_REQUESTED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())

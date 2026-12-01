"""Native project entry point — isolated successor of T07 batch_005/cluster_v2.

Implements the four operations PROJECT_RUNTIME.md names as a native capability
module: create/bind an owned project, recover its state, claim a task, and locate
its returned immutable products.

Adapted, not replaced
---------------------
Adapted from the retrieved incident cone (see REPORT.md for the exact bindings):

* ``build_transfer_package_v0_1._portable_member`` -> ``relative_member``
* ``build_manifest.carries_host_path``             -> ``carries_host_path``
* ``build_manifest.build``                         -> ``build_project_manifest``
* ``cluster_v2/coordinator/verify_v2._resolve``    -> ``resolve_member``
* ``cluster_v2/coordinator/verify_v2.sha256``      -> ``file_sha256``
* ``pie_native_capabilities_v0_1.schema/safe_id/read/digest/create`` -> same names
* ``cluster_v2/coordinator/identity.py``           -> actor/host separation reused

Minimal new glue (attributed to this worker, not to T07 or Qwen):

* ``ProjectError`` with a stable ``code`` so a refusal is data, not a traceback.
* ``Workspace`` root resolution from WORKSPACE.json roles / PIE_*_ROOT env.
* ``claim_task`` / ``locate_products`` task-scoped product addressing.

Preserved distinctions: actor-vs-host identity; owner-vs-contributor signing;
exclusive create-new claims (never stolen); absolute/traversal/symlink refusal;
a sealed batch is immutable; publication is not execution and acceptance is not
execution authority; a receiver template carries no live claim/session/secret.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

__all__ = [
    "ProjectError", "Workspace", "TOOLS", "schema", "safe_id", "read",
    "file_sha256", "digest", "create", "write", "carries_host_path",
    "relative_member", "resolve_member", "portable_actor", "host_binding",
    "actor_matches_claim", "create_project", "build_project_manifest",
    "project_state", "claim_task", "locate_products", "handle",
]

ID_RE = re.compile(r"[A-Za-z0-9_-]{1,96}")
ABS_RE = re.compile(rb"[A-Za-z]:[\\/]")
ROOT_ROLES = ("field", "root", "workspace_root", "PIE_V2_ROOT")

# Keys a receiver template must never carry out of a sender's live tree.
LIVE_STATE_KEYS = ("claims", "bindings", "dispatches", "leases", "locks",
                   "sessions", "tokens", "secrets", "OPENCODE_RUNTIME",
                   "QWEN_LEASE")


class ProjectError(Exception):
    """A refusal carrying a stable code. Callers branch on ``code``."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


# --- primitives (adapted from pie_native_capabilities_v0_1 / build_manifest) ---

def schema(properties, required=()):
    return {"type": "object", "properties": properties,
            "required": list(required), "additionalProperties": False}


def safe_id(value):
    """A bounded identity token, never a path fragment."""
    if not isinstance(value, str) or not ID_RE.fullmatch(value):
        raise ProjectError("INVALID_IDENTITY",
                           "expected [A-Za-z0-9_-]{1,96}, not a path or claim about identity")
    return value


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write(path, value):
    """Replace a file only through a unique staging sibling."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(f".{path.name}-{digest(value)[:12]}.tmp")
    with staging.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    staging.replace(path)
    return path


def create(path, data):
    """Exclusive create-new. An existing claim is evidence, never a free target."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except FileExistsError as exc:
        raise ProjectError("CLAIM_TAKEN",
                           f"{path.name} already exists; read it and select an unclaimed task") from exc
    return path


def carries_host_path(path):
    """True when the bytes carry a host-absolute path (portability L1, not L2)."""
    try:
        return bool(ABS_RE.search(Path(path).read_bytes()))
    except OSError:
        return False


def relative_member(root: Path, name: str) -> Path:
    """Adapted from build_transfer_package_v0_1._portable_member."""
    if not isinstance(name, str) or not name or "\\" in name:
        raise ProjectError("INVALID_MEMBER", "use a relative POSIX member name")
    parsed = PurePosixPath(name)
    if parsed.is_absolute() or PureWindowsPath(name).drive or ".." in parsed.parts:
        raise ProjectError("REFUSED_TRAVERSAL", "absolute/traversal member refused")
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ProjectError("REFUSED_ESCAPE", "member escapes the declared root")
    return path


def resolve_member(root: Path, rel: str):
    """Adapted from cluster_v2 verify_v2._resolve; returns a verification dict.

    The component walk runs on unresolved paths, so a symlink escape is reported
    as REFUSED_SYMLINK_ESCAPE rather than being masked by the generic
    REFUSED_ESCAPE that a resolve-first containment check would produce.
    """
    root = Path(root).resolve()
    if not isinstance(rel, str) or not rel or "\\" in rel:
        return {"path": rel, "status": "INVALID_MEMBER",
                "detail": "use a relative POSIX member name"}
    parsed = PurePosixPath(rel)
    if parsed.is_absolute() or PureWindowsPath(rel).drive or ".." in parsed.parts:
        return {"path": rel, "status": "REFUSED_TRAVERSAL",
                "detail": "absolute/traversal binding refused"}
    cur = root
    for part in [p for p in parsed.parts if p not in ("", ".")]:
        cur = cur / part
        if cur.is_symlink():
            target = Path(os.path.realpath(cur))
            if not (target == root or target.is_relative_to(root)):
                return {"path": rel, "status": "REFUSED_SYMLINK_ESCAPE",
                        "detail": "symlink resolves outside the declared root"}
    path = root / rel
    if not path.exists():
        return {"path": rel, "status": "MISSING_MEMBER",
                "detail": "not found under declared root"}
    if not path.resolve().is_relative_to(root):
        return {"path": rel, "status": "REFUSED_ESCAPE",
                "detail": "member escapes the declared root"}
    return {"path": rel, "status": "PRESENT", "sha256": file_sha256(path),
            "portability_level": "L1" if carries_host_path(path) else "L2"}


# --- actor/host separation (reused from T07 coordinator/identity.py) ---

def portable_actor(worker_id: str, scope: str = "native_project_runtime"):
    return {"schema": "portable-actor-identity-v0.1", "actor_name": worker_id,
            "scope": scope, "portable": True, "derivation": "declared, not host-derived"}


def host_binding(session_id, pid=None):
    return {"schema": "host-binding-v0.1", "session_id": session_id, "pid": pid,
            "portable": False, "role": "evidence-of-location-not-identity"}


def actor_matches_claim(actor_name: str, claim_owner: str, contributor: str = None):
    is_owner = actor_name == claim_owner
    is_contributor = contributor is not None and actor_name == contributor
    return {"actor": actor_name, "claim_owner": claim_owner, "contributor": contributor,
            "is_owner": is_owner, "is_contributor": is_contributor,
            "may_sign_as_claimant": is_owner and not is_contributor,
            "may_contribute_additively": is_contributor or is_owner}


ADMIN_SCHEMA_MARKERS = ("release", "additive", "pending", "lease", "retire", "completion")


def _classify_claim_record(record, declared):
    """Separate T07 administrative records from claims for declared tasks."""
    family = str(record.get("schema") or "").lower()
    if any(marker in family for marker in ADMIN_SCHEMA_MARKERS):
        return "administrative"
    if "state" in record and "claimed_utc" not in record:
        return "administrative"
    return "claim" if record.get("task_id") in declared else "administrative"


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- bound roots (WORKSPACE.json roles first, then PIE_*_ROOT environment) ---

class Workspace:
    """Bound roots for a receiver field. Never derived from C:/Users or a sender path."""

    def __init__(self, root, roles=None, source="explicit-argument"):
        self.root = Path(root).resolve()
        self.source = source
        self.roles = dict(roles or {})

    @classmethod
    def from_file(cls, path):
        data = read(path)
        roots = data.get("roots") or {}
        role_map = data.get("roles") or {}
        chosen = None
        for key in ROOT_ROLES:
            if roots.get(key):
                chosen = roots[key]
                break
        if chosen is None:
            for key in sorted(role_map):
                if key in ROOT_ROLES and isinstance(role_map[key], str):
                    chosen = role_map[key]
                    break
        if chosen is None:
            chosen = os.environ.get("PIE_WORKSPACE_ROOT") or os.environ.get("PIE_V2_ROOT")
        if not chosen:
            raise ProjectError("UNBOUND_ROOT",
                               "WORKSPACE.json declares no root role and no PIE_*_ROOT is set")
        resolved = Path(chosen)
        if not resolved.is_absolute():
            resolved = Path(path).resolve().parent / resolved
        return cls(resolved, {**role_map, **roots}, f"WORKSPACE.json:{path}")

    @classmethod
    def resolve(cls, workspace=None, file=None):
        if workspace is not None:
            return workspace if isinstance(workspace, cls) else cls(workspace)
        if file is not None:
            return cls.from_file(file)
        env = os.environ.get("PIE_WORKSPACE_ROOT") or os.environ.get("PIE_V2_ROOT")
        if env:
            return cls(env, source="environment")
        raise ProjectError("UNBOUND_ROOT", "supply a workspace root, a WORKSPACE.json, or PIE_WORKSPACE_ROOT")

    def project_root(self, project_id):
        """Projects live under an environment/explicit bound root, not under a sender path."""
        base = self.roles.get("agent_projects")
        if not base:
            inbox = self.roles.get("inbox") or self.roles.get("inbox_root")
            base = str(Path(inbox) / "projects") if inbox else self.roles.get("projects") or self.root
        base = Path(base) if Path(base).is_absolute() else self.root / base
        target = (base / safe_id(project_id)).resolve()
        if not target.is_relative_to(self.root):
            raise ProjectError("REFUSED_ESCAPE", "Project root escapes the bound receiver field")
        return target

    def _live_state_roots(self):
        out = []
        for role, value in self.roles.items():
            if any(k in role.upper() for k in LIVE_STATE_KEYS) and isinstance(value, str):
                out.append(role)
        return sorted(out)


# --- operation 1: create / bind an owned project ---

def create_project(workspace, project_id, owner, *, tasks=(), request_root="projects",
                   actor=None, host=None, authority=None, pile_ref=None, plan_ref=None,
                   scaffolding=None):
    """Create the project scaffold. Re-binding an identical project is idempotent."""
    workspace = Workspace.resolve(workspace)
    safe_id(project_id)
    safe_id(owner)
    root = workspace.project_root(project_id)
    request_root = root.parent.relative_to(workspace.root).as_posix()
    project_path = root / "PROJECT.json"
    layout = {
        "schema": "pie-project-runtime-v0.1",
        "project_id": project_id,
        "owner": owner,
        "status": "OPEN",
        "authority": authority or "architecture/PILE_SPEC_v0_1.json",
        "claims": f"{request_root}/{project_id}/claims",
        "inbox": f"{request_root}/{project_id}/results",
        "request_root": request_root,
        "root_binding": "by-identity; resolved against a caller-supplied workspace root",
        "actor": actor or portable_actor(owner),
        "host": host or host_binding(None),
        "created_utc": _now(),
        "tasks": [{"id": safe_id(t["id"]), "session": t.get("session"),
                   "request": t.get("request"),
                   **{k: t[k] for k in ("capability_refs", "constraint_refs", "toy_tests") if k in t}}
                  for t in tasks],
        "coordination_boundary": ("project scaffold only; not a compiled pile, new core "
                                  "authority or evidence of installed capability"),
        "live_state_exported": [],
    }
    if any(value is not None for value in (pile_ref, plan_ref, scaffolding)):
        if not pile_ref or not plan_ref or not isinstance(scaffolding, list) or not scaffolding:
            raise ProjectError("MISSING_PROJECT_BINDINGS", "Bind pile_ref, plan_ref and nonempty scaffolding together")
        for ref in (pile_ref, plan_ref):
            _check_field_source(workspace, ref)
        known = {t["id"] for t in layout["tasks"]}
        for row in scaffolding:
            if not isinstance(row, dict) or row.get("task_id") not in known:
                raise ProjectError("UNKNOWN_TASK", "Scaffolding must name a declared project task")
            if not all(isinstance(row.get(k), str) and row[k] for k in ("part", "interface", "destination")):
                raise ProjectError("MISSING_SCAFFOLDING", "Each scaffolding row needs part, interface and destination")
            relative_member(workspace.root, row["destination"])
        layout.update(pile_ref=pile_ref, plan_ref=plan_ref, scaffolding=scaffolding)
    if project_path.exists():
        prior = read(project_path)
        comparable = {k: v for k, v in prior.items() if k != "created_utc"}
        if comparable == {k: v for k, v in layout.items() if k != "created_utc"}:
            return dict(prior, status="PROJECT_EXISTS_IDENTICAL")
        raise ProjectError("PROJECT_DIVERGENT",
                           f"project {project_id} exists with different declared content; "
                           f"retain it and select an explicit successor")
    create(project_path, layout)
    for sub in ("claims", "results", "tasks", "contributions"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return dict(layout, status="PROJECT_CREATED", project_root=str(root))


# --- operation 2: recover project state ---

def project_state(workspace, project_id):
    workspace = Workspace.resolve(workspace)
    root = workspace.project_root(project_id)
    project_path = root / "PROJECT.json"
    if not project_path.exists():
        raise ProjectError("UNKNOWN_PROJECT", f"no PROJECT.json under {root}")
    project = read(project_path)
    claims_dir = root / "claims"
    claims = {}
    administrative = []
    declared = {t["id"] for t in project.get("tasks", [])}
    if claims_dir.is_dir():
        for path in sorted(claims_dir.glob("*.json")):
            record = read(path)
            if _classify_claim_record(record, declared) == "claim" and path.stem == record["task_id"]:
                claims[record["task_id"]] = {"owner": record.get("actor_name") or record.get("worker_id"),
                                            "session_id": record.get("session_id"),
                                            "claimed_utc": record.get("claimed_utc")}
            else:
                administrative.append({"record": path.stem, "schema": record.get("schema"),
                                       "state": record.get("state"), "is_task_claim": False})
    tasks = []
    for task in project.get("tasks", []):
        claims_dir_task = claims.get(task["id"])
        tasks.append({**task, "claim": claims_dir_task,
                      "claim_state": "CLAIMED" if claims_dir_task else "UNCLAIMED"})
    return {"schema": "pie-project-state-v0.1", "project_id": project_id,
            "project_root": str(root), "project_sha256": file_sha256(project_path),
            "status": project.get("status"), "owner": project.get("owner"),
            "tasks": tasks,
            "claimed": sorted(claims), "unclaimed": sorted(t["id"] for t in tasks if not claims.get(t["id"])),
            "administrative_records": administrative,
            "contributions": [{"id": p.stem, "sha256": file_sha256(p),
                               "status": read(p).get("status")}
                              for p in sorted((root / "contributions").glob("*.json"))],
            "comparisons": [{"id": p.stem, "sha256": file_sha256(p),
                             "status": read(p).get("status"),
                             "hyperedges": read(p).get("hyperedges", []),
                             "inputs_current": _comparison_current(workspace, read(p))}
                            for p in sorted((root / "comparisons").glob("*/*.json"))],
            "live_state_roles_present": workspace._live_state_roots(),
            "recovered_from": workspace.source,
            "state_read_is_not_execution": True}


# --- operation 3: claim a task (exclusive create-new, never stolen) ---

def claim_task(workspace, project_id, task_id, *, actor_name, session_id, nonce,
               outputs=(), scope=None, pid=None, contributor=None):
    workspace = Workspace.resolve(workspace)
    root = workspace.project_root(project_id)
    project_path = root / "PROJECT.json"
    if not project_path.exists():
        raise ProjectError("UNKNOWN_PROJECT", f"no PROJECT.json under {root}")
    project = read(project_path)
    known = {t["id"] for t in project.get("tasks", [])}
    if task_id not in known:
        raise ProjectError("UNKNOWN_TASK", f"{task_id} is not a declared task of {project_id}")
    assigned = next(t for t in project["tasks"] if t["id"] == task_id)
    if assigned.get("session") and assigned["session"] != session_id:
        raise ProjectError("TASK_SESSION_MISMATCH", "The task is bound to another existing chat")
    claim_path = (root / "claims" / f"{task_id}.json")
    if claim_path.exists():
        existing = read(claim_path)
        signer = actor_matches_claim(actor_name, existing.get("actor_name", ""), contributor)
        return {"schema": "pie-claim-probe-v0.1", "status": "CLAIM_TAKEN",
                "task_id": task_id, "existing_claim": existing,
                "observed_owner": existing.get("actor_name"),
                "may_sign_as_claimant": signer["may_sign_as_claimant"],
                "may_contribute_additively": signer["may_contribute_additively"],
                "claim_was_not_stolen": True,
                "note": "an existing claim is evidence; a stale-looking pid or clock is not permission to steal it"}
    record = {
        "schema": "pie-worker-claim-v0.1", "task_id": task_id,
        "project_id": project_id, "actor_name": safe_id(actor_name),
        "session_id": safe_id(session_id), "claimed_utc": _now(), "nonce": nonce,
        "claim_method": "exclusive create-new (open 'x')",
        "intended_output": list(outputs), "scope": scope,
        "actor": portable_actor(actor_name), "host": host_binding(session_id, pid),
        "actor_is_not_host": True,
    }
    create(claim_path, record)
    return dict(record, status="CLAIM_CREATED", claim_path=str(claim_path))


# --- operation 4: locate returned immutable products ---

def locate_products(workspace, project_id, task_id, session_id, batch="batch_001"):
    workspace = Workspace.resolve(workspace)
    root = workspace.project_root(project_id)
    safe_id(task_id), safe_id(session_id), safe_id(batch)
    inbox = root / "results" / task_id / session_id / batch
    claim_path = root / "claims" / f"{task_id}.json"
    result = {"schema": "pie-project-products-v0.1", "project_id": project_id,
              "task_id": task_id, "session_id": session_id, "batch": batch,
              "inbox_root": str(inbox)}
    if not inbox.is_dir():
        result.update(status="NOT_RETURNED", products=[], manifest=None,
                      note="no returned batch; publication is not a PIE return")
        return result
    products = []
    for path in sorted(inbox.rglob("*")):
        if path.is_file() and not path.name.startswith("."):
            products.append(resolve_member(inbox, path.relative_to(inbox).as_posix()))
    manifest = inbox / "MANIFEST.json"
    result.update(status="RETURNED",
                  products=products,
                  product_count=len(products),
                  manifest=(read(manifest) if manifest.is_file() else None),
                  manifest_sha256=(file_sha256(manifest) if manifest.is_file() else None),
                  immutable=True)
    if not claim_path.is_file():
        result.update(status="RETURNED_WITHOUT_CLAIM",
                      note="products exist with no exclusive claim; authorship is unattributed")
    result["claim_present"] = claim_path.is_file()
    result["presence_is_not_completion"] = True
    return result


# --- manifest for the delivered batch (adapted from build_manifest.build) ---

def build_project_manifest(project_root, batch_root):
    batch_root = Path(batch_root)
    members = []
    for path in sorted(Path(batch_root).rglob("*")):
        if path.is_file() and not path.name.startswith("."):
            members.append({"path": path.relative_to(batch_root).as_posix(),
                            "sha256": file_sha256(path),
                            "portability_level": "L1" if carries_host_path(path) else "L2",
                            "role": "product"})
    return {"schema": "pie-project-batch-manifest-v0.1",
            "declared_root_binding": "by-identity; resolved against a caller-supplied root",
            "project_root": str(project_root),
            "members": members,
            "completion": "isolated successor built and tested; not an install or certification"}


def _check_field_source(workspace, binding):
    """A current field source, not a caller-selected alternate workspace."""
    if not isinstance(binding, dict) or not binding.get("path") or not binding.get("sha256"):
        raise ProjectError("MISSING_SOURCE_BINDING", "Supply field-relative path and SHA-256")
    path = relative_member(workspace.root, binding["path"])
    if not path.is_file() or file_sha256(path) != binding["sha256"]:
        raise ProjectError("STALE_SOURCE_BINDING", f"Re-examine changed or absent source: {binding['path']}")
    return path


def contribution_api():
    """Load the packaged, source-derived validator; never the exchange directory."""
    spec = importlib.util.spec_from_file_location("pie_contribution_bindings",
        Path(__file__).with_name("pie_contribution_bindings_v0_1.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _comparison_current(workspace, receipt):
    try:
        for binding in receipt.get("inputs", []):
            _check_field_source(workspace, binding)
        for binding in receipt.get("runtime_sources", []):
            if file_sha256(binding["path"]) != binding["sha256"]:
                return False
        return True
    except (ProjectError, OSError):
        return False


def compare_contribution(workspace, arguments, *, runtime_root=None):
    for key in ("project_id", "task_id", "actor_name", "session_id", "contribution_id", "comparison_id"):
        if not arguments.get(key):
            raise ProjectError("MISSING_FIELD", "compare requires " + key)
    if not arguments.get("comparison_source"):
        return {"status": "NEEDS_BINDINGS", "operational_role": "construction_obligation",
                "required_relation": "BIND_SOURCE_BOUND_COMPARISON_FACE", "form": COMPARISON_FACE,
                "diagnosis": "A declared interface name is not a forcing request or chart pair. Bind the actual face.",
                "performs_comparison": False}
    root = workspace.project_root(safe_id(arguments["project_id"]))
    source = relative_member(root, "contributions/" + safe_id(arguments["contribution_id"]) + ".json")
    if not source.is_file():
        raise ProjectError("UNKNOWN_CONTRIBUTION", "Submit this contribution before comparing it")
    parent = read(source)
    project_path = root / "PROJECT.json"
    claim_path = root / "claims" / (safe_id(arguments["task_id"]) + ".json")
    if not claim_path.is_file():
        raise ProjectError("UNKNOWN_CLAIM", "Compare as the exact submitted task claimant")
    if file_sha256(project_path) != parent["project_sha256"] or file_sha256(claim_path) != parent["claim_sha256"]:
        raise ProjectError("CONTRIBUTION_CONTEXT_DRIFT", "Re-examine changed project/claim; do not repair hashes")
    validation = project_contribution(workspace, {**arguments, "action": "validate", "record": parent["record"]})
    if validation.get("status") != "CONTRIBUTION_VALID":
        return validation
    face_path = _check_field_source(workspace, arguments["comparison_source"])
    if face_path.stat().st_size > 131072:
        raise ProjectError("COMPARISON_FACE_TOO_LARGE", "Use a bounded face (128 KiB)")
    face = read(face_path)
    project = read(project_path)
    pile = read(_check_field_source(workspace, project["pile_ref"]))
    helper = Path(__file__).with_name("pie_project_comparison_v0_1.py")
    runtime = Path(runtime_root) if runtime_root else Path(__file__).resolve().parents[2] / "runtime/PIE_v1.0/PIE_v2.0"
    # Backend roots are not used to select executable code. Only this installed
    # plugin's payload and Python may execute; field sources remain data.
    if not (runtime / "Fin/pie_runtime/forcing_map.py").is_file():
        raise ProjectError("MISSING_COMPARISON_RUNTIME", "Configured installed runtime has no forcing checker")
    runtime_paths = [helper, runtime / "Fin/pie_runtime/forcing_map.py",
                     runtime / "Fin/pie_runtime/runtime_contracts.py",
                     runtime.parent / "tools/run_cross_lane_hessian_upgrade_v0_1.py"]
    if not all(p.is_file() for p in runtime_paths):
        raise ProjectError("MISSING_COMPARISON_RUNTIME", "The installed math dependency closure is incomplete")
    runtime_sources = [{"path": str(p.resolve()), "sha256": file_sha256(p)} for p in runtime_paths]
    request = {"face": face, "record": parent["record"], "pile": pile}
    # The helper's source walk validates every nested premise/candidate/chart
    # before execution. Also retain every binding for later drift readouts.
    spec = importlib.util.spec_from_file_location("pie_project_comparison_bindings", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.current_sources(face, workspace.root)
    except (ValueError, TypeError, KeyError) as error:
        raise ProjectError("INVALID_COMPARISON_SOURCE", str(error)) from error
    inputs = [arguments["comparison_source"], project["pile_ref"], project["plan_ref"],
              {k: parent["record"]["built_artifact"][k] for k in ("path", "sha256")},
              {"path": source.relative_to(workspace.root).as_posix(), "sha256": file_sha256(source)},
              {"path": project_path.relative_to(workspace.root).as_posix(), "sha256": file_sha256(project_path)},
              {"path": claim_path.relative_to(workspace.root).as_posix(), "sha256": file_sha256(claim_path)}]
    inputs += [{"path": row["path"], "sha256": row["sha256"]} for row in module.source_refs(face)]
    for binding in inputs:
        _check_field_source(workspace, binding)
    input_digest = digest({"inputs": inputs, "runtime_sources": runtime_sources})
    target = relative_member(root, "comparisons/" + safe_id(arguments["contribution_id"]) + "/" + safe_id(arguments["comparison_id"]) + ".json")
    if target.exists():
        result = read(target)
        if result.get("input_digest") != input_digest:
            raise ProjectError("COMPARISON_DIVERGENT", "Use a successor comparison identity for changed inputs/runtime")
    else:
        completed = subprocess.run([sys.executable, "-B", str(helper), str(runtime), str(workspace.root)],
            input=json.dumps(request), capture_output=True, text=True, encoding="utf-8", timeout=45,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if completed.returncode:
            raise ProjectError("COMPARISON_RUNTIME_ERROR", completed.stderr[-1500:])
        result = {**json.loads(completed.stdout), "schema": "pie-project-comparison-return-v0.1",
                  "project_id": arguments["project_id"], "task_id": arguments["task_id"],
                  "contribution_id": arguments["contribution_id"], "comparison_id": arguments["comparison_id"],
                  "inputs": inputs, "runtime_sources": runtime_sources, "input_digest": input_digest,
                  "created_utc": _now(), "placement_performed": False, "certification_performed": False}
        if not _comparison_current(workspace, result):
            raise ProjectError("COMPARISON_INPUT_DRIFT", "Inputs changed during comparison; re-examine them")
        create(target, result)
    return {**result, "receipt": {"path": target.relative_to(workspace.root).as_posix(), "sha256": file_sha256(target)}}


def project_contribution(workspace, arguments, *, runtime_root=None):
    """Validate/retain one claimed contribution. No placement or comparison is implied."""
    action = arguments["action"]
    if action == "describe":
        return {**contribution_api().describe(), "record_contract": CONTRIBUTION_RECORD,
                "project_binding": "pie_project_create pile_ref + plan_ref + scaffolding",
                "actions": ["describe", "validate", "submit", "compare"],
                "comparison_face_contract": COMPARISON_FACE,
                "compare_arguments": ["project_id", "task_id", "actor_name", "session_id", "contribution_id", "comparison_id", "comparison_source"],
                "submission_state": "VALIDATED_AWAITING_COMPARISON",
                "performs_placement": False, "performs_certification": False}
    workspace = Workspace.resolve(workspace)
    if action == "compare":
        return compare_contribution(workspace, arguments, runtime_root=runtime_root)
    if action not in {"validate", "submit"}:
        raise ProjectError("UNKNOWN_ACTION", "Choose describe, validate or submit")
    for key in ("project_id", "task_id", "actor_name", "session_id", "record"):
        if not arguments.get(key):
            raise ProjectError("MISSING_FIELD", f"{action} requires {key}")
    if action == "submit" and not arguments.get("contribution_id"):
        raise ProjectError("MISSING_FIELD", "submit requires contribution_id")
    record = arguments.get("record")
    if not isinstance(record, dict):
        raise ProjectError("MISSING_FIELD", "record must satisfy the returned contribution contract")
    project_id, task_id = safe_id(arguments["project_id"]), safe_id(arguments["task_id"])
    root = workspace.project_root(project_id)
    project_path = root / "PROJECT.json"
    if not project_path.is_file():
        raise ProjectError("UNKNOWN_PROJECT", project_id)
    project = read(project_path)
    tasks = {t["id"]: t for t in project.get("tasks", [])}
    if task_id not in tasks:
        raise ProjectError("UNKNOWN_TASK", task_id)
    if record.get("project_id") != project_id or record.get("task_id") != task_id:
        raise ProjectError("CONTRIBUTION_TARGET_MISMATCH", "Record and tool must name the same project/task")
    claim_path = root / "claims" / f"{task_id}.json"
    if not claim_path.is_file():
        raise ProjectError("UNKNOWN_CLAIM", "Claim this exact task before contributing")
    claim = read(claim_path)
    actor, session = arguments["actor_name"], arguments["session_id"]
    if (_classify_claim_record(claim, {task_id}) != "claim" or
            claim.get("task_id") != task_id or claim.get("actor_name") != actor):
        raise ProjectError("CLAIMANT_MISMATCH", "Only this task's actual claimant may submit")
    if claim.get("session_id") != session or tasks[task_id].get("session") not in (None, session):
        raise ProjectError("TASK_SESSION_MISMATCH", "Use the exact task claimant chat")
    if not project.get("pile_ref") or not project.get("plan_ref") or not project.get("scaffolding"):
        raise ProjectError("MISSING_PROJECT_BINDINGS", "Seat pile_ref, plan_ref and scaffolding on the project first")
    for key in ("pile_ref", "plan_ref"):
        if record.get(key) != project[key]:
            raise ProjectError("PROJECT_PARENT_MISMATCH", f"{key} differs from the seated project authority")
    part = record.get("contributes_to") or {}
    if not isinstance(part, dict) or not any(
        row.get("task_id") == task_id and row.get("part") == part.get("part") and
        row.get("interface") == part.get("interface") and row.get("destination") == record.get("destination")
        for row in project["scaffolding"]):
        raise ProjectError("UNSEATED_CONTRIBUTION", "No declared task/part/interface/destination join matches")
    for key in ("capability_refs", "constraint_refs"):
        if not isinstance(record.get(key), list) or not all(isinstance(v, str) for v in record[key]):
            raise ProjectError("INVALID_CONTRIBUTION", f"{key} must be an array of declared identities")
        if key in tasks[task_id] and not set(record.get(key) or []).issubset(tasks[task_id][key]):
            raise ProjectError("TASK_REFERENCE_MISMATCH", f"Contribution exceeds task's declared {key}")
    if record.get("toy_test_id") is not None and record["toy_test_id"] not in tasks[task_id].get("toy_tests", []):
        raise ProjectError("UNKNOWN_TOY_TEST", "Toy test must be declared on the exact task")
    try:
        verdict = contribution_api().validate_contribution(record, field_root=workspace.root,
            project_context={"tasks": {task_id}, "claim_owner": claim["actor_name"]})
    except (TypeError, KeyError, AttributeError, ValueError) as exc:
        raise ProjectError("INVALID_CONTRIBUTION", str(exc)) from exc
    verdict.update(performs_comparison=False, performs_placement=False, performs_certification=False)
    if verdict["status"] != "CONTRIBUTION_VALID" or action == "validate":
        return verdict
    identity = safe_id(arguments["contribution_id"])
    # Retain the binding's consequence, not an unperformed comparison/placement.
    payload = {"project_sha256": file_sha256(project_path), "claim_sha256": file_sha256(claim_path),
               "record": record}
    receipt = {"schema": "pie-project-contribution-return-v0.1", "contribution_id": identity,
               "status": "VALIDATED_AWAITING_COMPARISON", "project_id": project_id, "task_id": task_id,
               "submission_digest": digest(payload), **payload, "binding_validation": verdict,
               "comparison": {"status": "OPEN", "required_relation": "BIND_SOURCE_BOUND_COMPARISON_RETURN"},
               "placement_performed": False, "certification_performed": False,
               "created_utc": _now()}
    destination = relative_member(root, f"contributions/{identity}.json")
    if destination.exists():
        if read(destination).get("submission_digest") != receipt["submission_digest"]:
            raise ProjectError("CONTRIBUTION_DIVERGENT", "Identity already names different bytes; use a successor")
        receipt = read(destination)
    else:
        create(destination, receipt)
    return {**receipt, "receipt": {"path": destination.relative_to(workspace.root).as_posix(),
                                  "sha256": file_sha256(destination)},
            "next_action": {"required_relation": "BIND_SOURCE_BOUND_COMPARISON_RETURN",
                            "scope": "PROJECT_INTEGRATION_NOT_CERTIFICATION"}}


SOURCE_REF = schema({"path": {"type": "string", "description": "Receiver-field-relative POSIX file"},
                     "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}, ["path", "sha256"])
COMPARISON_FACE = schema({
    "schema": {"type": "string", "enum": ["pie-project-comparison-face-v0.1"]},
    "type": {"type": "string", "enum": ["forcing_request", "chart_pair"]},
    "project_id": {"type": "string"}, "task_id": {"type": "string"},
    "pile_ref": SOURCE_REF, "plan_ref": SOURCE_REF, "artifact_ref": SOURCE_REF,
    "common_comparison_face": {"type": "string", "description": "Exact interface label from validated contribution"},
    "hyperedge_mapping": {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        "description": "Every original candidate identity (forcing) or axis id (chart) -> declared constraint hyperedge IDs"},
    "request": schema({"variables": {"type": "object", "additionalProperties": {"type": "string", "enum": ["Bool", "Int", "Real", "String"]}},
        "scope": {"type": "string"}, "gauge": {"type": "string"}, "invariant": {"type": "string"},
        "goal": {"description": "Existing expression grammar: literal, {var:name}, or {op:and|or|not|implies|eq|ne|lt|le|gt|ge|add|sub|mul,args:[expressions]}. Never inferred from prose."},
        **{key: {"type": "array", "items": schema({"source": SOURCE_REF, "expression": {}}, ["source", "expression"])}
           for key in ("field", "formal", "context", "constructor_constraints")},
        "alternative_ids": {"type": "array", "items": {"type": "string"}},
        "unencoded_residue": {"type": "array", "items": {"type": "string"}}
    }, ["variables", "scope", "gauge", "invariant", "goal", "alternative_ids"]),
    "candidate_bindings": {"type": "array", "minItems": 1, "maxItems": 64, "items": schema({"source": SOURCE_REF, "pointer": {"type": "string"}}, ["source"]),
        "description": "Current pie-runtime-contract-v0.1 sources; at least one consumes the contributed artifact"},
    "chart_pair": schema({"charts": {"type": "array", "minItems": 2, "maxItems": 2,
        "items": schema({"source": SOURCE_REF, "pointer": {"type": "string"}}, ["source"])},
        "parameters_source": SOURCE_REF, "parameters_pointer": {"type": "string"}}, ["charts", "parameters_source"])
}, ["schema", "type", "project_id", "task_id", "pile_ref", "plan_ref", "artifact_ref", "common_comparison_face", "hyperedge_mapping"])
SCAFFOLDING_ROW = schema({k: {"type": "string"} for k in
                          ("task_id", "part", "interface", "destination")},
                         ["task_id", "part", "interface", "destination"])
CONTRIBUTION_RECORD = schema({
    "schema": {"type": "string", "enum": ["pie-contribution-binding-v0.1"]},
    "project_id": {"type": "string"}, "task_id": {"type": "string"},
    "claimant": schema({"actor_name": {"type": "string"}}, ["actor_name"]),
    "pile_ref": SOURCE_REF, "plan_ref": SOURCE_REF,
    "capability_refs": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    "constraint_refs": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    "toy_test_id": {"type": "string"},
    "built_artifact": schema({**SOURCE_REF["properties"], "origin": {"type": "string", "enum": ["PRODUCED", "FOUND"]}},
                             ["path", "sha256", "origin"]),
    "research_finding": schema({"attribution": {"type": "string"}, "statement": {"type": "string"}},
                               ["attribution", "statement"]),
    "contributes_to": schema({"part": {"type": "string"}, "interface": {"type": "string"}}, ["part", "interface"]),
    "common_comparison_face": {"type": "string", "description": "Declared pile interface identity, not a numeric chart"},
    "destination": {"type": "string", "description": "Exact destination declared in project scaffolding"},
    "placement": {"type": "string", "enum": ["AUTHORIZED_PLACEMENT"]}
}, ["project_id", "task_id", "claimant", "pile_ref", "plan_ref", "capability_refs", "constraint_refs",
    "built_artifact", "contributes_to", "common_comparison_face", "destination"])


# --- native dispatch surface, matching pie_native_capabilities_v0_1.handle ---

TOOLS = [
    {"name": "pie_project_create", "description": "Create or idempotently bind an owned project scaffold.",
     "inputSchema": schema({"workspace_file": {"type": "string"}, "project_id": {"type": "string"},
                       "owner": {"type": "string"},
                       "tasks": {"type": "array", "items": {"type": "object"}},
                       "pile_ref": SOURCE_REF, "plan_ref": SOURCE_REF,
                       "scaffolding": {"type": "array", "items": SCAFFOLDING_ROW, "minItems": 1},
                       "authority": {"type": "string"}},
                      ["project_id", "owner"])},
    {"name": "pie_project_state", "description": "Recover declared tasks, claims and unclaimed seats.",
     "inputSchema": schema({"workspace_file": {"type": "string"}, "project_id": {"type": "string"}},
                      ["project_id"])},
    {"name": "pie_project_claim", "description": "Claim one declared task with exclusive create-new.",
     "inputSchema": schema({"workspace_file": {"type": "string"}, "project_id": {"type": "string"},
                       "task_id": {"type": "string"}, "actor_name": {"type": "string"},
                       "session_id": {"type": "string"}, "nonce": {"type": "string"}},
                      ["project_id", "task_id", "actor_name", "session_id", "nonce"])},
    {"name": "pie_project_products", "description": "Locate a task's returned immutable products.",
     "inputSchema": schema({"workspace_file": {"type": "string"}, "project_id": {"type": "string"},
                       "task_id": {"type": "string"}, "session_id": {"type": "string"},
                       "batch": {"type": "string"}},
                      ["project_id", "task_id", "session_id"])},
    {"name": "pie_project_contribution", "description": "Describe, validate, submit or compare a claimed project contribution. compare consumes a source-bound forcing request or matched chart pair against the seated pile/plan, runs existing math and retains actual incident hyperedges. It does not place files or certify. describe returns both forms.",
     "inputSchema": schema({"workspace_file": {"type": "string"},
                           "action": {"type": "string", "enum": ["describe", "validate", "submit", "compare"]},
                           "project_id": {"type": "string"}, "task_id": {"type": "string"},
                           "session_id": {"type": "string"}, "actor_name": {"type": "string"},
                           "contribution_id": {"type": "string"}, "record": CONTRIBUTION_RECORD,
                           "comparison_id": {"type": "string"}, "comparison_source": SOURCE_REF}, ["action"])},
]


def handle(name, arguments, *, workspace=None, runtime_root=None):
    """Dispatch by exact registered name. Unknown names raise; nothing is guessed."""
    known = {t["name"] for t in TOOLS}
    if name not in known:
        raise ProjectError("UNKNOWN_CAPABILITY", f"{name} is not a registered project capability")
    ws = Workspace.resolve(workspace, arguments.get("workspace_file"))
    try:
        if name == "pie_project_create":
            return create_project(ws, arguments["project_id"], arguments["owner"],
                                  tasks=arguments.get("tasks", []),
                                  request_root=arguments.get("request_root", "projects"),
                                  authority=arguments.get("authority"), pile_ref=arguments.get("pile_ref"),
                                  plan_ref=arguments.get("plan_ref"), scaffolding=arguments.get("scaffolding"))
        if name == "pie_project_state":
            return project_state(ws, arguments["project_id"])
        if name == "pie_project_claim":
            return claim_task(ws, arguments["project_id"], arguments["task_id"],
                              actor_name=arguments["actor_name"],
                              session_id=arguments["session_id"], nonce=arguments["nonce"],
                              outputs=arguments.get("outputs", ()), scope=arguments.get("scope"),
                              pid=arguments.get("pid"), contributor=arguments.get("contributor"))
        if name == "pie_project_contribution":
            return project_contribution(ws, arguments, runtime_root=runtime_root)
        return locate_products(ws, arguments["project_id"], arguments["task_id"],
                               arguments["session_id"], arguments.get("batch", "batch_001"))
    except ProjectError as exc:
        return {"schema": "pie-project-refusal-v0.1", "status": exc.code,
                "capability": name, "detail": exc.detail}

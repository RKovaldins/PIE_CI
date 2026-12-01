"""Candidate contribution/scaffolding binding validator.

Isolated candidate implementation for CONTRIBUTION_BINDINGS. It validates one
contribution binding record against the *actual* pile authority, so every
capability, constraint, interface and planned part it accepts is a real declared
reference. It never invents a predicate, a score, a threshold or a numeric chart:
a binding either names something the pile declares, or it is refused.

Separations the record makes structurally, not by prose label:

* ``research_finding`` and ``built_artifact`` are distinct fields. A finding is an
  attributed statement; an artifact is bytes with a SHA-256. A finding is never an
  artifact and an artifact is never a finding.
* ``placement`` may only be ``AUTHORIZED_PLACEMENT``. A worker binding cannot
  assert ``CERTIFICATION``; that is refused as ``MISLABELED_PLACEMENT``. An
  authorized placement is not a semantic certification of what was placed.

Adapted, not invented (exact bindings in REPORT.md):

* ``verify_v2._resolve`` / ``_symlink_escape`` -> ``_resolve_destination``
  (absolute, ``..`` and symlink-escape refusal)
* ``verify_v2.sha256`` -> ``file_sha256``
* ``build_manifest.carries_host_path`` -> ``carries_host_path`` (portability L1/L2)
* ``build_transfer_package_v0_1._portable_member`` -> ``_portable_member``
* ``pie_project_runtime_v0_1`` claim/actor separation -> claimant check

Scope: this module reads and validates. It performs no comparison, installs
nothing, mutates no shared module, and holds no authority.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

SCHEMA = "pie-contribution-binding-v0.1"
VERDICT_SCHEMA = "pie-contribution-binding-verdict-v0.1"

# placement authority. CERTIFICATION is deliberately absent: it is not a value a
# contribution binding may assert.
PLACEMENT = "AUTHORIZED_PLACEMENT"
ARTIFACT_ORIGINS = ("PRODUCED", "FOUND")

REQUIRED_FIELDS = (
    "project_id", "claimant", "pile_ref", "plan_ref", "capability_refs",
    "constraint_refs", "task_id", "built_artifact", "contributes_to",
    "common_comparison_face", "destination",
)

VERDICT_CODES = (
    "CONTRIBUTION_VALID",
    "MISSING_FIELD",
    "UNBOUND_ROOT",
    "STALE_PILE_PARENT", "ABSENT_PILE_PARENT",
    "STALE_PLAN_PARENT", "ABSENT_PLAN_PARENT",
    "UNKNOWN_CAPABILITY", "UNKNOWN_CONSTRAINT",
    "UNKNOWN_TASK", "CLAIMANT_MISMATCH", "UNKNOWN_CLAIM",
    "INVALID_TYPED_PART", "INVALID_INTERFACE",
    "MISSING_COMPARISON_FACE",
    "ARTIFACT_ABSENT", "ARTIFACT_STALE", "ARTIFACT_ORIGIN_INVALID",
    "REFUSED_TRAVERSAL", "REFUSED_ESCAPE", "REFUSED_SYMLINK_ESCAPE",
    "MISLABELED_PLACEMENT", "FINDING_MISLABELED",
)


class BindingError(Exception):
    def __init__(self, code, detail, **extra):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.extra = extra


# --- primitives (adapted from the retrieved incident cone) ---

def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def carries_host_path(path):
    """Adapted from build_manifest.carries_host_path: host-absolute bytes are L1."""
    try:
        return bool(re.search(rb"[A-Za-z]:[\\/]", Path(path).read_bytes()))
    except OSError:
        return False


def _portable_member(root: Path, name: str) -> Path:
    """Adapted from build_transfer_package_v0_1._portable_member."""
    if not isinstance(name, str) or not name or "\\" in name:
        raise BindingError("REFUSED_TRAVERSAL", "use a receiver-field-relative POSIX path")
    parsed = PurePosixPath(name)
    if parsed.is_absolute() or PureWindowsPath(name).drive or ".." in parsed.parts:
        raise BindingError("REFUSED_TRAVERSAL", "absolute/traversal destination refused")
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise BindingError("REFUSED_ESCAPE", "destination escapes the receiver field")
    return path


def _resolve_destination(field_root, rel):
    """Adapted from verify_v2._resolve: report, never repair."""
    root = Path(field_root).resolve()
    if not isinstance(rel, str) or not rel or "\\" in rel:
        return {"path": rel, "status": "REFUSED_TRAVERSAL"}
    parsed = PurePosixPath(rel)
    if parsed.is_absolute() or PureWindowsPath(rel).drive or ".." in parsed.parts:
        return {"path": rel, "status": "REFUSED_TRAVERSAL"}
    cur = root
    for part in [p for p in parsed.parts if p not in ("", ".")]:
        cur = cur / part
        if cur.is_symlink():
            target = Path(os.path.realpath(cur))
            if not (target == root or target.is_relative_to(root)):
                return {"path": rel, "status": "REFUSED_SYMLINK_ESCAPE"}
    return {"path": rel, "status": "RECEIVER_FIELD_RELATIVE"}


def _need(record, key):
    if key not in record or record[key] in (None, "", [], {}):
        raise BindingError("MISSING_FIELD", f"required field '{key}' is absent")
    return record[key]


# --- pile authority: the single source of real IDs ---

class PileAuthority:
    """The bound pile spec. Every accepted reference must exist here."""

    def __init__(self, path, spec, sha256):
        self.path = str(path)
        self.spec = spec
        self.sha256 = sha256
        self.residents = {r["id"]: r for r in spec.get("residents", [])}
        self.hyperedges = {h["id"]: h for h in spec.get("hyperedges", [])}
        self.constituents = {c["id"]: c for c in spec.get("constituents", [])}
        self.parts = list(spec.get("candidate_contract", {}).get("required_parts", []))
        self.interfaces = sorted({o for r in self.residents.values()
                                  for o in r.get("aptitudo", {}).get("outputs", [])})

    @classmethod
    def load(cls, field_root, ref):
        """Resolve a pile binding, refusing a stale or absent parent."""
        if not isinstance(ref, dict) or "path" not in ref or "sha256" not in ref:
            raise BindingError("MISSING_FIELD", "pile_ref needs path and sha256")
        resolved = _resolve_destination(field_root, ref["path"])
        if resolved["status"] != "RECEIVER_FIELD_RELATIVE":
            raise BindingError(resolved["status"], f"pile_ref {ref['path']}")
        full = Path(field_root).resolve() / ref["path"]
        if not full.is_file():
            raise BindingError("ABSENT_PILE_PARENT", f"{ref['path']} not found under the field root")
        actual = file_sha256(full)
        if actual != ref["sha256"]:
            raise BindingError("STALE_PILE_PARENT",
                               f"expected {ref['sha256'][:16]}... actual {actual[:16]}...",
                               expected=ref["sha256"], actual=actual)
        return cls(full, json.loads(full.read_text(encoding="utf-8")), actual)


def load_project_context(field_root, project_id):
    """Declared tasks and the exclusive claimant, read from the bound field."""
    root = Path(field_root).resolve() / "PIE_v2.0" / "coordination" / "inbox" / "projects" / project_id
    project_path = root / "PROJECT.json"
    if not project_path.is_file():
        raise BindingError("UNKNOWN_TASK", f"no project {project_id} under the bound field")
    project = json.loads(project_path.read_text(encoding="utf-8"))
    tasks = {t["id"] for t in project.get("tasks", [])}
    owner = None
    claims = root / "claims"
    if claims.is_dir():
        for path in sorted(claims.glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            if record.get("schema") == "pie-worker-claim-v0.1" and record.get("task_id") in tasks:
                owner = record.get("actor_name")
    return {"project_root": str(root), "tasks": tasks, "claim_owner": owner,
            "owner_declared": project.get("owner")}


# --- the validator ---

def validate_contribution(record, *, field_root, project_context=None):
    """Return a verdict dict. Never raises for a bad binding; never repairs one."""
    try:
        return _validate(record, field_root, project_context)
    except BindingError as exc:
        verdict = {"schema": VERDICT_SCHEMA, "status": exc.code, "detail": exc.detail,
                   "binding_is_certification": False}
        verdict.update(exc.extra)
        return verdict


def _validate(record, field_root, project_context):
    if not isinstance(record, dict):
        raise BindingError("MISSING_FIELD", "record must be an object")
    if record.get("schema") not in (None, SCHEMA):
        raise BindingError("MISSING_FIELD", f"unsupported record schema {record.get('schema')!r}")
    if field_root is None:
        raise BindingError("UNBOUND_ROOT", "a receiver-field root is required")
    root = Path(field_root).resolve()

    for key in REQUIRED_FIELDS:
        # common_comparison_face is validated by its own check so an absent or empty
        # face reports MISSING_COMPARISON_FACE, not the generic MISSING_FIELD.
        if key != "common_comparison_face":
            _need(record, key)

    project_id = record["project_id"]

    # placement authority: a binding authorizes placement, it never certifies.
    placement = record.get("placement", PLACEMENT)
    if placement != PLACEMENT:
        raise BindingError("MISLABELED_PLACEMENT",
                           "a contribution binding authorizes placement only; "
                           "CERTIFICATION is not assertable by a binding")

    # research finding vs built artifact are separate fields.
    finding = record.get("research_finding")
    if finding is not None:
        if not isinstance(finding, dict) or not finding.get("attribution") or not finding.get("statement"):
            raise BindingError("FINDING_MISLABELED",
                               "research_finding needs attribution and statement")
        if "sha256" in finding or "path" in finding:
            raise BindingError("FINDING_MISLABELED",
                               "a research finding is an attributed statement, not a byte-bearing artifact")
    if "built_artifact" not in record:
        raise BindingError("MISSING_FIELD", "built_artifact is required and distinct from research_finding")

    # --- parents ---
    pile = PileAuthority.load(root, record["pile_ref"])
    plan_ref = record["plan_ref"]
    plan_status = _resolve_destination(root, plan_ref.get("path", ""))
    if plan_status["status"] != "RECEIVER_FIELD_RELATIVE":
        raise BindingError(plan_status["status"], f"plan_ref {plan_ref.get('path')}")
    plan_full = root / plan_ref["path"]
    if not plan_full.is_file():
        raise BindingError("ABSENT_PLAN_PARENT", f"{plan_ref['path']} not found under the field root")
    plan_actual = file_sha256(plan_full)
    if plan_actual != plan_ref.get("sha256"):
        raise BindingError("STALE_PLAN_PARENT",
                           f"expected {str(plan_ref.get('sha256'))[:16]}... actual {plan_actual[:16]}...",
                           expected=plan_ref.get("sha256"), actual=plan_actual)

    # --- declared references ---
    for cap in record["capability_refs"]:
        if cap not in pile.residents:
            raise BindingError("UNKNOWN_CAPABILITY",
                               f"{cap} is not a declared resident of {pile.spec.get('pile_id')}")
    for con in record["constraint_refs"]:
        if con not in pile.hyperedges and con not in pile.constituents:
            raise BindingError("UNKNOWN_CONSTRAINT",
                               f"{con} is neither a declared hyperedge nor a declared constituent")

    task_id = record["task_id"]
    context = project_context or load_project_context(root, project_id)
    if task_id not in context["tasks"]:
        raise BindingError("UNKNOWN_TASK", f"{task_id} is not a declared task of {project_id}")
    toy = record.get("toy_test_id")
    if toy is not None and (not isinstance(toy, str) or not toy.strip()):
        raise BindingError("MISSING_FIELD", "toy_test_id, when supplied, must be a non-empty id")

    # --- claimant ---
    claimant = record["claimant"]
    actor = claimant.get("actor_name") if isinstance(claimant, dict) else None
    if not actor:
        raise BindingError("UNKNOWN_CLAIM", "claimant.actor_name is required")
    if context["claim_owner"] is None:
        raise BindingError("UNKNOWN_CLAIM", f"no exclusive claim names a declared task of {project_id}")
    if actor != context["claim_owner"]:
        raise BindingError("CLAIMANT_MISMATCH",
                           f"observed claimant {context['claim_owner']}; binding signed as {actor}")

    # --- planned part / interface ---
    part = record["contributes_to"].get("part")
    interface = record["contributes_to"].get("interface")
    if part not in pile.parts:
        raise BindingError("INVALID_TYPED_PART",
                           f"{part!r} is not a candidate_contract required_part {pile.parts}")
    if interface not in pile.interfaces:
        raise BindingError("INVALID_INTERFACE",
                           f"{interface!r} is not a declared resident aptitudo output")

    # --- common comparison face: bound to a real declared interface ---
    face = record.get("common_comparison_face")
    if not face or not isinstance(face, str):
        raise BindingError("MISSING_COMPARISON_FACE",
                           "a common comparison face is required to compare contributions")
    if face not in pile.interfaces:
        raise BindingError("MISSING_COMPARISON_FACE",
                           f"{face!r} is not a declared resident aptitudo output")

    # --- artifact ---
    artifact = record["built_artifact"]
    for key in ("path", "sha256", "origin"):
        if not artifact.get(key):
            raise BindingError("MISSING_FIELD", f"built_artifact.{key} is required")
    if artifact["origin"] not in ARTIFACT_ORIGINS:
        raise BindingError("ARTIFACT_ORIGIN_INVALID",
                           f"origin must be one of {ARTIFACT_ORIGINS}")
    art_status = _resolve_destination(root, artifact["path"])
    if art_status["status"] != "RECEIVER_FIELD_RELATIVE":
        raise BindingError(art_status["status"], f"built_artifact {artifact['path']}")
    art_full = root / artifact["path"]
    if not art_full.is_file():
        raise BindingError("ARTIFACT_ABSENT", f"{artifact['path']} not found under the field root")
    art_actual = file_sha256(art_full)
    if art_actual != artifact["sha256"]:
        raise BindingError("ARTIFACT_STALE",
                           f"expected {artifact['sha256'][:16]}... actual {art_actual[:16]}...",
                           expected=artifact["sha256"], actual=art_actual)

    # --- destination ---
    dest_status = _resolve_destination(root, record["destination"])
    if dest_status["status"] != "RECEIVER_FIELD_RELATIVE":
        raise BindingError(dest_status["status"], f"destination {record['destination']}")

    return {
        "schema": VERDICT_SCHEMA,
        "status": "CONTRIBUTION_VALID",
        "project_id": project_id,
        "task_id": task_id,
        "toy_test_id": toy,
        "claimant": {"actor_name": actor, "matches_exclusive_claim": True},
        "pile_parent": {"path": record["pile_ref"]["path"], "sha256": pile.sha256,
                        "pile_id": pile.spec.get("pile_id"), "current": True},
        "plan_parent": {"path": plan_ref["path"], "sha256": plan_actual, "current": True},
        "capability_refs": list(record["capability_refs"]),
        "constraint_refs": list(record["constraint_refs"]),
        "contributes_to": {"part": part, "interface": interface},
        "common_comparison_face": face,
        "built_artifact": {"path": artifact["path"], "sha256": art_actual,
                           "origin": artifact["origin"], "portability_level":
                               "L1" if carries_host_path(art_full) else "L2"},
        "research_finding_present": finding is not None,
        "destination": record["destination"],
        "placement": PLACEMENT,
        "binding_is_certification": False,
        "validated_is_not_comparison": True,
        "validated_is_not_execution": True,
    }


# --- minimum machine-readable interface for Codex ---

def describe():
    return {
        "schema": "pie-contribution-bindings-capability-v0.1",
        "entry_point": "validate_contribution(record, *, field_root, project_context=None)",
        "record_schema": SCHEMA,
        "verdict_schema": VERDICT_SCHEMA,
        "required_fields": list(REQUIRED_FIELDS),
        "verdict_codes": list(VERDICT_CODES),
        "placement_value": PLACEMENT,
        "artifact_origins": list(ARTIFACT_ORIGINS),
        "declares_no_predicate": True,
        "declares_no_numeric_chart": True,
        "performs_comparison": False,
        "mutates_shared_module": False,
    }

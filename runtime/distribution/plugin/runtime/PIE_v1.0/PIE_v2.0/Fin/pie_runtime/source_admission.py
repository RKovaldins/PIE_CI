"""Admit an exact source tree using PIE's existing verification/certification returns.

This consumes trusted-host evidence. It does not generate a certificate, replace
Colosseum, execute a worker, or turn a model's proposed verdict into authority.
"""
import hashlib
import fnmatch
import json
from pathlib import Path
import re
import subprocess

from .coupled_review import closure_ready


STAGES = ["Separation", "Normalization", "Exact-state construction", "Law trial", "Recoverability exit"]
HEX = re.compile(r"[0-9a-f]{40}")


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def file_ref(path):
    path = Path(path).resolve(strict=True)
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def bound(binding, roots):
    path = Path(binding["path"]).resolve(strict=True)
    if not any(path.is_relative_to(Path(r).resolve(strict=True)) for r in roots):
        raise ValueError("EVIDENCE_OUTSIDE_TRUSTED_HOST_ROOTS")
    if file_ref(path)["sha256"] != binding["sha256"]:
        raise ValueError("STALE_SOURCE_ADMISSION_EVIDENCE")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    pointer = binding.get("pointer", "")
    if pointer and not pointer.startswith("/"):
        raise ValueError("INVALID_EVIDENCE_POINTER")
    for token in pointer.split("/")[1:]:
        key = token.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def git(repo, *args, binary=False):
    repo = Path(repo).resolve(strict=True)
    p = subprocess.run(["git", "-c", "safe.directory=" + str(repo), "-C", str(repo), *args],
                       capture_output=True, timeout=30)
    if p.returncode:
        raise ValueError("SOURCE_GIT_CHECK_FAILED: " + p.stderr.decode(errors="replace")[-500:])
    return p.stdout if binary else p.stdout.decode("utf-8").strip()


def snapshot(repo, base, candidate):
    if not HEX.fullmatch(base) or not HEX.fullmatch(candidate):
        raise ValueError("BIND_EXACT_BASE_AND_CANDIDATE_COMMITS")
    git(repo, "merge-base", "--is-ancestor", base, candidate)
    paths = git(repo, "diff", "--name-only", "--no-renames", "-z", base, candidate, binary=True)
    changes = []
    for raw in paths.split(b"\0"):
        if not raw:
            continue
        name = raw.decode("utf-8")
        entries = git(repo, "ls-tree", "-z", candidate, "--", name, binary=True)
        if not entries:
            changes.append({"relative_path": name, "deleted": True})
            continue
        mode, kind, oid = entries.split(b"\t", 1)[0].decode().split()
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError("BIND_REGULAR_SOURCE_FILE: " + name)
        data = git(repo, "cat-file", "blob", oid, binary=True)
        changes.append({"relative_path": name, "mode": mode, "sha256": hashlib.sha256(data).hexdigest()})
    if not changes:
        raise ValueError("NO_SOURCE_CHANGE_TO_ADMIT")
    return {"schema": "pie-source-tree-v0.1", "base_revision": base,
            "candidate_revision": candidate, "candidate_tree": git(repo, "rev-parse", candidate + "^{tree}"),
            "changes": changes}


def _dependencies_current(boundary, roots):
    for role, records in boundary.get("checked_dependencies", {}).items():
        for record in records if role == "updates" else [records]:
            source = record.get("source", record)
            bound(dict(source, pointer=record.get("pointer", source.get("pointer", ""))), roots)


def admit(request, policy, *, repo):
    """Use a host-owned policy; arbitrary contributor JSON is not that policy."""
    if request.get("schema") != "pie-source-admission-v0.1" or policy.get("schema") != "pie-source-admission-policy-v0.1":
        raise ValueError("BIND_SOURCE_ADMISSION_REQUEST_AND_HOST_POLICY")
    roots = policy["evidence_roots"]
    artifact_ref = request["artifact"]
    artifact = bound(artifact_ref, roots)
    current = snapshot(repo, request["base_revision"], request["candidate_revision"])
    if artifact != current:
        raise ValueError("CERTIFIED_ARTIFACT_IS_NOT_EXACT_CANDIDATE_TREE")
    if request["repository"] != policy["repository"]:
        raise ValueError("WRONG_SOURCE_REPOSITORY")
    authority = bound(policy["authority"], roots)
    required = policy["required_claim_scope"]
    if not required or len(required) != len(set(required)):
        raise ValueError("BIND_NONEMPTY_AUTHORITY_CLAIM_SCOPE")
    for change in current["changes"]:
        covered = set()
        for route in policy.get("source_coverage", []):
            if fnmatch.fnmatchcase(change["relative_path"], route["pattern"]):
                covered.update(route["claims"])
        if not covered or not covered.issubset(set(required)):
            raise ValueError("CHANGED_SOURCE_INTERFACE_UNCOVERED: " + change["relative_path"])
    witness = bound(request["verification"], roots)
    if not (witness.get("passed") is True and witness.get("executed_step_count") == 4
            and len(witness.get("actual_results", [])) == 4 and str(witness.get("contract_identity", "")).startswith(("Verify::", "Verify_2::"))):
        raise ValueError("FULL_NATIVE_VERIFY_EXECUTION_REQUIRED")
    result = witness["actual_results"][3]
    if [x.get("port") for x in witness["actual_results"]] != ["VerificationIntake", "VerificationAdmitted", "VerificationTrial", "VerificationResult"]:
        raise ValueError("NATIVE_VERIFICATION_STAGE_TYPES_REQUIRED")
    if result.get("port") != "VerificationResult" or result.get("verification_complete") is not True:
        raise ValueError("ACTUAL_VERIFICATION_RESULT_REQUIRED")
    if result.get("authority") != authority:
        raise ValueError("AUTHORITY_CHANGED_OR_WEAKENED")
    if result.get("claim_target") != {"kind": "artifact", "source": artifact_ref}:
        raise ValueError("CERTIFICATION_TARGET_MISMATCH")
    certificate = result.get("certificate", {})
    boundary = result.get("dependency_boundary", {})
    if (certificate.get("verdict") != "SCOPED_EXECUTABLE_PREDICATES_PASSED"
            or certificate.get("predicate_verdict") != "SCOPED_EXECUTABLE_PREDICATES_PASSED"
            or boundary.get("status") != "DEPENDENCIES_BOUND" or boundary.get("open_seats")):
        raise ValueError("CERTIFICATION_DEPENDENCIES_OR_PREDICATES_OPEN")
    checked = boundary.get("checked_dependencies", {})
    if not {"pile", "plan", "build", "updates"}.issubset(checked) or not checked["updates"]:
        raise ValueError("ACTUAL_CERTIFICATION_DEPENDENCY_BINDINGS_REQUIRED")
    if set(certificate.get("claim_scope", [])) != set(required):
        raise ValueError("REQUIRED_SOURCE_CLAIMS_NOT_CERTIFIED")
    if certificate.get("unbound_obligations") or certificate.get("open_residents"):
        raise ValueError("SOURCE_CLAIMS_RETAIN_OPEN_OBLIGATIONS")
    trial = result.get("trial", {})
    if not trial.get("trial_complete") or trial.get("ordered_stages") != STAGES or trial.get("quarantine"):
        raise ValueError("FULL_COLOSSEUM_STAGES_REQUIRED")
    laws = trial.get("stages", {}).get("law_trial", [])
    scoped = [x for x in laws if x.get("resident_id") in required]
    obligations = {(r["id"], o) for r in authority["specification"]["residents"] if r["id"] in required for o in r.get("obligations", [])}
    measured = {(x.get("resident_id"), x.get("obligation")) for x in scoped
                if x.get("passed") is True and x.get("predicate_scope") != "SUPPORT_FACE_PRESENCE_ONLY"
                and not x.get("pointer", "").endswith("/claim_count")}
    if not scoped or any(x.get("passed") is not True for x in scoped) or not obligations.issubset(measured):
        raise ValueError("EXACT_EXECUTABLE_OBLIGATION_BINDINGS_REQUIRED")
    if result.get("hessian", {}).get("verdict") != "MATCHED_SOURCE_BOUND_HESSIANS":
        raise ValueError("MATCHED_HESSIAN_REQUIRED")
    if any(x.get("resident_id") in required for x in result.get("update_demands", [])):
        raise ValueError("SOURCE_UPDATE_DEMANDS_REMAIN_OPEN")
    if result.get("observed_runtime", {}).get("verification_module_sha256") != policy["verifier_sha256"]:
        raise ValueError("WRONG_TRUSTED_VERIFIER_IMPLEMENTATION")
    _dependencies_current(boundary, roots)
    for source in authority.get("specification_sources", []):
        bound(source, roots)
    bound(result["parameters_source"], roots)
    review = bound(request["core_update"], roots)
    if not closure_ready(review):
        raise ValueError("COUPLED_CANDIDATE_CORE_EXAMINER_REVIEW_OPEN")
    if review.get("case_source") != policy["coupled_case"]:
        raise ValueError("WRONG_TRUSTED_COUPLED_CASE")
    case = bound(policy["coupled_case"], roots)
    if case.get("candidate_artifact") != artifact_ref:
        raise ValueError("COUPLED_REVIEW_IS_FOR_ANOTHER_CANDIDATE")
    tested = review["seats"]["candidate"]["executions"][1]["snapshot"]
    tested_path = Path(tested["path"]).resolve(strict=True)
    try:
        tested_relative = tested_path.relative_to(Path(repo).resolve(strict=True)).as_posix()
    except ValueError as exc:
        raise ValueError("BIND_TESTED_SOURCE_TO_CANDIDATE_REPOSITORY") from exc
    tested_blob = git(repo, "show", request["candidate_revision"] + ":" + tested_relative, binary=True)
    if hashlib.sha256(tested_blob).hexdigest() != tested["sha256"]:
        raise ValueError("TESTED_SOURCE_DIFFERS_FROM_CANDIDATE_COMMIT")
    for binding in review.get("source_bindings", []):
        path = Path(binding["path"]).resolve(strict=True)
        if not any(path.is_relative_to(Path(r).resolve(strict=True)) for r in roots) or file_ref(path) != binding:
            raise ValueError("STALE_COUPLED_SOURCE_BINDING")
    # Admission of ordinary code can preserve the core. Changing the core also
    # requires its existing, separately bound core-update sequence.
    core_changed = any(x["relative_path"].startswith(("core/", "operators/")) or "/core/" in x["relative_path"] or "/operators/" in x["relative_path"] for x in current["changes"])
    if core_changed:
        sequence = bound(request.get("core_sequence", {}), roots)
        if (sequence.get("schema") != "pie_core_update_sequence_v0_1" or sequence.get("verdict") != "CORE_UPDATE_SEQUENCE_SEATED"
                or [x.get("step") for x in sequence.get("sequence", [])] != ["freeze_parent", "force_residue", "compile_minimal_change", "self_audit", "recoverable_promotion"]):
            raise ValueError("EXISTING_CORE_UPDATE_SEQUENCE_REQUIRED")
        binding = bound(request.get("core_candidate_binding", {}), roots)
        if binding.get("artifact") != artifact_ref or binding.get("core_sequence") != request["core_sequence"]:
            raise ValueError("CORE_UPDATE_CANDIDATE_BINDING_REQUIRED")
        for role in ("packet", "audit"):
            value = bound(binding[role], roots)
            if value.get("artifact") != artifact_ref:
                raise ValueError("CORE_UPDATE_INPUT_TARGET_MISMATCH")
    return {"schema": "pie-source-admission-result-v0.1", "status": "SOURCE_ADMITTED",
            "repository": request["repository"], "base_revision": request["base_revision"],
            "candidate_revision": request["candidate_revision"], "candidate_tree": current["candidate_tree"],
            "artifact": artifact_ref, "verification": request["verification"], "core_update": request["core_update"],
            "claim_scope": required, "core_changed": core_changed,
            "scope": "Exact candidate source tree under the bound authority; deployment is separately witnessed."}

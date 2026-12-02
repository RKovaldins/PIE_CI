"""Recover actual certification dependencies and reverify one unchanged artifact.

This builds an evidence source package. It does not repair T2, re-run completed
Lean proofs, modify frozen returns, or manufacture a native builder return.
The build receipt describes the actual local package-construction steps below.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
PILE = Path(__file__).resolve().parents[1]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def bind(path):
    p = Path(path).resolve()
    return {"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def save(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_bound(ref):
    p = Path(ref["path"]).resolve()
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != ref["sha256"]:
        raise ValueError("stale source: " + str(p))
    return data


def select(value, pointer):
    for token in pointer.lstrip("/").split("/") if pointer else []:
        key = token.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def recover_native_plan(heads_file, identity, out):
    """Export the exact native stored record, retaining the actual SAT receipt."""
    source = bind(heads_file)
    raw = read_bound(source)
    data = json.loads(raw)
    record = data["plans"][identity]
    plan, solution = record["plan"], record["plan_solution"]
    if plan["plan_identity"] != identity or plan.get("schema") != "pie_conjugate_update_plan_v0_1":
        raise ValueError("not the selected native plan")
    if not (solution.get("satisfiable") is True and solution.get("values", {}).get("plan_conjugacy_holds") is True
            and solution.get("model_source_sha256") == plan.get("model_source_sha256")):
        raise ValueError("actual stored model/solution binding does not close")
    destination = out/"NATIVE_PLAN_RECORD.json"
    save(destination, record)  # same object, no insertion or alteration of values
    reread = json.loads(destination.read_text(encoding="utf-8"))
    if canonical(record) != canonical(reread):
        raise ValueError("native plan changed during materialization")
    save(out/"PLAN_RECOVERY.json", {"schema": "pie-existing-native-plan-recovery-v0.1", "native_source_observed": source,
          "native_pointer": "/plans/"+identity, "selected_object_sha256": hashlib.sha256(canonical(record)).hexdigest(),
          "materialized_record": bind(destination), "materialization": "UNCHANGED_SELECTED_OBJECT; unrelated native records excluded",
          "source_scope": "Historical native plan/solver return; this extraction does not execute or re-solve it.",
          "semantic_scope": "Declared math/code-to-Colosseum/Lean construction and manuscript integration; no new general T2 realization."})
    return {"source": bind(destination)}


def construct_artifact_package(entries, target, out):
    """Actually copy and validate this target's source/evidence package.

    Returns the local executed build receipt accepted by the existing boundary's
    source-bound execution-return branch. It is not labelled a native PIE return.
    """
    package = out/"artifact_package"
    package.mkdir()
    trace = []
    checked = []
    for role, ref in entries:
        raw = read_bound(ref)
        checked.append({"role": role, "source": ref, "bytes": len(raw)})
    trace.append({"operation": "check_current_bound_sources", "checked": checked})
    copied = []
    for index, (role, ref) in enumerate(entries):
        original = Path(ref["path"])
        name = f"{index:03d}_{role}" + original.suffix
        destination = package/name
        data = read_bound(ref)
        destination.write_bytes(data)
        copied.append({"role": role, "path": name, "sha256": hashlib.sha256(data).hexdigest(),
                       "bytes": len(data), "original_source": ref})
    trace.append({"operation": "copy_exact_source_bytes", "copied": copied})
    target_rows = [row for row in copied if row["role"] == "exact_claim_target"]
    if len(target_rows) != 1 or target_rows[0]["original_source"] != target:
        raise ValueError("package did not construct the exact requested target copy")
    manifest_path = package/"PACKAGE_MANIFEST.json"
    manifest = {"schema": "pie-certification-evidence-source-package-v0.1", "target": target,
                "target_member": target_rows[0]["path"], "members": copied,
                "scope": "Actual copied finite T2/math/Lean/Colosseum evidence for the unchanged joined measurement artifact",
                "GENERAL_T2": "OPEN; this package establishes no general-domain entity-local realization",
                "historical_reference_policy": "Copied historical records retain original embedded locators/statuses. Packaging their bytes does not revalidate every historical embedded claim or current source checkout."}
    save(manifest_path, manifest)
    trace.append({"operation": "write_artifact_package_manifest", "manifest": bind(manifest_path), "target": target})
    failures = []
    for member in copied:
        p = (package/member["path"]).resolve()
        if not p.is_relative_to(package.resolve()) or bind(p)["sha256"] != member["sha256"]:
            failures.append(member["path"])
    if read_bound(target) != (package/target_rows[0]["path"]).read_bytes():
        failures.append("exact target copy differs")
    trace.append({"operation": "validate_copied_artifact_package", "files_checked": len(copied), "mismatches": failures,
                  "target_copy_sha256": bind(package/target_rows[0]["path"])["sha256"]})
    receipt = {"schema": "pie-local-artifact-package-build-return-v0.1", "executor": "LOCAL_SOURCE_BUILDER_NOT_NATIVE_BACKEND_EXECUTOR",
               "contract_identity": "dependency_receipts.construct_artifact_package::"+bind(__file__)["sha256"],
               "builder_source": bind(__file__), "executed_step_count": len(trace), "actual_results": trace,
               "passed": not failures, "artifact_target": target, "produced_artifacts": [bind(manifest_path)],
               "scope": "Evidence-package construction and exact source/target integrity; completed mathematical proofs are reused, not rerun or newly certified."}
    save(out/"BUILD_RETURN.json", receipt)
    if failures:
        raise ValueError("actual package construction failed: " + repr(failures))
    return {"source": bind(out/"BUILD_RETURN.json")}


def close_join(handoff_state, out, *, native_heads=None, plan_identity="pie-plan::168bedcd4cbc5eca4f806498"):
    """Bind existing dependencies and execute same-authority artifact Verify_2."""
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    state_ref = bind(handoff_state)
    state = json.loads(read_bound(state_ref))
    evidence = state["evidence"]
    original_input = evidence["joined_verification_input"]
    parent_ref = evidence["joined_verification"]
    request = json.loads(read_bound(original_input))
    parent = json.loads(read_bound(parent_ref))
    target = copy.deepcopy(request["claim_target"]["source"])
    if parent.get("update_demands") or parent.get("verification_complete") is not True:
        raise ValueError("actual parent does not witness a no-change decision")
    # Native identity matching compares the complete source object. Recover the
    # already existing full source object rather than editing the old receipt.
    same = [x for x in parent["contestant_sources"] if x["path"] == target["path"] and x["sha256"] == target["sha256"]]
    if len(same) != 1:
        raise ValueError("parent no-change witness names another/multiple artifact")
    source_with_metadata = copy.deepcopy(same[0])
    read_bound(source_with_metadata)
    save(out/"TARGET_METADATA_TRANSPORT.json", {"schema": "pie-exact-artifact-metadata-transport-v0.1",
          "original_target": target, "current_target": source_with_metadata,
          "unchanged_coordinates": ["path", "sha256"], "transported_metadata": {k:v for k,v in source_with_metadata.items() if k not in target},
          "parent_verification": parent_ref,
          "reason": "Existing native no-change check compares complete source dictionaries; recover the same source_id metadata already present in the parent's contestant binding.",
          "target_bytes_unchanged": True, "frozen_input_and_parent_unchanged": True})
    request["claim_target"]["source"] = source_with_metadata
    native_heads = Path(native_heads or "C:/Users/Administrator/.codex/plugins/data/pie-host-runtime-personal/backend/plugin-host-runtime/heads.json")
    plan = recover_native_plan(native_heads, plan_identity, out)
    # The original authority-owned seven-resident trial field is the exact
    # authoritative pile for this artifact's scoped predicates.
    pile = {"source": {k:original_input[k] for k in ("path", "sha256")}, "pointer": "/authority/specification"}
    measurement = json.loads(read_bound(source_with_metadata))
    entries = [("exact_claim_target", source_with_metadata), ("original_verify_input", {k:original_input[k] for k in ("path", "sha256")}),
               ("parent_verification", {k:parent_ref[k] for k in ("path", "sha256")}), ("handoff_state", state_ref),
               ("native_plan_record", plan["source"]), ("native_pile_ancestry", bind(PILE/"PILE_SPEC.json"))]
    for index, ref in enumerate(measurement.get("sources") or []):
        entries.append(("measurement_source_"+str(index), ref))
    for key in ["t2_execution", "t2_runtime_checks", "t2_lean_source", "t2_lean_check", "t2_negative_controls",
                "math_specification", "math_generated_code", "bridge_statement", "bridge_solution", "bridge_journal"]:
        if key in evidence:
            entries.append((key, {k:evidence[key][k] for k in ("path", "sha256")}))
    build = construct_artifact_package(entries, source_with_metadata, out)
    deps = {"pile": pile, "plan": plan, "build": build, "updates": [{"source": {k:parent_ref[k] for k in ("path", "sha256")}}]}
    request["certification_dependencies"] = deps
    request["parent_verification"] = {"source": {k:parent_ref[k] for k in ("path", "sha256")}}
    save(out/"CERTIFICATION_DEPENDENCIES.json", deps)
    save(out/"VERIFY_INPUT.json", request)
    sys.path.insert(0, str(ROOT/"PIE_v2.0/Fin"))
    from pie_runtime import verification_path as verification
    # Do not mutate active shared route cells. Local invocation uses the exact
    # existing native functions and isolates their produced receipts here.
    before = os.environ.get("PLUGIN_DATA")
    os.environ["PLUGIN_DATA"] = str(out/"runtime_receipts")
    journal = []
    try:
        boundary = verification.certification_dependency_boundary(request, root=ROOT)
        save(out/"BOUNDARY_PREFLIGHT.json", boundary)
        current = request
        for i, fn in enumerate([verification.verification_bind, verification.verification_admit, verification.verification_trial, verification.verification_compare]):
            start = time.monotonic()
            current = fn(current, root=ROOT, runtime_python=sys.executable)
            p = out/(str(i)+"_"+current["port"]+".json")
            save(p, current)
            journal.append({"stage": fn.__name__, "elapsed_seconds": time.monotonic()-start, "actual_return": bind(p)})
            save(out/"JOURNAL.json", journal)
    finally:
        if before is None:
            os.environ.pop("PLUGIN_DATA", None)
        else:
            os.environ["PLUGIN_DATA"] = before
    certificate = current["certificate"]
    result = {"schema": "pie-exact-artifact-certification-dependency-join-v0.1",
              "verdict": certificate["verdict"], "predicate_verdict": certificate.get("predicate_verdict"),
              "dependency_status": certificate["dependency_boundary"]["status"],
              "open_dependency_seats": certificate["dependency_boundary"]["open_seats"],
              "authority_preserved": current["authority"] == json.loads(read_bound(original_input))["authority"],
              "artifact_path_hash_preserved": all(current["claim_target"]["source"][k] == target[k] for k in ("path", "sha256")),
              "claim_scope_preserved": current["certificate"]["claim_scope"] == json.loads(read_bound(original_input))["claim_scope"],
              "frozen_input_preserved": bind(original_input["path"])["sha256"] == original_input["sha256"],
              "frozen_parent_preserved": bind(parent_ref["path"])["sha256"] == parent_ref["sha256"],
              "hessian_verdict": current["hessian"].get("verdict"), "reverification": current.get("reverification"),
              "actual_verification": bind(out/"3_VerificationResult.json"), "dependency_bindings": deps,
              "GENERAL_T2": "OPEN; no general-domain realization or universal Python refinement established",
              "proof_reexecution": False, "build_scope": "Actual constructed and validated evidence source package, tied to the exact unchanged artifact",
              "verification_implementation": bind(ROOT/"PIE_v2.0/Fin/pie_runtime/verification_path.py")}
    save(out/"RESULT.json", result)
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = close_join(args.state, args.out)
    print(json.dumps({k:result[k] for k in ["verdict", "predicate_verdict", "dependency_status", "open_dependency_seats", "hessian_verdict", "GENERAL_T2", "actual_verification"]}, ensure_ascii=False, indent=2))

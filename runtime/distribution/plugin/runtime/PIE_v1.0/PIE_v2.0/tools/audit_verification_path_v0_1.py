"""Task-3 recovery audit; emits data only, never installs or runs a cold trial."""
from __future__ import annotations

import ast
import hashlib
import json
from collections import Counter
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
OUT = V2 / "piles/verification_path_v0_1"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def emit(name, value):
    # Derived audit artifacts, not runtime authority or source rewrites.
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    contract = read(OUT / "VERIFICATION_PATH_v0_1.json")
    source_paths = {
        "plan": "architecture/PIE_RESEARCH_PATH_TASK_PLAN_v0_1.md",
        "path_contract": "piles/verification_path_v0_1/VERIFICATION_PATH_v0_1.json",
        "path_spec": "piles/verification_path_v0_1/VERIFICATION_PATH_SPEC_v0_1.md",
        "audit_implementation": "tools/audit_verification_path_v0_1.py",
        "catalogue": "Fin/pie_runtime/operation_catalogue.py",
        "adapters": "Fin/pie_runtime/operation_adapters.py",
        "forcing": "Fin/pie_runtime/forcing_map.py",
        "contracts": "Fin/pie_runtime/runtime_contracts.py",
        "materializer": "tools/materialize_plugin_reverification_v0_1.py",
        "installer": "tools/install_plugin_verification_correction_v0_1.py",
        "post_update": "piles/compare_verify/POST_UPDATE_VERIFICATION_v0_1.md",
        "authority_pile": "piles/compare_verify/PILE_SPEC_v0_3.json",
        "continuity": "piles/pie_plugin_continuity_v0_1/THEOREM_FIRST_ORDER_SPECIFICATION_BEFORE_SECOND_ORDER_REALIZATION_v0_1.md",
        "hessian_parameters": "piles/compare_verify/MATCHED_HESSIAN_PARAMETERS_v0_1.json",
        "baseline_chart": "piles/compare_verify/LIVE_COLOSSEUM_COMPARISON_v0_1.json",
        "install_receipt": "runs/pie_plugin_post_update_verification_v0_1/install/20261016T134853924527Z/receipt.json",
    }
    history = contract["historical_example"]
    observations, raw = {}, {}
    for phase, key in (("before_correction", "before"), ("after_correction", "after")):
        folder = V2 / history["root"] / phase
        for kind in ("trial", "hessian"):
            path = folder / (kind + "_witness.json")
            demand(sha(path) == history[key + "_" + kind + "_sha256"], "Changed historical witness: " + str(path))
            source_paths[key + "_" + kind] = str(path.relative_to(V2))
            raw[key + "_" + kind] = read(path)
        trial = raw[key + "_trial"]
        demand(trial["executed_step_count"] == 3, "Colosseum step count differs")
        demand([r["port"] for r in trial["actual_results"]] == ["ColosseumIntake", "AdmittedContestant", "ColosseumResult"], "Colosseum port transport differs")
        result = trial["actual_results"][2]
        hessian = raw[key + "_hessian"]["actual_results"][0]
        demand(hessian["verdict"] == "MATCHED_SOURCE_BOUND_HESSIANS", "Not a matched Hessian return")
        for index, face in enumerate(("authority_chart", "comparison_chart")):
            chart = result[face]
            hchart = hessian["charts"][index]
            demand(hchart["source"]["sha256"] == sha(folder / "trial_witness.json"), "Hessian parent receipt mismatch")
            demand(hchart["source_pointer"] == "/actual_results/2/" + face, "Hessian source pointer differs")
            for field in ("axes", "values", "gauge", "invariant"):
                demand(chart[field] == hchart[field], "Hessian chart face differs: " + field)
        a, b = hessian["charts"]
        demand(all(a[field] == b[field] for field in ("axes", "gauge", "invariant")), "Unmatched common face")
        delta = [[x-y for x,y in zip(ra, rb)] for ra,rb in zip(hessian["H_a"], hessian["H_b"])]
        demand(delta == hessian["delta_H"], "Stored Hessian subtraction differs")
        norm = sum(x*x for row in delta for x in row) ** 0.5
        demand(abs(norm-hessian["frobenius_delta"]) < 1e-12, "Stored Hessian norm differs")
        probe = read(folder / "probe.json")
        source_paths[key + "_probe"] = str((folder / "probe.json").relative_to(V2))
        observations[key] = {
            "axes": len(result["comparison_chart"]["axes"]),
            "support_counts": dict(Counter(x["classification"] for x in result["comparison_scratchpad"])),
            "recoverability": result["recoverability"]["verdict"],
            "failed_laws": sum(not law["passed"] for law in result["stages"]["law_trial"]),
            "law_bindings": len(result["stages"]["law_trial"]),
            "unbound_obligation_debts": len(result["unresolved_debts"]),
            "all_default_laws_are_claim_count_checks": all(law["operator"] == "count_gte" and law["pointer"].endswith("/claim_count") for law in result["stages"]["law_trial"]),
            "probe_returncode": probe["returncode"],
            "probe_checks": probe["checks"],
            "frobenius_delta": norm,
        }
    before = raw["before_trial"]["actual_results"][2]["comparison_chart"]
    after = raw["after_trial"]["actual_results"][2]["comparison_chart"]
    demand(before["axes"] == after["axes"], "Before/after coordinate identities differ")
    restored = [axis["id"] for axis,x,y in zip(after["axes"],before["values"],after["values"]) if x == 0 and y == 1]
    demand(len(restored) == 7, "Historical seven-face restoration differs")
    demand(observations["after"]["probe_returncode"] == 0, "Historical corrected probe was not successful")
    demand(all(observations["after"]["probe_checks"].values()), "Historical corrected checks did not all pass")
    # Verify authority did not change across these two trial returns.
    demand(raw["before_trial"]["actual_results"][0]["authority"] == raw["after_trial"]["actual_results"][0]["authority"], "Frozen historical authority differs")
    audit = {
        "schema": "pie-verification-path-witness-audit-v0.1",
        "scope": "RECEIPT_BYTES_PORT_TRANSPORT_CHART_IDENTITY_AND_STORED_ARITHMETIC_NOT_SEMANTIC_CERTIFICATION",
        "passed": True, "historical": observations, "restored_faces": restored,
        "semantic_law_adequacy": "NOT_ESTABLISHED_BY_CLAIM_COUNT_CHECKS",
        "new_runtime_execution": False, "runtime_changes": [],
        "audited_receipts": [{"relation": "HISTORICAL_RECORD_NOT_CURRENT_EXECUTABLE_DEPENDENCY", "artifact_path": str((V2/path).resolve()), "content_sha256": sha(V2/path)} for sid,path in source_paths.items() if sid.startswith(("before_", "after_"))],
    }
    emit("WITNESS_AUDIT_v0_1.json", audit)
    source_paths["witness_audit"] = "piles/verification_path_v0_1/WITNESS_AUDIT_v0_1.json"
    sources = [{"source_id": sid, "path": str((V2 / path).resolve()), "sha256": sha(V2 / path)} for sid,path in source_paths.items()]
    source_by_id = {x["source_id"]: x for x in sources}
    emit("SOURCE_BINDINGS_v0_1.json", {"schema": "pie-verification-path-source-bindings-v0.1", "sources": sources})
    # Extract exact chart data, not the whole historical execution cone: an old
    # foreign-client probe has ephemeral ancestry which must not be re-admitted
    # as a currently executable dependency. Parent bytes stay pinned and audited.
    chart_packet = {face: raw["after_trial"]["actual_results"][2][face] for face in ("authority_chart", "comparison_chart")}
    chart_packet["lineage"] = {"relation": "EXACT_FACE_EXTRACTION_FROM_AUDITED_HISTORICAL_RETURN", "parent_artifact": source_by_id["after_trial"]["path"], "parent_content_sha256": source_by_id["after_trial"]["sha256"], "parent_pointers": ["/actual_results/2/"+face for face in ("authority_chart", "comparison_chart")], "extractor_artifact": str(Path(__file__)), "extractor_content_sha256": sha(Path(__file__))}
    emit("CHART_PAIR_v0_1.json", chart_packet)
    chart_source = {"path": str(OUT/"CHART_PAIR_v0_1.json"), "sha256": sha(OUT/"CHART_PAIR_v0_1.json")}
    intake = {"chart_pair": {"charts": [{"source": chart_source, "pointer": "/"+face} for face in ("authority_chart", "comparison_chart")], "parameters_source": {k: source_by_id["hessian_parameters"][k] for k in ("path", "sha256")}}}
    emit("MATCHED_HESSIAN_INTAKE_v0_1.json", intake)
    residents = [{"id": s["resident"], "relation": s["input"] + " -> " + s["output"], "scope": s["id"], "independence_family": s["id"], "aptitudo": s["obligations"][0], "valentia": "DERIVED_PATH_REQUIREMENT_NOT_PLUGIN_VERDICT", "obligations": s["obligations"], "source_ids": s["source_ids"]} for s in contract["stages"]]
    continuity = contract["continuity"]
    residents.append({"id": continuity["resident"], "relation": continuity["logical_order"], "scope": "all stage transitions", "independence_family": "continuity", "aptitudo": "recoverable executor ancestry", "valentia": "SOURCE_NORMATIVE_REQUIREMENT", "obligations": continuity["obligations"], "source_ids": continuity["source_ids"]})
    stages = {x["id"]: x for x in contract["stages"]}
    edges = [{"id": x["id"], "members": [stages[x["from"]]["resident"], stages[x["to"]]["resident"], "V_continuity"], "joint_obligations": [x["invariant"]]} for x in contract["connections"]]
    constituents = []
    for sid in ("plan", "catalogue", "adapters", "forcing", "contracts", "materializer", "installer", "continuity", "post_update", "witness_audit", "path_contract"):
        related = [r["id"] for r in residents if sid in r["source_ids"]] or [r["id"] for r in residents]
        constituents.append({"id": "C_"+sid, "label": sid, "reference": source_by_id[sid], "provenance_class": "SOURCE_CODE_OR_RECORDED_RECEIPT" if sid not in ("plan", "path_contract") else "USER_TASK_OR_DERIVED_SPECIFICATION", "attribution_boundary": "original source stays distinct from this task's inferred composition", "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY", "source_contribution": "See checked source and symbol locations in VERIFICATION_PATH_SPEC_v0_1.md", "pie_inference": "Path contract recovers supported stage connections; remaining demands are not enacted implementations.", "user_cross_connection": "Task 3: recover verification as a reusable path, using compare_verify as example only.", "maps_to_residents": related, "maps_to_hyperedges": [e["id"] for e in edges if set(e["members"]) & set(related)]})
    specification = {"pile_id": "verification_path_v0_1", "unknown": "Which executable composition realizes verification and which typed connections remain to construct?", "historical_parent_epoch": "compare_verify witnessed example; task 3 separate path recovery", "construction_triad": {"action": "recover and specify verification", "actionable_surface": "source-bound path graph, existing contracts and checked historical returns", "actor": "LLM with Serena and PIE; no runtime update authority"}, "residents": residents, "hyperedges": edges, "constituents": constituents, "candidates": []}
    factory_sources = [s for s in sources if not s["source_id"].startswith(("before_", "after_")) and s["source_id"] not in ("authority_pile", "baseline_chart")]
    demand(all(set(r["source_ids"]) <= {s["source_id"] for s in factory_sources} for r in residents), "Resident source binding absent")
    emit("FACTORY_INPUT_v0_1.json", {"specification": specification, "sources": factory_sources})
    for path in (V2 / source_paths["catalogue"], V2 / source_paths["adapters"], Path(__file__)):
        ast.parse(path.read_text(encoding="utf-8-sig"))
    print(json.dumps({"passed": True, "sources": len(sources), "residents": len(residents), "hyperedges": len(edges), "restored_faces": restored, "after_support_counts": observations["after"]["support_counts"], "factory_input_bytes": (OUT/"FACTORY_INPUT_v0_1.json").stat().st_size}))


if __name__ == "__main__":
    main()

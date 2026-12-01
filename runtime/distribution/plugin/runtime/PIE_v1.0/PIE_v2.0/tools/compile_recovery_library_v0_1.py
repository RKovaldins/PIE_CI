"""Seat Task 1 paths + Task 2 derived obligations as non-executable knowledge."""
import argparse
import hashlib
import json
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]


def binding(path, root):
    return {"path": path.resolve().relative_to(root.resolve()).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def compile_library(root):
    root = Path(root).resolve()
    v2 = root / "PIE_v2.0"
    paths = {}
    for task, folder, documents in (("task1", "repo_wide_path_recovery_intake_v0_1", ["COVERAGE_RECORD_v0_1.md"]),
                                     ("task2", "generic_adapter_derivation_v0_1", ["DERIVATION_RECORD_v0_1.md", "SOLVER_EVIDENCE_v0_1.json"])):
        base = v2 / "piles" / folder
        for name in ["PILE_SPEC_v0_1.json", "FACTORY_RECEIPT_v0_1.json", *documents]:
            paths[task + "/" + name] = base / name
    piles = {}
    for task in ("task1", "task2"):
        pile = json.loads(paths[task+"/PILE_SPEC_v0_1.json"].read_text(encoding="utf-8"))
        receipt = json.loads(paths[task+"/FACTORY_RECEIPT_v0_1.json"].read_text(encoding="utf-8"))
        actual = receipt["actual_results"][0]
        if actual.get("port") != "ConstructedPile" or actual.get("pile_constructed") is not True or actual["pile"] != pile:
            raise ValueError("materialized pile does not match native construction: " + task)
        piles[task] = pile
    operations = {"R_pile_factory_compile": ["ConstructPile"], "R_universal_translation": ["pie_translate_packet"],
                  "R_colosseum_trial": ["ColosseumTrial", "Verify"]}
    forms = {"R_derivation_atlas": ["pie.intake.incremental_atlas"], "R_repository_intake": ["pie.intake.incremental_atlas"],
             "R_matched_hessian_comparison": ["pie.intake.matched_hessians"]}
    entries = []
    for row in piles["task1"]["residents"]:
        entries.append({"id": "path/"+row["id"], "kind": "path", "relation": row["relation"], "scope": row["scope"],
                        "operational_role": "RECOVERED_PATH_KNOWLEDGE_NOT_NEW_EXECUTABLE",
                        "recorded_resident": row, "operation_ids": operations.get(row["id"], []), "intake_schema_ids": forms.get(row["id"], []),
                        "recorded_hyperedges": [edge for edge in piles["task1"]["hyperedges"] if row["id"] in edge["members"]],
                        "parent": "task1/PILE_SPEC_v0_1.json",
                        "integration_relation": "Current declaration references are rebound separately; original historical source claims are not rewritten."})
        if row["id"] in ("R_generic_adapter_gap", "R_universal_translation"):
            entries[-1]["related_knowledge"] = [{"entry_id":"adapter/generic", "relation":"DERIVED_ADAPTATION_CONTRACT_SUCCESSOR", "status":"CONTRACT_DERIVED_EXECUTABLE_REALIZATION_OPEN"}]
    evidence = json.loads(paths["task2/SOLVER_EVIDENCE_v0_1.json"].read_text(encoding="utf-8"))
    entries.append({"id": "adapter/generic", "kind": "adapter_contract", "relation": "GENERIC_ADAPTATION_CONSTRUCTION_CONTRACT",
                    "scope": "source/target interfaces, invariant image, role/authority, realization, recovery and loss/return requirements",
                    "operational_role": "DERIVED_CONSTRUCTION_CONSTRAINTS_NOT_GENERIC_ADAPTER_IMPLEMENTATION",
                    "facets": piles["task2"]["residents"], "hyperedges": piles["task2"]["hyperedges"],
                    "parent": "task2/PILE_SPEC_v0_1.json", "operation_ids": [],
                    "open_realization": "derive_adapter has no generic executable realization established by these packages",
                    "related_knowledge": [{"entry_id":"path/"+identity,"relation":"RECOVERED_COMPONENT_OR_PARENT_DEMAND_NOT_COMPLETE_ADAPTER"} for identity in ("R_generic_adapter_gap","R_universal_translation","R_declared_invocation")],
                    "reported_solver_probes": evidence["probes"],
                    "integration_corrections": {
                        "C1": "Finite injectivity at |S|=3>|T|=2 is impossible in the reported encoding; this refutes universal invertibility, not every form of adaptation.",
                        "C2": "SAT is feasibility of the supplied constraint-preserving encoding, not a necessity or universal-existence proof. The raw report remains attributed historical evidence.",
                        "inverse_scope": "A two-sided bijection requires equal finite cardinalities; a left inverse on the image is a different scope.",
                        "recovery_scope": "Exact Decode(Transport(Encode(x)))=x applies to admitted lossless transports. Lossy adapters require an explicit quotient/recovery scope or sufficient retained residue, not an invented inverse."},
                    "construction_requirements": [
                        "Bind source and target domains, grammars and typed interfaces.",
                        "Use translation as a component only when representation transport is required and supported.",
                        "Preserve operational-floor reference roles, invariant image and authority/certificate scope.",
                        "Retain declared callable binding and witnessed interface composition as separate obligations.",
                        "State admissible recovery scope and explicit loss/residue; do not require every adapter to be invertible.",
                        "Return actual consequences; proposed candidates gain no executable authority from this library." ]})
    return {"schema": "pie-recovery-library-v0.1", "identity": "task1_paths_task2_adaptation_v0_1",
            "parents": [dict(binding(path, root), source_id=sid, role="HISTORICAL_CONSTRUCTION_OR_DERIVATION_RECORD_NOT_CURRENT_EXECUTABLE_ANCESTRY") for sid,path in paths.items()],
            "entries": entries, "coverage": "bounded source closure recovered in Task 1, not independently established exhaustive repository coverage",
            "promotion_law": "Recover knowledge; bind domain; construct/check candidate; obtain actual return; only then admit a lawful executable contract through its existing return path.",
            "execution_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=V2.parent)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    library = compile_library(args.root)
    path = args.output or args.root / "PIE_v2.0/Fin/spec/recovery_library_v0_1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(library, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps({"output": str(path), "entries": len(library["entries"]), "parents": len(library["parents"]), "execution_authorized": False}))


if __name__ == "__main__":
    main()

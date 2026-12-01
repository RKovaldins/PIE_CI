"""Prepare factory input, then materialize an ACTUAL native ConstructPile return.

This is file transport, not a substitute pile constructor or implementation
executor. Existing sources and previously materialized outputs are never replaced.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
ROOT = V2.parent
DEST = V2 / "architecture"
ORIGINALS = [
    "Boolean_Gates_Valere.PNG", "FIN_PILE_INVARIANT_PROVENANCE_v0_1.md",
    "GAUGE_OF_THE_INVARIANT_SEAT_v0_1.md", "GEOMETRIC_GENERATOR_SYSTEM_MAP_v0_1.md",
    "OPENCODE_HANDOFF_PATH_INTAKE_AND_ADAPTER_DERIVATION_v0_1.md",
    "PIE_ENTIRE_SYSTEM_DAG_INTERNAL_MODEL_v0_1.json", "PIE_ENTIRE_SYSTEM_DAG_v0_1.png",
    "PIE_RECOVERY_LIBRARY_ADAPTATION_INTEGRATION_v0_1.md",
    "PIE_RESEARCH_PATH_TASK_PLAN_v0_1.md", "RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md",
    "RATIO_CONSTRUENDI_LOGICAL_NECESSITY_RECONSTRUCTION_NOTE_v0_1.md",
    "ratio_construendi_workspace_contract_v0_1.json", "README.md", "softmaxPNG.PNG",
]
SOURCES = ORIGINALS + ["PIE_V2_0_UPDATE_PLAN_v0_1.md", "PILE_ROLE_v0_1.md"]
OUTPUTS = ["PILE_SPEC_v0_1.json", "PILE_READ_v0_1.md", "CONSTITUENT_LEDGER_v0_1.json",
           "CONSTITUENT_LEDGER_v0_1.md", "FACTORY_RECEIPT_v0_1.json",
           "FACTORY_EXECUTION_v0_1.json", "SOURCE_SNAPSHOT_v0_1.json",
           "MATERIALIZATION_CHECK_v0_1.json"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def put(name, value):
    path = DEST / name
    data = (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"refusing to overwrite existing artifact: {path}")
    else:
        path.write_bytes(data)


def ref(path):
    return {"path": str(path), "sha256": sha(path)}


def resident(key, relation, scope, family, sources, obligations, ports):
    return {"id": key, "relation": relation, "scope": scope,
            "independence_family": family, "source_ids": sources,
            "aptitudo": {"inputs": ports[0], "outputs": ports[1]},
            "valentia": "Admits typed joins to incident residents; no executed candidate is asserted.",
            "obligations": obligations}


def prepare():
    sources = [{"source_id": f"S{i:02}", **ref(DEST / name)} for i, name in enumerate(SOURCES, 1)]
    inventory = [{**s, "bytes": (DEST / name).stat().st_size,
                  "preexisting": name in ORIGINALS} for s, name in zip(sources, SOURCES)]
    r = [
        resident("R_generator", "Local cut -> self projection -> typed split; shared ancestry licenses comparison, not identity.",
                 "PIE v2 generator ancestry and descendants", "geometric_generator", ["S04", "S06", "S10"],
                 ["Keep PiXPi, Ix and QXQ distinct; carry the declared observer and domain readout.",
                  "Do not replace a constrained architecture's open realization with another ungrounded parent."],
                 (["local_cut", "projector", "scope"], ["typed_interface", "candidate_family"])),
        resident("R_roles", "Declare gauge, operational floor, role and transport before comparing or invoking.",
                 "Comparison, interpretation and source/operation discrimination", "gauge_and_role", ["S03", "S05", "S10", "S15"],
                 ["A name, reference or historical instruction is not present execution authority.",
                  "Retain gauge changes and unresolved correspondence instead of guessing from labels."],
                 (["typed_reference", "gauge", "authority"], ["admitted_comparison_face", "located_obligation"])),
        resident("R_pile", "Intake constituents -> admitted residents -> joint hyperedges -> candidate trial, perturbation and carry.",
                 "Active specification and inquiry construction", "ratio_construendi", ["S10", "S11", "S12", "S13", "S16"],
                 ["Retain construction triad, unknown, historical parent, source attribution, independence and open candidate fiber.",
                  "A folder, formula, hash or compiled pressure is not a witnessed realization.",
                  "User designation seats architecture in place without relocating original sources."],
                 (["sources", "demand", "unknown"], ["typed_pile", "construction_pressure", "residue"])),
        resident("R_attribution", "Source contribution, user cross-connection and PIE inference remain separately attributable.",
                 "Normative, explanatory, historical and illustrative constituents", "attribution_boundary", ["S01", "S02", "S07", "S10", "S11", "S14", "S16"],
                 ["Do not count dependent copies as independent constraints.",
                  "Do not promote physics-facing explanations, diagram labels or numeric illustrations to domain proof.",
                  "Keep unreviewed cited material referenced, not asserted as reviewed source closure."],
                 (["constituent", "provenance", "source_role"], ["attributed_constraint", "unresolved_reference"])),
        resident("R_continuity", "Actual action and observer returns retain non-erased ancestry across generations.",
                 "ENGINE work recovery, receipts and successor instantiation", "return_and_nonerasure", ["S05", "S06", "S08", "S10", "S15"],
                 ["Keep proposal, action, consequence, witness and carry distinct.",
                  "Retain exact product and parent identities; unknown reachability does not establish deletion.",
                  "Return into the next admitted field without silently restarting all work."],
                 (["parent", "actual_consequence", "residue"], ["recoverable_successor", "scoped_close"])),
        resident("R_library", "Recovered knowledge locates applicable contracts or construction obligations; it grants no execution authority by itself.",
                 "Task 1 library and current-contract recovery", "recovery_library", ["S05", "S08", "S09", "S15"],
                 ["Retain current source bindings, historic parents and route/contract/recovery distinctions.",
                  "Demonstrate cold retrieval of applicable knowledge without treating recorded coverage as exhaustive certification."],
                 (["demand", "recovered_relations"], ["applicable_contract", "construction_obligation"])),
        resident("R_adapter", "Derive candidate correspondences under source/target contracts; preserve authority, invariants, explicit loss and supported recovery.",
                 "Task 2 generic adaptation and concrete applications", "generic_adaptation", ["S05", "S08", "S09", "S15"],
                 ["Universal translation is a component, not the whole adapter generator.",
                  "Do not assume universal invertibility or promote SAT feasibility to semantic necessity.",
                  "Derive missing correspondence, execute the admitted realization, and return actual effects."],
                 (["source_contract", "target_contract", "constraints"], ["adapter_candidates", "witnessed_adapter", "loss_residue"])),
        resident("R_trial", "Actual build enters specification authority -> compare -> matched Hessian -> localized updates -> Verify_2 -> scoped certificate plus residue.",
                 "Task 3 verification and incident re-verification", "comparison_and_certification", ["S06", "S09", "S10", "S15"],
                 ["Normalize to a source-bound common chart before comparison; preserve OR when not discriminated.",
                  "Bind obligations to executable predicates or explicit evidence support and retain their scope.",
                  "A zero measured Hessian difference is not evidence of a discriminating test or universal conformance."],
                 (["authoritative_pile", "actual_build", "readout_maps"], ["hyperedges", "update_demands", "scoped_certificate", "residue"])),
        resident("R_workflow", "Source-backed planning -> ENGINE-carried work -> bound executor -> accounted actual return; discovery is not a fixed stage sequence.",
                 "Task 4 integrates the other paths", "research_composition", ["S05", "S08", "S09", "S15"],
                 ["Planning lineage must be recovered, not invented labels; plan SAT is not execution.",
                  "ENGINE carries work, not a mandatory executor at every abstract stage.",
                  "A Qwen proposal, materialized binding and executed construction are distinct products under one identity.",
                  "Join the complete output boundary and fresh recovery before claiming an end-to-end result."],
                 (["pile", "lineage", "work_item", "proposal"], ["plan", "checked_construction", "executor_return"])),
        resident("R_realizations", "Paper authoring and Modelica simulation/visualization are separate realizations connected through shared typed research interfaces.",
                 "Tasks 5 and 6; downstream artifacts do not become plugin core", "parallel_realizations", ["S09", "S15", "S16"],
                 ["Paper claims consume measured run and literature references, with explicit missing evidence.",
                  "Modelica consumes typed inputs and emits versioned outputs with separate compile, simulation, render and scientific witnesses.",
                  "Do not integrate a specific broken or formerly validated vehicle file as plugin authority."],
                 (["research_contract", "evidence", "typed_model"], ["manuscript_artifact", "simulation_artifact", "visual_artifact", "witnesses"])),
        resident("R_readout", "Action and observer lanes compare owned prediction and actual world consequence; Boolean validity and numeric/physical valere are different coordinates.",
                 "Whole-system map and illustrative gate/softmax material", "system_readout", ["S01", "S06", "S07", "S10", "S14"],
                 ["Use the DAG as revisionable synthesis, not a replacement for source operator order.",
                  "A normalized distribution or gate decision does not establish unique mechanism, causal force or scientific truth."],
                 (["prediction", "world_return", "typed_measure"], ["readout", "audit", "retained_alternatives"])),
    ]
    edge_rows = [
        ("E_source_intake", ["R_pile", "R_attribution", "R_roles"], "Admit sources with type/scope/provenance and role before compiling joint constraints."),
        ("E_generator_compare", ["R_generator", "R_roles", "R_trial", "R_readout"], "Construct the common chart and declared readout without identifying unrelated operational floors."),
        ("E_recover_adapt", ["R_library", "R_adapter", "R_workflow"], "Recover an applicable contract or derive the missing correspondence; caching alone does not construct or authorize it."),
        ("E_construct_return", ["R_pile", "R_workflow", "R_continuity"], "Bind source-backed work, proposal/check, executor, exact output boundary and recoverable actual return under the same construction."),
        ("E_verify_update", ["R_trial", "R_workflow", "R_continuity"], "Translate supported discrepancies to localized changes and return the successor through affected verification, not rewritten authority."),
        ("E_adapter_applications", ["R_adapter", "R_realizations", "R_workflow"], "Construct concrete paper and Modelica bindings as separate realizations with explicit executable returns and loss."),
        ("E_realization_witness", ["R_realizations", "R_attribution", "R_trial", "R_continuity"], "Bind each versioned artifact to its own evidence scope; old validation does not validate changed bytes."),
        ("E_selective_reentry", ["R_library", "R_workflow", "R_trial", "R_continuity"], "Retain dependency incidence so changed interfaces reopen affected obligations rather than causing a whole-workflow restart."),
        ("E_authority_close", ["R_pile", "R_roles", "R_attribution", "R_continuity"], "Keep specification authority, construction closure, implementation certification, empirical claims and open residue distinct."),
    ]
    edges = [{"id": e, "members": members, "joint_obligations": [o]} for e, members, o in edge_rows]
    mappings = [
        (["R_attribution", "R_readout"], "Historical gate-versus-value discussion image; not an executable instruction or numeric proof.", "historical_discussion_image"),
        (["R_attribution", "R_generator"], "Explanatory provenance of translated invariant faces, with its own claimed derivation boundaries.", "explanatory_provenance"),
        (["R_roles", "R_generator"], "Normative gauge/zero-seat declaration and transport distinctions; dedicated generator gauge remains open.", "normative_scoped_note"),
        (["R_generator", "R_readout"], "Compact generator ancestry, split, interface and moving-projector map.", "structural_map"),
        (["R_library", "R_adapter", "R_workflow", "R_roles", "R_continuity"], "Historical Tasks 1/2 lane instructions and native service/authority contracts; do not re-execute them on mention.", "historical_handoff"),
        (["R_generator", "R_continuity", "R_trial", "R_readout"], "Revisionable operational synthesis, action/observer lanes and next-generation return; not timeless completed competence.", "revisionable_system_synthesis"),
        (["R_attribution", "R_readout"], "Rendered system DAG as a visualization companion to S06, not independent corroboration.", "dependent_system_image"),
        (["R_library", "R_adapter", "R_workflow", "R_continuity"], "Recorded recovery-library integration, scoped tests, adapter advisory contract and open accounting relation.", "historical_implementation_record"),
        (["R_library", "R_adapter", "R_trial", "R_workflow", "R_realizations"], "Original six separately bounded research assignments, not a compulsory serial pipeline.", "user_task_plan"),
        (["R_pile", "R_attribution", "R_roles", "R_generator", "R_continuity", "R_trial", "R_readout"], "Normative typed-pile grammar, interaction, admission, valere, witness, perturbation and append-only carry.", "normative_grammar"),
        (["R_pile", "R_attribution"], "Reconstruction/provenance of intake and compiler surfaces; cited authors did not formulate PIE.", "method_reconstruction"),
        (["R_pile", "R_attribution"], "Existing normative workspace contract; location convention retained as ancestry and explicitly overridden by user's in-place designation.", "normative_workspace_contract"),
        (["R_pile", "R_generator"], "Generator-centered workspace roles and active inquiry registration demand.", "architecture_entry_note"),
        (["R_attribution", "R_readout"], "Softmax numerical illustration; no independent forcing or semantic proof follows from normalized scores.", "illustrative_image"),
        (["R_library", "R_adapter", "R_trial", "R_workflow", "R_realizations", "R_continuity", "R_roles"], "Verbatim preceding assistant answer, designated update plan; status claims attributed to prior receipts, not freshly certified here.", "user_designated_update_plan"),
        (["R_pile", "R_attribution", "R_roles", "R_realizations", "R_workflow"], "User's architecture-in-place authority designation, retained source roles and no-execution boundary.", "authority_and_location_record"),
    ]
    constituents = []
    for i, (residents, contribution, kind) in enumerate(mappings, 1):
        constituents.append({"id": f"C{i:02}", "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY",
            "label": SOURCES[i-1], "reference": f"S{i:02}", "source_contribution": contribution,
            "provenance_class": kind,
            "attribution_boundary": "Retain the source's scope/role; citation and current bytes do not certify its claims or admit cited executables.",
            "pie_inference": "Model-authored typed projection into incident residents; not exhaustive semantic equivalence or a candidate result.",
            "user_cross_connection": "architecture is the PIE v2.0 specification pile; the preceding response is its update plan.",
            "maps_to_residents": residents,
            "maps_to_hyperedges": [e["id"] for e in edges if set(e["members"]) & set(residents)]})
    specification = {"pile_id": "pie_v2_0_architecture_specification_v0_1",
        "unknown": "What interacting specification relations must PIE v2.0 realize, and which source-bound joins must its update plan construct without conflating declaration, execution, return and certification?",
        "historical_parent_epoch": {"epoch": 13, "role": "current research/plugin carrier parent; earlier theory and diagram ancestry retained, not redated"},
        "construction_triad": {"actor": "existing architecture constituents and user designation",
             "actionable_surface": "PIE_v2.0/architecture in place, under its typed-pile grammar",
             "action": "ConstructPile: compile attributed interacting constraints; no implementation candidate trial"},
        "residents": r, "hyperedges": edges, "constituents": constituents,
        "execution_order": ["intake", "admit", "attach", "intersect", "classify_fiber", "recover_minimal_basis", "compile", "execute", "bind", "perturb", "carry"],
        "candidate_contract": {"required_parts": ["construction_procedure", "dynamics", "readout_maps", "residue"]}}
    put("SOURCE_INVENTORY_v0_1.json", {"schema": "architecture-frozen-source-inventory-v0.1", "sources": inventory})
    put("CONSTRUCTION_INPUT_v0_1.json", {"specification": specification, "sources": sources})
    put("MATERIALIZATION_CONTRACT_v0_1.json", {"schema": "architecture-materialization-effects-v0.1",
        "producer": ref(Path(__file__).resolve()), "outputs": [str(DEST / n) for n in OUTPUTS],
        "mechanism": "Copy the actual native factory product/receipt, retain source bindings, and verify original source bytes. No alternative constructor."})
    print(json.dumps({"sources": len(sources), "residents": len(r), "hyperedges": len(edges),
                      "input_bytes": (DEST / "CONSTRUCTION_INPUT_v0_1.json").stat().st_size}))


def materialize(witness_path):
    inventory = json.loads((DEST / "SOURCE_INVENTORY_v0_1.json").read_text(encoding="utf-8"))
    for s in inventory["sources"]:
        if sha(s["path"]) != s["sha256"]:
            raise ValueError("source changed after freeze: " + s["path"])
    witness = json.loads(witness_path.read_text(encoding="utf-8"))
    def products(x):
        if isinstance(x, dict):
            if x.get("port") == "ConstructedPile" and x.get("pile_constructed") is True:
                yield x
            else:
                for v in x.values():
                    yield from products(v)
        elif isinstance(x, list):
            for v in x:
                yield from products(v)
    found = list(products(witness))
    if not found or any(p != found[0] for p in found):
        raise ValueError("native witness must contain one unambiguous ConstructedPile product")
    product = found[0]
    pile, receipt = product["pile"], product["factory_receipt"]
    inputs = json.loads((DEST / "CONSTRUCTION_INPUT_v0_1.json").read_text(encoding="utf-8"))
    expected = {"schema": "pie_v2_constraint_pile_spec_v0_1", **inputs["specification"]}
    if pile != expected:
        raise ValueError("native pile differs from checked input")
    if pile.get("candidates"):
        raise ValueError("no candidate was authorized for this construction")
    put("PILE_SPEC_v0_1.json", pile)
    put("FACTORY_RECEIPT_v0_1.json", receipt)
    put("SOURCE_SNAPSHOT_v0_1.json", product["source_snapshot"])
    put("FACTORY_EXECUTION_v0_1.json", {"execution_witness": ref(witness_path),
        "certificate_scope": product["certificate_scope"], "native_product": product})
    put("CONSTITUENT_LEDGER_v0_1.json", {"pile_id": pile["pile_id"], "constituents": pile["constituents"]})
    ledger = ["# Constituent ledger\n", "Source contribution, model projection and user designation are separate.\n"]
    for c in pile["constituents"]:
        ledger += [f"## {c['id']} — {c['label']}\n", f"Source: {c['reference']}; role: `{c['provenance_class']}`.\n",
                   c["source_contribution"] + "\n", c["attribution_boundary"] + "\n",
                   "PIE/model projection: " + c["pie_inference"] + "\n",
                   "User connection: " + c["user_cross_connection"] + "\n",
                   "Residents: " + ", ".join(c["maps_to_residents"]) + ".\n"]
    put("CONSTITUENT_LEDGER_v0_1.md", "\n".join(ledger))
    read = ["# PIE v2.0 — architecture specification pile\n",
        "This directory is the user-designated specification pile, constructed in place through native `ConstructPile`.\n",
        "[Typed pile](PILE_SPEC_v0_1.json) · [Verbatim update plan](PIE_V2_0_UPDATE_PLAN_v0_1.md) · [Authority and scope](PILE_ROLE_v0_1.md)\n",
        f"Pile: `{pile['pile_id']}`. {len(pile['residents'])} residents, {len(pile['hyperedges'])} hyperedges, {len(pile['constituents'])} constituents.\n",
        f"Factory closure: `{receipt.get('closure')}`. No candidate supplied; candidate fiber is deliberately uninstantiated.\n",
        "## Joint specification pressure\n"]
    read += [f"- **{r['id']}**: {r['relation']}" for r in pile["residents"]]
    read += ["\n## Continuation\n", "The update plan prioritizes Task 4's same-construction round-trip. It then applies shared adaptation to paper and, separately, Modelica. The six tasks are not a fixed execution schedule.\n",
        "Compare an actual implementation against this authority before deriving implementation deltas. This construction does not run that comparison or the update cascade. Existing scope-limited reports remain attributed claims, not newly certified results.\n",
        "## Recovery\n", "`SOURCE_INVENTORY_v0_1.json` freezes all fourteen originals plus the two added notes. `SOURCE_SNAPSHOT_v0_1.json` is the exact native snapshot. `CONSTRUCTION_INPUT_v0_1.json` preserves the filled factory form. `FACTORY_EXECUTION_v0_1.json` retains the immutable execution witness and exact native product. The constituent ledger preserves source/projection/user roles. No originals were rewritten.\n",
        "Open: implementation candidate comparison, empirical/numeric source validation, the plan's surviving joins, and further incident specification refinements. No exhaustive whole-repository or semantic-completeness claim is made.\n"]
    put("PILE_READ_v0_1.md", "\n".join(read))
    check = {"originals_unchanged": all(sha(s["path"]) == s["sha256"] for s in inventory["sources"] if s["preexisting"]),
             "native_pile_equal_to_input": pile == expected, "candidate_supplied": False,
             "factory_witness": ref(witness_path), "materialized": [ref(DEST / n) for n in OUTPUTS if n != "MATERIALIZATION_CHECK_v0_1.json"]}
    put("MATERIALIZATION_CHECK_v0_1.json", check)
    print(json.dumps({"closure": receipt.get("closure"), "originals_unchanged": check["originals_unchanged"],
                      "native_pile_equal_to_input": True, "output_count": len(OUTPUTS)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "materialize"])
    parser.add_argument("--witness", type=Path)
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare()
    else:
        if args.witness is None:
            parser.error("materialize requires --witness")
        materialize(args.witness.resolve())

"""Source-bound preparation replay; no plugin mutation or historical main calls.

Authored semantic bindings are inputs, not automatic semantic entailment.
Reuse the existing freeze/transport/comparator/Hessian pure functions. Preserve
exact parent bytes and emit six bounded products in a fresh evidence directory.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parents[1]
V1 = V2.parent
OUTPUTS = (
    "PARENTS_FROZEN_v0_1.json", "SORT_PAIR_v0_1.json", "GEN_PAIR_v0_1.json",
    "CROSS_PAIR_v0_1.json", "META_PROCESS_RETURN_v0_1.json", "COLLISION_READOUT_v0_1.md",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def pointer(obj, key):
    for part in key.strip("/").split("/"):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="evidence/pile_collision_pass_0001")
    args = parser.parse_args()
    out = (HERE / args.output).resolve()
    if not out.is_relative_to(HERE / "evidence") or out.exists():
        raise ValueError("Use a new evidence directory inside this collision workspace")

    paths = {
        "K_S": HERE / "PILE_SPEC_v0_1.json",
        "P_S": HERE / "IMPLEMENTATION_PLAN_v0_1.json",
        "K_G": V2 / "piles/epoch_5_theory_zoo_generative_structure_v0_1/PILE_SPEC_v0_1.json",
        "P_G": HERE / "GEN2_PLUGIN_IMPLEMENTATION_PLAN_v0_1.json",
        "S_inversion": HERE / "PLAN_INVERSION_BINDINGS_v0_1.json",
        "G_inversion": HERE / "GEN2_INVERSION_BINDINGS_v0_1.json",
        "S_trace": HERE / "SORT2_TOOL_COMPOSITION_TRACE_v0_1.json",
        "J": HERE / "SORT_GEN_CONJUGATE_COLLISION_v0_1.json",
        "Ratio": V2 / "architecture/ratio_construendi_workspace_contract_v0_1.json",
        "meta_parent": HERE / "META_PROCESS_DESCRIPTION_CORE_CANDIDATE_v0_1.json",
        "reasoning": HERE / "META_PROCESS_REASONING_RECORD_v0_1.json",
        "core": V1 / "core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt",
    }
    anchors = {k: {"path": str(p), "sha256": sha(p)} for k, p in paths.items()}
    data = {k: read(p) for k, p in paths.items() if p.suffix == ".json"}
    ks, ps, kg, pg = (data[k] for k in ("K_S", "P_S", "K_G", "P_G"))
    sb, gb, trace, joint = (data[k] for k in ("S_inversion", "G_inversion", "S_trace", "J"))
    assert kg["unknown"] == pg["unknown"], "Gen plan must retain the actual parent question"
    assert joint["shared_chart"]["basis"] == data["Ratio"]["execution_order"] == kg["execution_order"]
    assert ps["ancestry"]["anchors"][2]["sha256"] == anchors["K_S"]["sha256"]

    tools = {}
    for key, filename in (
        ("freeze", "run_cross_lane_freeze_probe_compare_v0_1.py"),
        ("transfer", "run_cross_lane_transfer_package_v0_1.py"),
        ("compare", "run_cross_lane_comparator_apparatus_v0_1.py"),
        ("hessian", "run_cross_lane_hessian_upgrade_v0_1.py"),
    ):
        path = V1 / "tools" / filename
        tools[key] = module(path, "pile_collision_" + key)
        anchors[key] = {"path": str(path), "sha256": sha(path)}
    f, t, c, h = (tools[k] for k in ("freeze", "transfer", "compare", "hessian"))

    def compare_pair(label, axes, labels, groups, units_a, units_b):
        # The entire binding survives beside its counting projection.
        def incidence(units):
            return {axis: sorted({u["id"] for u in units if axis in u["residents"]}) for axis in axes}
        ia, ib = incidence(units_a), incidence(units_b)
        va, vb = ({k: float(len(v)) for k, v in inc.items()} for inc in (ia, ib))
        va["presentation_kind"], vb["presentation_kind"] = 1.0, 0.0
        f.PROBE_BASIS = {k: (lambda s, key=k: s["contract_incidence"].get(key)) for k in va}
        f.GROUPS = t.GROUPS = groups
        t.QUOTIENT_FEATURES = ["presentation_kind"]
        def sigma(lane, values, units):
            return {"lane": lane, "compare_state": {"kind": "SOURCE_BOUND_SPECIFICATION", "epoch": 13},
                    "core_state": {"core_sha256": anchors["core"]["sha256"]},
                    "state_diagnostics": {"units": len(units)}, "contract_incidence": values,
                    "residue_state": {"external_pressure": [], "next_seed": [],
                                      "typed_residue_remaining": ["Runtime execution remains unobserved."]},
                    "source_paths": [a["path"] for a in anchors.values()], "witness_artifacts": [],
                    "input_payload": {"binding_label": label}}
        sa, si = sigma(label + "_A", va, units_a), sigma(label + "_B", vb, units_b)
        pa, pb = f.extract_probe_space(sa), f.extract_probe_space(si)
        transport = f.compare_probe_spaces(pa, pb)
        transport["common_chart"]["transport_rule"] = "Exact source-bound chart IDs and retained authored incidence"
        receipt = {"transport_compare": transport, "core_relation": {"same_parent": True, "same_child": False},
                   "dominant_sector": max(transport["group_norms"], key=transport["group_norms"].get),
                   "probe_spaces": {"user": pa, "no_user": pb},
                   "lane_states": {"user": sa["compare_state"], "no_user": si["compare_state"]},
                   "lane_hashes": {"user_sigma": c.canonical_hash(sa), "nouser_sigma": c.canonical_hash(si),
                                   "user_probe": pa["hash"], "nouser_probe": pb["hash"]}}
        packet_path = out / (label + "_v0_1.json")
        package = {"weak": t.build_weak(receipt), "medium": t.build_medium(receipt),
                   "strong": t.build_strong(receipt, sa, si),
                   "alignment_quotient": t.build_alignment_view(transport),
                   "current_carrier": "retained source-bound specification incidence and interface packet",
                   "package_paths": {level + "_json": str(packet_path) + "#/transfer/" + level
                                     for level in ("weak", "medium", "strong")}}
        package["historical_guidance_not_applied"] = package["weak"]["instruction"]
        package["weak"]["instruction"] = {"do": ["Recover the retained typed bindings and interface differences."],
                                            "dont": ["Do not identify this local-action curvature with runtime quality."]}
        # These helpers require the identity of their input ports, but not disk sigma files.
        c.USER_SIGMA_JSON = str(packet_path) + "#/input_sigmas/A"
        c.NOUSER_SIGMA_JSON = str(packet_path) + "#/input_sigmas/B"
        comparator = c.build_comparator(receipt, package, sa, si)
        comparator["source_bound_chart"] = {"basis": axes, "labels": labels, "incidence_a": ia, "incidence_b": ib}
        comparator.pop("sha256", None)
        comparator["sha256"] = c.canonical_hash(comparator)
        debt = c.build_debt(comparator)
        basis = h.basis_from_comparator(comparator)
        assert basis == axes, (label, basis, axes)
        scales, na, nb = h.normalize_vectors(h.lane_vector(receipt, "user", basis), h.lane_vector(receipt, "no_user", basis))
        h.SECTOR_MAP = groups
        indices = h.sector_indices(basis)
        wa, wb = h.sector_weights(na, indices, {}), h.sector_weights(nb, indices, {})
        ha, hb = (h.finite_difference_hessian(v, indices, w, h.STEP) for v, w in ((na, wa), (nb, wb)))
        def analytic(v, w):
            return [[(1 + abs(v[i]) if i == j else 0) + sum(w[k] for k, ids in indices.items() if i in ids and j in ids)
                     for j in range(len(v))] for i in range(len(v))]
        error = max(abs(hh[i][j] - aa[i][j]) for hh, aa in ((ha, analytic(na, wa)), (hb, analytic(nb, wb)))
                    for i in range(len(axes)) for j in range(len(axes)))
        assert error < 1e-9
        delta = h.matrix_sub(ha, hb)
        return {"chart": {"basis": axes, "labels": labels, "unit": "authored source-binding incidence",
                          "incidence_a": ia, "incidence_b": ib, "normalization_scales": scales},
                "input_sigmas": {"A": sa, "B": si}, "freeze_transport": receipt,
                "transfer": package, "comparator_C": comparator, "comparison_D0": debt,
                "hessians": {"H_A": ha, "H_B": hb, "Delta_H": delta,
                             "frobenius_delta_h": h.frobenius(delta), "top_rows": h.row_norms(delta, basis),
                             "analytic_replay_max_abs_error": error, "action_source": anchors["hessian"]},
                "scope": "Declared local-action incidence curvature, not semantic equivalence, executable completion or evidence rank."}

    sfaces = copy.deepcopy(sb["faces"])
    for face in sfaces:
        face["original_constraints"] = pointer(ps, face["source"])
    required = {"/target"} | {"/implementation_rules/" + k for k in ps["implementation_rules"]}
    required |= {f"/phases/{i}" for i in range(len(ps["phases"]))} | {f"/acceptance_cases/{i}" for i in range(len(ps["acceptance_cases"]))}
    assert required == {face["source"] for face in sfaces}
    refined_s = {k: copy.deepcopy(v) for k, v in ps.items() if k != "planning_receipt"}
    refined_s.update(state="CONSTRUCTIVELY_REFINED_NOT_IMPLEMENTED", constructive_faces=sfaces,
                     interfaces=sb["interfaces_to_construct"], composition_trace=trace,
                     joint_gen_plan=anchors["P_G"], parent_plan=anchors["P_S"])
    sresult = compare_pair("SORT_PAIR", [r["id"] for r in ks["residents"]],
                           {r["id"]: r["label"] for r in ks["residents"]},
                           {e["id"]: e["members"] for e in ks["hyperedges"]},
                           sfaces + sb["interfaces_to_construct"],
                           [{"id": x["id"], "residents": x["maps_to_residents"]} for x in ks["constituents"]])
    sresult.update(initial_pile=anchors["K_S"], initial_plan=anchors["P_S"], refined_plan=refined_s,
                   refined_pile_face={"parent": anchors["K_S"], "construction_interfaces": sb["interfaces_to_construct"],
                                      "new_binding": trace, "meaning": "Source-bound refinement face; initial pile remains intact."},
                   verification={"authored_inversion_coverage": len(sfaces), "interface_count": len(sb["interfaces_to_construct"]),
                                 "full_semantic_entailment_proved": False})

    gfaces = copy.deepcopy(gb["faces"])
    assert {f["source"] for f in gfaces} == {f"/phases/{i}" for i in range(len(pg["phases"]))}
    for face in gfaces:
        parent = pointer(pg, face["source"])
        face.update(original_constraints=parent, invariant=parent["invariant"], residents=parent["residents"])
    refined_g = copy.deepcopy(pg)
    refined_g.update(state="CONSTRUCTIVELY_REFINED_NOT_IMPLEMENTED", constructive_faces=gfaces,
                     parent_plan=anchors["P_G"], parent_pile=anchors["K_G"])
    gresult = compare_pair("GEN_PAIR", [r["id"] for r in kg["residents"]],
                           {r["id"]: r["label"] for r in kg["residents"]},
                           {e["id"]: e["members"] for e in kg["hyperedges"]}, gfaces,
                           [{"id": x["id"], "residents": x["maps_to_residents"]} for x in kg["constituents"]])
    gresult.update(initial_pile=anchors["K_G"], initial_plan=anchors["P_G"], refined_plan=refined_g,
                   refined_pile_face={"parent": anchors["K_G"], "demand": pg["demand"],
                                      "parent_components": kg["candidates"][0]["components"],
                                      "new_construction_interfaces": [f["interfaces"] for f in gfaces],
                                      "physical_obligations": "RETAINED_NOT_DISCHARGED_BY_TOOLAGE_TRANSPORT"},
                   verification={"authored_inversion_coverage": len(gfaces), "full_semantic_entailment_proved": False})

    def stage_units(rows):
        return [{"id": x["id"], "residents": x["ratio_stages"]} for x in rows]
    axes = joint["shared_chart"]["basis"]
    cross = compare_pair("CROSS_PAIR", axes, {x: x for x in axes}, joint["shared_chart_sectors"],
                         stage_units(trace["trace"]), stage_units(pg["phases"]))
    presentation = [(x["S"], x["G"], x["invariant"]) for x in joint["exchange"]]
    invert = lambda rows: [(b, a, invariant) for a, b, invariant in rows]
    assert invert(invert(presentation)) == presentation
    assert [x[2] for x in invert(presentation)] == [x[2] for x in presentation]
    cross.update(binding=joint, witnesses={"presentation_involution": True, "presentation_invariant_preserved": True,
                                          "raw_operator_inverse_proved": False, "operational_round_trip_executed": False},
                 interface_product={"exposed_edges": joint["joint_update_edges"],
                                    "unresolved": pg["remaining_runtime_edges"],
                                    "native_charts_preserved": [sresult["chart"], gresult["chart"]]})

    artifacts = {name: path for name, path in paths.items() if name in ("K_S", "P_S", "K_G", "P_G")}
    frozen = {name: {**anchors[name], "bytes_hex": path.read_bytes().hex()} for name, path in artifacts.items()}
    for name, value in frozen.items():
        assert hashlib.sha256(bytes.fromhex(value["bytes_hex"])).hexdigest() == anchors[name]["sha256"]
    assert all(sha(paths[k]) == anchors[k]["sha256"] for k in paths)
    meta = {"schema": "actual_collision_preparation_meta_return_v0_1", "source_anchors": anchors,
            "executed": ["typed Sort_2 composition trace", "29-face Sort-plan constructive inversion replay",
                         "Gen_2 realization plan construction", "5-face Gen-plan constructive inversion replay",
                         "two native source-bound pair comparisons", "shared Ratio-stage comparison and matched Hessians",
                         "presentation involution and invariant checks", "exact parent-byte recovery"],
            "not_executed": ["plugin implementation", "operational Gen_2/Sort_2 round-trip", "literature expansion",
                             "repeated refinement cycle", "core promotion", "complete semantic entailment proof"],
            "process_candidates": joint["joint_update_edges"],
            "meta_candidate": {"route": "CoreUpdatePath", "status": "REFINEMENT_DATA_FOR_EXISTING_CORE_DESCRIPTION",
                               "equation": "Refine(R_0,Xi_collision,I_collision) -> process candidates + meta candidates",
                               "finding": "Use located obligation/contract gaps to activate construction/recovery interfaces. A shared fixed stage list does not make all stages mandatory in every runtime demand."},
            "candidate_routes": {"PROCESS": ["Sort_2", "Gen_2"], "META": "CoreUpdatePath"},
            "user_stop_boundary": "Show the finished preparation before implementing the coordinated plugin update."}
    score = {name: {"dimensions": len(result["chart"]["basis"]),
                    "frobenius_delta_h": result["hessians"]["frobenius_delta_h"],
                    "top_rows": result["hessians"]["top_rows"][:3]}
             for name, result in (("Sort", sresult), ("Gen", gresult), ("Cross", cross))}
    lines = ["# Pile-collision preparation", "", "Role promoted; path and parents preserved.", "",
             "Sort: existing pile + plan -> 29 constructive faces + 10 retained interfaces.",
             "Gen: existing theory-zoo construction pile -> plugin realization plan -> 5 constructive phase faces.",
             "Both pairs pass through the existing freeze/transport/comparator/debt/Hessian functions.", "",
             "## Comparison readouts", "", "| Pair | Labeled dimensions | Frobenius Delta H |", "|---|---:|---:|"]
    lines.extend(f"| {name} | {value['dimensions']} | {value['frobenius_delta_h']:.9g} |" for name, value in score.items())
    lines += ["", "These are declaration-incidence local-action Hessians, not performance scores or complete semantic proofs.",
              "Native charts and full interface packets are retained beside the common Ratio-stage projection.", "",
              "## One coordinated update", "", "Keep original Sort P0..P7 dependencies. Bind Gen G0..G4 to their shared substrate:",
              "typed contract/cache/ancestry/checker -> located gap -> construction -> executed packet -> recoverable cache return.", "",
              "Required missing interfaces:", ""] + ["- " + edge for edge in pg["remaining_runtime_edges"]]
    lines += ["", "The witnessed presentation swap is involutive and preserves its declared invariant.",
              "The raw operators' inverse relation and the operational round-trip are still implementation obligations.", "",
              "New process objects route to Sort_2/Gen_2; governing-description changes route to CoreUpdatePath.",
              "The actual preparation trace now exists. It does not stand in for later plugin execution.", "",
              "No literature expansion or repeated cycle was run. Plugin sources, installed models and core are unchanged by this pass."]
    out.mkdir(parents=True)
    for filename, value in zip(OUTPUTS[:5], (frozen, sresult, gresult, cross, meta)):
        (out / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / OUTPUTS[5]).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(out), "comparisons": score, "parents_unchanged": True,
                      "plugin_changed": False, "outputs": list(OUTPUTS)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

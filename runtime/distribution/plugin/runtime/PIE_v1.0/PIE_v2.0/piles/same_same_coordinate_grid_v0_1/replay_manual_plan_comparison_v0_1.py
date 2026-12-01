"""One manual port binding/replay of existing comparison functions; not plugin runtime.

Semantic inversion and bindings are authored in PLAN_INVERSION_BINDINGS_v0_1.json.
No historical main(), registry mutation, live solver mutation or installation.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parents[1]
V1 = V2.parent
OUT = HERE / "evidence" / "manual_plan_comparison_0001"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def emit(name, value):
    path = OUT / name
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load(name, filename):
    path = V1 / "tools" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module, path


def pointer(value, path):
    for key in path.strip("/").split("/"):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parent_path = HERE / "IMPLEMENTATION_PLAN_v0_1.json"
    pile_path = HERE / "PILE_SPEC_v0_1.json"
    binding_path = HERE / "PLAN_INVERSION_BINDINGS_v0_1.json"
    plan, pile, binding = read(parent_path), read(pile_path), read(binding_path)
    anchors = {str(p): sha(p) for p in (parent_path, pile_path, binding_path, Path(__file__).resolve())}
    frozen = OUT / "initial_pile_v0_1.json"
    if frozen.exists() and frozen.read_bytes() != pile_path.read_bytes():
        raise RuntimeError("Refuse to replace this run's frozen pile parent")
    frozen.write_bytes(pile_path.read_bytes())
    (OUT / "initial_plan_v0_1.json").write_bytes(parent_path.read_bytes())
    faces = copy.deepcopy(binding["faces"])
    for face in faces:
        face["original_constraints"] = pointer(plan, face["source"])
        face["interpretation_status"] = "MANUAL_CONSTRUCTIVE_FACE_WITH_RETAINED_PARENT"
    required = {"/target"} | {"/implementation_rules/" + k for k in plan["implementation_rules"]}
    required |= {f"/phases/{i}" for i in range(len(plan["phases"]))}
    required |= {f"/acceptance_cases/{i}" for i in range(len(plan["acceptance_cases"]))}
    assert required == {f["source"] for f in faces}, "Incomplete authored-plan inversion coverage"
    refined = {k: copy.deepcopy(plan[k]) for k in ("schema", "pile_id", "request", "ancestry", "target")}
    refined.update(schema="pie_manual_inversion_refined_implementation_plan_v0_1", state="REFINED_NOT_IMPLEMENTED",
                   parent_plan={"path": str(parent_path), "sha256": sha(parent_path)},
                   construction_faces=faces, interfaces_to_construct=binding["interfaces_to_construct"],
                   semantic_authority=binding["authority"], initial_pile={"path": str(frozen), "sha256": sha(frozen)})
    refined["phases"] = copy.deepcopy(plan["phases"])
    interface_phases = {"I_request_field":["P3","P4"],"I_admission_effect":["P0","P4","P6"],
                        "I_coordinate_trace":["P1","P2","P3","P4"],"I_part_glue":["P1","P3"],
                        "I_system_domain":["P3"],"I_gap_generation":["P3","P4"],
                        "I_chart_curvature":["P2","P5"],"I_return_schedule":["P0","P4","P6"],
                        "I_change_restart":["P1","P2","P6","P7"],"I_install_witness":["P6","P7"]}
    for phase, face in zip(refined["phases"], [f for f in faces if f["source"].startswith("/phases/")]):
        phase["parent_build"] = phase["build"]
        phase["build"] = [face["positive"]]
        phase["preserved_invariant"] = face["invariant"]
        phase["derived_interfaces"] = [i["id"] for i in binding["interfaces_to_construct"] if phase["id"] in interface_phases[i["id"]]]
    generation = read(HERE / "GENERATION_LINEAGE_RECOVERY_v0_1.json")
    refined["generation_ancestry"] = generation
    refined["preimplementation_pass"] = {"operation":"UnoReverso -> recover common descriptors -> CompareRecoverably -> matched Hessians -> Hessian comparison -> return",
                                        "upstream_generation":"Existing generation pile plus Ratio Construendi construction contract recovered; bind the remaining toolage-domain seam rather than create another pile.",
                                        "authority":"Finish the plan only; source implementation/installation is not executed by this replay."}
    refined_path = emit("REFINED_IMPLEMENTATION_PLAN_v0_1.json", refined)

    freeze, freeze_path = load("manual_freeze", "run_cross_lane_freeze_probe_compare_v0_1.py")
    transfer, transfer_path = load("manual_transfer", "run_cross_lane_transfer_package_v0_1.py")
    compare, compare_path = load("manual_comparator", "run_cross_lane_comparator_apparatus_v0_1.py")
    hessian, hessian_path = load("manual_hessian", "run_cross_lane_hessian_upgrade_v0_1.py")
    axes = [r["id"] for r in pile["residents"]]
    labels = {r["id"]: r["label"] for r in pile["residents"]}
    groups = {e["id"]: e["members"] for e in pile["hyperedges"]}
    a_units = faces + binding["interfaces_to_construct"]
    b_units = [{"id": c["id"], "residents": c["maps_to_residents"]} for c in pile["constituents"]]
    def incidence(units):
        return {axis: sorted({u["id"] for u in units if axis in u["residents"]}) for axis in axes}
    inc_a, inc_b = incidence(a_units), incidence(b_units)
    emit("MANUAL_SORT_RECOVERY_v0_1.json", {
        "authority":"MANUAL_APPLICATION_OF_EXISTING_SORT_2_AND_RECOVERY_CONTRACT_NOT_NATIVE_ATLAS_UPDATE",
        "same_operation_classes":[{"id":axis,"label":labels[axis],"plan_members":inc_a[axis],"pile_members":inc_b[axis]} for axis in axes],
        "real_separators":["source statement vs manual constructive interpretation","declaration vs executable implementation","chart projection vs full multi-faceted object","generation domain vs tool-recovery domain"],
        "ancestry_edges":[{"child":f["id"],"parent":str(parent_path)+"#"+f["source"],"parent_sha256":sha(parent_path),"retained_invariant":f["invariant"]} for f in faces],
        "source_linked_chart_bindings":{"plan":inc_a,"pile":inc_b},
        "interface_phase_bindings":interface_phases,"generation_ancestry":generation,
        "carried_residue":binding["comparison_binding"]["noncomparability"]})
    vals_a = {k: float(len(v)) for k, v in inc_a.items()}
    vals_b = {k: float(len(v)) for k, v in inc_b.items()}
    vals_a["document_kind"] = 1.0
    vals_b["document_kind"] = 0.0
    for unit in binding["interfaces_to_construct"]:
        vals_a["plan_interface::" + unit["id"]] = 1.0
    for unit in b_units:
        vals_b["pile_constituent::" + unit["id"]] = 1.0
    all_keys = list(dict.fromkeys([*vals_a, *vals_b]))
    freeze.PROBE_BASIS = {k: (lambda s, key=k: s["contract_incidence"].get(key)) for k in all_keys}
    freeze.GROUPS = groups
    transfer.GROUPS = groups
    transfer.QUOTIENT_FEATURES = ["document_kind"]
    compare.USER_SIGMA_JSON, compare.NOUSER_SIGMA_JSON = OUT / "SIGMA_REFINED_PLAN_v0_1.json", OUT / "SIGMA_INITIAL_PILE_v0_1.json"
    def sigma(role, path, values, units):
        return {"lane":role,"compare_state":{"kind":"SPECIFICATION_STRUCTURE_NOT_IMPLEMENTATION","epoch":plan["ancestry"]["pile_generation"]},
                "core_state":{"parent_pile_sha256":sha(frozen),"document_sha256":sha(path)},
                "state_diagnostics":{"units":len(units)},"contract_incidence":values,
                "residue_state":{"external_pressure":["construction obligations require implementation"],"next_seed":[],
                                 "typed_residue_remaining":binding["comparison_binding"]["noncomparability"]},
                "input_payload":{"path":str(path),"sha256":sha(path)},"witness_artifacts":[str(binding_path)],
                "source_paths":[str(path),str(binding_path)]}
    sa, sb = sigma("refined_plan", refined_path, vals_a, a_units), sigma("initial_pile", frozen, vals_b, b_units)
    emit(compare.USER_SIGMA_JSON.name, sa)
    emit(compare.NOUSER_SIGMA_JSON.name, sb)
    pa, pb = freeze.extract_probe_space(sa), freeze.extract_probe_space(sb)
    transported = freeze.compare_probe_spaces(pa, pb)
    transported["common_chart"]["transport_rule"] = "Source-witnessed resident-ID transport; exact shared labels/units; declaration incidence only"
    core_relation = {"same_parent": plan["ancestry"]["anchors"][2]["sha256"] == sha(pile_path),
                     "same_child": sha(refined_path) == sha(frozen)}
    assert core_relation["same_parent"], "Plan does not bind this pile parent"
    receipt = {"transport_compare":transported,"core_relation":core_relation,
               "dominant_sector":max(transported["group_norms"],key=transported["group_norms"].get),
               "probe_spaces":{"user":pa,"no_user":pb},"lane_states":{"user":sa["compare_state"],"no_user":sb["compare_state"]},
               "lane_hashes":{"user_sigma":sha(compare.USER_SIGMA_JSON),"nouser_sigma":sha(compare.NOUSER_SIGMA_JSON),
                              "user_probe":pa["hash"],"nouser_probe":pb["hash"]}}
    emit("FREEZE_PROBE_COMPARE_v0_1.json", receipt)
    weak, medium, strong = transfer.build_weak(receipt), transfer.build_medium(receipt), transfer.build_strong(receipt,sa,sb)
    legacy_guidance = copy.deepcopy(weak["instruction"])
    weak["instruction"] = {"do":["Recover differences through the declared source-linked incidence chart and retain every side face."],
                           "dont":["Do not reinterpret declaration-incidence curvature as execution quality, semantic completeness or physical curvature."]}
    package = {"weak":weak,"medium":medium,"strong":strong,"alignment_quotient":transfer.build_alignment_view(transported),
               "current_carrier":"source-linked declaration-incidence delta",
               "package_paths":{"weak_json":str(OUT/"TRANSFER_WEAK_v0_1.json"),"medium_json":str(OUT/"TRANSFER_MEDIUM_v0_1.json"),"strong_json":str(OUT/"TRANSFER_STRONG_v0_1.json")},
               "historical_guidance_retained_not_applied":legacy_guidance}
    for key in ("weak","medium","strong"):
        emit(f"TRANSFER_{key.upper()}_v0_1.json",package[key])
    emit("TRANSFER_PACKAGE_v0_1.json",package)
    comparator = compare.build_comparator(receipt,package,sa,sb)
    comparator["X_common"]["chart_name"] = binding["comparison_binding"]["chart"]
    comparator["manual_binding"] = {"user_port":"refined_plan","no_user_port":"initial_pile","labels":labels,
                                    "incidence_a":inc_a,"incidence_b":inc_b,"scope":binding["comparison_binding"]}
    comparator.pop("sha256",None)
    comparator["sha256"] = compare.canonical_hash(comparator)
    debt = compare.build_debt(comparator)
    emit("COMPARATOR_C_v0_1.json",comparator)
    emit("COMPARISON_D0_v0_1.json",debt)
    emit("LEGACY_COMPARATOR_CHECK_v0_1.json",compare.build_audit(comparator,debt))

    basis = hessian.basis_from_comparator(comparator)
    assert basis == axes, "Hessian basis does not preserve pile resident identities"
    scales, va, vb = hessian.normalize_vectors(hessian.lane_vector(receipt,"user",basis),hessian.lane_vector(receipt,"no_user",basis))
    hessian.SECTOR_MAP = groups
    indices = hessian.sector_indices(basis)
    wa, wb = hessian.sector_weights(va,indices,{}), hessian.sector_weights(vb,indices,{})
    ha = hessian.finite_difference_hessian(va,indices,wa,hessian.STEP)
    hb = hessian.finite_difference_hessian(vb,indices,wb,hessian.STEP)
    delta = hessian.matrix_sub(ha,hb)
    analytic = lambda vec, weights: [[((1+abs(vec[i])) if i==j else 0)+sum(weights[k] for k,ids in indices.items() if i in ids and j in ids) for j in range(len(vec))] for i in range(len(vec))]
    errors = [abs(h[i][j]-a[i][j]) for h,a in ((ha,analytic(va,wa)),(hb,analytic(vb,wb))) for i in range(len(axes)) for j in range(len(axes))]
    h_receipt = {"schema":"manual_matched_incidence_hessian_compare_v0_1","symbol":"D_ab^(2)","parent_comparator_sha256":comparator["sha256"],"parent_debt_sha256":debt["sha256"],
                 "definition":"CompareRecoverably(nabla^2 S_refined_plan,nabla^2 S_initial_pile; common resident-incidence chart)",
                 "basis":basis,"labels":labels,"normalization_scales":scales,"vector_a_normalized":va,"vector_b_normalized":vb,
                 "sector_indices":indices,"sector_weights_a":wa,"sector_weights_b":wb,"step":hessian.STEP,
                 "H_refined_plan":ha,"H_initial_pile":hb,"Delta_H":delta,"frobenius_delta_h":hessian.frobenius(delta),
                 "top_delta_h_rows":hessian.row_norms(delta,basis),"analytic_replay_max_abs_error":max(errors),
                 "scope":binding["comparison_binding"],"historical_asymmetric_residue_bias":"not imported into this declaration-incidence chart"}
    assert max(errors)<1e-9
    emit("HESSIAN_COMPARISON_D2_v0_1.json",h_receipt)
    anchors.update({str(p):sha(p) for p in (freeze_path,transfer_path,compare_path,hessian_path,
                    HERE/"GENERATION_LINEAGE_RECOVERY_v0_1.json",V2/"Fin/spec/FIN_MULTI_FACETED_HOLONOMY_v0_1.md",
                    V2/"architecture/GAUGE_OF_THE_INVARIANT_SEAT_v0_1.md",
                    V2/generation["generation_pile"]["path"],V2/generation["generation_construction_plan"]["grammar"],
                    V2/generation["generation_construction_plan"]["machine_contract"])})
    summary = {"schema":"manual_plan_refinement_return_v0_1","plan_faces":len(faces),"derived_interfaces":len(binding["interfaces_to_construct"]),
               "common_axes":basis,"comparison_order":["semantic UnoReverso","source-linked descriptor binding","freeze/extract_probe_space","compare_probe_spaces","weak/medium/strong transport","build_comparator","build_debt","matched local-action Hessians","matrix_sub","retained return"],
               "frobenius_delta_h":h_receipt["frobenius_delta_h"],"top_delta_h_rows":h_receipt["top_delta_h_rows"][:3],"analytic_replay_max_abs_error":max(errors),
               "parent_pile_unchanged":sha(pile_path)==sha(frozen),"parent_plan_unchanged":sha(parent_path)==anchors[str(parent_path)],
               "plugin_source_changed":False,"historical_main_called":False,"generation_pair":generation["status"],
               "remaining_work":[generation["generation_to_sort_seam"]["remaining_work"],"Turn the manual semantic port bindings into the requested plugin runtime after the plan is finished.","This structural Hessian witness does not test execution or prove full semantic equivalence of plan and pile."],
               "source_hashes":anchors,"outputs":sorted(p.name for p in OUT.iterdir() if p.is_file())}
    emit("MANUAL_RETURN_v0_1.json",summary)
    print(json.dumps({k:summary[k] for k in ("plan_faces","derived_interfaces","common_axes","frobenius_delta_h","top_delta_h_rows","analytic_replay_max_abs_error","parent_pile_unchanged","parent_plan_unchanged")},indent=2))


if __name__ == "__main__":
    main()

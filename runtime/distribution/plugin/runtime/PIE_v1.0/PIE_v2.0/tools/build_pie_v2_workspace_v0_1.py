from __future__ import annotations
import hashlib, json, math, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

V2 = Path(__file__).resolve().parents[1]
V1 = V2.parent
FORCING_BASIS = (
    "K_flow",
    "K_null_image",
    "K_forced_finite",
    "K_unit_morphism",
    "K_provenance",
)
DERIVED_COORDINATES = (
    "Beta_interface",
    "Lambda_lane_A",
    "Zeta_balance",
)

def dump(rel, obj):
    p = V2 / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")

def write(rel, body):
    p = V2 / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body.rstrip() + "\n", encoding="utf-8")

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def digest(p):
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def src(rel, role):
    p = V1 / rel
    return {"relative_path": rel, "absolute_path": str(p.resolve()), "role": role, "exists": p.is_file(), "sha256": digest(p), "mutation_policy": "READ_ONLY_PROVENANCE"}

def norm(raw, spec):
    factor = float(spec.get("factor_value", 1.0))
    return raw / factor if spec.get("orientation") == "divide" else raw * factor if spec.get("orientation") == "multiply" else raw

def classify(route_id):
    table = {
        "R_Z0_FROM_TRIAD": ("MODEL_FACE", "LINEAGE_CIRCULAR_WITNESS", "INTERNAL_IDENTITY_ONLY"),
        "R_ALPHA_INV_CLEAN": ("CALIBRATED_CANDIDATE", "SOURCE_OVERLAP_WITH_DERIVED_READOUT", "OPEN_CARRIED"),
        "R_P_OVER_E_LIVE": ("CALIBRATED_CANDIDATE", "SOURCE_OVERLAP_WITH_DERIVED_READOUT", "OPEN_CARRIED"),
        "R_SIN2_THETA_W_CLEAN": ("LOCAL_DERIVATION", "NO_EXTERNAL_COMPARATOR", "DOMAIN_INCOMPLETE"),
        "R_ALPHA_S_CLEAN": ("LOCAL_DERIVATION", "NO_EXTERNAL_COMPARATOR", "DOMAIN_INCOMPLETE"),
        "R_LAMBDA_OBS_CORE": ("INTERNAL_REPLAY", "SELF_REFERENCE", "INTERNAL_CONSISTENCY_ONLY"),
        "R_LAMBDA_OBS_INTEGER": ("INTERNAL_REPLAY", "SELF_REFERENCE", "INTERNAL_CONSISTENCY_ONLY"),
        "R_G_CANDIDATE_ARCHIVED": ("CARRIED_CANDIDATE", "NO_EXTERNAL_COMPARATOR", "NOT_EXECUTABLE"),
    }
    return table.get(route_id, ("UNCLASSIFIED", "UNKNOWN", "OPEN_CARRIED"))


def coordinate_dependencies(steps):
    step_ids = {step["step_id"] for step in steps}
    return {
        "Beta_interface": (
            "EXPLICIT_ROUTE_STEP"
            if any("BETA" in step_id for step_id in step_ids)
            else "NOT_COMPILED_IN_ROUTE_PACKET"
        ),
        "Lambda_lane_A": (
            "EXPLICIT_ROUTE_STEP"
            if any("LAM_" in step_id or "LAMBDA" in step_id for step_id in step_ids)
            else "NOT_COMPILED_IN_ROUTE_PACKET"
        ),
        "Zeta_balance": "NOT_COMPILED_IN_ROUTE_PACKET",
    }

def main():
    now = datetime.now(timezone.utc).isoformat()
    sources = [
        src("core/TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt", "primitive_parent"),
        src("core/TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt", "closure_return"),
        src("core/TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt", "split_geometry"),
        src("core/TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt", "generator"),
        src("operators/pie_main_operator_v1_12.py", "implementation"),
        src("theorems/THEOREM_1_SUFFICIENT_RECOVERY_v0_1.md", "theorem_chain"),
        src("theorems/THEOREM_9_OPERATIVE_CLOSURE_WITH_RESIDUE_v0_1.md", "closure_law"),
        src("theorems/THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md", "self_recovery_law"),
        src("theorems/THEOREM_13_DIMENSION_AMPLIFIED_INTERFACE_RESIDUE_v0_1.md", "interface_law"),
        src("theorems/evidence/README.md", "evidence_index"),
        src("other/gemini-code-1786200011654.py", "ranked_simulation"),
        src("other/tail_end_filter_v0_1.py", "floor_simulation"),
        src("EPOCH 7/Fresh_Conversation_Start_transcript.md", "correction_angle"),
        src("Capture.PNG", "visual"),
        src("CABBAGE UNIVERSE/tamagotchi/exports/constants_layer_import_v0_1/constants_layer_import_v0_1.json", "legacy_constants"),
        src("EPOCH 11/exports/LANE_B_ALLOWED_CONSTANT_RECONCILIATION_ROUTE_REGISTRY_COMPATIBILITY_v0_1.json", "legacy_routes"),
        src("runs/aperture_interface_core_promotion_v0_1/interface_measurement_registry_v0_1.json", "legacy_metrics"),
        src("EPOCH 6/runs/epoch_6_omega_residue_seat_v0_1/epoch_6_omega_residue_seat_v0_1.json", "omega_residue"),
        src("runs/cycle_1_constants_crosslane_projection_v0_1/cycle_1_constants_crosslane_projection_v0_1.json", "constants_projection"),
        src("EPOCH 13/lanes/lane_b_interactive_derivation_v0_1/exports/LANE_B_CYCLE_21_CONSTANT_BOUNDARY_INTERFACE_v0_1.json", "runtime_boundary"),
    ]
    missing = [x["relative_path"] for x in sources if not x["exists"]]
    if missing:
        raise RuntimeError("Missing V1 sources: " + repr(missing))
    trace_dir = V1 / "runs/tamagotchi_chat_loop_v0_1/derivations"
    latest = sorted(trace_dir.glob("turn_*_PIE_DERIVATION_TRACE_v0_1.json"), reverse=True)[:12]
    snapshot = {
        "schema": "pie_v2_v1_source_snapshot_v0_1", "generated_at": now,
        "source_root": str(V1.resolve()), "target_root": str(V2.resolve()),
        "policy": {"v1_is_immutable_provenance": True, "v2_contains_manifests_not_research_duplicates": True, "historical_epochs_are_not_relocated": True},
        "sources": sources, "missing_required_sources": missing,
        "latest_tamagotchi_traces": [{"path": str(p.resolve()), "sha256": digest(p)} for p in latest],
    }
    generator = {
        "schema": "pie_v2_geometric_generator_binding_v0_1",
        "generator_id": "P_self_projection", "primitive_parent": "P_local_cut",
        "status": "SEATED_IN_V1_REFERENCED_BY_V2",
        "canonical_equation": "P_self-projection=[Phi_ID/G/D o tau_split o W_(Lambda,beta,zeta)]_(~I)",
        "state_transition": "(X_t,Pi_t,rho_t)->(X_(t+1),Pi_(t+1),rho_(t+1))",
        "geometry": {
            "split": "X=Pi X Pi+I_X+Q X Q",
            "interface": "I_X=Pi X Q+Q X Pi=[Pi,[Pi,X]]",
            "moving_cut": "Pi_(t+1)=U_t Pi_t U_t^-1",
            "rank_faces": "SEL=k^2; INT=2k(11-k); RES=(11-k)^2",
            "conjugate_maxima": "k=5<->6; INT=60",
        },
        "observer_orbit": {
            "conjugate_orbit": [5, 6],
            "even": ["I", "D", "beta", "I_thetaW"],
            "integer_fixed_points": [],
            "involution": "J(k)=n-k",
            "neutral_read": "J-invariant quotient/readout",
            "odd": ["F", "tau", "Lambda_odd"],
            "representative_read": "lane-relative",
            "rule": "empty point fixed set does not imply empty invariant algebra",
        },
        "parity_refinement": {
            "Lambda": "99/40-tau*11/40",
            "interface_coupling": "11/2400",
            "odd_face": "11/40",
            "runtime_status": "ALGEBRA_SEATED_MORPHISM_OPEN",
            "tau": "sgn(SEL-RES)",
        },
        "reduced_block": {
            "C": "S+I+R=n^2=121",
            "D": "S+R=61",
            "F": "S-R",
            "identity": "F^2+I^2=D^2",
            "warning": "D is not C",
        },
        "seat_debt_path": {
            "4": "select and create recovery debt",
            "6": "emit conjugate branches",
            "7": "recover continuous parent",
            "10": "carry or compare discarded context",
            "11": "re-enter after carry",
        },
        "stank_certification_split": {
            "source": "difference may exist without observer",
            "event": "observer-dependent registration",
            "certification": "witness and comparison",
            "rule": "absence of witness does not imply absence of difference",
        },
        "symbol_scrub": {"M": 2640, "Theta": 2641, "n": 11},
        "typed_dynamics": {
            "anti_hermitian_generator": "B=[Pi,X]",
            "cut": "delta_Pi(X)=[Pi,X]",
            "guard": "projector spectral invariants reduce to rank and cannot encode natural constants",
            "interface": "I_Pi(X)=delta_Pi^2(X)",
            "projector_flow": "dot(Pi)=[B,Pi]=-[Pi,[Pi,X]]",
        },
        "closure": {
            "contraction": "d(FX,FY)<=k d(X,Y), 0<=k<1",
            "floor": "Sigma_tail=A Sigma_tail A^T+Sigma_trace",
            "return": "generate->split->select->recover->close->carry->return",
            "finite_residue": "closure does not require rho=0",
        },
        "descendant_families": ["ranked simulations", "operator ring", "theorems 1-11", "natural constants", "correction angle", "nested/interface visual"],
    }
    symbols = {
        "schema": "pie_v2_constants_symbol_registry_v0_1",
        "symbols": [
            {"id": "Beta_interface", "expression": "1/(2*5*(11-5))=1/60", "value": 1/60, "class": "DERIVED_INTERFACE_COORDINATE", "derived_from": ["Carrier_n", "Rank_A", "Interface_I"]},
            {"id": "Lambda_lane_A", "expression": "11/(5-1)=11/4", "value": 11/4, "class": "DERIVED_LANE_COORDINATE", "derived_from": ["Carrier_n", "Rank_A"]},
            {"id": "Zeta_balance", "expression": "sqrt(rho_hat_A+rho_hat_B)=sqrt(2)", "value": math.sqrt(2), "class": "DERIVED_BALANCE_NORMALIZATION", "derived_from": ["doubled_residue_balance"]},
            {"id": "Z0_orbit", "expression": "2*pi/beta=120*pi", "value": 120*math.pi, "class": "MODEL_FACE", "unit_policy": "not SI ohms without morphism"},
            {"id": "Z0_SI", "expression": "2*alpha*R_K", "value": 376.730313412, "class": "MEASURED_REFERENCE", "unit": "ohm"},
            {"id": "Omega_N", "expression": "N/(N+1)", "value_N2640": 2640/2641, "class": "RETAINED_FACE"},
            {"id": "rho_N", "expression": "1/(N+1)", "value_N2640": 1/2641, "class": "FINITE_RESIDUE"},
            {"id": "K_model", "expression": "Omega_N*Z0_orbit", "value_N2640": (2640/2641)*120*math.pi, "class": "MODEL_FACE"},
        ],
        "forbidden_aliases": [
            {"alias": "Beta_anchor", "replacements": ["Beta_interface"]},
            {"alias": "Lambda_anchor", "replacements": ["Lambda_lane_A"]},
            {"alias": "Zeta_anchor", "replacements": ["Zeta_balance"]},
            {"alias": "Z0_read", "replacements": ["Z0_orbit", "Z0_SI"]},
            {"alias": "clean constant", "replacements": ["LOCAL_DERIVATION", "EXTERNAL_COMPARISON", "CLAIM_WITNESSED"]},
        ],
    }
    forcing_basis = {
        "schema": "pie_v2_generator_forcing_basis_v0_1",
        "id": "GENERATOR_FORCING_BASIS_FROM_ABLATION_v0_1",
        "rule": "a cut is admitted as a constructive condition only when the removed defect contracts the candidate fiber",
        "conditions": [
            {"id": "K_flow", "forbids": "constant projector multiplied by a scalar cascade", "requires": "separate rank-changing k-sweep genesis from fixed-k isospectral frame dynamics", "status": "GENESIS_DYNAMICS_SPLIT_SEATED"},
            {"id": "K_null_image", "forbids": "decorative null label and scalar-tail residue", "requires": "a typed null-sector projector in H_121 whose image carries residue", "status": "REDUCED_GRAM_KERNEL_SEATED_PHYSICAL_NULL_BINDING_OPEN"},
            {"id": "K_forced_finite", "forbids": "choosing a stopping index to hit a target fraction", "requires": "termination fixed by a derived carrier boundary or null-cap condition", "status": "TRACE_FLOOR_SEATED_TERMINATION_CAUSE_OPEN"},
            {"id": "K_unit_morphism", "forbids": "unreceipted scale or unit shifts", "requires": "an explicit executable readout and unit morphism", "status": "PARTIAL_TWO_STAGE_MORPHISM_OPEN"},
            {"id": "K_provenance", "forbids": "foreign numerology promoted as generator descent", "requires": "receipted descent from P_local_cut through P_self_projection or typed analogy status", "status": "SEATED_ADMISSION_GATE"},
        ],
        "derived_coordinates": list(DERIVED_COORDINATES),
        "construction_receipt": "runs/projective_genesis_cascade_v0_1/PROJECTIVE_GENESIS_CASCADE_LATEST_v0_1.json",
        "distinction": "forcing conditions constrain admissibility; derived coordinates parameterize surviving readouts",
    }
    anchors = {
        "schema": "pie_v2_superseded_anchor_registry_v0_1",
        "id": "LEGACY_VALUE_ANCHORS_SUPERSEDED_v0_1",
        "status": "SUPERSEDED_BY_FORCING_BASIS_AND_DERIVED_COORDINATES",
        "superseded": ["Lambda_anchor", "Beta_anchor", "Zeta_anchor"],
        "replacements": {
            "Lambda_anchor": "Lambda_lane_A",
            "Beta_anchor": "Beta_interface",
            "Zeta_anchor": "Zeta_balance",
        },
        "canonical_registry": "forcing_basis_v0_1.json",
        "reason": "the values are generator-derived coordinates; blanket route incidence was not compiled dependence",
    }
    metrics = {
        "schema": "pie_v2_metric_registry_v0_1", "parent": "P_self_projection",
        "measurements": [
            {"id": "m_1", "name": "carrier_partition_sweep", "equation": "interface peak at half-rank; shape survives rank", "status": "SEATED_SOURCE_PRESERVED", "readability": "READABLE"},
            {"id": "m_2", "name": "interface_leverage", "equation": "boundary_parity/boundary_slab=nL/2", "status": "SEATED_SOURCE_PRESERVED", "readability": "READABLE"},
            {"id": "m_3", "name": "resolution_indexed_reality_metric", "equation": "mu=2n/(2R+1); R*=n-1/2", "status": "SEATED_SOURCE_PRESERVED", "readability": "READABLE_BETWEEN_STAGES"},
            {"id": "m_4", "name": "observer_aperture_position", "equation": None, "status": "REOPENED_BY_NUMERIC_SEAT_CORRECTION", "readability": "UNREADABLE_FROM_WITHIN_ACTIVE_APERTURE"},
            {"id": "m_5", "name": "depth_warp", "equation": "sigma=c1*d+c2*ln(1+c3*d)", "status": "CARRIED_UNSEATED_DESCENDANT", "readability": "NO_EXECUTED_DERIVATION"},
            {"id": "m_6", "name": "ring_layer_line_element", "equation": "W=sum_(k=1)^10 exp(-2*(Lambda/k)*d)", "status": "CARRIED_BUILT_SOURCE", "readability": "EXECUTED_CHECK_NOT_PROMOTED", "pullback": "lim_(d->0)W=10"},
        ],
        "removed_binding": {"old": "m_4=grav_em_residual_law", "new_location": "candidate_relation_registry_v0_1.json"},
    }
    legacy_path = V1 / "EPOCH 11/exports/LANE_B_ALLOWED_CONSTANT_RECONCILIATION_ROUTE_REGISTRY_COMPATIBILITY_v0_1.json"
    legacy = load(legacy_path)
    routes, changes = [], []
    for old in legacy["routes"]:
        rid = old["route_id"]
        evidence, independence, closure = classify(rid)
        raw = float(old["ordered_steps"][-1]["expected_value"])
        cooked = norm(raw, old.get("normalization") or {})
        witness = (old.get("external_witness") or {}).get("value")
        cid = "Z0_orbit" if rid == "R_Z0_FROM_TRIAD" else old["constant_id"]
        routes.append({
            "route_id": rid, "constant_id": cid, "legacy_constant_id": old["constant_id"],
            "generator_parent": "P_self_projection",
            "generator_forcing_basis": forcing_basis["id"],
            "coordinate_dependencies": coordinate_dependencies(old["ordered_steps"]),
            "step_ids": [s["step_id"] for s in old["ordered_steps"]],
            "raw_value": raw, "normalization": old.get("normalization"), "normalized_value": cooked,
            "reference_value": witness,
            "ppm_diagnostic_only": None if witness in (None, 0) else (cooked-witness)/witness*1e6,
            "evidence_class": evidence, "witness_independence": independence, "closure_state": closure,
            "source": str(legacy_path.resolve()), "source_hash": digest(legacy_path),
        })
        changes.append({"route_id": rid, "old": old.get("route_admission"), "new": closure, "evidence": evidence, "witness": independence})
    route_registry = {
        "schema": "pie_v2_route_registry_v0_1", "id": "NATURAL_CONSTANTS_ROUTE_REGISTRY_v0_1",
        "parent": "P_self_projection",
        "rule": "claim closure requires compiled morphism and independent comparator",
        "typed_terminals": ["ROUTE_EXECUTED", "INTERNAL_CONSISTENCY_ONLY", "EXTERNAL_WITNESS_INDEPENDENT", "CLAIM_WITNESSED", "OPEN_CARRIED", "DOMAIN_INCOMPLETE", "NOT_EXECUTABLE"],
        "forbidden_terminal": "PASS", "routes": routes,
    }
    witnesses = {
        "schema": "pie_v2_witness_registry_v0_1",
        "rule": "witness ancestry may not pass through tested route",
        "independent_witness_count": 0,
        "rows": [{"route_id": r["route_id"], "reference_value": r["reference_value"], "independence": r["witness_independence"], "claim_admitted": False} for r in routes],
        "verdict": "WITNESS_INDEPENDENCE_OPEN",
    }
    candidates = {
        "schema": "pie_v2_candidate_relations_v0_1",
        "rows": [
            {"id": "grav_em_residual_law", "equation": "log10(F_EM/F_G)|pp=36+11/(2|I_X|)+log10(1+8*beta^2/5)", "status": "CARRIED_UNSEATED_CANDIDATE", "moved_from": "m_4", "owed": ["readout morphism", "independent witness", "matched perturbations"]},
            {"id": "G_candidate", "status": "CARRIED_NOT_EXECUTABLE", "owed": ["compiled route", "independent comparator", "unit morphism"]},
        ],
    }
    residues = {
        "schema": "pie_v2_residue_registry_v0_1",
        "rows": [
            {"id": "rho_N_2640", "value": 1/2641, "type": "FINITE_CARRIED_RESIDUE", "status": "SEATED_NONZERO"},
            {"id": "Z0_orbit_to_Z0_SI_gap", "value": 120*math.pi-376.730313412, "type": "MISSING_READOUT_MORPHISM", "status": "OPEN_CARRIED"},
            {"id": "m_4_unreadability", "type": "OBSERVER_APERTURE_UNREADABLE", "status": "OPEN_CARRIED"},
            {"id": "witness_independence", "route_ids": [r["route_id"] for r in routes], "type": "ANCESTRY_DEBT", "status": "OPEN_CARRIED"},
        ],
        "rule": "compact by type; recall by relevance; never erase or globally contaminate later questions",
    }
    evidence = {
        "schema": "pie_v2_generator_convergence_evidence_v0_1",
        "status": "ANCESTRY_CONVERGENCE_CANDIDATE",
        "families": [
            {"id": "ranked_simulations", "read": "contraction/divergence and nonzero floor", "sources": [sources[10]["absolute_path"], sources[11]["absolute_path"]]},
            {"id": "operator_ring", "read": "generate/split/select/recover/close/carry/return", "sources": [sources[1]["absolute_path"]]},
            {"id": "theorems_1_11", "read": "descendants recover generating law", "sources": [sources[7]["absolute_path"]]},
            {"id": "constants_cascades", "read": "projected scalar faces with finite residue", "sources": [sources[17]["absolute_path"]]},
            {"id": "correction_angle", "read": "moving-projector invariant coordinate", "sources": [sources[12]["absolute_path"]]},
            {"id": "nested_interface_visual", "read": "half-rank maximum and nonzero floor", "sources": [sources[13]["absolute_path"]]},
        ],
        "warning": "shared ancestry is not identical equations",
    }
    classes = {}
    for r in routes:
        classes.setdefault(r["evidence_class"], []).append(r["route_id"])
    sort_receipt = {
        "schema": "pie_v2_sort_receipt_v0_1", "operator": "Sort_2", "parent": "P_self_projection",
        "same_operation_classes": classes,
        "separators": ["MODEL_FACE!=MEASURED_REFERENCE", "INTERNAL_REPLAY!=INDEPENDENT_WITNESS", "LOCAL_DERIVATION!=CLAIM_WITNESSED", "READABLE!=OBSERVER_UNREADABLE", "INCIDENCE!=NONZERO_DEPENDENCE"],
        "ancestry": ["P_local_cut->P_self_projection", "P_self_projection->m_1..m_6", "P_self_projection->constant_routes", "runtime_closure->Tamagotchi_shadow"],
        "carried": ["m_4", "m_5", "m_6"], "verdict": "SORTED_WITH_TYPED_RESIDUE",
    }
    compare_receipt = {
        "schema": "pie_v2_compare_receipt_v0_1", "operator": "CompareRecoverably", "parent": "P_self_projection",
        "chart": ["route_id", "constant_id", "anchors", "raw", "normalization", "reference", "independence", "closure"],
        "changes": changes,
        "residue": ["no route has independent external comparison", "model agreement and replay previously overstated closure"],
        "verdict": "COMPARISON_BOUNDARIES_REOPENED",
    }
    hessian = {
        "schema": "pie_v2_hessian_requests_v0_1", "operator": "HessianIntegrate", "parent": "P_self_projection",
        "requests": [
            {"id": "H_Z0", "left": "Z0_orbit", "right": "Z0_SI", "state": "BLOCKED_MATCHED_PERTURBATIONS_REQUIRED"},
            {"id": "H_ALPHA_PE", "left": "R_ALPHA_INV_CLEAN", "right": "R_P_OVER_E_LIVE", "state": "BLOCKED_INDEPENDENT_WITNESSES_REQUIRED"},
            {"id": "H_LAMBDA", "left": "R_LAMBDA_OBS_CORE", "right": "R_LAMBDA_OBS_INTEGER", "state": "ADMITTED_INTERNAL_GEOMETRY_ONLY"},
            {"id": "H_DEPTH", "left": "m_3", "right": ["m_5", "m_6"], "state": "BLOCKED_M5_UNSEATED"},
        ],
    }
    beta, eps = 1/60, 1e-6
    def spine(b):
        z = 2*math.pi/b
        om = 2640/2641
        return {"epsilon": b/(8*math.pi), "Z0_orbit": z, "gJ": 1+b/44, "Omega_N": om, "K_model": om*z}
    base, lo, hi = spine(beta), spine(beta*(1-eps)), spine(beta*(1+eps))
    perturb = {
        "schema": "pie_v2_perturbation_receipt_v0_1", "operator": "Perturb", "parent": "P_self_projection",
        "coordinate": "Beta_interface", "relative_step": eps, "baseline": base,
        "sensitivities": {k: (hi[k]-lo[k])/(2*beta*eps) for k in base},
        "carried": [
            {"coordinate": "Lambda_lane_A", "reason": "complete executable morphisms absent"},
            {"coordinate": "Zeta_balance", "reason": "route dependence uncompiled"},
        ],
        "verdict": "BETA_COORDINATE_SPINE_EXECUTED_OTHER_COORDINATES_CARRIED",
    }
    tamagotchi = {
        "schema": "pie_v2_tamagotchi_runtime_binding_v0_2",
        "mode": "LIVE_V0_7_EXPERIMENT",
        "mutates_v1_runtime": False,
        "mutates_legacy_v0_6_runtime": False,
        "parent": "P_self_projection",
        "face": str((V1/"CABBAGE UNIVERSE/tamagotchi/dashboard_v0_6/index.html").resolve()),
        "carrier": str((V1/"CABBAGE UNIVERSE/Tamagotchi v0.2/run_world_first_runtime_v0_7.py").resolve()),
        "brain_bridge": str((V2/"tools/run_runtime_construction_audit_bridge_v0_1.py").resolve()),
        "proof_receipt": str((V2/"runs/runtime_construction_audit_bridge_v0_1/PIE_V2_RUNTIME_BRIDGE_PROOF_RECEIPT_v0_1.json").resolve()),
        "world_secant_proof_receipt": str((V2/"runs/runtime_world_secant_collision_v0_1/PIE_V2_WORLD_SECANT_COLLISION_PROOF_RECEIPT_v0_1.json").resolve()),
        "route_registry": str((V2/"natural_constants/registry/route_registry_v0_1.json").resolve()),
        "metric_registry": str((V2/"natural_constants/registry/metric_faces_v0_1.json").resolve()),
        "operator_cycle": ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"],
        "selection_gate": "both action-selection lanes must select the same lawful successor",
        "forbidden": ["conversational terminalization", "untyped PASS", "residue deletion", "PIE_v2 to OLD_v0_6"],
        "open": ["world-perturbation repeatability", "shrinking-amplitude local limit", "continuous physical Hessian dynamics"],
    }
    docs = {
        "README.md": """# PIE v2.0

PIE v2.0 is the clean, generator-centered active workspace. PIE v1.0 remains immutable provenance.

## Governing Model

```text
P_local_cut
  -> P_self_projection
  -> (Pi X Pi, I_X, Q X Q)
  -> indexed measurements
  -> natural-constant readout morphisms
  -> typed residue
  -> carry and return
```

The active generator candidate is:

```text
P_self_projection =
  [Phi_ID/G/D o tau_split o W_(Lambda,beta,zeta)]_(~I)
```

The repeated families are treated as descendants of this geometry, not as identical equations: ranked simulations, the operator ring, Theorems 1-11, constants cascades, the correction angle, and the nested-interface visualization.

## Workspace Rule

- V1 sources are read-only and hash-pinned in `provenance/v1_source_snapshot_v0_1.json`.
- V2 stores manifests, corrected registries, tools, tests, and receipts.
- Historical epochs are not moved or duplicated.
- No untyped `PASS` is allowed.
- Closure claims require both a compiled readout morphism and an independent witness.

## Natural-Constants Correction

V2 separates four things that V1 often displayed together:

1. model face;
2. readout morphism;
3. measured/reference face;
4. witness ancestry and carried residue.

In particular:

```text
Z0_orbit = 2*pi/beta = 120*pi
Z0_SI    = 2*alpha*R_K
```

They are distinct faces. Their gap is an open morphism, not a solved identity.

Every route declares incidence with `Lambda`, `Beta`, and `Zeta`; incidence does not prove compiled nonzero dependence.

## Ratio Construendi Workspace

Every active investigation is a registered typed constraint pile. The normative
contract is `architecture/RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md`; the
machine-readable contract, pile registry, and append-only receipts live under
`architecture/`, `piles/`, and `runs/constraint_pile_factory_v0_1/`. A compiled
pile is an executable construction demand, not a discovered mechanism.

Workspace roles remain distinct:

- `architecture/`: normative grammars and contracts;
- `core/`: compiled forms;
- `geometry/`, `natural_constants/`, and `theorems/`: resident and witness libraries;
- `hypotheses/`: candidate staging;
- `piles/`: active inquiries;
- `provenance/`: immutable ancestry;
- `runs/`: append-only history;
- `runtime/`: downstream consumption, not construction authority.

## Runtime v0.7 Binding

    FACE_v0.6 -> CARRIER_v0.7 -> PIE_v2 -> action -> witness -> typed residue -> pullback

PIE v2 now drives the isolated v0.7 experiment through a two-lane action-selection collision. Current and prior typed residue can alter executable action support. The legacy v0.6 chat controller remains untouched. Executed bidirectional world secants now collide through the same lane geometry. Repeatability, the shrinking-amplitude local limit, and continuous physical Hessian dynamics remain open.
## Run

```powershell
python tools\\build_pie_v2_workspace_v0_1.py
python -m unittest discover -s tests -p 'test_*.py' -v
python tools\\validate_pie_v2_workspace_v0_1.py
```

The latest typed result lives in `runs/reorganization_v0_1/VALIDATION_RECEIPT_v0_1.json`.
""",
        "architecture/README.md": """# Architecture

V2 organizes the system by generator ancestry rather than by the historical order in which descendants were discovered.

The active spine is:

```text
local cut -> self projection -> split/interface/reservoir
          -> measurement family -> readout morphism
          -> witness audit -> closure or typed carry -> return
```

See `GEOMETRIC_GENERATOR_SYSTEM_MAP_v0_1.md` for the operational map. Historical system-shape, layer-map, and bootstrap documents remain in V1.

Active inquiries must also satisfy the normative Ratio Construendi workspace
contract: one unknown, an Epoch parent, typed residents and hyperedges, a
candidate contract, the full construction trajectory, append-only receipts, and
typed residue. Topic folders and prose alone are not active V2 inquiries.
""",
        "architecture/GEOMETRIC_GENERATOR_SYSTEM_MAP_v0_1.md": """# Geometric Generator System Map

## Primitive Ancestry

```text
P_local_cut -> P_self_projection
```

```text
P_self_projection =
  [Phi_ID/G/D o tau_split o W_(Lambda,beta,zeta)]_(~I)
```

The triad identifies, generates, and describes. The split supplies the three operational faces:

```text
X = Pi X Pi + I_X + Q X Q
I_X = Pi X Q + Q X Pi = [Pi,[Pi,X]]
```

The projector may move:

```text
Pi_(t+1) = U_t Pi_t U_t^(-1)
```

For an eleven-carrier rank cut:

```text
SEL = k^2
INT = 2k(11-k)
RES = (11-k)^2
```

The conjugate maxima are `k=5` and `k=6`, both with `INT=60`.

## Runtime Cycle

```text
generate -> split -> identify/sort -> select -> recover
         -> close or carry -> render -> return
```

The state transition is:

```text
(X_t, Pi_t, rho_t) -> (X_(t+1), Pi_(t+1), rho_(t+1))
```

Closure is contraction with a nonzero admissible floor; it is not residue erasure.

## Descendant Families

- ranked simulations: contraction, divergence, and nonzero floor;
- operator ring: executable transition order;
- Theorems 1-11: recovery of the generating law;
- constants cascades: scalar readouts with finite residue;
- correction angle: moving-projector coordinate;
- nested-interface visual: half-rank maximum and nonzero floor.

Shared ancestry licenses comparison. It does not collapse the descendants into one equation.
""",
        "geometry/README.md": """# Geometry

The active geometry is the moving local cut:

```text
X = Pi X Pi + I_X + Q X Q
I_X = [Pi,[Pi,X]]
Pi_(t+1) = U_t Pi_t U_t^(-1)
```

The indexed measurement faces are:

- `m_1`: carrier partition sweep;
- `m_2`: dimension-amplified interface leverage;
- `m_3`: resolution-indexed reality metric;
- `m_4`: observer aperture position, unreadable from within;
- `m_5`: depth warp, still unseated;
- `m_6`: ring-layer metric, built but not promoted.

The gravity-EM residual law is a constants candidate, not `m_4`.
""",
        "hypotheses/README.md": """# Hypotheses

Primary candidate: the indexed convergence families descend from `P_self_projection`.

This is an ancestry hypothesis. It is not a claim that the ranked simulations, theorem chain, constants routes, correction angle, and visualization are algebraically identical.

Promotion requires family-specific morphisms, matched perturbations, and independent witnesses.
""",
        "versioning/README.md": """# Versioning

- PIE v1.0 is immutable provenance for this reorganization.
- PIE v2.0 owns new registries, receipts, validators, and runtime bindings.
- Historical epoch folders are not relocated.
- Source hashes are frozen in `provenance/v1_source_snapshot_v0_1.json`.
- A V2 build may regenerate V2 artifacts but may not edit a frozen V1 source.
""",
        "natural_constants/README.md": """# Natural Constants

Natural constants are treated as readouts of the geometric generator, not as one undifferentiated solved board.

## Required Route Faces

Each route must expose:

```text
model face -> morphism -> reference -> witness ancestry -> residue -> closure
```

The old value-anchor triad is superseded:

```text
{Lambda_anchor, Beta_anchor, Zeta_anchor} -> SUPERSEDED
{Lambda_lane_A, Beta_interface, Zeta_balance} -> derived coordinates
```

The canonical anchor is now the ablation-derived forcing basis:

```text
K_flow ∩ K_null_image ∩ K_forced_finite ∩ K_unit_morphism ∩ K_provenance
```

Routes inherit that admission basis, but must record their actual compiled
coordinate dependencies. Mere incidence is forbidden.

## Corrected Classifications

- `R_Z0_FROM_TRIAD`: model face; internal identity only.
- `R_ALPHA_INV_CLEAN`: calibrated candidate; open carried.
- `R_P_OVER_E_LIVE`: calibrated candidate; open carried.
- `R_SIN2_THETA_W_CLEAN`: local derivation; domain incomplete.
- `R_ALPHA_S_CLEAN`: local derivation; domain incomplete.
- `R_LAMBDA_OBS_CORE`: internal replay; internal consistency only.
- `R_LAMBDA_OBS_INTEGER`: internal replay; internal consistency only.
- `R_G_CANDIDATE_ARCHIVED`: carried candidate; not executable.

No route currently has an independent external witness.

## Vacuum-Impedance Split

```text
Z0_orbit = 2*pi/beta = 120*pi
Z0_SI    = 2*alpha*R_K
```

`Z0_orbit` is a model face. `Z0_SI` is a measured/reference face. The numerical gap is stored as typed residue until a valid morphism is derived.

## Promotion Gate

A route may reach `CLAIM_WITNESSED` only when:

1. its morphism executes;
2. its comparator is independent;
3. matched perturbations survive;
4. its residue remains explicit;
5. replay does not masquerade as external confirmation.
""",
        "natural_constants/rejected_or_superseded/README.md": """# Rejected Or Superseded Bindings

The following bindings are inactive in V2:

- `Z0_read` as an alias collapsing `Z0_orbit` and `Z0_SI`;
- `clean constant` as a terminal state;
- `m_4 = grav_em_residual_law`;
- internal replay labeled as independent confirmation;
- local derivation labeled as global closure.
""",
        "theorems/evidence/geometric_generator_convergence_v0_1/README.md": """# Geometric Generator Convergence Evidence

The evidence index groups six descendant families under `P_self_projection`:

1. ranked simulations;
2. operator ring;
3. Theorems 1-11;
4. constants cascades;
5. correction-angle work;
6. nested-interface visualization.

The receipt preserves both common ancestry and non-identity. Each family must still supply its own local realization and witness contract.
""",
        "runtime/tamagotchi/README.md": """# Tamagotchi V2 Binding

The v0.6 dashboard remains the face. Runtime v0.7 is the persistent causal carrier. PIE v2 is the live construction/audit brain for the isolated experiment.

    FACE_v0.6 -> CARRIER_v0.7 -> PIE_v2
    PIE_v2 := GenerateSeparator -> SortIdentify -> PullbackInstantiate

Both action-selection lanes must select the same lawful successor before it reaches the face. Residue events are append-only within a campaign; prior residue is causal only when ablation removes a later action and restoration returns it.

The legacy v0.6 chat controller is not mutated. Executed wound/heal perturbations now emit matched cross-lane secant collision receipts. Repeatability, the shrinking-amplitude local limit, and continuous physical Hessian dynamics remain open.""",
    }
    for p, body in docs.items():
        write(p, body)
    outputs = {
        "provenance/v1_source_snapshot_v0_1.json": snapshot,
        "core/geometric_generator_binding_v0_1.json": generator,
        "natural_constants/registry/symbols_v0_1.json": symbols,
        "natural_constants/registry/anchors_v0_1.json": anchors,
        "natural_constants/registry/forcing_basis_v0_1.json": forcing_basis,
        "natural_constants/registry/metric_faces_v0_1.json": metrics,
        "natural_constants/registry/route_registry_v0_1.json": route_registry,
        "natural_constants/registry/witness_registry_v0_1.json": witnesses,
        "natural_constants/registry/candidate_relation_registry_v0_1.json": candidates,
        "natural_constants/residues/residue_registry_v0_1.json": residues,
        "theorems/evidence/geometric_generator_convergence_v0_1/EVIDENCE_INDEX_v0_1.json": evidence,
        "runtime/tamagotchi/constants_shadow_binding_v0_1.json": tamagotchi,
        "runs/reorganization_v0_1/SORT_2_RECEIPT_v0_1.json": sort_receipt,
        "runs/reorganization_v0_1/COMPARE_RECEIPT_v0_1.json": compare_receipt,
        "runs/reorganization_v0_1/HESSIAN_REQUESTS_v0_1.json": hessian,
        "runs/reorganization_v0_1/PERTURBATION_RECEIPT_v0_1.json": perturb,
    }
    for p, obj in outputs.items():
        dump(p, obj)
    folders = {"Z0_orbit":"vacuum_impedance","alpha_inv":"alpha_inverse","proton_electron_ratio":"proton_electron_ratio","sin2_theta_W":"weak_angle","alpha_s":"strong_coupling","Lambda_obs_m_minus2":"observed_vacuum","G_candidate":"gravity"}
    for r in routes:
        write(f"natural_constants/routes/{folders[r['constant_id']]}/{r['route_id']}.md", f"# {r['constant_id']}\n\nRoute: {r['route_id']}\nEvidence: {r['evidence_class']}\nWitness: {r['witness_independence']}\nClosure: {r['closure_state']}\nParent: P_self_projection")
    constraint_pile_builder = V2 / "tools" / "build_constraint_pile_workspace_v0_1.py"
    constraint_pile_status = "NOT_AVAILABLE"
    constraint_pile_fiber = "NOT_AVAILABLE"
    if constraint_pile_builder.is_file():
        subprocess.run([sys.executable, str(constraint_pile_builder)], cwd=V2, check=True)
        constraint_pile_latest = load(
            V2 / "runs/constraint_pile_factory_v0_1/"
            "EPOCH_5_THEORY_ZOO_GENERATIVE_STRUCTURE_LATEST_v0_1.json"
        )
        constraint_pile_status = constraint_pile_latest["closure"]
        constraint_pile_fiber = constraint_pile_latest["candidate_fiber"]["state"]
    moving_world_auditor = V2 / "tools" / "run_moving_world_claim_audit_v0_1.py"
    if moving_world_auditor.is_file():
        subprocess.run([sys.executable, str(moving_world_auditor)], cwd=V2, check=True)
    observer_orbit_auditor = V2 / "tools" / "run_observer_orbit_invariant_audit_v0_1.py"
    if observer_orbit_auditor.is_file():
        subprocess.run([sys.executable, str(observer_orbit_auditor)], cwd=V2, check=True)
    shell_fermi_auditor = V2 / "tools" / "run_shell_fermi_quotient_audit_v0_1.py"
    if shell_fermi_auditor.is_file():
        subprocess.run([sys.executable, str(shell_fermi_auditor)], cwd=V2, check=True)
    projective_genesis_runner = V2 / "tools" / "run_projective_genesis_cascade_v0_1.py"
    projective_genesis_status = "NOT_AVAILABLE"
    if projective_genesis_runner.is_file():
        subprocess.run([sys.executable, str(projective_genesis_runner)], cwd=V2, check=True)
        projective_genesis_status = "PROJECTIVE_GENESIS_AND_ISOSPECTRAL_DYNAMICS_SEPARATED"
    runtime_bridge_proof = V2 / "tools" / "run_runtime_construction_audit_bridge_proof_v0_1.py"
    runtime_bridge_status = "NOT_AVAILABLE"
    if runtime_bridge_proof.is_file():
        subprocess.run([sys.executable, str(runtime_bridge_proof)], cwd=V2, check=True)
        runtime_bridge_status = "CAUSAL_PULLBACK_INSTANTIATED"
    world_secant_proof = V2 / "tools" / "run_world_secant_collision_proof_v0_1.py"
    world_secant_status = "NOT_AVAILABLE"
    if world_secant_proof.is_file():
        subprocess.run([sys.executable, str(world_secant_proof)], cwd=V2, check=True)
        world_secant_status = "EXECUTED_WORLD_SECANT_COLLISION_INSTANTIATED"
    backward_binder = V2 / "tools" / "bind_backward_symbolic_synthesis_v0_1.py"
    backward_registry = V2 / "natural_constants" / "registry" / "backward_factorization_v0_1.json"
    backward_binding = "NOT_AVAILABLE"
    if backward_binder.is_file() and backward_registry.is_file():
        subprocess.run([sys.executable, str(backward_binder)], cwd=V2, check=True)
        backward_binding = "SURVIVING_REFINEMENTS_REBOUND"
    receipt = {"schema":"pie_v2_build_receipt_v0_1","generated_at":now,"status":"WORKSPACE_COMPILED","source_count":len(sources),"route_count":len(routes),"metric_count":6,"independent_witness_count":0,"open_residue_count":4,"tamagotchi_binding":"LIVE_V0_7_EXPERIMENT","runtime_bridge":runtime_bridge_status,"world_secant_collision":world_secant_status,"backward_symbolic_binding":backward_binding,"ratio_construendi_workspace":constraint_pile_status,"constraint_pile_fiber":constraint_pile_fiber,"projective_genesis_cascade":projective_genesis_status}
    dump("runs/reorganization_v0_1/BUILD_RECEIPT_v0_1.json", receipt)
    print(json.dumps(receipt, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())






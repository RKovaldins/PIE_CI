from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/"runs"/"backward_symbolic_synthesis_v0_1"

def load(rel):
    return json.loads((ROOT/rel).read_text(encoding="utf-8-sig"))

def dump(rel,obj):
    p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def upsert(rows,row):
    rows[:]=[old for old in rows if old.get("id")!=row["id"]]
    rows.append(row)

def main():
    factor=load("natural_constants/registry/backward_factorization_v0_1.json")
    geometry=load("geometry/backward_symbolic_synthesis_v0_1.json")
    moving=load("geometry/moving_world_claim_audit_v0_1.json")
    observer=load("geometry/observer_orbit_invariant_audit_v0_1.json")
    if moving["status"]!="STATIC_ALGEBRA_ACCEPTED_DYNAMIC_INSTANTIATION_REJECTED":
        raise RuntimeError("moving-world audit state changed")
    if observer["status"]!="POINT_NEUTRALITY_REJECTED_INVARIANT_NEUTRALITY_SEATED":
        raise RuntimeError("observer-orbit audit state changed")
    if not any(row["id"]=="lambda_parity" for row in factor["exact"]):
        raise RuntimeError("lambda parity did not survive the audit")

    symbols=load("natural_constants/registry/symbols_v0_1.json")
    additions=[
      {"id":"Carrier_n","expression":"11","value":11,"class":"GEOMETRY_CARRIER"},
      {"id":"Carrier_C","expression":"S+I+R=n^2=121","value":121,"class":"FULL_CARRIER_COUNT"},
      {"id":"ReducedDiagonal_D","expression":"S+R=61","value":61,"class":"REDUCED_BLOCK_TRACE"},
      {"id":"Rank_A","expression":"5","value":5,"class":"CONJUGATE_RANK"},
      {"id":"Rank_B","expression":"6","value":6,"class":"CONJUGATE_RANK"},
      {"id":"Interface_I","expression":"2*k*(n-k)","value_at_5_6":60,"class":"SHARED_INTERFACE"},
      {"id":"Lambda_B","expression":"11/5","value":2.2,"class":"CONJUGATE_MODEL_ANCHOR"},
      {"id":"Lambda_even","expression":"(Lambda_A+Lambda_B)/2=99/40","value":2.475,"class":"PARITY_EVEN_FACE"},
      {"id":"Lambda_odd","expression":"(Lambda_A-Lambda_B)/2=11/40","value":0.275,"class":"PARITY_ODD_FACE"},
      {"id":"Lambda_interface_coupling","expression":"Lambda_odd/I=11/2400","value":11/2400,"class":"COMPILED_GEOMETRIC_COUPLING"},
      {"id":"InterfaceCopies_A","expression":"n^2/Lambda_A=44","value":44,"class":"LANE_SPECIFIC_MULTIPLICITY"},
      {"id":"InterfaceCopies_B","expression":"n^2/Lambda_B=55","value":55,"class":"LANE_SPECIFIC_MULTIPLICITY"},
      {"id":"EM_M","expression":"44*I=2640","value":2640,"class":"EM_SELECTED_BLOCK"},
      {"id":"EM_Theta","expression":"M+1=2641","value":2641,"class":"UNNORMALIZED_BLOCK_TRACE"},
      {"id":"gJ","expression":"1+beta/44=2641/2640=Omega_N^-1","value":2641/2640,"class":"MODEL_JACOBIAN"},
    ]
    for row in additions: upsert(symbols["symbols"],row)
    symbols["symbol_scrub"]={
      "forbidden_overload":"N",
      "replacements":{"carrier_dimension":"n","em_selected_block":"M","em_unnormalized_trace":"Theta"},
      "binding":{"n":11,"M":2640,"Theta":2641},
    }
    dump("natural_constants/registry/symbols_v0_1.json",symbols)

    metrics=load("natural_constants/registry/metric_faces_v0_1.json")
    metric={row["id"]:row for row in metrics["measurements"]}
    metric["m_4"].update({
      "readability":"CONDITIONAL_SELF_NULL",
      "within_stage_readability":"SELF_VERIFIABLE_IF_CAT_X_CARRIED_OR_JOINT_MAP",
      "between_stage_readability":"READABLE_IF_TRANSITION_EXECUTED_AND_RECEIPTED",
      "self_null_condition":"Cat(X) selection context not carried",
      "delta_object":"Delta(aperture_state_t,aperture_state_t+1)",
    })
    metric["m_5"].update({
      "status":"LOCAL_SURROGATE_DERIVED_GLOBAL_IDENTITY_REJECTED",
      "exact_parent":"sigma_exact(d)=-ln(W(d)/10)",
      "surrogate_scope":"matches asymptotic slope and local derivatives through second order only",
    })
    metric["m_6"].update({
      "exact_transform":"sigma_exact(d)=-ln(W(d)/10)",
      "relation_to_m_5":"PARENT_OF_LOCAL_SURROGATE_NOT_GLOBAL_IDENTITY",
    })
    dump("natural_constants/registry/metric_faces_v0_1.json",metrics)

    residues=load("natural_constants/residues/residue_registry_v0_1.json")
    rows={row["id"]:row for row in residues["rows"]}
    rows["Z0_orbit_to_Z0_SI_gap"].update({
      "type":"PARTIAL_TWO_STAGE_UNIT_MORPHISM",
      "status":"OPEN_CARRIED_AFTER_LEGACY_C_TRANSPORT",
      "route":["Z0_orbit","multiply c/c0","legacy_mu0*c","multiply mu0_SI/mu0_legacy","Z0_SI"],
      "remaining":"mu0_SI/mu0_legacy must be receipted under current SI",
    })
    rows["m_4_unreadability"].update({
      "type":"CONDITIONAL_SELECTION_CONTEXT_CARRY",
      "status":"SELF_NULL_IFF_CAT_X_NOT_CARRIED",
      "readable_when":"Cat(X) is carried, the joint map is injective, or a higher-order descendant preserves the distinction",
    })
    for row in (
      {"id":"K_physics","type":"UNEXECUTED_FIELD_EQUATION","status":"OPEN_CARRIED"},
      {"id":"lambda_odd_runtime_morphism","type":"UNEXECUTED_PARITY_MORPHISM","status":"OPEN_CARRIED"},
      {"id":"constant_readout_ancestry","type":"PRE_REGISTRATION_AND_INDEPENDENCE_DEBT","status":"OPEN_CARRIED"},
    ): rows[row["id"]]=row
    residues["rows"]=list(rows.values())
    dump("natural_constants/residues/residue_registry_v0_1.json",residues)

    core=load("core/geometric_generator_binding_v0_1.json")
    core["symbol_scrub"]={"n":11,"M":2640,"Theta":2641}
    core["reduced_block"]={"C":"S+I+R=n^2=121","D":"S+R=61","F":"S-R","identity":"F^2+I^2=D^2","warning":"D is not C"}
    core["observer_orbit"]={"involution":"J(k)=n-k","integer_fixed_points":[],"conjugate_orbit":[5,6],"representative_read":"lane-relative","neutral_read":"J-invariant quotient/readout","even":["I","D","beta","I_thetaW"],"odd":["F","tau","Lambda_odd"],"rule":"empty point fixed set does not imply empty invariant algebra"}
    core["seat_debt_path"]={"4":"select and create recovery debt","6":"emit conjugate branches","7":"recover continuous parent","10":"carry or compare discarded context","11":"re-enter after carry"}
    core["stank_certification_split"]={"source":"difference may exist without observer","event":"observer-dependent registration","certification":"witness and comparison","rule":"absence of witness does not imply absence of difference"}
    core["typed_dynamics"]={
      "cut":"delta_Pi(X)=[Pi,X]",
      "interface":"I_Pi(X)=delta_Pi^2(X)",
      "anti_hermitian_generator":"B=[Pi,X]",
      "projector_flow":"dot(Pi)=[B,Pi]=-[Pi,[Pi,X]]",
      "guard":"projector spectral invariants reduce to rank and cannot encode natural constants",
    }
    core["parity_refinement"]={
      "tau":"sgn(SEL-RES)",
      "Lambda":"99/40-tau*11/40",
      "odd_face":"11/40",
      "interface_coupling":"11/2400",
      "runtime_status":"ALGEBRA_SEATED_MORPHISM_OPEN",
    }
    dump("core/geometric_generator_binding_v0_1.json",core)

    receipt={
      "schema":"pie_v2_backward_symbolic_binding_receipt_v0_1",
      "generated_at":datetime.now(timezone.utc).isoformat(),
      "status":"SURVIVING_REFINEMENTS_BOUND_OPEN_RESIDUE_PRESERVED",
      "bound":["symbol scrub","Lambda parity","lane multiplicities","typed projector flow","m4 stage relativity","m5/m6 parent relation","Z0 two-stage morphism","C/D symbol separation","moving-world static/dynamic claim separation","observer point/orbit separation","conditional seat4 self-nullity","source/witness/certification split"],
      "not_promoted":["K_physics","global m5=m6 identity","hardcoded heartbeat numerics","projector spectral constants","live heartbeat","isospectral flow instantiated","runtime-independent theta witness","F4 probability","universal subjectivity","reality equals k5","QXQ equals minus beta","matter-antimatter observer equivalence","vacuum catastrophe hidden lane"],
      "source_receipt":"BACKWARD_SYMBOLIC_SYNTHESIS_RECEIPT_v0_1.json",
      "geometry":geometry["schema"],
      "moving_world_audit":moving["schema"],
      "observer_orbit_audit":observer["schema"],
    }
    dump("runs/backward_symbolic_synthesis_v0_1/BINDING_RECEIPT_v0_1.json",receipt)
    print(json.dumps(receipt,indent=2,sort_keys=True))
    return 0

if __name__=="__main__": raise SystemExit(main())





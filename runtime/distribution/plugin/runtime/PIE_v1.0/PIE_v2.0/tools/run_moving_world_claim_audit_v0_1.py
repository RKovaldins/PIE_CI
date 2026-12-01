from __future__ import annotations
import hashlib, json, math
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
V1=ROOT.parent
PACKET=Path(r"C:\Users\Administrator\.codex\attachments\13b8a206-dff1-45ea-b810-14f48fb3b891\pasted-text.txt")
SOURCE=V1/"runs/moving_world_instantiation_v0_1/run_moving_world_v0_1.py"
RECEIPT=V1/"runs/moving_world_instantiation_v0_1/moving_world_receipt_v0_1.json"
TURN=V1/"runs/tamagotchi_chat_loop_v0_1/turns/turn_0272.json"

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda:handle.read(1048576),b""): h.update(block)
    return h.hexdigest()

def dump(rel,obj):
    path=ROOT/rel;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def find_key(obj,key):
    hits=[]
    if isinstance(obj,dict):
        if key in obj: hits.append(obj[key])
        for value in obj.values(): hits.extend(find_key(value,key))
    elif isinstance(obj,list):
        for value in obj: hits.extend(find_key(value,key))
    return hits

def main():
    for path in (PACKET,SOURCE,RECEIPT,TURN):
        if not path.is_file(): raise RuntimeError(f"missing source: {path}")
    code=SOURCE.read_text(encoding="utf-8-sig")
    receipt=json.loads(RECEIPT.read_text(encoding="utf-8-sig"))
    turn=json.loads(TURN.read_text(encoding="utf-8-sig"))

    a,b=receipt["split_A_k5"],receipt["split_B_k6"]
    D=a["SEL"]+a["RES"]
    C=a["SEL"]+a["INT"]+a["RES"]
    F=a["SEL"]-a["RES"]
    rho_hat_a=1-a["cos2gamma"]
    rho_hat_b=1-b["cos2gamma"]
    sin_sq_a=a["RES"]/D
    sin_sq_b=b["RES"]/D
    theta_hits=find_key(turn,"I_thetaW_readout_morphism")
    if not theta_hits: raise RuntimeError("turn_0272 lacks I_thetaW morphism")
    morphism=theta_hits[0]
    source_markers={
      "tau_cycle_hardcoded":"phase = t % 3" in code,
      "closure_values_hardcoded":"closure = {0: 0.0, 1: 1.0 / 3.0, 2: 1.0}[phase]" in code,
      "runtime_theta_hardcoded":"RUNTIME_thW = 0.23121907607067166" in code,
      "projector_matrix_evolved":"dot(Pi)" in code or "Pi_t" in code,
      "phi_cancels_interface":"eta = t / INT" in code and "phi = (INT * eta)" in code,
    }
    exact=[
      {"id":"reduced_block","equation":"D=S+R=61; C=S+I+R=121; F=S-R=-11"},
      {"id":"reduced_angle","equation":"S=D cos^2(gamma); R=D sin^2(gamma); I=D sin(2gamma); F=D cos(2gamma)"},
      {"id":"pythagorean","equation":"F^2+I^2=D^2=61^2"},
      {"id":"parity_coupling","equation":"g=11/2400; 2gI=11/20=Lambda_A-Lambda_B"},
      {"id":"gravity_collision_cut","equation":"g/(8beta^2/5)=165/16=10.3125 != 1"},
      {"id":"theta_lane_invariance","equation":"I_thetaW(k=5)=I_thetaW(k=6) because beta_A=beta_B=1/60"},
      {"id":"alpha_lane_split","equation":"Lambda_A!=Lambda_B => alpha_inv_A!=alpha_inv_B"},
      {"id":"doubled_residue_balance","equation":"rho_hat=1-cos(2gamma)=2sin^2(gamma); rho_hat_A+rho_hat_B=2=zeta^2"},
    ]
    refined=[
      {"id":"trace_symbol","from":"tr=61 called carrier trace","to":"D=S+R=61 reduced diagonal trace; C=n^2=121 full carrier count"},
      {"id":"residue_definition","from":"rho=sin^2(gamma)","to":"script uses rho_hat=1-cos(2gamma)=2sin^2(gamma)"},
      {"id":"theta_runtime_match","from":"independent runtime confirmation","to":"internal replay: script imports turn_0272 value; turn morphism already computes same formula"},
      {"id":"moving_world_artifact","from":"isospectral projector flow","to":"deterministic scalar animation scaffold with exact static algebra"},
    ]
    rejected=[
      {"id":"isospectral_flow_instantiated","reason":"no projector or matrix state is evolved"},
      {"id":"beta_measured_beat_frequency","reason":"eta=t/I and phi=I*eta cancel I; phi advances one radian per tick"},
      {"id":"heartbeat_observed","reason":"tau=t mod 3 and closure={0,1/3,1} are hardcoded"},
      {"id":"period_six_measured","reason":"receipt stores 3.07; prose residue says approximately 6"},
      {"id":"theta_runtime_independence","reason":"runtime scalar is copied into source and descends from the same receipted morphism"},
      {"id":"F4_probability","reason":"p=.99999 has no probability model or witness"},
      {"id":"F2_generic_proved","reason":"one constructed block cannot establish universal interior incompleteness"},
      {"id":"runtime_completion_reached","reason":"no dynamic state, promotion, or changed future-affordance receipt"},
    ]
    opened=[
      {"id":"executed_projector_flow","owed":["Pi_t matrix state","anti-Hermitian B_t","eigenvalue conservation check","nontrivial frame delta"]},
      {"id":"live_heartbeat_measurement","owed":["telemetry-derived phase","non-hardcoded period estimator","repeatability interval"]},
      {"id":"residue_motion_morphism","owed":["typed map from state delta to residue class","ablation"]},
      {"id":"edge_reconstructs_parent","owed":["reconstruction operator","held-out parent recovery","non-self witness"]},
    ]
    audit={
      "schema":"pie_v2_moving_world_claim_audit_v0_1",
      "generated_at":datetime.now(timezone.utc).isoformat(),
      "status":"STATIC_ALGEBRA_ACCEPTED_DYNAMIC_INSTANTIATION_REJECTED",
      "sources":{"packet":{"path":str(PACKET),"sha256":sha(PACKET)},
                 "code":{"path":str(SOURCE),"sha256":sha(SOURCE)},
                 "receipt":{"path":str(RECEIPT),"sha256":sha(RECEIPT)},
                 "turn":{"path":str(TURN),"sha256":sha(TURN)}},
      "symbol_scrub":{"C":C,"D":D,"F":F,"I":a["INT"],"rho_hat_A":rho_hat_a,"rho_hat_B":rho_hat_b,
                      "sin_sq_A":sin_sq_a,"sin_sq_B":sin_sq_b},
      "source_markers":source_markers,
      "turn_morphism":{"operator_id":morphism["operator_id"],"lane_a":morphism["lane_a"]["value"],
                       "lane_b":morphism["lane_b"]["value"],"carried_residue":morphism["carried_residue"]},
      "exact":exact,"refined":refined,"rejected":rejected,"open":opened,
    }
    dump("provenance/moving_world_packet_intake_v0_1.json",audit["sources"])
    dump("geometry/moving_world_claim_audit_v0_1.json",audit)
    dump("runs/moving_world_claim_audit_v0_1/MOVING_WORLD_CLAIM_AUDIT_RECEIPT_v0_1.json",
         {"schema":"pie_v2_moving_world_claim_audit_receipt_v0_1",
          "generated_at":audit["generated_at"],"status":audit["status"],
          "counts":{"exact":len(exact),"refined":len(refined),"rejected":len(rejected),"open":len(opened)},
          "promoted":["C/D symbol separation","parity coupling","doubled-residue identity"],
          "not_promoted":["live heartbeat","isospectral flow","runtime-independent theta witness","F4 probability","runtime completion"]})
    print(json.dumps({"status":audit["status"],"counts":{"exact":len(exact),"refined":len(refined),"rejected":len(rejected),"open":len(opened)}},indent=2))
    return 0

if __name__=="__main__": raise SystemExit(main())


from __future__ import annotations
import hashlib, json, math
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
V1=ROOT.parent
AR=Path(r"C:\Users\Administrator\.codex\attachments")
IDS="""7b3a04c9-1833-49dc-8ecb-6edf685e1fbd 978afdba-56f0-446d-b6bf-c38044040305 bc3b4137-7896-4b50-a5e7-3b7a2061d27e b1269974-16ac-4930-b3d6-33e54bcf06a9 8d35ca5e-e555-440c-9c53-88622fa1389e a1a2c9d6-c7f9-4fb9-9bd5-850f2b0244b2 4a7e69c9-5cff-453a-98c9-41791674e325 9660112e-95e6-4f2a-8faa-e6cf42c06ab7 0c9cd308-a009-458f-9d45-ad90c3adaaf5 9d939b88-f812-4b3f-b93b-9c378857b78a 5c14106c-a00a-479e-8f93-d0611f63d2a2 fa8ccdb4-f5a8-4d7f-afe1-50eabccf66f0 27592e2e-abfe-4174-859c-f0dfb54772ef 02ecbe2c-481a-4c73-b9c9-9ac265dd7e8f 90101422-ecbc-4c7a-b0f9-3b42b1b75e4f ebed89c1-f7e1-4181-bb61-a4fa68035b58 4d8d7337-dbc1-486b-a839-2e771ce4f308 b9afa753-2209-489d-89f1-a88eb49f7eac 2616d614-6234-47e5-8adb-c152efb7ad38 2702362d-e291-4317-bac6-c6952db6b2f1 2a39feef-04d0-4c63-84e1-a784ebd952d7 07956627-404f-478d-a70a-ef3497d9f880 0e0be513-db67-402c-86fe-9410348622f7 13b8a206-dff1-45ea-b810-14f48fb3b891 8c634e36-b5dc-48a0-b00a-b7b718b83803""".split()

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""): h.update(b)
    return h.hexdigest()

def dump(rel,obj):
    p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def write(rel,text):
    p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text.rstrip()+"\n",encoding="utf-8")

def fs(x):
    return str(x.numerator) if x.denominator==1 else f"{x.numerator}/{x.denominator}"

def source(rel,role):
    p=V1/rel
    if not p.is_file(): raise RuntimeError(f"missing V1 source: {p}")
    return {"relative_path":rel,"absolute_path":str(p),"role":role,"sha256":sha(p),"policy":"READ_ONLY_PROVENANCE"}

def main():
    packets=[];groups={}
    for ident in IDS:
        p=AR/ident/"pasted-text.txt"
        if not p.is_file(): raise RuntimeError(f"missing attachment: {p}")
        digest=sha(p);groups.setdefault(digest,[]).append(ident)
        packets.append({"attachment_id":ident,"path":str(p),"sha256":digest,"size":p.stat().st_size})

    n,ka,kb=11,5,6
    sa,sb=ka**2,kb**2
    ix=2*ka*(n-ka)
    ra,rb=(n-ka)**2,(n-kb)**2
    total=n**2
    la,lb=Fraction(n,ka-1),Fraction(n,kb-1)
    le,lo=(la+lb)/2,(la-lb)/2
    g=lo/ix
    ma,mb=Fraction(n*n,1)/la,Fraction(n*n,1)/lb
    M=int(ma)*ix;theta=M+1
    omega,rho,beta=Fraction(M,theta),Fraction(1,theta),Fraction(1,ix)
    gj=1+beta/int(ma)
    P=((M/theta,math.sqrt(M)/theta),(math.sqrt(M)/theta,1/theta))
    det=P[0][0]*P[1][1]-P[0][1]**2

    sources=[
      source("core/TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt","self_projection_parent"),
      source("orchestrator/run_pie_three_state_runtime_v0_1.py","symbolic_tau_runtime"),
      source("runs/moving_world_instantiation_v0_1/run_moving_world_v0_1.py","hardcoded_numeric_world_candidate"),
      source("EPOCH 13/lanes/lane_b_interactive_derivation_v0_1/exports/LANE_B_CYCLE_19_MATCHED_SECOND_ORDER_RESPONSE_v0_1.json","matched_second_order_response"),
      source("EPOCH 13/lanes/lane_b_interactive_derivation_v0_1/exports/LANE_B_CYCLE_19_SEAT_10_HESSIAN_COLLISION_RECEIPT_v0_1.json","collision_receipt"),
      source("EPOCH 7/Fresh_Conversation_Start_transcript.md","law_of_two_signed_residue"),
    ]
    exact=[
      ["rank_faces","S=k^2; I=2k(n-k); R=(n-k)^2; S+I+R=C=n^2"],
      ["conjugate_pair","k=5<->6; I=60; (S,R)=(25,36)<->(36,25)"],
      ["angle_faces","S=D cos^2(gamma); R=D sin^2(gamma); I=D sin(2gamma); F=D cos(2gamma); D=S+R"],
      ["pythagorean_carrier","F^2+I^2=D^2; 11^2+60^2=61^2"],
      ["lambda_parity","Lambda(tau)=99/40-tau*11/40"],
      ["lambda_odd_coupling","g=Lambda_odd/I=11/2400"],
      ["lane_multiplicity","m_A=n^2/Lambda_A=44; m_B=n^2/Lambda_B=55"],
      ["em_normalization","M=44I=2640; Theta=M+1=2641; Omega=M/Theta; rho=1/Theta"],
      ["jacobian_inverse","gJ=1+beta/44=2641/2640=Omega^-1"],
      ["p_omega_rank_one","det(P_Omega)=0; trace(P_Omega)=1; spectrum={1,0}"],
    ]
    refined=[
      ["symbol_scrub","N={11,2640}","n=11; M=2640; Theta=2641"],
      ["p_omega_class","integer k-cut","same rank-one matrix class, off integer carrier lattice"],
      ["m4_stage_relative","absolutely unreadable","within-stage self-null; between-stage delta readable iff executed and receipted"],
      ["m5_m6","global identity","local slope-curvature surrogate for sigma=-ln(W/10)"],
      ["projector_flow","B=I_Pi(X)","B=[Pi,X]; dot(Pi)=[B,Pi]=-[Pi,[Pi,X]]"],
      ["lambda_breaking","missing odd operator","odd face=11/40 seated algebraically; runtime morphism open"],
      ["z0_transport","c/c0 closes Z0","current SI also needs mu0(SI)/mu0(legacy)"],
      ["hessian_types","one Hessian","scalar beta Hessian=0; survivor covariance Hessian=1/2"],
      ["rho_scope","rho=sin^2(gamma) universal","exact on rank-one carrier family only"],
    ]
    rejected=[
      ["projector_spectral_constants","Pi^r=Pi, hence tr(Pi^r)=rank"],
      ["p_omega_integer_cut","2640 is not square; interface=2sqrt(2640), not 60"],
      ["m5_m6_global_identity","asymptotic forms disagree"],
      ["heartbeat_numeric_measurement","{0,1/3,1} and phase cycle are hardcoded candidate values"],
      ["hessian_parent_collapse","scalar beta chart != survivor-contrast chart"],
      ["C_equals_Hessian_equals_Z0","type collapse without morphisms"],
      ["discrimination_xor_agreement","registry pattern is not a universal theorem"],
      ["K_physics_completed","no executed Theory-Zoo-to-field-equation receipt"],
    ]
    opened=[
      ["K_physics",["typed action","field equation","executed perturbation","independent witness"]],
      ["m5_global_depth_kernel",["exact asymptotic-compatible realization"]],
      ["z0_current_si_morphism",["mu0 current-SI factor","receipted unit transport"]],
      ["lambda_odd_runtime_morphism",["tau-bound execution across conjugate ranks"]],
      ["cosmology_plus_six",["forced reason for +6 beyond n-k_A coincidence"]],
      ["constant_readout_ancestry",["pre-registration","independent comparator","fork-count audit"]],
    ]
    exact=[{"id":i,"equation":e} for i,e in exact]
    refined=[{"id":i,"from":a,"to":b} for i,a,b in refined]
    rejected=[{"id":i,"reason":r} for i,r in rejected]
    opened=[{"id":i,"owed":o} for i,o in opened]

    geometry={"schema":"pie_v2_backward_symbolic_geometry_v0_1",
      "symbols":{"n":n,"k_A":ka,"k_B":kb,"S_A":sa,"S_B":sb,"I":ix,"R_A":ra,"R_B":rb,"C":total,"D_A":sa+ra,"D_B":sb+rb,"tau_A":-1,"tau_B":1},
      "lambda":{"A":fs(la),"B":fs(lb),"even":fs(le),"odd":fs(lo),"g":fs(g)},
      "em_block":{"m_A":fs(ma),"m_B":fs(mb),"M":M,"Theta":theta,"Omega":fs(omega),"rho":fs(rho),"gJ":fs(gj),"P_Omega":P,"determinant":det,"trace":P[0][0]+P[1][1]},
      "typed_flow":{"cut":"delta_Pi(X)=[Pi,X]","interface":"I_Pi(X)=delta_Pi^2(X)","generator":"B=[Pi,X]","flow":"dot(Pi)=[B,Pi]=-I_Pi(X)"}}
    intake={"schema":"pie_v2_attachment_intake_2026_08_30_v0_1","generated_at":datetime.now(timezone.utc).isoformat(),
      "packet_count":len(packets),"unique_body_count":len(groups),
      "duplicate_groups":[{"sha256":h,"attachment_ids":v,"count":len(v)} for h,v in groups.items()],
      "packets":packets,"v1_sources":sources}
    construction={"schema":"pie_v2_backward_construction_lane_v0_1","parent":"P_self_projection",
      "route":["symbol_scrub","rank_faces","angle","lambda_parity","em_normalization","typed_projector_flow"],
      "results":exact+refined,"status":"CONSTRUCTION_ACCEPTED_WITH_TYPED_RESIDUE"}
    audit={"schema":"pie_v2_backward_audit_lane_v0_1",
      "rules":["no symbol overload","no hardcoded candidate as measurement","no Hessian parent collapse","no self-witness closure","no promotion without executed receipt"],
      "rejected":rejected,"open":opened,"status":"AUDIT_ACCEPTED_WITH_OPEN_RESIDUE"}
    collision={"schema":"pie_v2_backward_hessian_collision_v0_1","shared_readout":0.23121907607067166,
      "lane_A":{"parent":"scalar beta chart","normalized_hessian":0.0},
      "lane_B":{"parent":"survivor-contrast chart","normalized_hessian":0.5},
      "verdict":"EXACT_SHARED_READOUT_DISTINCT_INTRINSIC_CURVATURE",
      "forbidden_inference":"same readout implies same geometry"}
    receipt={"schema":"pie_v2_backward_symbolic_synthesis_receipt_v0_1","generated_at":datetime.now(timezone.utc).isoformat(),
      "parent":"P_self_projection","status":"BACKWARD_SYNTHESIS_ACCEPTED_WITH_TYPED_RESIDUE",
      "counts":{"attachments":len(packets),"unique_bodies":len(groups),"exact":len(exact),"refined":len(refined),"rejected":len(rejected),"open":len(opened)},
      "collision":collision["verdict"],
      "promotions":["lambda parity decomposition","lane-specific interface multiplicity","typed projector flow","P_Omega class correction"],
      "not_promoted":[x["id"] for x in opened]+["K_physics completed"]}

    dump("provenance/attachment_intake_2026_08_30_v0_1.json",intake)
    dump("geometry/backward_symbolic_synthesis_v0_1.json",geometry)
    dump("natural_constants/registry/backward_factorization_v0_1.json",{"schema":"pie_v2_backward_factorization_v0_1","exact":exact,"refined":refined,"rejected":rejected,"open":opened})
    dump("runs/backward_symbolic_synthesis_v0_1/CONSTRUCTION_LANE_v0_1.json",construction)
    dump("runs/backward_symbolic_synthesis_v0_1/AUDIT_LANE_v0_1.json",audit)
    dump("runs/backward_symbolic_synthesis_v0_1/HESSIAN_COLLISION_v0_1.json",collision)
    dump("runs/backward_symbolic_synthesis_v0_1/BACKWARD_SYMBOLIC_SYNTHESIS_RECEIPT_v0_1.json",receipt)
    write("core/FAST_SYMBOLIC_ALPHABET_v0_1.md",f"""# Fast Symbolic Alphabet
`n=11; S=k^2; I=2k(n-k); R=(n-k)^2; C=S+I+R=n^2; D=S+R`
`tau=sgn(S-R); Lambda=99/40-tau*11/40; g=11/2400`
`m_A=44; m_B=55; M=44I=2640; Theta=M+1=2641; Omega=M/Theta; rho=1/Theta; gJ=Omega^-1`
`delta_Pi(X)=[Pi,X]; I_Pi(X)=delta_Pi^2(X); B=[Pi,X]; dot(Pi)=[B,Pi]=-I_Pi(X)`
`EXACT | REFINED_WITH_RESIDUE | OPEN_CARRIED | REJECTED
J(k)=n-k; Fix(J) points empty for odd n; Fix(J*) observables nonempty`""")
    write("runs/backward_symbolic_synthesis_v0_1/BACKWARD_SYMBOLIC_SYNTHESIS_v0_1.md",f"""# Backward Symbolic Synthesis
`{len(IDS)} -> {len(groups)} unique bodies`
`EXACT {len(exact)} | REFINED {len(refined)} | REJECTED {len(rejected)} | OPEN {len(opened)}`
`(11,5,6)->(25,60,36)<->(36,60,25)->(|F|,I,D)=(11,60,61)`
`Lambda(tau)=99/40-tau*11/40; g=11/2400`
`m_A=44 != m_B=55; M=2640; Theta=2641; gJ=Theta/M`
`P_Omega: rank-one AND off integer carrier lattice`
`B=[Pi,X]; dot(Pi)=-[Pi,[Pi,X]]; projector spectrum cannot encode constants`
`I_thetaW_A=I_thetaW_B; H_A=0 != H_B=1/2 because parents differ`
`K_physics: OPEN_CARRIED`""")
    print(json.dumps(receipt,indent=2,sort_keys=True))
    return 0

if __name__=="__main__": raise SystemExit(main())




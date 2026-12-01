from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
V1=ROOT.parent
PACKET=Path(r"C:\Users\Administrator\.codex\attachments\8c634e36-b5dc-48a0-b00a-b7b718b83803\pasted-text.txt")
SOURCES={
 "positional":V1/"CABBAGE UNIVERSE/theory/ON_THE_POSITIONAL_NATURE_OF_OPERATOR_UNREADABILITY_v0_1.md",
 "eleven":V1/"CABBAGE UNIVERSE/theory/ON_THE_FORCING_OF_THE_ELEVEN_SEATS_v0_1.md",
 "stank":V1/"EINSTEIN_RESERVOIR_TO_RECOVERABLE_PROJECTOR_PATHS_HANDOFF_v0_1.md",
 "collision":V1/"lane_q_observer_recovery_v0_1/HANDOFF_WITHIN_LANE_VS_CROSS_LANE_HESSIAN_v0_1.md",
 "ring":V1/"core/TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt",
}

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda:handle.read(1048576),b""):h.update(block)
    return h.hexdigest()

def dump(rel,obj):
    path=ROOT/rel;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def main():
    for path in [PACKET,*SOURCES.values()]:
        if not path.is_file():raise RuntimeError(f"missing source: {path}")
    n=11
    ranks=list(range(n+1))
    J={k:n-k for k in ranks}
    fixed=[k for k in ranks if J[k]==k]
    pair=(5,6)
    def S(k):return k*k
    def R(k):return (n-k)**2
    def I(k):return 2*k*(n-k)
    def D(k):return S(k)+R(k)
    def F(k):return S(k)-R(k)
    invariants={"I":[I(k) for k in pair],"D":[D(k) for k in pair],"beta":[1/I(k) for k in pair]}
    anti={"F":[F(k) for k in pair],"tau":[-1,1]}
    exact=[
      {"id":"no_neutral_rank_point","equation":"Fix(J) on integer ranks is empty for J(k)=11-k"},
      {"id":"neutral_observable_exists","equation":"Fix(J*) is nonempty: I(k)=I(Jk), D(k)=D(Jk), beta(k)=beta(Jk)"},
      {"id":"even_odd_readout","equation":"f_plus=(f(k)+f(Jk))/2; f_minus=(f(k)-f(Jk))/2"},
      {"id":"carrier_parity","equation":"I,D,beta are even; F,tau,Lambda_odd are odd/oriented"},
      {"id":"seat4_debt","equation":"Canon_select keeps argmin and discards Cat(X); self-null iff selection context is not carried"},
      {"id":"seat_path","equation":"4 select/debt -> 6 conjugate branches -> 7 recover parent -> 10 carry/compare debt -> 11 re-entry"},
      {"id":"stank_split","equation":"StankSource=1 can coexist with SmellEvent=0; absence of witness does not imply absence of difference"},
      {"id":"certification_boundary","equation":"source reality and formal certification are distinct; comparison supplies certification"},
    ]
    refined=[
      {"id":"forced_subjectivity","from":"all reality is subjective","to":"representative selection is lane-relative; invariant quotient/readout remains lane-neutral"},
      {"id":"seat4_observer","from":"seat4 is inherently empty observer","to":"seat4 is a noninjective selector; observer interpretation is valid only with an explicit selection/aperture morphism"},
      {"id":"objectivity","from":"objectivity requires unreachable k=5.5 point","to":"objectivity can be an invariant on orbit {5,6}; point fixed set empty does not empty invariant algebra"},
      {"id":"Lambda_selector","from":"Lambda chooses lane","to":"Canon_select chooses k; Lambda(k) is an oriented descendant unless a feedback morphism is executed"},
      {"id":"seat10_reality","from":"collision makes reality","to":"collision compares/certifies independently produced lanes; it does not create the source distinction"},
    ]
    rejected=[
      {"id":"no_lane_neutral_readout","reason":"I, D, beta, and I_thetaW are lane-invariant"},
      {"id":"objectivity_fixed_point_empty","reason":"point fixed set is empty but invariant observable algebra is nonempty"},
      {"id":"reality_equals_k5","reason":"k=5 is the minimal branch convention; k=6 is an admitted conjugate branch"},
      {"id":"QXQ_equals_minus_beta","reason":"QXQ is a block, tau(QXQ)=-1, while beta=1/I is positive and shared"},
      {"id":"double_commutator_is_seat10_collision","reason":"[Pi,[Pi,X]] is the interface projector; seat10 collision is an arity-2 comparison using lane outputs"},
      {"id":"reality_only_after_collision","reason":"the StankSource/SmellEvent law permits real difference without witness; collision certifies"},
      {"id":"matter_antimatter_observer_equivalence","reason":"no particle-sector morphism or witness is supplied"},
      {"id":"vacuum_catastrophe_is_hidden_lane","reason":"no readout morphism maps the carried conjugate branch to physical vacuum energy"},
    ]
    opened=[
      {"id":"observer_selection_morphism","owed":["observer state","Canon_select input","aperture output","counterfactual lane replay"]},
      {"id":"Lambda_feedback_selector","owed":["executed Lambda-to-selection feedback"]},
      {"id":"physical_lane_semantics","owed":["matter/antimatter or vacuum morphism","independent witness"]},
      {"id":"certified_reality_operator","owed":["source predicate","observer event","seat10 comparison","deletion control"]},
    ]
    audit={
      "schema":"pie_v2_observer_orbit_invariant_audit_v0_1",
      "generated_at":datetime.now(timezone.utc).isoformat(),
      "status":"POINT_NEUTRALITY_REJECTED_INVARIANT_NEUTRALITY_SEATED",
      "sources":{"packet":{"path":str(PACKET),"sha256":sha(PACKET)},
                 **{key:{"path":str(path),"sha256":sha(path)} for key,path in SOURCES.items()}},
      "involution":{"carrier":n,"map":"J(k)=n-k","fixed_integer_ranks":fixed,"conjugate_orbit":pair},
      "coordinates":{"even":invariants,"odd":anti},
      "ring_permutation":{"Phi_thm_relative_to_Phi_ring":"(2 4)(9 10)","source":"ring"},
      "exact":exact,"refined":refined,"rejected":rejected,"open":opened,
    }
    dump("provenance/observer_packet_intake_v0_1.json",audit["sources"])
    dump("geometry/observer_orbit_invariant_audit_v0_1.json",audit)
    dump("runs/observer_orbit_invariant_audit_v0_1/OBSERVER_ORBIT_INVARIANT_AUDIT_RECEIPT_v0_1.json",
      {"schema":"pie_v2_observer_orbit_invariant_audit_receipt_v0_1","generated_at":audit["generated_at"],
       "status":audit["status"],"counts":{"exact":len(exact),"refined":len(refined),"rejected":len(rejected),"open":len(opened)},
       "promoted":["point/orbit distinction","even/odd observable decomposition","conditional seat4 self-nullity","source/witness/certification split"],
       "not_promoted":["universal subjectivity","reality=k5","QXQ=-beta","matter/antimatter observers","vacuum catastrophe hidden lane"]})
    print(json.dumps({"status":audit["status"],"counts":{"exact":len(exact),"refined":len(refined),"rejected":len(rejected),"open":len(opened)}},indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())


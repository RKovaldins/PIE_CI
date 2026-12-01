from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT.parent
SOURCES = {
    "shell_packet": V1 / "EPOCH 9/lanes/galactic_shell_transfer_cosmology_v0_1/intake/GALACTIC_SHELL_TRANSFER_COSMOLOGY_PACKET_v0_1.json",
    "reciprocity_transfer": V1 / "EPOCH 9/lanes/galactic_shell_transfer_cosmology_v0_1/research/cycle_0005/epoch_9_shell_reciprocity_transfer_v0_1.json",
    "fermi_pressure": V1 / "EPOCH 9/lanes/galactic_shell_transfer_cosmology_v0_1/research/cycle_0007/epoch_9_fermi_gate_pressure_v0_1.json",
    "fermi_execution": V1 / "EPOCH 9/lanes/galactic_shell_transfer_cosmology_v0_1/research/cycle_0009/epoch_9_shell_fermi_gate_execution_v0_1.json",
    "observer_orbit": ROOT / "geometry/observer_orbit_invariant_audit_v0_1.json",
}

def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            digest.update(block)
    return digest.hexdigest()

def dump(relative_path: str, payload) -> None:
    path = ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def main() -> int:
    for path in SOURCES.values():
        if not path.is_file():
            raise RuntimeError(f"missing source: {path}")
    transfer = load(SOURCES["reciprocity_transfer"])
    fermi = load(SOURCES["fermi_execution"])
    observer = load(SOURCES["observer_orbit"])
    if observer["status"] != "POINT_NEUTRALITY_REJECTED_INVARIANT_NEUTRALITY_SEATED":
        raise RuntimeError("observer-orbit audit state changed")
    if fermi["verdict"] != "FERMI_GATE_FAIL_REQUIRES_EXTRA_ASSUMPTION":
        raise RuntimeError("Epoch 9 Fermi gate state changed")

    candidate = {
        "name": "shell_orbit_residue_transport",
        "involution": "J(k)=n-k",
        "projectors": {"P_plus": "(Id+J)/2", "P_minus": "(Id-J)/2"},
        "equation": "T_tilde_Sigma(x)=T_plus(P_plus x) direct_sum C_minus(P_minus x)",
        "active_readout": "R_obs(T_tilde_Sigma(x))=R_obs(T_plus(P_plus x))",
        "null_read_condition": "R_obs(C_minus(P_minus x))=0",
        "nondeletion_condition": "Recover(C_minus(P_minus x))=P_minus x",
        "interpretation": "the even face remains visible; the odd face is not deleted but transported as typed recoverable residue",
    }
    exact = [
        {"id": "seated_shell_transfer_domain", "equation": transfer["transfer_family"]["formula"], "read": "the Epoch 9 transfer acts on D_A and D_L and preserves distance duality"},
        {"id": "same_shell_visibility_default", "equation": "ordinary-sector same-shell populations remain ordinary-visible unless an executed transfer moves matter, energy, or information"},
        {"id": "residue_required_for_sector_escape", "equation": "cross-sector civilization transfer must leave residue on a seated owner face"},
        {"id": "prior_fermi_gate_identified_missing_slot", "equation": "Epoch 9 failed exactly because civilization transfer and its residue face were uninstantiated"},
    ]
    refined = [
        {"id": "old_gate_relation", "from": "Epoch 9 disproved shell invisibility", "to": "Epoch 9 exposed the precise missing physical mechanism; the V2 quotient candidate attempts to instantiate that slot"},
        {"id": "f_minus_erasure", "from": "the shell erases f_minus", "to": "a lawful PIE transport may null f_minus only at the active readout while carrying it in C_minus as recoverable residue"},
        {"id": "universal_physics_claim", "from": "all f_plus physics crosses every shell", "to": "the model candidate preserves its declared even coordinate; physical universality requires a concrete encoder/readout for each observable"},
        {"id": "technosignature_null_falsifier", "from": "extra-galactic technosignatures are structurally zero", "to": "conditional prediction: null readout follows if technology maps to P_minus and the physical shell transport realizes T_tilde_Sigma"},
    ]
    rejected = [
        {"id": "civilizations_invisible_at_any_advancement_unconditionally", "reason": "the claim suppresses the required technology-to-P_minus map and physical transport realization"},
        {"id": "thetaW_invariance_alone_implies_shell_transport", "reason": "shared output under J motivates the candidate but cannot instantiate the cosmological encoder, carrier, or readout"},
    ]
    opened = [
        {"id": "shell_to_rank_conjugacy", "candidate": candidate["equation"], "owed": ["physical domain map", "operator intertwiner", "kernel/image proof", "deletion control"]},
        {"id": "technosignature_coordinate_map", "owed": ["technology state space", "P_plus/P_minus decomposition", "observable readout"]},
        {"id": "civilization_transfer_threshold", "owed": fermi["next_pressure"]},
        {"id": "physical_residue_channel", "owed": ["carrier for C_minus(P_minus x)", "independent witness", "recovery test"]},
    ]
    audit = {
        "schema": "pie_v2_shell_fermi_quotient_audit_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "FERMI_QUOTIENT_KMODEL_CANDIDATE_OPEN_KPHYS_REALIZATION_UNSEATED",
        "frozen_prediction": {"shell_boundary": "J-quotient", "crosses": "f_plus", "active_readout_null": "f_minus", "technosignature": "f_minus", "claimed_result": "extra-galactic technosignatures structurally null"},
        "sources": {key: {"path": str(path), "sha256": sha256(path)} for key, path in SOURCES.items()},
        "seated_epoch9_transfer": transfer["transfer_family"],
        "candidate_transport": candidate,
        "K_model_vs_K_phys": {
            "K_model": {"state": "COMPILED_CANDIDATE", "body": candidate["equation"], "contains": ["J", "P_plus", "P_minus", "visible even channel", "recoverable odd residue channel"]},
            "K_phys": {"state": "UNSEATED_REALIZATION", "body": "R_phys o T_phys o E_phys", "owed": ["physical shell encoder E_phys", "executed transfer T_phys", "observer readout R_phys", "residue witness", "independent data"]},
            "separator": "formal closeness does not collapse model grammar into physical realization; the separator is the executed typed morphism plus independent witness",
        },
        "prior_gate": {
            "verdict": fermi["verdict"],
            "same_shell_visibility_default": fermi["gate_evaluation"]["same_shell_visibility_default"],
            "civilization_transfer_mechanism_seated": fermi["gate_evaluation"]["civilization_transfer_mechanism_seated"],
            "sector_transfer_residue_face_seated": fermi["gate_evaluation"]["sector_transfer_residue_face_seated"],
            "new_read": "parent failure identifying the exact K_phys realization slot, not a rejection of a later K_model candidate",
        },
        "exact": exact,
        "refined": refined,
        "rejected": rejected,
        "open": opened,
    }
    dump("geometry/shell_fermi_quotient_audit_v0_1.json", audit)
    receipt = {
        "schema": "pie_v2_shell_fermi_quotient_audit_receipt_v0_1",
        "generated_at": audit["generated_at"],
        "status": audit["status"],
        "counts": {"exact": len(exact), "refined": len(refined), "rejected": len(rejected), "open": len(opened)},
        "seated_as": "K_model transport candidate",
        "not_seated_as": "K_phys or Fermi resolution",
        "survives": ["f_plus/f_minus algebra", "non-erasing residue transport candidate", "frozen falsifier shape", "Epoch 9 missing-slot diagnosis"],
        "next_pressure": opened,
    }
    dump("runs/shell_fermi_quotient_audit_v0_1/SHELL_FERMI_QUOTIENT_AUDIT_RECEIPT_v0_1.json", receipt)
    print(json.dumps({"status": audit["status"], "counts": receipt["counts"], "K_model": audit["K_model_vs_K_phys"]["K_model"]["state"], "K_phys": audit["K_model_vs_K_phys"]["K_phys"]["state"]}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

"""Compile the executed sweep pile into a PIE v2 core descendant binding."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "core" / "geometric_generator_binding_v0_1.json"
PILE = ROOT / "runs" / "constraint_pile_factory_v0_1" / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json"
SWEEP = ROOT / "runs" / "sweep_transport_operator_v0_1" / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json"
LCDM = ROOT / "runs" / "sweep_lcdm_readout_v0_1" / "SWEEP_LCDM_READOUT_LATEST_v0_1.json"
NUMERIC = ROOT / "runs" / "sweep_numeric_residue_audit_v0_1" / "SWEEP_NUMERIC_RESIDUE_AUDIT_LATEST_v0_1.json"
OUTPUT = ROOT / "core" / "sweep_transport_operator_binding_v0_1.json"
RUN_DIR = ROOT / "runs" / "sweep_transport_core_update_v0_1"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def compile_binding() -> tuple[dict[str, Any], dict[str, Any]]:
    inputs = {"parent": PARENT, "pile": PILE, "sweep": SWEEP, "lcdm": LCDM, "numeric": NUMERIC}
    missing = [str(path) for path in inputs.values() if not path.is_file()]
    if missing:
        raise RuntimeError(f"Missing core-update inputs: {missing}")

    parent, pile, sweep, lcdm, numeric = (load(inputs[key]) for key in ("parent", "pile", "sweep", "lcdm", "numeric"))
    gates = {
        "parent_is_p_self_projection": parent.get("generator_id") == "P_self_projection",
        "pile_executed_typed_fiber": pile.get("closure") == "CONSTRAINT_PILE_EXECUTED_WITH_TYPED_FIBER",
        "single_identified_survivor": pile.get("candidate_fiber", {}).get("state") == "IDENTIFIED_SURVIVOR"
        and pile.get("candidate_fiber", {}).get("survivors") == ["S_regular_dihedral_carrier_v0_1"],
        "sweep_runtime_passed": sweep.get("realization_pass") is True,
        "lcdm_readout_passed": lcdm.get("pass") is True,
        "numeric_residue_classified": numeric.get("pass") is True,
        "sweep_perturbations_passed": all(row.get("detected") for row in sweep.get("perturbations", [])),
        "readout_perturbations_passed": all(row.get("detected") for row in lcdm.get("perturbations", [])),
        "monitor_under_change_passed": sweep.get("monitor_under_change", {}).get("law_survives_change") is True
        and lcdm.get("monitor_under_change", {}).get("pass") is True,
    }
    if not all(gates.values()):
        raise RuntimeError(f"Core-update gate failed: {gates}")

    hashes = {key: sha256(path) for key, path in inputs.items()}
    binding = {
        "schema": "pie_v2_sweep_transport_operator_binding_v0_1",
        "operator_id": "mathfrak_S_regular_dihedral_carrier",
        "symbol": "mathfrak_S",
        "status": "SEATED_TYPED_DESCENDANT",
        "parent_generator": {
            "id": "P_self_projection",
            "path": "core/geometric_generator_binding_v0_1.json",
            "sha256": hashes["parent"],
        },
        "seat": {
            "ring_parent": "Transport_nonerase",
            "role": "carrier-side motion between rendered exposures; not an additional serial ring seat",
            "return_relation": "Render_face -> Transport_nonerase[mathfrak_S] -> Return -> next Render_face",
        },
        "carrier": {
            "group": "D_inf = Z semidirect Z_2",
            "product": "(n,e)(m,h)=(n+(-1)^e m,e+h mod 2)",
            "generators": "a=(1,0), iota=(0,1); iota^2=e; iota a iota=a^-1",
            "action": "(L_g f)(h)=f(g^-1 h)",
            "recovery": "L_(g^-1) o L_g = Id",
            "exposure": "R_e(L_g f)=R_(g^-1)(f)",
        },
        "projector_separator": {
            "wobble": "Pi -> U Pi U^-1 preserves rank within Gr(k,11)",
            "complement": "C(Pi)=I-Pi maps rank 5 <-> rank 6",
            "shared_interface": "2k(11-k)=60 for k in {5,6}",
            "rule": "complement exchange is not similarity conjugation",
        },
        "domain_readout_class": {
            "seated": "[J_LambdaCDM]_~I",
            "intertwining": "J o mathfrak_S = Phi_dt^LambdaCDM o J on one forward-advance chart",
            "witness": "nonconstant pressureless top-hat continuity-Euler-Poisson readout",
            "uniqueness": "NOT_CLAIMED",
        },
        "numeric_classification": {
            "native": ["(sqrt(2))^12=64", "reciprocal face 1/64"],
            "not_intrinsic": ["carrier period 64", "60+4 addition", "10^3 scale owner", "15.625 Hz apparatus"],
        },
        "runtime_receipts": {
            "pile": {"path": "runs/constraint_pile_factory_v0_1/SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json", "sha256": hashes["pile"]},
            "sweep": {"path": "runs/sweep_transport_operator_v0_1/SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json", "sha256": hashes["sweep"]},
            "lcdm": {"path": "runs/sweep_lcdm_readout_v0_1/SWEEP_LCDM_READOUT_LATEST_v0_1.json", "sha256": hashes["lcdm"]},
            "numeric": {"path": "runs/sweep_numeric_residue_audit_v0_1/SWEEP_NUMERIC_RESIDUE_AUDIT_LATEST_v0_1.json", "sha256": hashes["numeric"]},
        },
        "closed_layer": [
            "recoverable carrier-side motion law",
            "successive non-erasing exposures",
            "projector-wobble/complement separator",
            "one non-unique LambdaCDM field-equation readout",
            "native numerical orbit versus external scale classification",
        ],
        "child_residue": [
            "owner of recurring 10^3 readout displacement",
            "experimental apparatus and provenance for the 15.625 Hz peak",
            "role of numerator 11 beyond the already seated carrier",
            "full structure formation is not established by the top-hat chart",
        ],
        "forbidden_promotions": [
            "PIE uniquely derives LambdaCDM",
            "64 is an intrinsic carrier period",
            "15.625 Hz is explained",
            "external experimental support exists without apparatus provenance",
        ],
    }
    receipt = {
        "schema": "pie_v2_sweep_transport_core_update_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "CORE_DESCENDANT_SEATED_CHILD_RESIDUE_CARRIED",
        "gates": gates,
        "binding_path": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
        "input_hashes": hashes,
        "closed_layer": binding["closed_layer"],
        "child_residue": binding["child_residue"],
    }
    return binding, receipt


def main() -> int:
    binding, receipt = compile_binding()
    write(OUTPUT, binding)
    write(RUN_DIR / "SWEEP_TRANSPORT_CORE_UPDATE_RECEIPT_v0_1.json", receipt)
    print(json.dumps({
        "status": receipt["status"],
        "binding": receipt["binding_path"],
        "gates_passed": sum(receipt["gates"].values()),
        "gates_total": len(receipt["gates"]),
        "child_residue_count": len(receipt["child_residue"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


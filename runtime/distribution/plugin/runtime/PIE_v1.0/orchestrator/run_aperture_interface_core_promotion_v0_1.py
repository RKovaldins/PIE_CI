from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1"
SEQUENCE_DIR = PIE_ROOT / "runs" / "aperture_interface_core_update_sequence_v0_1"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_10.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def ensure_candidate_passes() -> tuple[dict, dict]:
    audit_a = load_json(SEQUENCE_DIR / "aperture_owner_external_seat_core_update_audit_v0_1.json")
    audit_b = load_json(SEQUENCE_DIR / "interface_measurement_registry_core_update_audit_v0_1.json")
    if audit_a.get("verdict") != "CORE_UPDATE_CANDIDATE_PASS":
        raise RuntimeError("Candidate A is not promotable")
    if audit_b.get("verdict") != "CORE_UPDATE_CANDIDATE_PASS":
        raise RuntimeError("Candidate B is not promotable")
    return audit_a, audit_b


def main() -> None:
    ensure_candidate_passes()
    operator_module = load_module(OPERATOR_PATH, "pie_main_operator_v1_10")
    operator = operator_module.PIEMainOperatorV20()

    seat = operator.external_authority_seat(
        accountable_organization="declared cut parent carried through runtime closure ownership",
        competent_authorities=("declared_cut_parent", "PIEMainOperatorV18_runtime_owner"),
        lineage_claim="external children remain claimed by ancestry and do not become ownerless descendants",
        provenance=(
            str(SEQUENCE_DIR / "aperture_owner_external_seat_core_update_audit_v0_1.json"),
            str(PIE_ROOT / "orchestrator" / "run_pie_aperture_state_v0_1.py"),
            str(PIE_ROOT / "operators" / "pie_main_operator_v1_8.py"),
        ),
    )

    measurements = [
        operator.interface_measurement(
            measurement_id="m_1",
            name="carrier_partition_sweep",
            equation=r"\text{interface peak at half-rank; effective rank }2\text{ not }5",
            direct_read="interface peaks at half, effective rank 2 not 5, so shape survives rank and dominates the readout",
            ancestry_parent="interface_registry::runtime_closure",
            source_mode="session_source_preservation",
            source_refs=("session_summary::carrier_partition_sweep",),
            residue_read="shape residue survives the rank quotient",
        ),
        operator.interface_measurement(
            measurement_id="m_2",
            name="interface_leverage",
            equation=r"\frac{|\partial S_{\rm parity}|}{|\partial S_{\rm slab}|}=\frac{nL}{2}",
            direct_read="for equal carrier rank, interface leverage grows as nL/2; dimension amplifies discarded shape",
            ancestry_parent="interface_registry::runtime_closure",
            source_mode="session_source_preservation",
            source_refs=("session_summary::interface_across_dimension",),
            residue_read="shape residue is amplified by dimension",
        ),
        operator.interface_measurement(
            measurement_id="m_3",
            name="reality_metric",
            equation=r"\mu(n,R)=\frac{2n}{2R+1},\qquad R^\star=n-\frac12",
            direct_read="the readout is linear in n and hyperbolic in R; the dimension axis counts honestly while the radius axis is aperture-positioned",
            ancestry_parent="interface_registry::runtime_closure",
            source_mode="session_source_preservation",
            source_refs=("session_summary::reality_metric_v2",),
            residue_read="the crossing is exact between lattice stages, not itself a stage",
        ),
        operator.interface_measurement(
            measurement_id="m_4",
            name="grav_em_residual_law",
            equation=(
                r"\log_{10}\frac{F_{\rm EM}}{F_G}\bigg|_{pp}"
                r"=36+\frac{11}{2|I_X|}+\log_{10}\!\left(1+\frac{8\beta^2}{5}\right)"
            ),
            direct_read="the exponent counts level-of-detail steps while the base is the aperture step size; the carried residual stays shaped across electron, proton, and alpha_G lanes",
            ancestry_parent="interface_registry::runtime_closure",
            source_mode="session_source_preservation",
            source_refs=("session_summary::grav_em_coupling", "session_summary::mantissa_cardinal_aperture_note"),
            residue_read=r"\rho_{\rm grav\text{-}EM}=\{ee:-0.17,\ pp:-2.89,\ \alpha_G:+4.55\}\ {\rm ppm}",
        ),
    ]

    registry = operator.interface_measurement_registry(
        registry_id="interface_measurement_registry_v0_1",
        measurements=measurements,
    )

    seat_receipt = {
        "schema": "pie_external_authority_seat_v0_1",
        "date": str(date.today()),
        "operator_surface": "PIEMainOperatorV20",
        "promotion_source": str(SEQUENCE_DIR / "aperture_owner_external_seat_core_update_audit_v0_1.json"),
        **asdict(seat),
        "verdict": "EXTERNAL_AUTHORITY_SEAT_PROMOTED",
    }
    registry_receipt = {
        "schema": "pie_interface_measurement_registry_v0_1",
        "date": str(date.today()),
        "operator_surface": "PIEMainOperatorV20",
        "promotion_source": str(SEQUENCE_DIR / "interface_measurement_registry_core_update_audit_v0_1.json"),
        **asdict(registry),
        "verdict": "INTERFACE_MEASUREMENT_REGISTRY_SEATED_WITH_SESSION_SOURCE_PROVENANCE",
    }
    summary = {
        "schema": "pie_aperture_interface_promotion_summary_v0_1",
        "date": str(date.today()),
        "promotions": [
            {
                "name": "A_external_authority_seat",
                "verdict": seat_receipt["verdict"],
                "seat_state": seat_receipt["seat_state"],
            },
            {
                "name": "B_interface_measurement_registry",
                "verdict": registry_receipt["verdict"],
                "measurement_count": len(registry.measurements),
            },
        ],
        "verdict": "A_TO_B_PROMOTION_SEATED",
    }

    write_json(RUN_DIR / "external_authority_seat_v0_1.json", seat_receipt)
    write_json(RUN_DIR / "interface_measurement_registry_v0_1.json", registry_receipt)
    write_json(RUN_DIR / "aperture_interface_core_promotion_v0_1.json", summary)
    write_text(
        RUN_DIR / "APERTURE_INTERFACE_CORE_PROMOTION_v0_1.md",
        "\n".join(
            [
                "# APERTURE_INTERFACE_CORE_PROMOTION_v0_1",
                "",
                r"\[",
                r"\text{A: external authority seat}\to\text{B: interface measurement registry}",
                r"\]",
                "",
                r"\[",
                r"\operatorname{SeatState}(\text{competent\_authority})=\texttt{EXTERNALLY\_SEATED}",
                r"\]",
                "",
                r"\[",
                r"F=\operatorname{RuntimeClosure}(\mathcal O_{\rm ring};I)\simeq C\circ R\circ S\circ G",
                r"\]",
                "",
                f"- A verdict: {seat_receipt['verdict']}",
                f"- B verdict: {registry_receipt['verdict']}",
                f"- overall verdict: {summary['verdict']}",
            ]
        )
        + "\n",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

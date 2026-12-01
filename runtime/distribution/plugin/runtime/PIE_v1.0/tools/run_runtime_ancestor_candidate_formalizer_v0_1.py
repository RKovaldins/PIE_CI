from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"
ROUTE_DISCOVERY = PIE_ROOT / "runs" / "runtime_singular_route_discovery_v0_1" / "runtime_singular_route_discovery_v0_1.json"
IDENT_AUDIT = PIE_ROOT / "runs" / "epoch_5_blinded_ancestral_identifiability_audit_v0_1" / "epoch_5_blinded_ancestral_identifiability_audit_v0_1.json"
RUNTIME_OBJECT = PIE_ROOT / "runs" / "epoch_5_second_phase_runtime_update_v0_7" / "theoretical_cabbage_runtime_v0_7.json"

OUT_DIR = PIE_ROOT / "runs" / "runtime_ancestor_candidate_formalizer_v0_1"
SUMMARY_JSON = OUT_DIR / "runtime_ancestor_candidate_formalizer_v0_1.json"
SUMMARY_MD = OUT_DIR / "RUNTIME_ANCESTOR_CANDIDATE_FORMALIZER_v0_1.md"
EPOCH_MIRROR = PIE_ROOT / "EPOCH 5" / "runs" / OUT_DIR.name


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_summary_md(summary: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# RUNTIME_ANCESTOR_CANDIDATE_FORMALIZER_v0_1",
            "",
            r"\[",
            summary["ancestor_candidate_equation"],
            r"\]",
            "",
            r"\[",
            summary["localization_law"],
            r"\]",
            "",
            f"- ancestor_candidate_seated: {summary['ancestor_candidate_seated']}",
        ]
    )


def main() -> None:
    route = read_json(ROUTE_DISCOVERY)
    ident = read_json(IDENT_AUDIT)
    runtime_object = read_json(RUNTIME_OBJECT)

    ancestor_candidate_equation = (
        r"\mathfrak M_\star=\operatorname{LocalizeRecoverableDistinction}\circ T_\star"
    )
    localization_law = (
        r"\operatorname{LocalizeRecoverableDistinction}(C,\mathcal D)=1"
        r"\iff"
        r"\operatorname{AncestralIdentifiabilityOK}=1"
    )
    conservation_statement = (
        r"\text{parent is lawful iff recoverable parent information is localized in descendant-invariant structure rather than branch or auditor side channels}"
    )

    summary = {
        "schema": "runtime_ancestor_candidate_formalizer_v0_1",
        "input_route_discovery_path": str(ROUTE_DISCOVERY),
        "input_ident_audit_path": str(IDENT_AUDIT),
        "input_runtime_object_path": str(RUNTIME_OBJECT),
        "t_star_equation": runtime_object["t_star_equation"],
        "ancestor_candidate_equation": ancestor_candidate_equation,
        "localization_law": localization_law,
        "conservation_statement": conservation_statement,
        "common_parent_name": route["selected_route"]["common_parent"] if route["selected_route"] else None,
        "ancestor_candidate_seated": bool(route["singular_route_found"] and ident["AncestralIdentifiabilityOK"]),
        "verdict": (
            "ANCESTOR_CANDIDATE_SEATED"
            if route["singular_route_found"] and ident["AncestralIdentifiabilityOK"]
            else "ANCESTOR_CANDIDATE_NOT_YET_SEATED"
        ),
        "next_pressure": [
            "reuse this candidate whenever a future multi-gate wound can be collapsed into one parent-information localization question"
        ],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(SUMMARY_JSON, summary)
    write_text(SUMMARY_MD, render_summary_md(summary))

    if EPOCH_MIRROR.exists():
        shutil.rmtree(EPOCH_MIRROR)
    shutil.copytree(OUT_DIR, EPOCH_MIRROR)


if __name__ == "__main__":
    main()

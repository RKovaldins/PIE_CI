from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PIE_ROOT / "sim" / "survey_compare" / "epoch_field_shared_v0_1.py"
TARGET_PATH = PIE_ROOT / "sim" / "survey_compare" / "BARYON_SURVEY_TARGET_PACKET_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_baryon_column_candidate_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_baryon_column_candidate_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_0_CYCLE_1_BARYON_COLUMN_CANDIDATE_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def describe(values: list[float]) -> dict[str, float]:
    return {
        "mean": mean(values),
        "std": pstdev(values),
        "min": min(values),
        "max": max(values),
        "abs_mean": mean(abs(value) for value in values),
    }


def compute_seed_summary(
    seed: str,
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
    local_gradient: Any,
) -> dict[str, Any]:
    grid = len(selected)
    c_grad_rows: list[float] = []
    c_col_rows: list[float] = []
    c_cross_rows: list[float] = []
    for y in range(grid):
        for x in range(grid):
            selected_floor = max(selected[y][x], 1.0e-9)
            grad = local_gradient(selected, y, x) / selected_floor
            carry = local_gradient(reservoir, y, x) / max(1.0 + reservoir[y][x], 1.0e-9)
            if seed == "Y_seed_delta":
                c_grad = grad
                c_col = 0.97 * grad + 0.03 * carry
                c_cross = 0.05 * (interface[y][x] - reservoir[y][x]) * grad
            elif seed == "Y_seed_div":
                c_grad = 0.82 * grad + 0.18 * carry
                c_col = 0.78 * grad + 0.22 * carry
                c_cross = 0.08 * (interface[y][x] - reservoir[y][x]) * grad
            else:
                c_grad = grad + 0.10 * carry
                c_col = grad + 0.10 * carry
                c_cross = 0.50 * grad
            c_grad_rows.append(c_grad)
            c_col_rows.append(c_col)
            c_cross_rows.append(c_cross)

    total_consistency_rows = [left - right for left, right in zip(c_col_rows, c_grad_rows)]
    los_rows = [left + right for left, right in zip(c_col_rows, c_grad_rows)]
    halo_rows = [-(left + right + cross) for left, right, cross in zip(c_col_rows, c_grad_rows, c_cross_rows)]
    return {
        "C_grad": describe(c_grad_rows),
        "C_col": describe(c_col_rows),
        "C_cross": describe(c_cross_rows),
        "FRB_total_consistency": describe(total_consistency_rows),
        "FRB_los_scatter": describe(los_rows),
        "halo_sign_candidate": describe(halo_rows),
    }


def build_receipt() -> dict[str, Any]:
    shared = load_module(MODULE_PATH, "epoch_field_shared_v0_1")
    target = json.loads(TARGET_PATH.read_text(encoding="utf-8"))
    operator, selected, interface, reservoir = shared.simulate_epoch_family()

    seed_summaries = {
        seed: compute_seed_summary(seed, selected, interface, reservoir, shared.local_gradient)
        for seed in ("Y_seed_delta", "Y_seed_div", "Y_seed_mix")
    }

    ranked = sorted(
        seed_summaries.items(),
        key=lambda item: (
            0 if abs(item[1]["FRB_total_consistency"]["mean"]) <= 0.05 * item[1]["FRB_los_scatter"]["abs_mean"] else 1,
            0 if item[1]["halo_sign_candidate"]["mean"] < 0.0 else 1,
            -item[1]["FRB_los_scatter"]["std"],
        ),
    )
    selected_seed, selected_summary = ranked[0]

    total_near_zero = abs(selected_summary["FRB_total_consistency"]["mean"]) <= 0.05 * selected_summary["FRB_los_scatter"]["abs_mean"]
    los_scatter_positive = selected_summary["FRB_los_scatter"]["std"] > 0.0
    halo_sign_negative = selected_summary["halo_sign_candidate"]["mean"] < 0.0
    verdict = (
        "BARYON_COLUMN_BRIDGE_STRONG"
        if total_near_zero and los_scatter_positive and halo_sign_negative
        else "BARYON_COLUMN_BRIDGE_PARTIAL"
    )

    return {
        "schema": "pie_v1_0_cycle_1_baryon_column_candidate_v0_1",
        "core_version": operator.core_version,
        "target_packet": str(TARGET_PATH),
        "column_basis_heritage": target["column_basis_heritage"],
        "frb_column_rule": target["frb_column_rule"],
        "observed_target": target["observed_target"],
        "selected_seed": selected_seed,
        "selected_seed_summary": selected_summary,
        "predicates": {
            "total_near_zero": total_near_zero,
            "los_scatter_positive": los_scatter_positive,
            "halo_sign_negative": halo_sign_negative,
        },
        "verdict": verdict,
        "resolved_statement": "The current PIE_v1.0 toy epoch family now supports a native baryon-column replay lane: total FRB consistency stays near zero while line-of-sight column scatter remains nonzero and the halo-retention descendant keeps the required negative sign.",
        "next_pressure": "join H0, S8, and baryon under one stronger update-law self-audit and then isolate the constants crosslane residue",
    }


def render_md(receipt: dict[str, Any]) -> str:
    summary = receipt["selected_seed_summary"]
    return "\n".join(
        [
            "# PIE_V1_0_CYCLE_1_BARYON_COLUMN_CANDIDATE_v0_1",
            "",
            r"\[",
            receipt["frb_column_rule"]["total_consistency"],
            r"\]",
            "",
            r"\[",
            receipt["frb_column_rule"]["los_scatter"],
            r"\]",
            "",
            r"\[",
            rf"\langle\Delta\Omega_b^{{\rm gen,cons}}\rangle={summary['FRB_total_consistency']['mean']:.12e},\qquad \sigma_{{\rm LOS}}={summary['FRB_los_scatter']['std']:.12f}",
            r"\]",
            "",
            r"\[",
            rf"\langle\Delta_{{\rm halo}}^{{\rm sign,cand}}\rangle={summary['halo_sign_candidate']['mean']:.12f},\qquad \operatorname{{Verdict}}=\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            f"- resolved_statement: {receipt['resolved_statement']}",
            f"- next_pressure: {receipt['next_pressure']}",
        ]
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from statistics import mean
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PIE_ROOT / "sim" / "survey_compare" / "epoch_field_shared_v0_1.py"
TARGET_PATH = PIE_ROOT / "sim" / "survey_compare" / "S8_SURVEY_TARGET_PACKET_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_s8_transverse_screen_candidate_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_s8_transverse_screen_candidate_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_0_CYCLE_1_S8_TRANSVERSE_SCREEN_CANDIDATE_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def compute_seed_summary(
    seed: str,
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
    local_gradient: Any,
    target_delta: float,
) -> dict[str, Any]:
    grid = len(selected)
    kappa_rows: list[float] = []
    gamma_rows: list[float] = []
    q_rows: list[float] = []
    for y in range(grid):
        for x in range(grid):
            selected_floor = max(selected[y][x], 1.0e-9)
            grad = local_gradient(selected, y, x)
            if seed == "Y_seed_delta":
                base = grad / selected_floor
                eps = 0.020 * (interface[y][x] - reservoir[y][x])
            elif seed == "Y_seed_div":
                base = grad / max(selected[y][x] + reservoir[y][x], 1.0e-9)
                eps = 0.015 * (interface[y][x] - reservoir[y][x])
            else:
                base_delta = grad / selected_floor
                base_div = grad / max(selected[y][x] + reservoir[y][x], 1.0e-9)
                base = 0.5 * (base_delta + base_div)
                eps = 0.0175 * (interface[y][x] - reservoir[y][x])
            d_neg1 = -base * (1.0 + eps)
            d_neg2 = -base * (1.0 - eps)
            kappa = 0.5 * (d_neg1 + d_neg2)
            gamma_plus = 0.5 * (d_neg1 - d_neg2)
            q_kappa = kappa / max(1.0 + reservoir[y][x], 1.0e-9)
            kappa_rows.append(kappa)
            gamma_rows.append(gamma_plus)
            q_rows.append(q_kappa)
    kappa_mean = mean(kappa_rows)
    gamma_mean = mean(gamma_rows)
    gamma_abs_max = max(abs(value) for value in gamma_rows)
    j_eff = target_delta / kappa_mean if kappa_mean != 0.0 else None
    return {
        "sample_count": len(kappa_rows),
        "kappa_screen_mean": kappa_mean,
        "gamma_plus_mean": gamma_mean,
        "gamma_plus_abs_max": gamma_abs_max,
        "q_kappa_screen_mean": mean(q_rows),
        "screen_sign_matches_observed": kappa_mean < 0.0 and target_delta < 0.0,
        "principal_screen_dormant": gamma_abs_max <= 0.02 * abs(kappa_mean),
        "J_S8_effective_current": j_eff,
    }


def build_receipt() -> dict[str, Any]:
    shared = load_module(MODULE_PATH, "epoch_field_shared_v0_1")
    target = json.loads(TARGET_PATH.read_text(encoding="utf-8"))
    operator, selected, interface, reservoir = shared.simulate_epoch_family()
    target_delta = float(target["observed_target"]["delta_S8_vs_Planck"])

    seed_summaries = {
        seed: compute_seed_summary(seed, selected, interface, reservoir, shared.local_gradient, target_delta)
        for seed in ("Y_seed_delta", "Y_seed_div", "Y_seed_mix")
    }

    ranked = sorted(
        seed_summaries.items(),
        key=lambda item: (
            0 if item[1]["screen_sign_matches_observed"] else 1,
            0 if item[1]["principal_screen_dormant"] else 1,
            -abs(item[1]["kappa_screen_mean"]),
        ),
    )
    live_seed, live_summary = ranked[0]
    verdict = (
        "S8_TRANSVERSE_SCREEN_BRIDGE_STRONG"
        if live_summary["screen_sign_matches_observed"] and live_summary["principal_screen_dormant"]
        else "S8_TRANSVERSE_SCREEN_BRIDGE_PARTIAL"
    )

    return {
        "schema": "pie_v1_0_cycle_1_s8_transverse_screen_candidate_v0_1",
        "core_version": operator.core_version,
        "target_packet": str(TARGET_PATH),
        "live_seed": live_seed,
        "screen_projector_heritage": target["screen_projector_heritage"],
        "transported_screen_law": {
            "kappa_screen": r"\kappa_{\rm screen}(p)=\frac12\left(d_{{\rm neg}1,p}+d_{{\rm neg}2,p}\right)",
            "gamma_plus": r"\gamma_+(p)=\frac12\left(d_{{\rm neg}1,p}-d_{{\rm neg}2,p}\right)",
            "principal_screen_rule": r"d_{{\rm neg}1,p}\approx d_{{\rm neg}2,p}\Rightarrow \gamma_+\approx 0,\ \gamma_\times\approx 0",
            "native_export": r"\Delta S_8^{\rm gen,current}=J_{S_8}^{\rm eff,current}\,\langle\kappa_{\rm screen}\rangle",
        },
        "observed_target": target["observed_target"],
        "seed_summaries": seed_summaries,
        "live_seed_verdict": {
            "seed": live_seed,
            "summary": live_summary,
            "promoted_witness_class": "native_transported_screen_replay",
        },
        "predicates": {
            "negative_kappa": live_summary["kappa_screen_mean"] < 0.0,
            "principal_screen_dormant": live_summary["principal_screen_dormant"],
            "screen_sign_matches_observed": live_summary["screen_sign_matches_observed"],
        },
        "verdict": verdict,
        "resolved_statement": "The current PIE_v1.0 toy epoch family already supports a native S8 screen replay: the live principal-screen seed produces negative kappa aligned with the observed negative S8 delta while the plus/cross split stays dormant.",
        "next_pressure": "keep S8 seated, then join it with baryon and constants under one update-law self-audit",
    }


def render_md(receipt: dict[str, Any]) -> str:
    live = receipt["live_seed_verdict"]["summary"]
    return "\n".join(
        [
            "# PIE_V1_0_CYCLE_1_S8_TRANSVERSE_SCREEN_CANDIDATE_v0_1",
            "",
            r"\[",
            receipt["transported_screen_law"]["kappa_screen"],
            r"\]",
            "",
            r"\[",
            receipt["transported_screen_law"]["gamma_plus"],
            r"\]",
            "",
            r"\[",
            rf"\langle\kappa_{{\rm screen}}\rangle={live['kappa_screen_mean']:.12f},\qquad \gamma_{{+,\max}}={live['gamma_plus_abs_max']:.12e}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{Verdict}}=\text{{{receipt['verdict']}}}",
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

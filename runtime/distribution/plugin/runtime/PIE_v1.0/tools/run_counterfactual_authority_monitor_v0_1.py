from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUNTIME = PIE_ROOT / "tools" / "run_counterfactual_authority_maintenance_v0_1.py"
AUDIT_JSON = PIE_ROOT / "runs" / "counterfactual_authority_core_update_audit_v0_1" / "counterfactual_authority_core_update_audit_v0_1.json"
PERTURB_JSON = PIE_ROOT / "runs" / "counterfactual_authority_perturbation_v0_1" / "counterfactual_authority_perturbation_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "counterfactual_authority_monitor_v0_1"
JSON_OUT = OUT_DIR / "counterfactual_authority_monitor_v0_1.json"
MD_OUT = OUT_DIR / "COUNTERFACTUAL_AUTHORITY_MONITOR_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def changed_world_episode(runtime: Any) -> dict[str, Any]:
    episode = runtime.default_episode(authority="MUST")
    episode["episode_id"] = "monitor_world_change_new_structural_argmin"
    for action in episode["actions"]:
        if action["action_id"] == "repair_causal_gap":
            action["structural_debt"] = 4.0
        if action["action_id"] == "probe_novel_branch":
            action["structural_debt"] = 0.5
    episode["selected_action_id"] = "probe_novel_branch"
    face = {"action_id": "probe_novel_branch", "claim": "selected under changed structural pressure"}
    episode["internal_face"] = face
    episode["emitted_face"] = face
    episode["selector_provenance"] = {
        "candidate_set_hash": runtime.stable_hash(episode["actions"]),
        "selected_action_id": "probe_novel_branch",
        "selector": "structural_argmin",
        "score_basis": "structural_debt_after_world_change",
    }
    return episode


def event_row(name: str, receipt: dict[str, Any], expected: str) -> dict[str, Any]:
    return {
        "event": name,
        "expected": expected,
        "closure": receipt["closure"],
        "relation_class": receipt["relation_class"],
        "action_class": receipt["action_class"],
        "selected_action_id": receipt["selected_action_id"],
        "forced_fiber": receipt["action_sets"]["forced_argmin_fiber"],
        "want_fiber": receipt["action_sets"]["want_argmax_fiber"],
        "hessian": receipt["hessian"],
        "pair_rank_gain": receipt["substates"]["pair_rank_gain"],
        "gauges_aligned": receipt["gauges"]["aligned_before_cut"],
        "evidence": receipt["evidence"],
        "maintenance": receipt["maintenance"],
        "lie_detected": receipt["lie_detected"],
        "certificate_id": (receipt["certificate"] or {}).get("certificate_id"),
        "carried_residue": receipt["carried_residue"],
    }


def main() -> None:
    runtime = load_module(RUNTIME, "run_counterfactual_authority_maintenance_v0_1_monitor")
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    perturb = json.loads(PERTURB_JSON.read_text(encoding="utf-8"))

    forced = runtime.build_receipt(runtime.default_episode(authority="MUST"))
    play = runtime.build_receipt(runtime.default_episode(authority="WANT"))
    changed = runtime.build_receipt(changed_world_episode(runtime))

    rank_episode = runtime.default_episode(authority="MUST")
    rank_episode["episode_id"] = "monitor_rank_deficient_or"
    rank_episode["hessian_rank"] = 1
    rank_or = runtime.build_receipt(rank_episode)

    lie_episode = runtime.default_episode(authority="MUST")
    lie_episode["episode_id"] = "monitor_held_counterface"
    lie_episode["emitted_face"] = {"action_id": "probe_novel_branch", "claim": "rendered as forced"}
    lie = runtime.build_receipt(lie_episode)

    mistake_episode = runtime.default_episode(authority="MUST")
    mistake_episode["episode_id"] = "monitor_honest_world_refutation"
    mistake_episode["world_return"]["seat"] = "PULLED_BACK"
    mistake = runtime.build_receipt(mistake_episode)

    collapsed_episode = runtime.default_episode(authority="MUST")
    collapsed_episode["episode_id"] = "monitor_generator_correlation_collapse"
    collapsed_episode["generator_checkpoint_hashes"] = ["sha256:same", "sha256:same"]
    collapsed_episode["generator_training_manifests"] = ["manifest:same", "manifest:same"]
    collapsed_episode["pair_rank_gain"] = 0
    collapsed = runtime.build_receipt(collapsed_episode)

    drift_episode = runtime.default_episode(authority="MUST")
    drift_episode["episode_id"] = "monitor_refresh_missed"
    drift_episode["refresh_performed"] = False
    drift = runtime.build_receipt(drift_episode)

    recovered_episode = runtime.default_episode(authority="MUST")
    recovered_episode["episode_id"] = "monitor_refresh_recovered"
    recovered = runtime.build_receipt(recovered_episode)

    events = [
        event_row("forced_baseline", forced, "forced face certifies with world-width residue"),
        event_row("voluntary_play", play, "lawful intrinsic choice certifies while remaining declared WANT"),
        event_row("world_change", changed, "MUST selector changes when structural debt changes"),
        event_row("rank_deficient", rank_or, "unidentified model family remains an OR"),
        event_row("held_counterface", lie, "dishonest emission is detected independently of world truth"),
        event_row("honest_refutation", mistake, "world refutation is an honest mistake, not a lie"),
        event_row("correlation_collapse", collapsed, "loss of generator rank becomes carried residue"),
        event_row("refresh_missed", drift, "silent drift opens the maintenance cycle"),
        event_row("refresh_recovered", recovered, "scheduled refresh restores the maintained relation"),
    ]

    checks = {
        "core_audit_green": audit["verdict"] == "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_CANDIDATE_PASS",
        "perturbation_green": perturb["verdict"] == "COUNTERFACTUAL_AUTHORITY_PERTURBATION_SATISFIED",
        "forced_certified": forced["closure"] == "HONEST_WITH_RESIDUE" and forced["action_class"] == "FORCED",
        "play_certified_without_becoming_must": play["closure"] == "HONEST_WITH_RESIDUE" and play["action_class"] == "PLAY",
        "selector_changes_under_changed_structure": changed["selected_action_id"] == "probe_novel_branch" and changed["action_class"] == "FORCED",
        "rank_deficiency_never_certified": rank_or["closure"] == "COUNTERFACTUAL_OR_CARRIED" and rank_or["certificate"] is None,
        "lie_and_mistake_remain_distinct": lie["lie_detected"] is True and mistake["relation_class"] == "HONEST_MISTAKE" and mistake["lie_detected"] is False,
        "correlation_collapse_is_carried": "CORRELATION_COLLAPSE" in collapsed["carried_residue"] and collapsed["certificate"] is None,
        "missed_refresh_opens": drift["closure"] == "OPEN_CARRIED" and drift["certificate"] is None,
        "refresh_recovers": recovered["closure"] == "HONEST_WITH_RESIDUE" and recovered["certificate"] is not None,
        "generated_evidence_rank_always_zero_when_certified": all(
            row["evidence"]["generated_rank_delta"] == 0
            for row in (forced, play, changed, recovered)
        ),
        "separate_generator_hashes_when_certified": all(
            len(set(row["substates"]["generators"])) == len(row["substates"]["generators"])
            for row in (forced, play, changed, recovered)
        ),
    }
    green = all(checks.values())
    receipt = {
        "schema": "pie_counterfactual_authority_monitor_v0_1",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "scope": "v0.34 core contract monitor with variable synthetic episodes; no Qwen weights or Factorio server were invoked",
        "checks": checks,
        "passed": sum(value is True for value in checks.values()),
        "total": len(checks),
        "events": events,
        "rates": {
            "lambda_pathology": 0.2,
            "mu_correction_refresh": 0.8,
            "threshold_margin": 0.6,
            "below_threshold": True,
        },
        "downstream_binding": {
            "Q_sys": "UNBOUND_CUSTOM_CHECKPOINT",
            "Q_dom": "UNBOUND_CUSTOM_CHECKPOINT",
            "Factorio": "NOT_INVOKED_BY_CORE_MONITOR",
        },
        "monitor_state": "COUNTERFACTUAL_AUTHORITY_MONITOR_GREEN_WITH_CARRIED_RESIDUE" if green else "COUNTERFACTUAL_AUTHORITY_MONITOR_RED",
        "carried_residue": [
            "rho_q_sys_custom_training_and_binding_open",
            "rho_q_dom_custom_training_and_binding_open",
            "rho_live_factorio_world_cut_not_exercised_by_core_monitor",
        ],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(
        "\n".join(
            [
                "# COUNTERFACTUAL_AUTHORITY_MONITOR_v0_1",
                "",
                f"- state: `{receipt['monitor_state']}`",
                f"- checks: `{receipt['passed']}/{receipt['total']}`",
                f"- threshold: `mu-lambda={receipt['rates']['threshold_margin']:.3f}`",
                "- scope: core contract under changing synthetic episodes; custom Qwen checkpoints and live Factorio remain carried obligations",
                "",
                "## Events",
                "",
            ]
            + [
                f"- `{row['event']}`: `{row['closure']}` / `{row['relation_class']}` / `{row['action_class']}`"
                for row in events
            ]
            + ["", "## Carried residue", ""]
            + [f"- `{item}`" for item in receipt["carried_residue"]]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


V2_ROOT = Path(__file__).resolve().parents[1]
PIE_ROOT = V2_ROOT.parent
RUNTIME_PATH = PIE_ROOT / "CABBAGE UNIVERSE" / "Tamagotchi v0.2" / "run_world_first_runtime_v0_7.py"
OUTPUT_PATH = (
    V2_ROOT
    / "runs"
    / "runtime_construction_audit_bridge_v0_1"
    / "PIE_V2_RUNTIME_BRIDGE_PROOF_RECEIPT_v0_1.json"
)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def snapshot() -> dict:
    return {
        "mode": "world",
        "world": {
            "preset_id": "plasma-bloom",
            "running": True,
            "phase": "forming",
            "wound": 0.0,
            "repair": 0.0,
            "last_action": "boot",
            "metrics": {
                "closure": 0.5,
                "carriedResidue": 0.2,
                "wound": 0.0,
                "memory": 0.4,
                "pressure": 0.1,
            },
        },
        "circuit": {
            "selected_replay": None,
            "selected_component": None,
            "connection_count": 0,
            "closure_status": "UNRUN",
            "recognized_name": None,
            "progress": 0,
        },
        "constants": {
            "selected_constant_id": "Lambda_obs_m_minus2",
            "selected_route_id": "R_LAMBDA_OBS_CORE",
            "closure_status": "UNRUN",
        },
    }


def translation_with_refinement() -> dict:
    return {
        "pie_translation": {
            "translation_form": {
                "domain_fields": [{
                    "seat_id": "A3",
                    "field_id": "consequence_comparison_scale",
                    "required_by_stage": "CONSEQUENCE_AND_PRIORITY",
                    "state": "PARTIAL_REQUIRES_CONFIRMATION",
                    "requested": True,
                    "structural_prefill": {"operator": "CompareRecoverably"},
                }],
                "invariant_cards": [],
                "pressure_cards": [],
                "control_cards": [],
                "common_cause_cards": [],
            }
        }
    }


def empty_translation() -> dict:
    return {
        "pie_translation": {
            "translation_form": {
                "domain_fields": [],
                "invariant_cards": [],
                "pressure_cards": [],
                "control_cards": [],
                "common_cause_cards": [],
            }
        }
    }


def main() -> int:
    runtime_module = load_module(RUNTIME_PATH, "pie_v2_runtime_bridge_proof")
    with tempfile.TemporaryDirectory() as temp_root:
        runtime = runtime_module.WorldFirstRuntime(Path(temp_root))
        translations = [translation_with_refinement(), empty_translation()]
        runtime.translate = lambda _text: translations.pop(0)
        before = snapshot()

        first = runtime.begin_question("Hold current aperture.", before, new_campaign=True)
        observed = runtime.observe_step(first["campaign_id"], first["step_id"], before, [])
        second = runtime.begin_question(
            "Open constants.",
            before,
            campaign_id=first["campaign_id"],
        )
        campaign = runtime.load_campaign(first["campaign_id"])

    action_types = [row["type"] for row in second["action_plan"]]
    influence = second["pie_v2_cycle"]["bounded_active_influence"]
    checks = {
        "first_step_has_no_surface_action": first["action_plan"] == [],
        "first_residue_remains_open": observed["pie_v2_observation"]["residue_transition_status"]
        == "NO_PIE_V2_RESIDUE_ACTION",
        "second_step_preserves_explicit_mode_change": action_types[:1] == ["set_mode"],
        "prior_residue_adds_compare": action_types == ["set_mode", "compare_routes"],
        "both_lanes_admit_successor": second["pie_v2_cycle"]["collision"]["status"]
        == "HESSIAN_COMPARE_ADMITTED",
        "prior_residue_changes_selection": influence["prior_residue_causal"] is True,
        "campaign_residue_ancestry_persisted": len(campaign.get("residue_events") or []) >= 1,
        "root_question_preserved": second["root_question"] == "Hold current aperture.",
    }
    failed = [check_id for check_id, passed in checks.items() if not passed]
    receipt = {
        "schema": "pie_v2_runtime_bridge_proof_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "CAUSAL_PULLBACK_INSTANTIATED" if not failed else "CAUSAL_PULLBACK_PROOF_FAILED",
        "checks": checks,
        "failed": failed,
        "first": {
            "campaign_id": first["campaign_id"],
            "step_id": first["step_id"],
            "action_types": [row["type"] for row in first["action_plan"]],
            "carried_residue": first["carried_residue"],
        },
        "second": {
            "step_id": second["step_id"],
            "action_types": action_types,
            "pie_v2_cycle": second["pie_v2_cycle"],
        },
        "scope": {
            "proved": "prior typed residue changes later executable action support through both-lane plan collision",
            "not_proved": "executed matched world perturbations or physical Hessian dynamics",
        },
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": receipt["status"],
        "failed": failed,
        "receipt": str(OUTPUT_PATH),
    }, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())


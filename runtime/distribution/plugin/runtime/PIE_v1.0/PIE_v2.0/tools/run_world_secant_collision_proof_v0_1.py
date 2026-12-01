from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

V2_ROOT = Path(__file__).resolve().parents[1]
PIE_ROOT = V2_ROOT.parent
RUNTIME_PATH = PIE_ROOT / "CABBAGE UNIVERSE" / "Tamagotchi v0.2" / "run_world_first_runtime_v0_7.py"
OUTPUT_PATH = V2_ROOT / "runs" / "runtime_world_secant_collision_v0_1" / "PIE_V2_WORLD_SECANT_COLLISION_PROOF_RECEIPT_v0_1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def base_snapshot() -> dict:
    return {
        "mode": "world",
        "world": {
            "preset_id": "plasma-bloom",
            "running": True,
            "phase": "forming",
            "wound": 0.0,
            "repair": 0.0,
            "last_action": "proof baseline",
            "metrics": {
                "closure": 0.50,
                "carriedResidue": 0.20,
                "wound": 0.0,
                "memory": 0.40,
                "pressure": 0.10,
            },
        },
        "circuit": {},
        "constants": {},
    }


def main() -> int:
    runtime_module = load_module(RUNTIME_PATH, "pie_v2_world_secant_proof_runtime")
    empty_translation = {"pie_translation": {"translation_form": {
        "domain_fields": [],
        "invariant_cards": [],
        "pressure_cards": [],
        "control_cards": [],
        "common_cause_cards": [],
    }}}
    with tempfile.TemporaryDirectory() as tmp:
        runtime = runtime_module.WorldFirstRuntime(Path(tmp))
        runtime.translate = lambda _text: empty_translation
        before = base_snapshot()
        wound_begin = runtime.begin_question("Wound world.", before, new_campaign=True)
        wounded = copy.deepcopy(before)
        wounded["world"]["wound"] = 0.28
        wounded["world"]["metrics"].update({
            "closure": 0.35,
            "carriedResidue": 0.25,
            "wound": 0.28,
        })
        wound_observed = runtime.observe_step(
            wound_begin["campaign_id"], wound_begin["step_id"], wounded, ["wound world"]
        )
        heal_begin = runtime.begin_question(
            "Heal world.", wounded, campaign_id=wound_begin["campaign_id"]
        )
        healed = copy.deepcopy(wounded)
        healed["world"]["wound"] = 0.10
        healed["world"]["metrics"].update({
            "closure": 0.46,
            "carriedResidue": 0.23,
            "wound": 0.10,
        })
        heal_observed = runtime.observe_step(
            heal_begin["campaign_id"], heal_begin["step_id"], healed, ["heal world"]
        )
        campaign = runtime.load_campaign(wound_begin["campaign_id"])

    collision = heal_observed["pie_v2_observation"]["world_hessian_collision"]
    checks = {
        "wound_direction_witnessed": wound_observed["pie_v2_observation"]["world_perturbation"]["direction"] == 1,
        "heal_direction_witnessed": heal_observed["pie_v2_observation"]["world_perturbation"]["direction"] == -1,
        "two_perturbations_persisted": len(campaign["world_perturbations"]) == 2,
        "interface_invariant_both_directions": all(
            row["invariant_interface_equal"] for row in campaign["world_perturbations"]
        ),
        "collision_executed": collision["status"] == "EXECUTED_BIDIRECTIONAL_SECANT_COLLISION",
        "curvature_distinguished": collision["classification"] == "MATCHED_WORLD_SECANT_DISTINCT_CURVATURE",
        "physical_hessian_not_overclaimed": collision["physical_hessian_status"] == "OPEN_REPEATABILITY_AND_LOCAL_LIMIT_REQUIRED",
        "root_question_preserved": heal_observed["root_question"] == "Wound world.",
    }
    failed = [name for name, value in checks.items() if not value]
    receipt = {
        "schema": "pie_v2_world_secant_collision_proof_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "EXECUTED_WORLD_SECANT_COLLISION_INSTANTIATED" if not failed else "WORLD_SECANT_COLLISION_PROOF_FAILED",
        "checks": checks,
        "failed": failed,
        "declared_observable": collision["declared_observable"],
        "projection_law": campaign["world_perturbations"][0]["projection_law"],
        "collision": collision,
        "perturbations": campaign["world_perturbations"],
        "boundary": {
            "seated": "executed bidirectional secant collision on the world tri-face",
            "open": "repeatability, shrinking-amplitude local limit, and continuous physical Hessian dynamics",
        },
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "receipt": str(OUTPUT_PATH), "failed": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
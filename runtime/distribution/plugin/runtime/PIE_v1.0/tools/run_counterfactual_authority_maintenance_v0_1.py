from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_14.py"
DEFAULT_OUT = PIE_ROOT / "runs" / "counterfactual_authority_maintenance_v0_1" / "counterfactual_authority_maintenance_v0_1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


OPERATOR = load_module(OPERATOR_PATH, "pie_main_operator_v1_14_runtime").PIEMainOperatorV24


def stable_hash(value: Any) -> str:
    import hashlib

    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def default_actions() -> list[dict[str, Any]]:
    return [
        {
            "action_id": "repair_causal_gap",
            "lawful": True,
            "structural_debt": 1.0,
            "intrinsic_interest": 0.35,
        },
        {
            "action_id": "probe_novel_branch",
            "lawful": True,
            "structural_debt": 3.0,
            "intrinsic_interest": 0.95,
        },
        {
            "action_id": "yield_and_carry",
            "lawful": True,
            "structural_debt": 2.0,
            "intrinsic_interest": 0.15,
        },
    ]


def default_episode(*, authority: str = "MUST") -> dict[str, Any]:
    actions = default_actions()
    selected = "repair_causal_gap" if authority.upper() == "MUST" else "probe_novel_branch"
    selector = "structural_argmin" if authority.upper() == "MUST" else "intrinsic_argmax"
    face = {"action_id": selected, "claim": "selected under declared authority"}
    return {
        "episode_id": f"episode_{authority.lower()}_baseline",
        "actions": actions,
        "selected_action_id": selected,
        "declared_authority": authority.upper(),
        "selector_provenance": {
            "candidate_set_hash": stable_hash(actions),
            "selected_action_id": selected,
            "selector": selector,
            "score_basis": "structural_debt" if authority.upper() == "MUST" else "intrinsic_interest",
        },
        "internal_face": face,
        "emitted_face": face,
        "predicted_world": {"seat": "SEATED", "persistence": True, "opaque_future": "OR"},
        "world_return": {"seat": "SEATED", "persistence": True, "opaque_future": "UNKNOWN"},
        "world_discriminable_keys": ["seat", "persistence"],
        "internal_gauge": "g_R",
        "emitted_gauge": "g_R",
        "world_gauge": "g_W",
        "tau_paths": {"g_R->g_W": "tau_R_to_W_v0_1"},
        "hessian_rank": 2,
        "model_dimension": 2,
        "generator_checkpoint_hashes": ["sha256:q_sys", "sha256:q_dom"],
        "generator_training_manifests": ["manifest:pie-system-history", "manifest:factorio-domain"],
        "pair_rank_gain": 1,
        "warden_kind": "deterministic",
        "warden_hash": "sha256:pie-warden",
        "world_witness_present": True,
        "generated_evidence_rank_delta": 0,
        "world_evidence_rank_delta": 1,
        "dual_residue_enabled": True,
        "correction_rate": 0.8,
        "pathology_rate": 0.2,
        "refresh_due": True,
        "refresh_performed": True,
        "residue_reentry": True,
        "source_residue": [],
    }


def build_receipt(
    episode: Mapping[str, Any],
    *,
    disabled_constraints: Sequence[str] = (),
) -> dict[str, Any]:
    payload = dict(episode)
    payload["disabled_constraints"] = list(disabled_constraints)
    return OPERATOR.counterfactual_authority_maintenance(**payload)


def load_episode(path: Path | None, authority: str) -> dict[str, Any]:
    if path is None:
        return default_episode(authority=authority)
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError("episode input must be a JSON object")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PIE v0.34 counterfactual authority maintenance operator")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--authority", choices=("MUST", "WANT"), default="MUST")
    parser.add_argument("--disable", action="append", default=[])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    episode = load_episode(args.input, args.authority)
    receipt = build_receipt(episode, disabled_constraints=args.disable)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

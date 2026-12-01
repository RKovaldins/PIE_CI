from __future__ import annotations

"""Evaluate one retained Fin/Qwen -> Factorio -> world output episode."""

import argparse
import json
import sys
from pathlib import Path


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.static_operator_algebra import algebra_receipt  # noqa: E402
from factorio_factory.world_model_output import (  # noqa: E402
    evaluate_output_episode,
    not_observed,
)


DEFAULT_OUTPUT = FIN_ROOT / "runs" / "world_model_output_v0_1" / "latest.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Check whether one exact dual-Qwen/Factorio output carries fixed A0 "
            "without collapsing action, gauge, witness, or I_X distinctions."
        ),
    )
    parser.add_argument(
        "--episode", type=Path,
        help="JSON episode containing the exact projected action and Factorio return",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.episode is None:
        result = not_observed("no --episode supplied; representation was not observed")
        source = None
    elif not args.episode.exists():
        result = not_observed(f"episode does not exist: {args.episode}")
        source = str(args.episode)
    else:
        with args.episode.open("r", encoding="utf-8") as handle:
            episode = json.load(handle)
        result = evaluate_output_episode(episode)
        source = str(args.episode.resolve())

    receipt = {
        "test": result.to_mapping(),
        "fixed_algebra": algebra_receipt(),
        "episode_source": source,
        "mutated_algebra": False,
        "trained_models": False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if result.verdict != "UNFAITHFUL_REPRESENTATION" else 1


if __name__ == "__main__":
    raise SystemExit(main())

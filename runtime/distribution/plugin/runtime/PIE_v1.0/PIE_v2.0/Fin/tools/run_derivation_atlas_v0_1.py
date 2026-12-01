from __future__ import annotations

"""Build, inspect, or query PIE's incremental derivation atlas."""

import argparse
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve()
FIN_ROOT = HERE.parents[1]
V2_ROOT = FIN_ROOT.parent
PIE_ROOT = V2_ROOT.parent
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from pie_runtime.derivation_atlas import PIEDerivationAtlas  # noqa: E402


DEFAULT_ATLAS_ROOT = (
    FIN_ROOT / "runs" / "pie_development_assistant_v0_1" / "derivation-atlas"
)
DEFAULT_SORT_RECEIPT = (
    PIE_ROOT / "runs" / "pie_repository_sort_v0_4"
    / "pie_repository_sort_receipt_v0_4.json"
)


def atlas(args: argparse.Namespace) -> PIEDerivationAtlas:
    return PIEDerivationAtlas(
        pie_root=args.pie_root,
        atlas_root=args.atlas_root,
        sort_receipt=args.sort_receipt,
    )


def refresh(args: argparse.Namespace) -> None:
    value = atlas(args)
    delta = value.refresh()
    print(json.dumps({
        "status": value.status(),
        "delta": {
            "added": len(delta.added),
            "modified": len(delta.modified),
            "deleted": len(delta.deleted),
            "affected": len(delta.affected),
            "coordinate_changes": delta.coordinate_changes,
            "generated_at": delta.generated_at,
        },
    }, indent=2, ensure_ascii=False))


def status(args: argparse.Namespace) -> None:
    print(json.dumps(atlas(args).status(), indent=2, ensure_ascii=False))


def neighborhood(args: argparse.Namespace) -> None:
    value = atlas(args).neighborhood(
        args.path,
        max_artifacts=args.max_artifacts,
        max_coordinates=args.max_coordinates,
    )
    print(json.dumps(value, indent=2, ensure_ascii=False))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        description="PIE DAG + ancestry-pullback derivation atlas"
    )
    root.add_argument("--pie-root", type=Path, default=PIE_ROOT)
    root.add_argument("--atlas-root", type=Path, default=DEFAULT_ATLAS_ROOT)
    root.add_argument("--sort-receipt", type=Path, default=DEFAULT_SORT_RECEIPT)
    commands = root.add_subparsers(dest="command", required=True)
    refresh_parser = commands.add_parser("refresh")
    refresh_parser.set_defaults(func=refresh)
    status_parser = commands.add_parser("status")
    status_parser.set_defaults(func=status)
    neighborhood_parser = commands.add_parser("neighborhood")
    neighborhood_parser.add_argument("--path", action="append", required=True)
    neighborhood_parser.add_argument("--max-artifacts", type=int, default=24)
    neighborhood_parser.add_argument("--max-coordinates", type=int, default=96)
    neighborhood_parser.set_defaults(func=neighborhood)
    return root


def main() -> None:
    args = parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

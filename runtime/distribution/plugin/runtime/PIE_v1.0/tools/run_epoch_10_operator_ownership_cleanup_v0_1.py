from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


RUN_DATE = "2026-08-08"


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_operator(module_path: Path):
    spec = importlib.util.spec_from_file_location(module_path.stem, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        "# Epoch 10 operator ownership cleanup v0.1",
        "",
        f"- status: {packet['status']}",
        "",
        "## Direct read",
        "",
        "- Promoted runtime core remains `PIEMainOperatorV11`.",
        "- Primitive-family cleanup remains `PIEMainOperatorV17`.",
        "- Explicit runtime-loop owner is now `PIEMainOperatorV18`.",
        "- Active primitive-facing tools are rebound to the runtime-owner line.",
        "",
        "## Active bindings",
        "",
    ]
    for key, value in packet["active_bindings"].items():
        lines.append(f"- {key}: `{value}`")
    return "\n".join(lines)


def main() -> None:
    pie = Path(__file__).resolve().parents[1]
    out_dir = pie / "EPOCH 10" / "runs" / "epoch_10_operator_ownership_cleanup_v0_1"
    operator_path = pie / "operators" / "pie_main_operator_v1_8.py"
    operator_module = load_operator(operator_path)
    operator = operator_module.PIEMainOperatorV18()

    receipt = {
        "schema": "epoch_10_operator_ownership_cleanup_v0_1",
        "date": RUN_DATE,
        "status": "ownership_cleanup_seated",
        "operator_ownership_map": operator.operator_ownership_map(),
        "active_bindings": {
            "runtime_owner_operator": str(operator_path),
            "primitive_evaluator": str(pie / "tools" / "run_epoch_10_primitive_generator_evaluator_v0_4.py"),
            "shell_folding_collision": str(pie / "tools" / "run_epoch_10_shell_folding_collision_v0_2.py"),
            "epoch8_runtime_bindings": str(pie / "EPOCH 8" / "runner" / "epoch_8_runtime_bindings_v0_3.py"),
            "epoch8_manifest": str(pie / "EPOCH 8" / "manifests" / "EPOCH_8_BASE_IMPORT_MANIFEST_v0_3.json"),
        },
        "direct_read": {
            "promoted_runtime_core": "PIEMainOperatorV11 remains the real promoted PIE_v1.1 runtime core",
            "primitive_cleanup_branch": "PIEMainOperatorV17 remains the positive recovery-path cleanup line",
            "runtime_owner": "PIEMainOperatorV18 explicitly owns runtime closure topology over the ring",
            "naming_cleanup": "promoted core, primitive cleanup, and runtime owner are now typed as different roles rather than one muddy lineage",
        },
    }

    write_json(out_dir / "epoch_10_operator_ownership_cleanup_v0_1.json", receipt)
    write_text(out_dir / "EPOCH_10_OPERATOR_OWNERSHIP_CLEANUP_v0_1.md", render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()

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
        "# Epoch 10 primitive runtime owner evaluator v0.4",
        "",
        f"- status: {packet['status']}",
        f"- runtime operator: `{packet['runtime_operator']}`",
        f"- runtime owner: `{packet['runtime_owner']['role']}`",
        "",
        "## Direct read",
        "",
        "- Primitive-family machinery is now evaluated from the explicit runtime-closure owner line.",
        "- The loop remains wider in scope than primitive recovery paths.",
        "- Canonical paths win while informative collapse variants remain carried as dominated residue.",
        "",
        "## Derived rule",
        "",
        f"- {packet['derived_law']['law']}",
        f"- formal: {packet['derived_law']['formal']}",
        "",
        "## Winners by family",
        "",
    ]
    for family, row in packet["family_winners"].items():
        lines.append(f"- {family}: {row['winner']} (score {row['composite']})")
    return "\n".join(lines)


def main() -> None:
    pie = Path(__file__).resolve().parents[1]
    out_dir = pie / "EPOCH 10" / "runs" / "epoch_10_primitive_generator_evaluator_v0_4"

    operator_path = pie / "operators" / "pie_main_operator_v1_8.py"
    operator_module = load_operator(operator_path)
    operator = operator_module.PIEMainOperatorV18()

    paths = list(operator.generate_primitive_paths())
    evaluations = [operator.evaluate_primitive_path(path) for path in paths]
    derived_law = operator.derive_better_primitive_path_law(evaluations)

    by_family: dict[str, list[Any]] = {}
    for evaluation in evaluations:
        by_family.setdefault(evaluation.base_family, []).append(evaluation)

    family_winners: dict[str, dict[str, Any]] = {}
    dominance_table: dict[str, list[str]] = {}
    for family, rows in by_family.items():
        ranked = sorted(rows, key=lambda row: row.scores["composite"], reverse=True)
        winner = ranked[0]
        family_winners[family] = {
            "winner": winner.name,
            "composite": winner.scores["composite"],
            "path_admissible": winner.path_admissible,
            "derived_read": winner.derived_read,
        }
        for row in rows:
            dominance_table[row.name] = [
                other.name for other in rows if operator.strictly_better_path(row, other)
            ]

    positive_gap_summary = {
        evaluation.name: list(evaluation.positive_gaps)
        for evaluation in evaluations
        if evaluation.positive_gaps
    }

    receipt = {
        "schema": "epoch_10_primitive_generator_evaluator_v0_4",
        "date": RUN_DATE,
        "runtime_operator": str(operator_path),
        "status": "accept-internal-tool",
        "source_core": str(pie / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"),
        "source_epoch": str(pie / "EPOCH 10" / "notes" / "EPOCH_10_CORE_UPDATE_RUNTIME_CLOSURE_TOPOLOGY_v0_1.md"),
        "runtime_typing": operator.runtime_closure_typing(),
        "runtime_owner": operator.operator_ownership_map()["runtime_closure_owner"],
        "path_count": len(paths),
        "family_count": len(by_family),
        "generated_paths": [path.__dict__ for path in paths],
        "evaluations": [evaluation.__dict__ for evaluation in evaluations],
        "family_winners": family_winners,
        "dominance_table": dominance_table,
        "positive_gap_summary": positive_gap_summary,
        "derived_law": derived_law,
        "cleanup_read": {
            "summary": (
                "Primitive-family machinery is now bound to the explicit runtime-closure owner line. "
                "The floor remains loop topology over the ring, and primitive paths remain one restricted recovery layer inside it."
            ),
            "carried_residue": (
                "Dominated but still admissible collapse variants remain visible as informative residue rather than being deleted."
            ),
        },
    }

    write_json(out_dir / "epoch_10_primitive_generator_evaluator_v0_4.json", receipt)
    write_text(out_dir / "EPOCH_10_PRIMITIVE_GENERATOR_EVALUATOR_v0_4.md", render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()

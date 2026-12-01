from __future__ import annotations

import json
from pathlib import Path

from mcp_solver.z3.environment import execute_z3_code


ITEMS_PATH = Path(__file__).parent / "generated" / "pie_v1_z3_items.json"
PROJECTION_PATH = Path(__file__).parent / "generated" / "pie_v1_z3_projection.json"


CONTRADICTIONS = {
    "stationary_action": "solver.add(pie_delta_S != 0)",
    "continuity": "solver.add(pie_divergence_J != 0)",
    "finite_propagation": "solver.add(Abs(pie_v_signal) > pie_c)",
    "probability_normalization": "solver.add(pie_probability_total != 1)",
    "entropy_arrow": "solver.add(pie_entropy_rate < 0)",
    "dissipative_descent": "solver.add(pie_free_energy_rate > 0)",
    "observation_coupling": (
        "solver.add(pie_H_int == 0)\n"
        "solver.add(pie_transferred_readout)"
    ),
    "projection_accounting": "solver.add(Not(pie_round_trip_accounted))",
}


def solve_with(extra: str = "") -> dict:
    items = json.loads(ITEMS_PATH.read_text(encoding="utf-8"))
    export_item = items.pop()
    code = "\n\n".join(items + ([extra] if extra else []) + [export_item])
    return execute_z3_code(code, timeout=20.0)


def is_sat(result: dict) -> bool:
    solution = result.get("solution") or {}
    return bool(solution.get("satisfiable"))


def main() -> None:
    projection = json.loads(PROJECTION_PATH.read_text(encoding="utf-8"))
    assert projection["round_trip_accounted"] is True
    assert projection["silent_loss"] == []

    base = solve_with()
    assert is_sat(base), base

    close_branch = solve_with(
        "for name in pie_invariant_labels:\n"
        "    solver.add(pie_preserved_or_derived[name])\n"
        "solver.add(pie_close_one)"
    )
    assert is_sat(close_branch), close_branch

    residue_branch = solve_with(
        "solver.add(Not(pie_preserved_or_derived['I_obs']))\n"
        "solver.add(pie_rho_I)"
    )
    assert is_sat(residue_branch), residue_branch

    results = {}
    for label, contradiction in CONTRADICTIONS.items():
        result = solve_with(contradiction)
        results[label] = {
            "expected": "unsat",
            "satisfiable": is_sat(result),
            "status": result.get("status"),
            "error": result.get("error"),
        }
        assert not is_sat(result), (label, result)

    print(
        json.dumps(
            {
                "base_satisfiable": True,
                "compiled_count": projection["compiled_count"],
                "residue_count": projection["residue_count"],
                "silent_loss": projection["silent_loss"],
                "close_branch_satisfiable": True,
                "residue_branch_satisfiable": True,
                "contradiction_tests": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

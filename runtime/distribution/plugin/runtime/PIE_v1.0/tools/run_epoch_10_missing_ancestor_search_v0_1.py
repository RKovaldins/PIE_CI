from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EPOCH10 = ROOT / "EPOCH 10"
RUN_DIR = EPOCH10 / "runs" / "epoch_10_missing_ancestor_search_v0_1"

PRIMITIVES = (
    EPOCH10
    / "runs"
    / "epoch_10_primitive_generator_evaluator_v0_2"
    / "epoch_10_primitive_generator_evaluator_v0_2.json"
)
SEED = (
    EPOCH10
    / "runs"
    / "epoch_10_identifiable_absence_seed_v0_1"
    / "epoch_10_identifiable_absence_seed_v0_1.json"
)
ZOO = (
    EPOCH10
    / "runs"
    / "epoch_10_theory_zoo_parent_hessian_v0_1"
    / "epoch_10_theory_zoo_parent_hessian_v0_1.json"
)
PRESSURE_2 = (
    EPOCH10
    / "notes"
    / "EPOCH_10_TO_EPOCH_11_SECOND_PRESSURE_READOUT_CLOSURE_SUPPRESSION_v0_1.md"
)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def choose_winners(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    generated = {candidate["name"]: candidate for candidate in data["generated_candidates"]}
    winners = {}
    for family, info in data["family_winners"].items():
        winners[family] = generated[info["winner"]]
        winners[family]["composite"] = info["composite"]
        winners[family]["derived_read"] = info["derived_read"]
    return winners


def powerset(names: list[str]) -> list[tuple[str, ...]]:
    combos: list[tuple[str, ...]] = []
    for r in range(1, len(names) + 1):
        combos.extend(itertools.combinations(names, r))
    return combos


def cover_score(combo: tuple[str, ...], requirements: dict[str, float], coverage: dict[str, set[str]]) -> dict[str, Any]:
    covered = set()
    for item in combo:
        covered |= coverage[item]
    weight_hit = sum(weight for key, weight in requirements.items() if key in covered)
    total_weight = sum(requirements.values())
    missed = [key for key in requirements if key not in covered]
    return {
        "combo": list(combo),
        "covered": sorted(covered),
        "missed": missed,
        "weight_hit": weight_hit,
        "weight_total": total_weight,
        "fraction": 0.0 if total_weight == 0 else weight_hit / total_weight,
        "size": len(combo),
        "perfect": len(missed) == 0,
    }


def best_combo(requirements: dict[str, float], coverage: dict[str, set[str]]) -> dict[str, Any]:
    names = list(coverage.keys())
    scored = [cover_score(combo, requirements, coverage) for combo in powerset(names)]
    scored.sort(key=lambda row: (-int(row["perfect"]), row["size"], -row["fraction"], row["combo"]))
    return scored[0]


def all_perfect(requirements: dict[str, float], coverage: dict[str, set[str]]) -> list[dict[str, Any]]:
    names = list(coverage.keys())
    scored = [cover_score(combo, requirements, coverage) for combo in powerset(names)]
    perfect = [row for row in scored if row["perfect"]]
    perfect.sort(key=lambda row: (row["size"], row["combo"]))
    return perfect


def main() -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    primitive_data = load_json(PRIMITIVES)
    seed = load_json(SEED)
    zoo = load_json(ZOO)
    winners = choose_winners(primitive_data)

    apparatus_requirements = {
        "positive_dispatch_from_pressure": 1.0,
        "readable_shared_face": 1.0,
        "hole_wall_extraction": 1.0,
    }
    filler_requirements = {
        "parent_condition_required": 0.2,
        "future_distinction_rule": 0.4,
        "whole_family_recovery": 0.8,
        "scoped_parent_nonuniversal": 0.2,
        "generator_unresolved": 0.2,
        "external_witness_discipline": 0.1,
        "generator_recovery_orientation": 0.5,
        "readout_closure_suppression_awareness": 0.5,
    }

    family_coverage = {
        "P_control_shell": {
            "positive_dispatch_from_pressure",
            "joint_break_tool",
            "single_axis_ordinary",
        },
        "P_compare": {
            "readable_shared_face",
            "transported_compare",
            "carried_noncomparability",
        },
        "P_higher_order": {
            "hole_wall_extraction",
            "future_sensitive_curvature",
        },
        "P_external_witness": {
            "external_witness_discipline",
            "readout_closure_suppression_awareness",
        },
        "P_owner_vocabulary": {
            "parent_condition_required",
            "generator_unresolved",
            "generator_recovery_orientation",
        },
        "P_local_cut": {
            "parent_condition_required",
            "future_distinction_rule",
            "whole_family_recovery",
            "scoped_parent_nonuniversal",
        },
    }

    apparatus_cover = {k: family_coverage[k] for k in ["P_control_shell", "P_compare", "P_higher_order", "P_external_witness", "P_owner_vocabulary", "P_local_cut"]}
    filler_cover = apparatus_cover

    best_apparatus = best_combo(apparatus_requirements, apparatus_cover)
    perfect_apparatus = all_perfect(apparatus_requirements, apparatus_cover)
    best_filler = best_combo(filler_requirements, filler_cover)
    perfect_filler = all_perfect(filler_requirements, filler_cover)

    full_union_names = sorted(set(best_apparatus["combo"]) | set(best_filler["combo"]))

    result = {
        "schema": "epoch_10_missing_ancestor_search_v0_1",
        "date": "2026-08-08",
        "status": "accept-internal-tool",
        "sources": {
            "primitive_evaluator": str(PRIMITIVES),
            "identifiable_absence_seed": str(SEED),
            "theory_zoo_parent_hessian": str(ZOO),
            "second_pressure_note": str(PRESSURE_2),
        },
        "boundary_read": seed["epoch_boundary_read"]["verdict"],
        "zoo_read": zoo["direct"],
        "shared_hole_geometry": seed["shared_hole_geometry"],
        "candidate_families": {
            family: {
                "winner": candidate["name"],
                "target_role": candidate["target_role"],
                "preserved_criterion": candidate["preserved_criterion"],
                "descendants": candidate["descendants"],
                "derived_read": candidate["derived_read"],
                "coverage": sorted(family_coverage[family]),
            }
            for family, candidate in winners.items()
        },
        "apparatus_requirements": apparatus_requirements,
        "filler_requirements": filler_requirements,
        "best_apparatus_combo": best_apparatus,
        "best_filler_combo": best_filler,
        "perfect_apparatus_combos": perfect_apparatus,
        "perfect_filler_combos": perfect_filler,
        "ancestor_candidate_read": {
            "apparatus_minimum": best_apparatus["combo"],
            "filler_minimum": best_filler["combo"],
            "full_interface_union": full_union_names,
            "strict_read": "The missing ancestor is not best read as a single previously seated primitive family. The strongest Epoch 10 read is a compound: owner-vocabulary plus local-cut plus external-witness as the filler-facing core, extracted through control-shell plus compare plus higher-order as the search apparatus.",
            "filler_descriptor": "a scoped non-universal parent condition requested by jointly earned descendants, constrained by future-relevant distinctions, required to recover the whole declared family, and prevented from collapsing into visible-face closure by external witness discipline",
            "why_not_single_family": [
                "P_owner_vocabulary can request an owner but cannot recover the whole family alone",
                "P_local_cut can type a lawful scoped parent but does not by itself encode readout-closure suppression",
                "P_external_witness disciplines visible-face success but does not supply the owner request or recovery contract",
            ],
            "why_not_absolute_bottom": "The winning read remains target-indexed and turtle-stable. It does not reinstate an absolute primitive throne.",
        },
        "next_pressure": [
            "deletion-stress the three-family filler core against the shared hole walls",
            "ask whether LambdaCDM lacks exactly this filler-core balance by over-weighting visible-face closure",
            "test whether zoo clusters separate more cleanly under filler-core versus apparatus coordinates",
        ],
    }

    json_path = RUN_DIR / "epoch_10_missing_ancestor_search_v0_1.json"
    md_path = RUN_DIR / "EPOCH_10_MISSING_ANCESTOR_SEARCH_v0_1.md"
    json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    md_lines = [
        "# Epoch 10 missing ancestor search v0.1",
        "",
        "- status: accept-internal-tool",
        "- boundary read: " + result["boundary_read"],
        "",
        "## Direct read",
        "",
        "- No single seated primitive family cleanly is the missing ancestor by itself.",
        "- The strongest Epoch 10 read is a split between search apparatus and filler-facing core.",
        "- Apparatus minimum: " + ", ".join(result["ancestor_candidate_read"]["apparatus_minimum"]),
        "- Filler minimum: " + ", ".join(result["ancestor_candidate_read"]["filler_minimum"]),
        "- Full interface union: " + ", ".join(result["ancestor_candidate_read"]["full_interface_union"]),
        "",
        "## Missing ancestor read",
        "",
        "- " + result["ancestor_candidate_read"]["strict_read"],
        "- Filler descriptor: " + result["ancestor_candidate_read"]["filler_descriptor"],
        "",
        "## Why not single-family",
        "",
    ]
    for line in result["ancestor_candidate_read"]["why_not_single_family"]:
        md_lines.append("- " + line)
    md_lines.extend([
        "",
        "## Next pressure",
        "",
    ])
    for line in result["next_pressure"]:
        md_lines.append("- " + line)
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": result["status"],
        "json": str(json_path),
        "md": str(md_path),
        "apparatus_minimum": result["ancestor_candidate_read"]["apparatus_minimum"],
        "filler_minimum": result["ancestor_candidate_read"]["filler_minimum"],
        "full_interface_union": result["ancestor_candidate_read"]["full_interface_union"],
    }, indent=2))


if __name__ == "__main__":
    main()

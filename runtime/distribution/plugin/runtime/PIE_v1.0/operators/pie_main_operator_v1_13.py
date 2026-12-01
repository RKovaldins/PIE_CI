from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_12.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PIEMainOperatorV22 = _BASE.PIEMainOperatorV22


class PIEMainOperatorV23(PIEMainOperatorV22):
    core_version = "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE"
    legacy_core_version = PIEMainOperatorV22.core_version
    legacy_operator_version = "PIEMainOperatorV22"
    runtime_owner_version = "RATIO_CONSTRUENDI_OWNER_v0_1"

    construction_constraints = (
        "diagnostic_fit",
        "invariant_preservation",
        "trajectory_accounting",
        "witness_realization",
        "provenance_binding",
    )
    diagnostic_action_classes = {
        "missing_operator": "operator_derivation",
        "new_operator_required": "operator_compile_audit",
        "misbound": "operator_rebinding",
        "under_specified": "operator_refinement",
        "missing_separator": "separator_generation",
        "missing_seat": "seat_recovery",
        "missing_witness": "witness_search",
        "missing_ledger": "ledger_recovery",
        "missing_interpretation_bridge": "bridge_recovery",
        "label_bias": "symbol_scrub_rerun",
        "zero_ledger_bias": "zero_event_residue_test",
        "new_invariant_family_candidate": "invariant_family_audit",
        "measurement_residue": "observation_contract_repair",
        "metric_residue": "metric_repair",
        "open_external_pressure_carry": "carry_external_pressure",
        "inline_fix_available": "inline_fix",
    }

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        mapping = dict(PIEMainOperatorV22.operator_ownership_map())
        mapping["ratio_construendi"] = {
            "operator_surface": "PIEMainOperatorV23",
            "primitive_parent": "PrimitiveGenerator",
            "role": (
                "convert typed residue into a minimal constraint pile, intersect lawful construction routes, "
                "compile and bind the unique operational witness, and return remaining residue as pressure"
            ),
            "ancestral_pressures": {
                "Noether-pressure": "admitted variation must expose invariant carry",
                "Wolfram-pressure": "a compact generator does not replace the required trajectory",
            },
        }
        return mapping

    @staticmethod
    def _candidate_passes(
        candidate: Mapping[str, Any],
        constraint: str,
        *,
        expected_action_class: str,
        active_invariants: Sequence[str],
        admissible_transforms: Sequence[str],
    ) -> bool:
        if constraint == "diagnostic_fit":
            return str(candidate.get("action_class") or "") == expected_action_class
        if constraint == "invariant_preservation":
            return bool(
                active_invariants
                and admissible_transforms
                and candidate.get("preserves_invariants")
                and candidate.get("recoverable_after_transform")
                and candidate.get("preserves_parent")
            )
        if constraint == "trajectory_accounting":
            trace = tuple(str(item) for item in candidate.get("trajectory") or ())
            return bool(trace and not candidate.get("shortcut_claim"))
        if constraint == "witness_realization":
            return bool(candidate.get("executable") and candidate.get("binds_state"))
        if constraint == "provenance_binding":
            return bool(candidate.get("provenance") and candidate.get("receipt_id"))
        raise ValueError(f"unknown construction constraint: {constraint}")

    @classmethod
    def ratio_construendi(
        cls,
        *,
        pressure_id: str,
        diagnostic: str,
        expected_action_class: str | None,
        candidates: Sequence[Mapping[str, Any]],
        active_invariants: Sequence[str],
        admissible_transforms: Sequence[str],
        source_residue: Sequence[str] = (),
        disabled_constraints: Iterable[str] = (),
        residue_reentry: bool = True,
    ) -> dict[str, Any]:
        derived_action_class = cls.diagnostic_action_classes.get(diagnostic)
        if derived_action_class is None:
            raise ValueError(f"unknown construction diagnostic: {diagnostic}")
        if expected_action_class is not None and expected_action_class != derived_action_class:
            raise ValueError(
                f"declared action {expected_action_class} conflicts with construction pressure {derived_action_class}"
            )
        expected_action_class = derived_action_class
        disabled = {str(item) for item in disabled_constraints}
        active_constraints = [
            constraint
            for constraint in cls.construction_constraints
            if constraint not in disabled
        ]
        normalized = [dict(candidate) for candidate in candidates]

        def survivors_for(constraints: Sequence[str]) -> list[str]:
            return [
                str(candidate["route_id"])
                for candidate in normalized
                if all(
                    cls._candidate_passes(
                        candidate,
                        constraint,
                        expected_action_class=expected_action_class,
                        active_invariants=active_invariants,
                        admissible_transforms=admissible_transforms,
                    )
                    for constraint in constraints
                )
            ]

        survivors = survivors_for(active_constraints)
        selected = next(
            (candidate for candidate in normalized if candidate.get("route_id") == survivors[0]),
            None,
        ) if len(survivors) == 1 else None

        deletion_reads: dict[str, Any] = {}
        minimal_basis: list[str] = []
        for constraint in active_constraints:
            reduced = [item for item in active_constraints if item != constraint]
            reduced_survivors = survivors_for(reduced)
            load_bearing = reduced_survivors != survivors
            if load_bearing:
                minimal_basis.append(constraint)
            deletion_reads[constraint] = {
                "survivors_without_constraint": reduced_survivors,
                "load_bearing": load_bearing,
                "valere_eliminated_routes": max(0, len(reduced_survivors) - len(survivors)),
            }

        witness = None
        if selected is not None:
            witness = {
                "witness_id": f"witness::{pressure_id}::{selected['route_id']}",
                "route_id": selected["route_id"],
                "action_class": selected["action_class"],
                "realization_state": "BOUND_OPERATIONAL_WITNESS",
                "trajectory": list(selected.get("trajectory") or []),
                "bound_to": pressure_id,
                "parent_projection": "drop child-local witness binding and recover the v0.32 parent",
                "preserves_parent": bool(selected.get("preserves_parent")),
                "receipt_id": selected.get("receipt_id"),
                "provenance": list(selected.get("provenance") or []),
            }

        carried = list(dict.fromkeys(str(item) for item in source_residue if str(item)))
        if not survivors:
            carried.append("rho_construction_no_lawful_survivor")
        elif len(survivors) > 1:
            carried.append("rho_construction_survivor_fiber_nonunique")
        if not residue_reentry:
            carried.append("rho_construction_residue_reentry_disabled")

        member_valences = {
            "Noether-pressure": ["invariant_transport", "conserved_carry", "parent_recovery"],
            "Wolfram-pressure": ["trajectory_execution", "resource_account", "readout_after_work"],
            "constraint_intersection": ["survivor_fiber", "minimal_basis", "conflict_location"],
            "witness_realization": ["compiled_witness", "state_binding", "future_affordance"],
            "residue_recursion": ["next_pressure"] if residue_reentry else [],
        }
        internally_consumed = {
            "invariant_transport",
            "trajectory_execution",
            "survivor_fiber",
            "compiled_witness",
        }
        outward_valentia = sorted(
            {
                port
                for ports in member_valences.values()
                for port in ports
                if port not in internally_consumed
            }
        )

        closure = (
            "CONSTRUCTION_WITNESS_BOUND"
            if witness is not None and residue_reentry
            else "CONSTRUCTION_OPEN_CARRIED"
        )
        return {
            "schema": "pie_ratio_construendi_receipt_v0_1",
            "owner": "PIEMainOperatorV23.ratio_construendi",
            "pressure_id": pressure_id,
            "diagnostic": diagnostic,
            "expected_action_class": expected_action_class,
            "ancestral_pressures": {
                "Noether-pressure": "variation -> invariant carry",
                "Wolfram-pressure": "generator + invariants does not erase trajectory cost",
            },
            "active_invariants": list(active_invariants),
            "admissible_transforms": list(admissible_transforms),
            "active_constraints": active_constraints,
            "disabled_constraints": sorted(disabled),
            "candidate_count": len(normalized),
            "survivor_routes": survivors,
            "selected_route": selected,
            "minimal_sufficient_pile": minimal_basis,
            "constraint_valere": deletion_reads,
            "witness": witness,
            "valentia": {
                "member_valences": member_valences,
                "internally_consumed_ports": sorted(internally_consumed),
                "outward_ports": outward_valentia,
            },
            "carried_residue": list(dict.fromkeys(carried)),
            "closure": closure,
            "parent_projection": "Pi_parent(K_v0_33)=K_v0_32",
        }

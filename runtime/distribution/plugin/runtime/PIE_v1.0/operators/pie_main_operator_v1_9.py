from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_8.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PIEMainOperatorV18 = _BASE.PIEMainOperatorV18
RuntimeClosureCycle = _BASE.RuntimeClosureCycle


@dataclass(frozen=True)
class SelfSortDecision:
    artifact: str
    operative_class: str
    lineage: str
    current_seat: str | None
    recovered_fiber: tuple[str, ...]
    pressure: str
    resolution_direction: str
    dispatch: str
    witnesses: tuple[str, ...]
    residue: tuple[str, ...]


@dataclass(frozen=True)
class SelfSortCompilePacket:
    generation_id: str
    decisions: tuple[SelfSortDecision, ...]
    move_count: int
    materialize_count: int
    residue_count: int
    mutation_bound: int
    automatic_reseed: bool
    closure_read: str


class PIEMainOperatorV19(PIEMainOperatorV18):
    core_version = PIEMainOperatorV18.core_version
    legacy_operator_version = "PIEMainOperatorV18"
    runtime_owner_version = "PIE_SELF_SORT_GENERATIVE_OWNER_v0_1"
    self_sort_design = "docs/architecture/PIE_SELF_SORT_GENERATIVE_DESIGN_v0_1.md"

    @staticmethod
    def self_sort_theorem_program() -> dict[str, str]:
        return {
            "T1": "generate sufficient artifact descendants and composition routes",
            "T2": "compile only a singleton operative seat fiber",
            "T3": "realize stiff uniquely forced placement and carry the soft tail",
            "T4": "recover role without granting ownership to filename or current description",
            "T5": "preserve cross-aperture witnesses and active bindings",
            "T6": "realize the recovered repository class as a filesystem descendant",
            "T7": "preserve the complete self-sort heredity packet for a future seeded cycle",
            "T8": "preserve operative artifact class and placement lineage as separate coordinates",
            "T9": "close after one full update with stationary explicit residue",
            "T10": "make the generating self-sort law recoverable from its receipts",
            "T11": "return the packet to its own operative class without automatic re-execution",
        }

    @staticmethod
    def self_sort_positive_domains() -> dict[str, str]:
        return {
            "KEEP": "current seat belongs to the recovered fiber or an active binding fixes the path",
            "MOVE": "seat fiber is singleton, target is vacant, and no active reference requires transport",
            "MATERIALIZE_SEAT": "declared role is recovered and its path realization is absent",
            "CARRY": "fiber is open, conflicting, noncomparable, referenced, or missing a lawful target",
        }

    @staticmethod
    def self_sort_pressure_shell() -> tuple[str, ...]:
        return (
            "stagnation",
            "conflict",
            "compression",
            "boundary",
            "dependency",
            "externalization",
            "recovery",
            "closure",
        )

    @staticmethod
    def self_sort_resolution_directions() -> tuple[str, ...]:
        return ("IN", "OUT", "UP")

    @staticmethod
    def self_sort_bounded_contract(artifact_count: int, seat_count: int) -> dict[str, Any]:
        return {
            "sealed_generation": True,
            "current_cycle_descendants_excluded": True,
            "artifact_moves_at_most_once": True,
            "no_delete": True,
            "no_overwrite": True,
            "unresolved_fibers_are_carried": True,
            "automatic_reseed": False,
            "mutation_bound": artifact_count + seat_count,
            "finite_measure": "M(X)=|uniquely_forced_unrealized_placements|+|recovered_missing_seats|",
        }

    @classmethod
    def self_sort_compile_packet(
        cls,
        *,
        generation_id: str,
        decisions: Sequence[SelfSortDecision],
        move_count: int,
        materialize_count: int,
        residue_count: int,
        artifact_count: int,
        seat_count: int,
    ) -> SelfSortCompilePacket:
        mutation_bound = artifact_count + seat_count
        if move_count + materialize_count > mutation_bound:
            raise ValueError("self-sort mutation count exceeds theorem-derived finite bound")
        closure_read = (
            "CLOSED_EXACT"
            if residue_count == 0
            else "CLOSED_WITH_RESIDUE"
        )
        return SelfSortCompilePacket(
            generation_id=generation_id,
            decisions=tuple(decisions),
            move_count=move_count,
            materialize_count=materialize_count,
            residue_count=residue_count,
            mutation_bound=mutation_bound,
            automatic_reseed=False,
            closure_read=closure_read,
        )

    @classmethod
    def self_sort_runtime_closure(
        cls,
        *,
        generation_id: str,
        descendants: Sequence[str],
        same_operation_classes: Sequence[str],
        real_separators: Sequence[str],
        ancestry_edges: Sequence[str],
        carried_residue: Sequence[str],
        recovered_class: str,
        executable_state: str,
        next_routes: Sequence[str],
    ) -> RuntimeClosureCycle:
        return cls.runtime_closure_cycle(
            state_signature=generation_id,
            descendants=descendants,
            lawful_route=(
                "theorem-generated Gen -> Sort_2 -> Recover -> Compose -> Compile -> "
                "Provenance -> Carry residue -> Return"
            ),
            same_operation_classes=same_operation_classes,
            real_separators=real_separators,
            ancestry_edges=ancestry_edges,
            carried_residue=carried_residue,
            recovered_class=recovered_class,
            recovery_kind="description-blind target-indexed repository seat recovery",
            primitive_fiber_active=True,
            executable_state=executable_state,
            admitted_tools=(
                "Abstract_repository_role_and_seat",
                "Sort_2",
                "CompareRecoverably",
                "TemporalPullback",
                "CrossApertureWitness",
                "LocalCutMinimality",
                "Close/Carry",
            ),
            next_routes=next_routes,
        )

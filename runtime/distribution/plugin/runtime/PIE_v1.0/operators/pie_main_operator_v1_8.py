from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_7.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PrimitiveRecoveryPath = _BASE.PrimitiveRecoveryPath
PrimitivePathEvaluation = _BASE.PrimitivePathEvaluation
PIEMainOperatorV17 = _BASE.PIEMainOperatorV17


@dataclass(frozen=True)
class RuntimeGeneratePhase:
    state_signature: str
    descendants: tuple[str, ...]
    lawful_route: str
    typed_read: str


@dataclass(frozen=True)
class RuntimeSortPhase:
    same_operation_classes: tuple[str, ...]
    real_separators: tuple[str, ...]
    ancestry_edges: tuple[str, ...]
    carried_residue: tuple[str, ...]
    typed_read: str


@dataclass(frozen=True)
class RuntimeRecoverPhase:
    recovered_class: str
    recovery_kind: str
    primitive_fiber_active: bool
    typed_read: str


@dataclass(frozen=True)
class RuntimeCompilePhase:
    executable_state: str
    admitted_tools: tuple[str, ...]
    next_routes: tuple[str, ...]
    typed_read: str


@dataclass(frozen=True)
class RuntimeClosureCycle:
    generate: RuntimeGeneratePhase
    sort: RuntimeSortPhase
    recover: RuntimeRecoverPhase
    compile: RuntimeCompilePhase
    closure_signature: str
    typed_read: str


class PIEMainOperatorV18(PIEMainOperatorV17):
    core_version = "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE"
    legacy_core_version = PIEMainOperatorV17.core_version
    runtime_owner_version = "EPOCH_10_CYCLE_11_RUNTIME_CLOSURE_OWNER_v0_1"

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        return {
            "promoted_runtime_core": {
                "operator_surface": "PIEMainOperatorV11",
                "role": "promoted PIE_v1.1 runtime identity and stable live core surface",
            },
            "primitive_family_inventory": {
                "operator_surface": "PIEMainOperatorV14",
                "role": "canonical primitive-family inventory",
            },
            "primitive_path_cleanup": {
                "operator_surface": "PIEMainOperatorV17",
                "role": "positive-domain primitive recovery-path cleanup",
            },
            "runtime_closure_owner": {
                "operator_surface": "PIEMainOperatorV18",
                "role": "explicit owner of runtime-closure topology over the ring with primitive recovery seated inside recovery",
            },
        }

    @classmethod
    def runtime_generate_phase(
        cls,
        state_signature: str,
        descendants: Sequence[str],
        lawful_route: str,
    ) -> RuntimeGeneratePhase:
        return RuntimeGeneratePhase(
            state_signature=state_signature,
            descendants=tuple(descendants),
            lawful_route=lawful_route,
            typed_read="run the already-seated operator body under current invariants to produce lawful descendants",
        )

    @classmethod
    def runtime_sort_phase(
        cls,
        same_operation_classes: Sequence[str],
        real_separators: Sequence[str],
        ancestry_edges: Sequence[str],
        carried_residue: Sequence[str],
    ) -> RuntimeSortPhase:
        return RuntimeSortPhase(
            same_operation_classes=tuple(same_operation_classes),
            real_separators=tuple(real_separators),
            ancestry_edges=tuple(ancestry_edges),
            carried_residue=tuple(carried_residue),
            typed_read="identify same-operation classes while preserving real separators, ancestry edges, and carried residue",
        )

    @classmethod
    def runtime_recover_phase(
        cls,
        recovered_class: str,
        recovery_kind: str,
        primitive_fiber_active: bool,
    ) -> RuntimeRecoverPhase:
        return RuntimeRecoverPhase(
            recovered_class=recovered_class,
            recovery_kind=recovery_kind,
            primitive_fiber_active=primitive_fiber_active,
            typed_read=(
                "recover an upstream equivalence class from the sorted descendant field; "
                "if the primitive fiber is active, primitive-family machinery sits here as restricted recovery path"
            ),
        )

    @classmethod
    def runtime_compile_phase(
        cls,
        executable_state: str,
        admitted_tools: Sequence[str],
        next_routes: Sequence[str],
    ) -> RuntimeCompilePhase:
        return RuntimeCompilePhase(
            executable_state=executable_state,
            admitted_tools=tuple(admitted_tools),
            next_routes=tuple(next_routes),
            typed_read="realize the recovered structure as executable state and expose the next admissible routes",
        )

    @classmethod
    def runtime_closure_cycle(
        cls,
        *,
        state_signature: str,
        descendants: Sequence[str],
        lawful_route: str,
        same_operation_classes: Sequence[str],
        real_separators: Sequence[str],
        ancestry_edges: Sequence[str],
        carried_residue: Sequence[str],
        recovered_class: str,
        recovery_kind: str,
        primitive_fiber_active: bool,
        executable_state: str,
        admitted_tools: Sequence[str],
        next_routes: Sequence[str],
    ) -> RuntimeClosureCycle:
        generate = cls.runtime_generate_phase(state_signature, descendants, lawful_route)
        sort = cls.runtime_sort_phase(same_operation_classes, real_separators, ancestry_edges, carried_residue)
        recover = cls.runtime_recover_phase(recovered_class, recovery_kind, primitive_fiber_active)
        compile = cls.runtime_compile_phase(executable_state, admitted_tools, next_routes)
        return RuntimeClosureCycle(
            generate=generate,
            sort=sort,
            recover=recover,
            compile=compile,
            closure_signature="F = RuntimeClosure(O_ring; I) ~= C o R o S o G",
            typed_read="the floor is an explicit operator-owned runtime closure cycle over the existing ring",
        )

    @classmethod
    def primitive_recovery_owner_packet(
        cls,
        path: PrimitiveRecoveryPath,
        evaluation: PrimitivePathEvaluation | None = None,
    ) -> dict[str, Any]:
        packet = {
            "path_name": path.name,
            "base_family": path.base_family,
            "runtime_owner_version": cls.runtime_owner_version,
            "recovery_seat": "R|primitive",
            "operator_relation": "P = Path_O_ring | primitive-family recovery",
            "admissible_domain": path.admissible_domain,
            "target_role": path.target_role,
        }
        if evaluation is not None:
            packet["evaluation"] = {
                "path_admissible": evaluation.path_admissible,
                "positive_gaps": list(evaluation.positive_gaps),
                "derived_read": evaluation.derived_read,
            }
        return packet

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_2.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


Invariant = _BASE.Invariant
CANONICAL_INVARIANTS = _BASE.CANONICAL_INVARIANTS
SplitState = _BASE.SplitState
EffectiveLambdaPack = _BASE.EffectiveLambdaPack
FiberAuditResult = _BASE.FiberAuditResult
DomainGateResult = _BASE.DomainGateResult
ClosurePartition = _BASE.ClosurePartition
ClosureResult = _BASE.ClosureResult
TypedIncident = _BASE.TypedIncident
HostState = _BASE.HostState
VariationalBranchResult = _BASE.VariationalBranchResult
GeneratorEquivalenceResult = _BASE.GeneratorEquivalenceResult
TemporalPullbackResult = _BASE.TemporalPullbackResult
TriggerAuditResult = _BASE.TriggerAuditResult
TriggerPullbackResult = _BASE.TriggerPullbackResult
PIEMainOperatorV12 = _BASE.PIEMainOperatorV12


@dataclass(frozen=True)
class ResolutionDirectionResult:
    direction: str
    admissible: bool
    action: str
    reason: str
    carried_residue: tuple[str, ...] = ()


@dataclass(frozen=True)
class DispatchResult:
    operator_name: str
    domain_admissible: bool
    dispatched: bool
    reason: str


class PIEMainOperatorV13(PIEMainOperatorV12):
    core_version = "TYPED_OPERATOR_RING_v0_28_EPOCH_9_RECURSIVE_CONTROL_SHELL_CANDIDATE"
    legacy_core_version = PIEMainOperatorV12.core_version
    resolution_directions = ("internal", "outside", "above")

    @classmethod
    def pressure_audit(
        cls,
        stagnation_persists: bool = False,
        seated_conflict: bool = False,
        common_parent_pressure: bool = False,
        boundary_failure: bool = False,
        dependency_variation_open: bool = False,
        external_pressure_required: bool = False,
        successor_recovery_required: bool = False,
        closure_conditions_met: bool = False,
    ) -> TriggerAuditResult:
        return cls.trigger_audit(
            stagnation_persists=stagnation_persists,
            seated_conflict=seated_conflict,
            common_parent_pressure=common_parent_pressure,
            boundary_failure=boundary_failure,
            dependency_variation_open=dependency_variation_open,
            external_pressure_required=external_pressure_required,
            successor_recovery_required=successor_recovery_required,
            closure_conditions_met=closure_conditions_met,
        )

    @staticmethod
    def positive_dispatch(operator_name: str, domain_admissible: bool) -> DispatchResult:
        if domain_admissible:
            return DispatchResult(
                operator_name=operator_name,
                domain_admissible=True,
                dispatched=True,
                reason="operator exists on this positive admissible domain",
            )
        return DispatchResult(
            operator_name=operator_name,
            domain_admissible=False,
            dispatched=False,
            reason="operator is undefined here; no negative guard is required",
        )

    @classmethod
    def internal_resolution(
        cls,
        condition_active: bool,
        operator_name: str,
        operator_available: bool,
        domain_admissible: bool,
        routing_edge_present: bool,
        carried_residue: Sequence[str] | None = None,
    ) -> ResolutionDirectionResult:
        residue = tuple(carried_residue or ())
        if not condition_active:
            return ResolutionDirectionResult(
                direction="internal",
                admissible=False,
                action="inactive",
                reason="no internal pressure face is currently active",
                carried_residue=residue,
            )
        if not operator_available:
            return ResolutionDirectionResult(
                direction="internal",
                admissible=False,
                action="carry",
                reason="the required operator is not yet seated inside the current turtle",
                carried_residue=residue,
            )
        if not domain_admissible:
            return ResolutionDirectionResult(
                direction="internal",
                admissible=False,
                action="undefined",
                reason="the operator exists but the current state is outside its positive admissible domain",
                carried_residue=residue,
            )
        if routing_edge_present:
            return ResolutionDirectionResult(
                direction="internal",
                admissible=True,
                action=f"invoke:{operator_name}",
                reason="the machinery already exists locally and the routing edge is present",
                carried_residue=residue,
            )
        return ResolutionDirectionResult(
            direction="internal",
            admissible=True,
            action=f"wire_dispatch:{operator_name}",
            reason="the machinery already exists locally; the live problem is missing dispatch, not missing theory",
            carried_residue=residue,
        )

    @classmethod
    def outside_resolution(
        cls,
        witness_name: str,
        witness_present: bool,
        mechanism_forced_without_witness: bool,
        carried_residue: Sequence[str] | None = None,
    ) -> ResolutionDirectionResult:
        residue = tuple(carried_residue or ())
        if not witness_present:
            return ResolutionDirectionResult(
                direction="outside",
                admissible=False,
                action="inactive",
                reason="no external witness is present on this face",
                carried_residue=residue,
            )
        if mechanism_forced_without_witness:
            return ResolutionDirectionResult(
                direction="outside",
                admissible=True,
                action=f"derive_from_local_state:{witness_name}",
                reason="deleting the witness still leaves the mechanism locally forced",
                carried_residue=residue,
            )
        return ResolutionDirectionResult(
            direction="outside",
            admissible=True,
            action=f"carry_external_residue:{witness_name}",
            reason="the witness exposes a mismatch but does not earn authority to construct the mechanism",
            carried_residue=residue,
        )

    @classmethod
    def above_resolution(
        cls,
        failure_geometry_ready: bool,
        unique_successor_identified: bool,
        outcome_changing_dof_remaining: bool,
        carried_residue: Sequence[str] | None = None,
    ) -> ResolutionDirectionResult:
        residue = tuple(carried_residue or ())
        if not failure_geometry_ready:
            return ResolutionDirectionResult(
                direction="above",
                admissible=False,
                action="inactive",
                reason="the current failure geometry is not yet typed strongly enough for successor compilation",
                carried_residue=residue,
            )
        if unique_successor_identified and not outcome_changing_dof_remaining:
            return ResolutionDirectionResult(
                direction="above",
                admissible=True,
                action="compile_successor",
                reason="failure geometry positively identifies one successor with no remaining outcome-changing freedom",
                carried_residue=residue,
            )
        return ResolutionDirectionResult(
            direction="above",
            admissible=True,
            action="carry_competing_successors",
            reason="failure geometry is informative but does not yet identify a unique lawful successor",
            carried_residue=residue,
        )


from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Sequence


@dataclass(frozen=True)
class Invariant:
    label: str
    equation: str
    meaning: str


CANONICAL_INVARIANTS: tuple[Invariant, ...] = (
    Invariant("I_cov", "E[X] = 0 iff E[T(X)] = 0 for admissible frame change T", "representation-stable law"),
    Invariant("I_act", "delta S = 0", "stationary-action reversible route"),
    Invariant("I_stab", "delta^2 S determines stable / unstable / neutral modes", "stability classifier"),
    Invariant("I_cons", "partial_mu J^mu = 0", "continuity / conservation"),
    Invariant("I_caus", "|v_signal| <= c", "finite lawful propagation"),
    Invariant("I_prob", "U_dagger U = I, sum_i p_i = 1", "probability accounting"),
    Invariant("I_ent", "dot S_tot >= 0", "entropy arrow"),
    Invariant("I_diss", "dot F <= 0", "dissipative descent"),
    Invariant("I_erase", "E_erase >= k_B T ln 2", "erasure cost"),
    Invariant("I_obs", "H_int = 0 => no transferred readout", "observation requires coupling"),
)


@dataclass(frozen=True)
class SplitState:
    selected: float
    interface: float
    reservoir: float

    @property
    def total(self) -> float:
        return self.selected + self.interface + self.reservoir


@dataclass(frozen=True)
class EffectiveLambdaPack:
    q_q: float
    n_eff: float
    lam_eff_read: float


@dataclass(frozen=True)
class FiberAuditResult:
    equivalent: bool
    separated: bool
    lawful_identity: bool
    residue: str


@dataclass(frozen=True)
class DomainGateResult:
    status: str
    reason: str


@dataclass(frozen=True)
class ClosurePartition:
    internal_open: tuple[str, ...] = ()
    external_pressure: tuple[str, ...] = ()
    next_seed: tuple[str, ...] = ()


@dataclass(frozen=True)
class ClosureResult:
    epoch_close: bool
    reason: str
    partition: ClosurePartition


@dataclass(frozen=True)
class TypedIncident:
    source_condition: str
    payload_exact: str
    transport_route: str
    witness: str
    residue: str = ""


@dataclass(frozen=True)
class HostState:
    resident_tokens: tuple[str, ...] = ()
    cached_routes: tuple[str, ...] = ()
    blocked_guarantees: tuple[str, ...] = ()


@dataclass(frozen=True)
class VariationalBranchResult:
    stationary: bool
    self_recovery_admissible: bool
    hessian_signature: tuple[int, int, int]
    branch_class: str
    need_metric_promotion: bool


@dataclass(frozen=True)
class GeneratorEquivalenceResult:
    quotient_left: Any
    quotient_right: Any
    equivalent: bool
    reason: str


@dataclass(frozen=True)
class TemporalPullbackResult:
    status: str
    downstream_realized: bool
    invariants_ok: bool
    causal_order_preserved: bool
    reason: str
    carried_residue: tuple[str, ...] = ()


@dataclass(frozen=True)
class TriggerAuditResult:
    fired_classes: tuple[str, ...]
    dominant_class: str
    suggested_operator: str
    reason: str


@dataclass(frozen=True)
class TriggerPullbackResult:
    status: str
    trigger_class: str
    later_trigger_explicit: bool
    invariants_ok: bool
    causal_order_preserved: bool
    historical_state_preserved: bool
    historical_intervention_matches: bool
    reason: str
    carried_residue: tuple[str, ...] = ()


Comparator = Callable[[Any], Any]
Witness = Callable[[Any], Any]
Recover = Callable[[Any], Any]
Transport = Callable[[Any], Any]
Lift = Callable[[Any], Any]
Project = Callable[[Any], Any]


class PIEMainOperatorV12:
    core_version = "TYPED_OPERATOR_RING_v0_27_EPOCH_9_TRIGGER_PULLBACK_CANDIDATE"
    legacy_core_version = "TYPED_OPERATOR_RING_v0_26_EPOCH_7_TURTLE_INVARIANT_CANDIDATE"
    trigger_classes = (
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
    def q_q(interface_norm: float, reservoir_norm: float) -> float:
        interface_sq = interface_norm * interface_norm
        reservoir_sq = reservoir_norm * reservoir_norm
        total = interface_sq + reservoir_sq
        if total == 0.0:
            return 0.0
        return reservoir_sq / total

    @classmethod
    def effective_lambda_pack(cls, interface_norm: float, reservoir_norm: float) -> EffectiveLambdaPack:
        reservoir_share = cls.q_q(interface_norm, reservoir_norm)
        effective_denominator = 4.0 + reservoir_share
        return EffectiveLambdaPack(
            q_q=reservoir_share,
            n_eff=effective_denominator,
            lam_eff_read=11.0 / effective_denominator,
        )

    @staticmethod
    def split_state(selected: float, interface: float, reservoir: float) -> SplitState:
        return SplitState(selected=selected, interface=interface, reservoir=reservoir)

    @staticmethod
    def operator_equivalent(left: Any, right: Any, comparator: Comparator) -> bool:
        return comparator(left) == comparator(right)

    @staticmethod
    def separating_witness(left: Any, right: Any, witnesses: Sequence[Witness]) -> bool:
        return any(witness(left) != witness(right) for witness in witnesses)

    @classmethod
    def fiber_audit(
        cls,
        left: Any,
        right: Any,
        comparator: Comparator,
        witnesses: Sequence[Witness],
    ) -> FiberAuditResult:
        equivalent = cls.operator_equivalent(left, right, comparator)
        separated = cls.separating_witness(left, right, witnesses)
        lawful_identity = equivalent and separated
        if not equivalent:
            residue = "lawful distinction witness already present"
        elif lawful_identity:
            residue = "identity promotion compatible with separating witness"
        else:
            residue = "operator-relative indistinguishability; carry residue or add separator"
        return FiberAuditResult(
            equivalent=equivalent,
            separated=separated,
            lawful_identity=lawful_identity,
            residue=residue,
        )

    @staticmethod
    def typed_incident(
        source_condition: str,
        payload_exact: str,
        transport_route: str,
        witness: str,
        residue: str = "",
    ) -> TypedIncident:
        return TypedIncident(
            source_condition=source_condition,
            payload_exact=payload_exact,
            transport_route=transport_route,
            witness=witness,
            residue=residue,
        )

    @staticmethod
    def mechanical_event_selection(host_state: HostState, incident: TypedIncident) -> dict[str, Any]:
        return {
            "host_signature": {
                "resident_tokens": host_state.resident_tokens,
                "cached_routes": host_state.cached_routes,
                "blocked_guarantees": host_state.blocked_guarantees,
            },
            "selection_key": (
                incident.source_condition,
                incident.transport_route,
                incident.payload_exact,
            ),
            "teleology_free": True,
        }

    @staticmethod
    def no_teleology_holds(
        selection_without_future: dict[str, Any],
        selection_with_future: dict[str, Any],
    ) -> bool:
        return selection_without_future == selection_with_future

    @staticmethod
    def admissible_self_recovery(domain_ok: bool, recovery_witness_ok: bool) -> bool:
        return domain_ok and recovery_witness_ok

    @staticmethod
    def stationary_self_action(action_stationary: bool, self_recovery_ok: bool) -> bool:
        return action_stationary and self_recovery_ok

    @staticmethod
    def branch_signature(hessian_eigenvalues: Sequence[float]) -> tuple[int, int, int]:
        positive = sum(1 for value in hessian_eigenvalues if value > 0)
        zero = sum(1 for value in hessian_eigenvalues if value == 0)
        negative = sum(1 for value in hessian_eigenvalues if value < 0)
        return positive, zero, negative

    @classmethod
    def classify_variational_branch(
        cls,
        hessian_eigenvalues: Sequence[float],
        action_stationary: bool,
        self_recovery_ok: bool,
        need_metric_promotion: bool,
    ) -> VariationalBranchResult:
        stationary = cls.stationary_self_action(action_stationary, self_recovery_ok)
        signature = cls.branch_signature(hessian_eigenvalues)
        _, zero, negative = signature
        if negative > 0:
            branch_class = "unstable"
        elif zero > 0:
            branch_class = "neutral"
        else:
            branch_class = "stable"
        return VariationalBranchResult(
            stationary=stationary,
            self_recovery_admissible=self_recovery_ok,
            hessian_signature=signature,
            branch_class=branch_class,
            need_metric_promotion=need_metric_promotion,
        )

    @staticmethod
    def redundancy_quotient(response: dict[str, Any], keys: Sequence[str]) -> tuple[Any, ...]:
        return tuple(response.get(key) for key in keys)

    @classmethod
    def generator_equivalent(
        cls,
        left_response: dict[str, Any],
        right_response: dict[str, Any],
        keys: Sequence[str],
        transport_ok: bool,
        readout_recovery_ok: bool,
    ) -> GeneratorEquivalenceResult:
        quotient_left = cls.redundancy_quotient(left_response, keys)
        quotient_right = cls.redundancy_quotient(right_response, keys)
        if not transport_ok or not readout_recovery_ok:
            return GeneratorEquivalenceResult(
                quotient_left=quotient_left,
                quotient_right=quotient_right,
                equivalent=False,
                reason="generator comparison blocked by failed transport or readout recoverability",
            )
        equivalent = quotient_left == quotient_right
        reason = "generator equivalence passes after quotient" if equivalent else "lawful generator distinction survives quotient"
        return GeneratorEquivalenceResult(
            quotient_left=quotient_left,
            quotient_right=quotient_right,
            equivalent=equivalent,
            reason=reason,
        )

    @staticmethod
    def metric_promotion_lawful(
        need_metric: bool,
        quotient_preserved: bool,
        faithful_transport_ok: bool,
        readout_recovery_ok: bool,
    ) -> bool:
        return need_metric and quotient_preserved and faithful_transport_ok and readout_recovery_ok

    @staticmethod
    def faithful_projection(sample_domain: Iterable[Any], lift: Lift, project: Project) -> bool:
        return all(project(lift(item)) == item for item in sample_domain)

    @staticmethod
    def faithful_transport(sample_domain: Iterable[Any], transport: Transport, recover: Recover) -> bool:
        return all(recover(transport(item)) == item for item in sample_domain)

    @staticmethod
    def strict_nonerase(probability_ok: bool, erase_ok: bool, faithful_transport_ok: bool) -> bool:
        return probability_ok and erase_ok and faithful_transport_ok

    @staticmethod
    def recover_dim(projection_recovers_face: bool, carried_residue_available: bool) -> bool:
        return projection_recovers_face and carried_residue_available

    @staticmethod
    def recover_epoch(next_epoch_present: bool, historical_recoverability: bool) -> bool:
        return next_epoch_present and historical_recoverability

    @staticmethod
    def epoch_selection_loss(
        structural_residue_norm: float,
        observable_delta_norm: float,
        heritage_break_count: float,
        unscrubbed_count: float,
        weights: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    ) -> float:
        w_rho, w_delta, w_heritage, w_unscrubbed = weights
        return (
            w_rho * structural_residue_norm
            + w_delta * observable_delta_norm
            + w_heritage * heritage_break_count
            + w_unscrubbed * unscrubbed_count
        )

    @staticmethod
    def mode_gate(
        action_stationary: bool,
        stability_classified: bool,
        epoch_loss_downhill: bool,
        entropy_ok: bool,
    ) -> str:
        if action_stationary and stability_classified:
            return "reversible"
        if epoch_loss_downhill and entropy_ok:
            return "dissipative"
        return "residue"

    @staticmethod
    def strict_anchor_rerun_ready(mode_status: str, faithful_transport_ok: bool) -> bool:
        return mode_status != "residue" and faithful_transport_ok

    @staticmethod
    def seed_epoch(epoch_close_ok: bool, recover_epoch_ok: bool) -> bool:
        return epoch_close_ok and recover_epoch_ok

    @staticmethod
    def partition_residue(
        internal_open: Sequence[str] | None = None,
        external_pressure: Sequence[str] | None = None,
        next_seed: Sequence[str] | None = None,
    ) -> ClosurePartition:
        return ClosurePartition(
            internal_open=tuple(internal_open or ()),
            external_pressure=tuple(external_pressure or ()),
            next_seed=tuple(next_seed or ()),
        )

    @staticmethod
    def epoch_close(
        partition: ClosurePartition,
        new_distinction_next: int,
        delta_core: int,
        delta_route: int,
        faithful_transport_ok: bool,
    ) -> ClosureResult:
        if partition.internal_open:
            return ClosureResult(False, "internal-open residue still blocks closure", partition)
        if new_distinction_next != 0:
            return ClosureResult(False, "new lawful distinction is still being forced", partition)
        if delta_core != 0:
            return ClosureResult(False, "core is still structurally moving", partition)
        if delta_route != 0:
            return ClosureResult(False, "route family is still structurally moving", partition)
        if not faithful_transport_ok:
            return ClosureResult(False, "faithful recoverability is not yet witnessed", partition)
        return ClosureResult(True, "epoch closure lawful", partition)

    @staticmethod
    def temporal_pullback_invariants(
        same_family_decomposition: bool,
        same_keep_rule: bool,
        fixed_bridge_ok: bool,
        no_candidate_specific_retuning: bool,
    ) -> bool:
        return (
            same_family_decomposition
            and same_keep_rule
            and fixed_bridge_ok
            and no_candidate_specific_retuning
        )

    @classmethod
    def temporal_pullback_recovery(
        cls,
        upstream_missing: bool,
        downstream_realized: bool,
        same_family_decomposition: bool,
        same_keep_rule: bool,
        fixed_bridge_ok: bool,
        no_candidate_specific_retuning: bool,
        causal_order_preserved: bool,
        carried_residue: Sequence[str] | None = None,
    ) -> TemporalPullbackResult:
        invariants_ok = cls.temporal_pullback_invariants(
            same_family_decomposition=same_family_decomposition,
            same_keep_rule=same_keep_rule,
            fixed_bridge_ok=fixed_bridge_ok,
            no_candidate_specific_retuning=no_candidate_specific_retuning,
        )
        residue = tuple(carried_residue or ())
        if not downstream_realized:
            return TemporalPullbackResult(
                status="absent",
                downstream_realized=False,
                invariants_ok=invariants_ok,
                causal_order_preserved=causal_order_preserved,
                reason="no downstream operational realization exists yet",
                carried_residue=residue,
            )
        if not invariants_ok:
            return TemporalPullbackResult(
                status="blocked_mismatch",
                downstream_realized=True,
                invariants_ok=False,
                causal_order_preserved=causal_order_preserved,
                reason="downstream realization exists, but family/bridge invariants do not match for lawful pullback",
                carried_residue=residue,
            )
        if not causal_order_preserved:
            return TemporalPullbackResult(
                status="blocked_causal_order",
                downstream_realized=True,
                invariants_ok=True,
                causal_order_preserved=False,
                reason="candidate pullback would rewrite causal order instead of retyping presentation",
                carried_residue=residue,
            )
        if upstream_missing:
            return TemporalPullbackResult(
                status="temporally_recoverable_missing",
                downstream_realized=True,
                invariants_ok=True,
                causal_order_preserved=True,
                reason="upstream absence is retyped as temporally recoverable because the same lawful route is operationally realized downstream",
                carried_residue=residue,
            )
        return TemporalPullbackResult(
            status="already_seated",
            downstream_realized=True,
            invariants_ok=True,
            causal_order_preserved=True,
            reason="upstream seat already exists and downstream realization preserves it",
            carried_residue=residue,
        )

    @classmethod
    def trigger_audit(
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
        fired: list[str] = []
        if stagnation_persists:
            fired.append("stagnation")
        if seated_conflict:
            fired.append("conflict")
        if common_parent_pressure:
            fired.append("compression")
        if boundary_failure:
            fired.append("boundary")
        if dependency_variation_open:
            fired.append("dependency")
        if external_pressure_required:
            fired.append("externalization")
        if successor_recovery_required:
            fired.append("recovery")
        if closure_conditions_met:
            fired.append("closure")

        if not fired:
            return TriggerAuditResult(
                fired_classes=(),
                dominant_class="none",
                suggested_operator="carry",
                reason="no generic trigger class fired under the supplied detector state",
            )

        dominant = fired[0]
        suggested_operator = {
            "stagnation": "probe_separator_or_new_axis",
            "conflict": "separate_or_reconcile",
            "compression": "internalize_common_parent_or_core_update",
            "boundary": "expand_state_space_or_type_new_boundary",
            "dependency": "vary_or_delete_assumption",
            "externalization": "bind_external_pressure",
            "recovery": "reconstruct_old_regime_under_successor",
            "closure": "freeze_and_reseed",
        }[dominant]
        reason = {
            "stagnation": "typed residue persists without meaningful reduction",
            "conflict": "two seated claims cannot remain jointly coherent",
            "compression": "several earned seats now demand one common parent or governing mechanism",
            "boundary": "the current representation can no longer preserve distinctions that change outcomes",
            "dependency": "a law face depends on an assumption that can be varied or deleted",
            "externalization": "internal machinery has saturated enough that progress requires external pressure",
            "recovery": "a successor move exists and the old successful regime must be reconstructed as a limit or conditioned case",
            "closure": "current cycle obligations are sufficiently satisfied to freeze state and reseed",
        }[dominant]
        return TriggerAuditResult(
            fired_classes=tuple(fired),
            dominant_class=dominant,
            suggested_operator=suggested_operator,
            reason=reason,
        )

    @staticmethod
    def temporal_trigger_pullback_invariants(
        same_trigger_class: bool,
        same_detector_family: bool,
        same_intervention_family: bool,
        no_candidate_specific_retuning: bool,
    ) -> bool:
        return (
            same_trigger_class
            and same_detector_family
            and same_intervention_family
            and no_candidate_specific_retuning
        )

    @classmethod
    def temporal_trigger_pullback_recovery(
        cls,
        upstream_missing: bool,
        later_trigger_explicit: bool,
        predicted_fire: bool,
        same_trigger_class: bool,
        same_detector_family: bool,
        same_intervention_family: bool,
        no_candidate_specific_retuning: bool,
        causal_order_preserved: bool,
        historical_state_preserved: bool,
        historical_intervention_observed: bool,
        trigger_class: str,
        carried_residue: Sequence[str] | None = None,
    ) -> TriggerPullbackResult:
        invariants_ok = cls.temporal_trigger_pullback_invariants(
            same_trigger_class=same_trigger_class,
            same_detector_family=same_detector_family,
            same_intervention_family=same_intervention_family,
            no_candidate_specific_retuning=no_candidate_specific_retuning,
        )
        residue = tuple(carried_residue or ())
        if not historical_state_preserved:
            return TriggerPullbackResult(
                status="blocked_state_absent",
                trigger_class=trigger_class,
                later_trigger_explicit=later_trigger_explicit,
                invariants_ok=invariants_ok,
                causal_order_preserved=causal_order_preserved,
                historical_state_preserved=False,
                historical_intervention_matches=False,
                reason="historical state is not preserved well enough for lawful trigger pullback",
                carried_residue=residue,
            )
        if not later_trigger_explicit:
            return TriggerPullbackResult(
                status="absent",
                trigger_class=trigger_class,
                later_trigger_explicit=False,
                invariants_ok=invariants_ok,
                causal_order_preserved=causal_order_preserved,
                historical_state_preserved=True,
                historical_intervention_matches=False,
                reason="no later explicit trigger derivation exists yet",
                carried_residue=residue,
            )
        if not invariants_ok:
            return TriggerPullbackResult(
                status="blocked_mismatch",
                trigger_class=trigger_class,
                later_trigger_explicit=True,
                invariants_ok=False,
                causal_order_preserved=causal_order_preserved,
                historical_state_preserved=True,
                historical_intervention_matches=False,
                reason="later trigger exists, but trigger class, detector family, or intervention family does not match for lawful pullback",
                carried_residue=residue,
            )
        if not causal_order_preserved:
            return TriggerPullbackResult(
                status="blocked_causal_order",
                trigger_class=trigger_class,
                later_trigger_explicit=True,
                invariants_ok=True,
                causal_order_preserved=False,
                historical_state_preserved=True,
                historical_intervention_matches=False,
                reason="candidate trigger pullback would rewrite causal order instead of retyping the missing derivation",
                carried_residue=residue,
            )
        if not predicted_fire:
            return TriggerPullbackResult(
                status="nonfiring",
                trigger_class=trigger_class,
                later_trigger_explicit=True,
                invariants_ok=True,
                causal_order_preserved=True,
                historical_state_preserved=True,
                historical_intervention_matches=False,
                reason="the later explicit trigger does not fire on the preserved historical state",
                carried_residue=residue,
            )
        if not historical_intervention_observed:
            return TriggerPullbackResult(
                status="unwitnessed",
                trigger_class=trigger_class,
                later_trigger_explicit=True,
                invariants_ok=True,
                causal_order_preserved=True,
                historical_state_preserved=True,
                historical_intervention_matches=False,
                reason="the later explicit trigger fires, but no historical intervention witness is recorded at the pressure point",
                carried_residue=residue,
            )
        if upstream_missing:
            return TriggerPullbackResult(
                status="temporally_recoverable_trigger_missing",
                trigger_class=trigger_class,
                later_trigger_explicit=True,
                invariants_ok=True,
                causal_order_preserved=True,
                historical_state_preserved=True,
                historical_intervention_matches=True,
                reason="the later explicit trigger fires on the preserved historical state and matches the recorded intervention family",
                carried_residue=residue,
            )
        return TriggerPullbackResult(
            status="already_seated",
            trigger_class=trigger_class,
            later_trigger_explicit=True,
            invariants_ok=True,
            causal_order_preserved=True,
            historical_state_preserved=True,
            historical_intervention_matches=True,
            reason="the trigger was already seated and the later explicit form preserves it",
            carried_residue=residue,
        )

    @staticmethod
    def assume_domain_or_refuse(
        projection_recovers_face: bool,
        invariants_ok: bool,
        unique_operational_surplus: bool,
    ) -> DomainGateResult:
        if projection_recovers_face and invariants_ok and unique_operational_surplus:
            return DomainGateResult("PROMOTE_DOMAIN", "domain claim is lawful and operationally nontrivial")
        if projection_recovers_face and invariants_ok:
            return DomainGateResult("EXTERNAL_RESIDUE", "claim is compatible but not yet uniquely operational")
        return DomainGateResult("REFUSE_DOMAIN", "claim breaks recoverability or invariant compatibility")


def demo_packet() -> dict[str, Any]:
    operator = PIEMainOperatorV12()
    effective = operator.effective_lambda_pack(interface_norm=1.0, reservoir_norm=0.5)
    incident = operator.typed_incident(
        source_condition="viewer_unavailable",
        payload_exact="self-sufficient artifact rule",
        transport_route="cached_browser_surface",
        witness="acl_render_failure",
        residue="observer dependency was implicit",
    )
    host = HostState(
        resident_tokens=("artifact", "recoverability", "observer"),
        cached_routes=("browser_surface",),
        blocked_guarantees=("viewer_always_works",),
    )
    selection = operator.mechanical_event_selection(host, incident)
    no_teleology = operator.no_teleology_holds(selection, dict(selection))
    fiber = operator.fiber_audit(
        left={"state": "x", "branch": 1},
        right={"state": "x", "branch": 2},
        comparator=lambda item: item["state"],
        witnesses=[lambda item: item["branch"]],
    )
    branch = operator.classify_variational_branch(
        hessian_eigenvalues=(2.0, 1.0, 0.0),
        action_stationary=True,
        self_recovery_ok=True,
        need_metric_promotion=True,
    )
    generator = operator.generator_equivalent(
        left_response={"pre": 1, "frontier": 0, "loop": 0},
        right_response={"pre": 1, "frontier": 0, "loop": 0},
        keys=("pre", "frontier", "loop"),
        transport_ok=True,
        readout_recovery_ok=True,
    )
    metric_ok = operator.metric_promotion_lawful(
        need_metric=branch.need_metric_promotion,
        quotient_preserved=generator.equivalent,
        faithful_transport_ok=True,
        readout_recovery_ok=True,
    )
    partition = operator.partition_residue(
        internal_open=(),
        external_pressure=("domain_identity_crown",),
        next_seed=(),
    )
    closure = operator.epoch_close(
        partition=partition,
        new_distinction_next=0,
        delta_core=0,
        delta_route=0,
        faithful_transport_ok=True,
    )
    temporal_pullback = operator.temporal_pullback_recovery(
        upstream_missing=True,
        downstream_realized=True,
        same_family_decomposition=True,
        same_keep_rule=True,
        fixed_bridge_ok=True,
        no_candidate_specific_retuning=True,
        causal_order_preserved=True,
        carried_residue=("explicit curvature carrier remains unseated",),
    )
    return {
        "core_version": operator.core_version,
        "canonical_invariant_count": len(CANONICAL_INVARIANTS),
        "typed_incident": incident.__dict__,
        "selection": selection,
        "no_teleology": no_teleology,
        "lambda_effective": effective.__dict__,
        "fiber_audit": fiber.__dict__,
        "variational_branch": branch.__dict__,
        "generator_equivalence": generator.__dict__,
        "metric_promotion_lawful": metric_ok,
        "temporal_pullback": temporal_pullback.__dict__,
        "closure": {
            "epoch_close": closure.epoch_close,
            "reason": closure.reason,
            "partition": {
                "internal_open": list(closure.partition.internal_open),
                "external_pressure": list(closure.partition.external_pressure),
                "next_seed": list(closure.partition.next_seed),
            },
        },
    }


if __name__ == "__main__":
    import json
    print(json.dumps(demo_packet(), indent=2, ensure_ascii=False))


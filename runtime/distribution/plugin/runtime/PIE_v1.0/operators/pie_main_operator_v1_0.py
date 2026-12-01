
from __future__ import annotations

from dataclasses import dataclass, field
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
class LambdaParentPack:
    selected_parent: float = 11.0 / 3.0
    interface_parent: float = 11.0 / 4.0
    reservoir_parent: float = 11.0 / 5.0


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


Comparator = Callable[[Any], Any]
Witness = Callable[[Any], Any]
Recover = Callable[[Any], Any]
Transport = Callable[[Any], Any]
Lift = Callable[[Any], Any]
Project = Callable[[Any], Any]


class PIEMainOperatorV10:
    core_version = "TYPED_OPERATOR_RING_v0_14"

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
    operator = PIEMainOperatorV10()
    effective = operator.effective_lambda_pack(interface_norm=1.0, reservoir_norm=0.5)
    fiber = operator.fiber_audit(
        left={"state": "x", "branch": 1},
        right={"state": "x", "branch": 2},
        comparator=lambda item: item["state"],
        witnesses=[lambda item: item["branch"]],
    )
    partition = operator.partition_residue(
        internal_open=("mode_route_invariant_completion_gate",),
        external_pressure=("recurring_universe_hypothesis",),
        next_seed=(),
    )
    closure = operator.epoch_close(
        partition=partition,
        new_distinction_next=1,
        delta_core=1,
        delta_route=1,
        faithful_transport_ok=False,
    )
    recover_dim_ok = operator.recover_dim(projection_recovers_face=True, carried_residue_available=True)
    recover_epoch_ok = operator.recover_epoch(next_epoch_present=True, historical_recoverability=False)
    loss = operator.epoch_selection_loss(
        structural_residue_norm=1.0,
        observable_delta_norm=0.5,
        heritage_break_count=0.0,
        unscrubbed_count=0.0,
    )
    mode = operator.mode_gate(
        action_stationary=True,
        stability_classified=True,
        epoch_loss_downhill=False,
        entropy_ok=True,
    )
    anchor_rerun_ready = operator.strict_anchor_rerun_ready(mode_status=mode, faithful_transport_ok=False)
    seed_2 = operator.seed_epoch(epoch_close_ok=closure.epoch_close, recover_epoch_ok=recover_epoch_ok)
    return {
        "core_version": operator.core_version,
        "canonical_invariant_count": len(CANONICAL_INVARIANTS),
        "lambda_effective": effective.__dict__,
        "fiber_audit": fiber.__dict__,
        "recoverability": {
            "recover_dim": recover_dim_ok,
            "recover_epoch": recover_epoch_ok,
        },
        "epoch_selection": {
            "loss_pie": loss,
            "mode": mode,
            "strict_anchor_rerun_ready": anchor_rerun_ready,
            "seed_2": seed_2,
        },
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
    print(json.dumps(demo_packet(), indent=2))

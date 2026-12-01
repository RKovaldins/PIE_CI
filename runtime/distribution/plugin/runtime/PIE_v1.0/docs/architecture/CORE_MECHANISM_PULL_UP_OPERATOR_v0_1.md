# Core Mechanism Pull-Up Operator v0.1

## Governing distinction

An upstream mechanism plan and a callable child realization may have the same structural description while differing operationally:

\[
\operatorname{PlanPresent}(F,r)=1
\not\Rightarrow
\operatorname{MechanismApplied}(F,r)=1.
\]

The missing state is:

\[
\operatorname{NeedsInstantiation}(F,r)
=
\operatorname{PlanPresent}(F,r)
\land
\neg\operatorname{MechanismApplied}(F,r).
\]

## Composition

The operator is a composition of three already-seated main tools:

\[
\boxed{
\operatorname{PullUp}_{F}
=
\operatorname{CoreUpdate}_{F}^{\rm local}
\circ
\operatorname{Abstract}_{Y}
\circ
\operatorname{Sort}_{2}
}
\]

1. \(\operatorname{Sort}_{2}\) preserves the distinction between a seated plan and an executed local instance.
2. \(\operatorname{Abstract}_{Y}\) recovers the already-seated upstream operator forced by the child audit.
3. \(\operatorname{CoreUpdate}_{F}^{\rm local}\) freezes the child parent, binds the operator locally, checks projection back to the parent, and carries residue.

The audit that forced the mechanism is not recreated:

\[
\operatorname{Audit}_{F}
=
\iota_F^{*}\operatorname{Audit}_{\rm source}.
\]

It is the same audit restricted and linked to the specific child floor.

## Cycle 19 realization

The Cycle 19 collision established:

\[
A\sim_{I_{\theta W}}B,
\qquad
A\not\sim_H B.
\]

The recovered foundation mechanism is the transported second-order separator already provided by `HessianIntegrate`. The child-local realization is:

\[
x\sim_{t+1}y
\iff
x\sim_t y
\land
\widetilde H_x=\widetilde H_y.
\]

This refines the quotient without selecting a winner or changing candidate weights. Forgetting the curvature coordinate projects the child back onto the original shared-readout parent class.

## Operational route

\[
\boxed{
\text{child obstruction}
\to
\text{plan/instance sort}
\to
\text{upstream mechanism recovery}
\to
\text{child binding}
\to
\text{inherited audit}
\to
\text{callable local instance}
}
\]

New tool derivation is only requested when no admitted upstream mechanism survives this recovery route.


## Post-Collision Temporal Pullback

The first pass may name only the locally visible obstruction. A later Hessian collision can expose the child-local operator role that the earlier vocabulary could not name. Label equality is therefore not the admission test.

\[
\operatorname{Compile}_{F}
=
\operatorname{PullUp}_{F}
\circ
\operatorname{TemporalPullback}
\circ
\operatorname{PrimitiveValidity}_{\mathbb P|_{Y=\mathrm{operator}}}
\]

The temporal pullback checks common ancestry, the fixed comparison bridge, preservation of the keep rule, absence of candidate-specific retuning, and causal order. It may return `temporally_recoverable_missing` even when the first-pass label differs from the later role.

## Bootstrap Boundary

The repair tool cannot certify its own admission.

\[
\operatorname{Valid}(\operatorname{AutoFix}_1)
=
\operatorname{EvaluatePrimitivePath}_{\mathbb P|_{Y=\mathrm{operator}}}
(\operatorname{AutoFix}_1)
\]

Only after the primitive generator returns an admissible path may the pull-up tool instantiate the recovered mechanism. An untyped primitive domain leaves the repair uninstantiated and carries the collision residue unchanged.
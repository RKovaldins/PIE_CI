# Main Tool Surface v0.8

This extends v0.7 with the self-projection primitive owner and its pressure-generated aperture.

## New core owner

\[
P_{\rm self\text{-}projection}
=
\left[
\Phi_{\rm ID/G/D}
\circ
\tau_{\rm split}
\circ
\mathcal W_{\Lambda,\beta,\zeta}
\right]_{\sim_I}
\]

\[
(\Lambda,\beta,\zeta)=(11/4,1/60,\sqrt2),
\qquad
(+1,0,-1)\leftrightarrow
(\operatorname{Identify},\operatorname{Generate},\operatorname{DescribeRecover})
\]

Owner:

- `operators/pie_main_operator_v1_12.py`
- `core/TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt`

Core update:

- `tools/compile_self_projection_primitive_core_update_package_v0_1.py`
- `tools/run_self_projection_primitive_core_update_audit_v0_1.py`
- `orchestrator/run_self_projection_primitive_core_update_sequence_v0_1.py`

Perturbation:

- `tools/run_self_projection_primitive_perturbation_v0_1.py`

Live instantiation:

- `orchestrator/run_pie_aperture_state_v0_1.py`

The declaration is now tick-zero seed only. Accumulated pressure descendants generate the active cut; rehydrate preserves that generated owner; projection and recoverability consume it.
from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "Perturbation",
        "symbol": "Perturb",
        "direct_read": "same wound class -> mobility or pinning threshold -> local reorganization strength -> backtrace to conservation floor",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
            abs_path("docs/architecture/TEN_BODY_RETURN_CORE_UPDATE_v0_1.md"),
            abs_path("docs/geometry/TYPED_EVENT_REORGANIZATION_GEOMETRY_v0_1.md"),
            abs_path("runs/self_projection_primitive_perturbation_v0_1/SELF_PROJECTION_PRIMITIVE_PERTURBATION_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_ten_body_return_perturbation_v0_1.py"),
            abs_path("tools/run_self_projection_primitive_perturbation_v0_1.py"),
            abs_path("EPOCH 6/specialized tools/run_epoch_6_residue_mobility_perturbation_v0_1.py"),
            abs_path("EPOCH 6/specialized tools/run_epoch_6_local_perturbation_backtrace_to_conservation_v0_1.py"),
        ],
    }
)

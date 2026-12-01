from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "NullAperture",
        "symbol": "NullAperture_A",
        "direct_read": "aperture-relative readability, kernel, ghost, higher-order, and compare/Hessian admission gate",
        "canonical_docs": [
            abs_path("docs/architecture/NULL_APERTURE_OPERATOR_v0_1.md"),
            abs_path("theorems/THEOREM_4_NULL_APERTURE_AND_COMPOSITIONAL_RECOVERY_CORRECTION_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("theorems/evidence/run_theorem_4_10_null_hessian_collision_v0_1.py"),
            abs_path("theorems/evidence/run_theorem_4_10_11_null_closure_collision_v0_2.py"),
            abs_path("tools/run_cross_lane_comparator_apparatus_v0_1.py"),
            abs_path("tools/run_cross_lane_hessian_upgrade_v0_1.py"),
        ],
    }
)

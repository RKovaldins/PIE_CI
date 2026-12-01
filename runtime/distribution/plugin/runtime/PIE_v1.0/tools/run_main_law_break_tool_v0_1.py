from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "LawBreak",
        "symbol": "LawBreak",
        "direct_read": "vary the claimed law face inside its admitted family and recover the invariant or boundary that resists the change",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_joint_dimensional_closure_break_v0_1.py"),
            abs_path("tools/run_identity_boundary_check_v0_2.py"),
        ],
    }
)

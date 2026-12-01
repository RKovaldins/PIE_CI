from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "UnoReverso",
        "symbol": "U_I",
        "direct_read": "family of inward reversals on the same invariant",
        "canonical_docs": [
            abs_path("docs/architecture/UNO_REVERSO_OPERATOR_FAMILY_v0_2.md"),
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_epoch_6_temporal_pullback_core_update_v0_1.py"),
            abs_path("tools/run_epoch_9_trigger_pullback_core_update_v0_1.py"),
        ],
    }
)

from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "CoreUpdate",
        "symbol": "CoreUpdate",
        "direct_read": "frozen parent -> forcing residue -> minimal lawful change -> self-audit -> recoverable promotion",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/compile_update_law_candidate_packet_v0_1.py"),
            abs_path("tools/run_update_law_self_audit_v0_5.py"),
        ],
    }
)

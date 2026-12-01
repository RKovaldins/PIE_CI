from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "Scrub",
        "symbol": "Scrub",
        "direct_read": "typed intake legality gate for symbols before core admission",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/compile_update_law_candidate_packet_v0_1.py"),
            abs_path("tools/compile_readability_core_update_package_v0_1.py"),
        ],
    }
)

from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "Abstract_Y",
        "symbol": "Abstract_Y",
        "direct_read": "export descendants relevant to target Y, sort them, recover the owner-class they force",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_runtime_ancestor_candidate_formalizer_v0_1.py"),
            abs_path("tools/run_runtime_singular_route_discovery_v0_1.py"),
        ],
    }
)

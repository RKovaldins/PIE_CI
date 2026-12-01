from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "Sort_2",
        "symbol": "Sort_2^H",
        "direct_read": "same-operation classes + real separators + ancestry edges + carried residue + Hessian-collision passports",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
            abs_path("docs/architecture/PIE_SELF_SORT_GENERATIVE_DESIGN_v0_1.md"),
            abs_path("docs/architecture/PIE_SELF_SORT_HESSIAN_REQUEST_EXTENSION_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("operators/pie_main_operator_v1_9.py"),
            abs_path("tools/run_pie_repository_sort_v0_4.py"),
            abs_path("tools/run_pie_self_sort_v0_5.py"),
            abs_path("orchestrator/run_pie_self_sort_v0_5.py"),
        ],
    }
)

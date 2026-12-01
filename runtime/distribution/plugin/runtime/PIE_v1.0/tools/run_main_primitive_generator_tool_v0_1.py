from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "PrimitiveGenerator",
        "symbol": "P_primitive",
        "direct_read": "target-indexed primitive-family recovery route -> local operator family for role Y -> carried residue",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_PRIMITIVE_GENERATOR_SEPARATOR_BINDING_v0_1.md"),
            abs_path("tools/MAIN_TOOL_SURFACE_v0_5.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_separator_generation_kernel_v0_1.py"),
            abs_path("operators/pie_main_operator_v1_9.py"),
        ],
    }
)

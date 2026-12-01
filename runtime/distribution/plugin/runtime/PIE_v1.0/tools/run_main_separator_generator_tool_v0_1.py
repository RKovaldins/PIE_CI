from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "SeparatorGenerator",
        "symbol": "SeparatorGenerator_Alias",
        "direct_read": "legacy local alias for the Y=separator face of PrimitiveGenerator",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_PRIMITIVE_GENERATOR_SEPARATOR_BINDING_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_separator_generation_kernel_v0_1.py"),
        ],
    }
)

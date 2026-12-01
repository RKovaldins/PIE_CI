from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "Vertere",
        "symbol": "Vertere",
        "direct_read": "type a token on both coordinates -> relation from the lexeme, position from the morphology -> carried residue where the source holds no position",
        "canonical_docs": [
            abs_path("instructions/TRANSLATION_CORRECTION_LEDGER_v0_1.md"),
            abs_path("docs/architecture/HONEST_SELF_IMPROVEMENT_HARNESS_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_latin_triad_translator_v0_1.py"),
            abs_path("tools/run_operator_derivation_primitive_generation_v0_1.py"),
        ],
    }
)

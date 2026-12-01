from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "CoreUpdate",
        "symbol": "CoreUpdate",
        "direct_read": "frozen parent -> forcing residue -> minimal lawful change -> self-audit -> recoverable promotion",
        "canonical_docs": [
            abs_path("docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
            abs_path("docs/architecture/TEN_BODY_RETURN_CORE_UPDATE_v0_1.md"),
            abs_path("candidates/self_projection_primitive_core_update_package_v0_1/SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_PACKAGE_v0_1.md"),
        ],
        "authoritative_scripts": [
            abs_path("orchestrator/run_core_update_sequence_v0_1.py"),
            abs_path("orchestrator/run_ten_body_return_core_update_sequence_v0_1.py"),
            abs_path("tools/compile_description_action_law_core_update_package_v0_1.py"),
            abs_path("tools/run_description_action_law_core_update_audit_v0_1.py"),
            abs_path("tools/compile_ten_body_return_core_update_package_v0_1.py"),
            abs_path("tools/run_ten_body_return_core_update_audit_v0_1.py"),
            abs_path("tools/compile_self_projection_primitive_core_update_package_v0_1.py"),
            abs_path("tools/run_self_projection_primitive_core_update_audit_v0_1.py"),
            abs_path("orchestrator/run_self_projection_primitive_core_update_sequence_v0_1.py"),
            abs_path("tools/run_update_law_self_audit_v0_5.py"),
        ],
    }
)

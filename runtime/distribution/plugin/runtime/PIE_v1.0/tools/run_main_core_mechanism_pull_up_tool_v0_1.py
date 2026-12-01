from __future__ import annotations

from tool_surface_common_v0_1 import abs_path, emit_surface


emit_surface(
    {
        "tool": "CoreMechanismPullUp",
        "symbol": "PullUp_F",
        "direct_read": (
            "child audit -> plan/instance distinction -> recover already-seated upstream core mechanism "
            "-> child-local callable instance using the same inherited audit"
        ),
        "canonical_docs": [
            abs_path("docs/architecture/CORE_MECHANISM_PULL_UP_OPERATOR_v0_1.md"),
            abs_path("tools/MAIN_TOOL_SURFACE_v0_7.md"),
        ],
        "authoritative_scripts": [
            abs_path("tools/run_core_mechanism_pull_up_v0_1.py"),
        ],
        "composed_surfaces": [
            abs_path("tools/run_main_sort_tool_v0_2.py"),
            abs_path("tools/run_main_abstraction_tool_v0_1.py"),
            abs_path("tools/run_main_core_update_tool_v0_2.py"),
        ],
    }
)


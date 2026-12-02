from __future__ import annotations

"""Expose the existing projection/fibre constructor through the core owner."""
import importlib.util
import sys
from pathlib import Path

_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_15.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load parent operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)
PIEMainOperatorV25 = _BASE.PIEMainOperatorV25


class PIEMainOperatorV26(PIEMainOperatorV25):
    """Existing-law composition; all inherited methods remain unchanged."""

    core_version = "TYPED_OPERATOR_RING_v0_37_PROJECTION_RECOVERY"
    legacy_core_version = PIEMainOperatorV25.core_version
    governing_core_parent = PIEMainOperatorV25.core_version
    legacy_operator_version = "PIEMainOperatorV25"

    @staticmethod
    def operator_ownership_map():
        mapping = dict(PIEMainOperatorV25.operator_ownership_map())
        mapping["projection_recovery"] = {
            "operator_surface": "PIEMainOperatorV26",
            "primitive_parent": "RatioConstruendi / RecoverableUnderstanding",
            "role": "bind available model projections and observation sources; invoke the existing affine fibre, action-closed frame, separating probes and quotient constructor",
            "claim_boundary": "finite rational-linear declared model; no unknown projection synthesis, new mathematical primitive or external execution",
        }
        return mapping

    @staticmethod
    def projection_recovery(payload, *, source_root=None):
        from pie_runtime.projection_recovery import recover_projection_class
        root = Path(source_root) if source_root is not None else Path(__file__).resolve().parents[1]
        result = recover_projection_class(payload, root=root)
        result["owner"] = "PIEMainOperatorV26.projection_recovery"
        result["core_version"] = PIEMainOperatorV26.core_version
        return result


__all__ = ["PIEMainOperatorV26"]

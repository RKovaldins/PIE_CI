"""Coupled review is an existing comparison instantiated at the core boundary."""
import importlib.util
from pathlib import Path
import sys

_PATH = Path(__file__).with_name("pie_main_operator_v1_16.py")
_SPEC = importlib.util.spec_from_file_location(_PATH.stem, _PATH)
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)
PIEMainOperatorV26 = _BASE.PIEMainOperatorV26


class PIEMainOperatorV27(PIEMainOperatorV26):
    core_version = "TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW"
    legacy_core_version = PIEMainOperatorV26.core_version
    governing_core_parent = PIEMainOperatorV26.core_version

    @staticmethod
    def operator_ownership_map():
        mapping = dict(PIEMainOperatorV26.operator_ownership_map())
        mapping["coupled_review"] = {
            "operator_surface": "PIEMainOperatorV27",
            "primitive_parent": "RatioConstruendi / comparison / recoverable execution",
            "role": "execute matched candidate, core and examiner probes; derive change, no-change or open residue",
            "claim_boundary": "finite declared probes; no new mathematical primitive or universal correctness"}
        return mapping

    @staticmethod
    def coupled_review(case_source, *, source_root=None, timeout_seconds=60):
        from pie_runtime.coupled_review import run_review
        result = run_review(case_source, root=source_root or Path(__file__).resolve().parents[1],
                            timeout_seconds=timeout_seconds)
        result.update(owner="PIEMainOperatorV27.coupled_review",
                      core_version=PIEMainOperatorV27.core_version)
        return result


__all__ = ["PIEMainOperatorV27"]

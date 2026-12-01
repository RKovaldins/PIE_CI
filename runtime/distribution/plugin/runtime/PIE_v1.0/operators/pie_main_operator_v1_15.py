from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_14.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)
PIEMainOperatorV24 = _BASE.PIEMainOperatorV24


def _runtime():
    name = "pie_runtime.recoverable_understanding"
    if name in sys.modules:
        return sys.modules[name]
    path = Path(__file__).resolve().parents[1] / "PIE_v2.0/Fin/pie_runtime/recoverable_understanding.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load recoverable-understanding runtime from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class PIEMainOperatorV25(PIEMainOperatorV24):
    """Candidate task-relative recovery owner; no inherited rule is rewritten."""

    core_version = "TYPED_OPERATOR_RING_v0_36_RECOVERABLE_UNDERSTANDING"
    legacy_core_version = PIEMainOperatorV24.core_version
    governing_core_parent = "TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE"
    legacy_operator_version = "PIEMainOperatorV24"
    runtime_owner_version = "RECOVERABLE_UNDERSTANDING_OWNER_v0_1_CANDIDATE"

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        mapping = dict(PIEMainOperatorV24.operator_ownership_map())
        mapping["recoverable_understanding"] = {
            "operator_surface": "PIEMainOperatorV25",
            "primitive_parent": "RatioConstruendi",
            "role": "retain task-relative faces and immutable sources; recover at the receiver; execute an admitted caller-bound continuation; append its actual consequences to a successor",
            "claim_boundary": "finite declared role/family; semantic candidate and source recovery are not semantic truth or inherited execution authority",
            "fibre_parent": "PIEMainOperatorV12.fiber_audit (inherited unchanged)",
        }
        return mapping

    @staticmethod
    def recoverable_understanding_validate(candidate: Mapping[str, Any], *, source_loader=None) -> dict[str, Any]:
        return _runtime().validate_candidate(candidate, source_loader=source_loader)

    @staticmethod
    def recoverable_understanding_recover(candidate: Mapping[str, Any], receiver: Mapping[str, Any], *, source_loader=None) -> dict[str, Any]:
        return _runtime().recover_for_receiver(candidate, receiver, source_loader=source_loader)

    @staticmethod
    def recoverable_understanding_continue(candidate: Mapping[str, Any], receiver: Mapping[str, Any], operation: Callable, *, source_loader=None) -> dict[str, Any]:
        return _runtime().continue_recovery(candidate, receiver, operation, source_loader=source_loader)

    @staticmethod
    def recoverable_understanding_successor(candidate: Mapping[str, Any], recovery: Mapping[str, Any], consequence: Mapping[str, Any], *, feedback: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
        return _runtime().build_successor(candidate, recovery, consequence, feedback=feedback)

    @staticmethod
    def recover_navigation_packet(packet_path: str, handles: Sequence[str | Mapping[str, Any]], *, expected_sha256: str) -> dict[str, Any]:
        return _runtime().recover_navigation_packet(packet_path, handles, expected_sha256=expected_sha256)


__all__ = ["PIEMainOperatorV25"]

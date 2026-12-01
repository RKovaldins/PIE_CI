from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]


def load_module(relative_path: str, name: str):
    path = PIE_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(
    "orchestrator/run_operational_demand_translation_v0_1.py",
    "test_explicit_comparison_contract_translator",
)


def comparison_field(text: str) -> dict:
    receipt = TRANSLATOR.build_receipt(text)
    return next(
        row
        for row in receipt["translation_form"]["domain_fields"]
        if row["field_id"] == "consequence_comparison_scale"
    )


def test_qec_equations_and_threshold_seat_local_comparison_contract() -> None:
    field = comparison_field(
        "The corrected fidelity is F_corrected = 1 - 3p^2 + 2p^3. "
        "The raw fidelity is F_raw = 1 - p. "
        "The corrected scheme improves fidelity compared with the raw channel for p < 1/2."
    )

    assert field["state"] == "SEATED"
    assert field["realization_diagnostic"]["class"] == "SUFFICIENT"
    contract = field["structural_prefill"]
    assert contract["binding"] == "EXPLICIT_SOURCE_COMPARISON_CONTRACT"
    assert contract["fallback_metric_used"] is False
    assert len(contract["equation_clauses"]) == 2
    assert any("p < 1/2" in clause for clause in contract["separator_clauses"])


def test_bare_compare_request_does_not_fake_a_completed_scale() -> None:
    field = comparison_field("Compare the clean evidence with the carried evidence.")

    assert field["state"] == "PARTIAL_REQUIRES_CONFIRMATION"
    assert field["realization_diagnostic"]["class"] == "UNDER_SPECIFIED"
    assert field["structural_prefill"]["seat_state"] == "PARTIAL_REQUIRES_CONFIRMATION"

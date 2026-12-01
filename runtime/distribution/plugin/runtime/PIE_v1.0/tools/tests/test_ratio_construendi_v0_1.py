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


FACTORY = load_module(
    "tools/run_ratio_construendi_v0_1.py",
    "test_ratio_construendi_factory",
)
FAILURE = load_module(
    "tools/run_failure_reintegrate_v0_1.py",
    "test_ratio_construendi_failure",
)
OPERATOR = load_module(
    "operators/pie_main_operator_v1_13.py",
    "test_ratio_construendi_operator",
).PIEMainOperatorV23


def packet(indicator: str) -> dict:
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": f"rho_test_{indicator}",
        "source_domain": "core",
        "residue_text": f"typed pressure for {indicator}",
        "forced_roles": ["invariant", "trajectory", "witness", "provenance", "residue"],
        "indicators": {indicator: True},
    }


def test_every_typed_obstruction_derives_one_bound_witness() -> None:
    for obstruction, action_class in FAILURE.ACTION_CLASS.items():
        receipt = FACTORY.build_receipt(
            packet(obstruction),
            primary_obstruction=obstruction,
            action_class=action_class,
        )
        assert receipt["survivor_routes"] == [f"Gamma::{action_class}"]
        assert receipt["witness"]["action_class"] == action_class
        assert receipt["witness"]["realization_state"] == "BOUND_OPERATIONAL_WITNESS"
        assert set(receipt["minimal_sufficient_pile"]) == set(OPERATOR.construction_constraints)


def test_failure_reintegrate_exports_construction_not_only_label() -> None:
    receipt = FAILURE.build_receipt(packet("under_specified"), input_path="INLINE::TEST")

    assert receipt["next_action_class"] == "operator_refinement"
    construction = receipt["ratio_construendi_receipt"]
    assert construction["owner"] == "PIEMainOperatorV23.ratio_construendi"
    assert construction["closure"] == "CONSTRUCTION_WITNESS_BOUND"
    assert receipt["compiled_next_pressure"]["construction_witness"]["bound_to"] == "rho_test_under_specified"
    assert "next_pressure" in receipt["compiled_next_pressure"]["valentia"]


def test_each_construction_constraint_blocks_one_counterfeit_route() -> None:
    rejected = {
        "invariant_preservation": "Gamma::invariant_break",
        "trajectory_accounting": "Gamma::shortcut",
        "witness_realization": "Gamma::description_only",
        "provenance_binding": "Gamma::unreceipted",
    }
    for constraint, route_id in rejected.items():
        receipt = FACTORY.build_receipt(
            packet("under_specified"),
            primary_obstruction="under_specified",
            action_class="operator_refinement",
            disabled_constraints=[constraint],
        )
        assert route_id in receipt["survivor_routes"]
        assert receipt["witness"] is None
        assert receipt["closure"] == "CONSTRUCTION_OPEN_CARRIED"


def test_diagnostic_fit_is_load_bearing() -> None:
    receipt = FACTORY.build_receipt(
        packet("under_specified"),
        primary_obstruction="under_specified",
        action_class="operator_refinement",
        disabled_constraints=["diagnostic_fit"],
    )

    assert len(receipt["survivor_routes"]) == len(receipt["action_owner_inventory"])
    assert receipt["witness"] is None


def test_preselected_action_cannot_override_pressure() -> None:
    try:
        FACTORY.build_receipt(
            packet("under_specified"),
            primary_obstruction="under_specified",
            action_class="seat_recovery",
        )
    except ValueError as error:
        assert "conflicts with RatioConstruendi route" in str(error)
    else:
        raise AssertionError("conflicting preselected action was accepted")


def test_residue_reentry_is_part_of_class_valentia() -> None:
    open_receipt = FACTORY.build_receipt(
        packet("under_specified"),
        primary_obstruction="under_specified",
        action_class="operator_refinement",
        residue_reentry=False,
    )

    assert "next_pressure" not in open_receipt["valentia"]["outward_ports"]
    assert "rho_construction_residue_reentry_disabled" in open_receipt["carried_residue"]
    assert open_receipt["closure"] == "CONSTRUCTION_OPEN_CARRIED"

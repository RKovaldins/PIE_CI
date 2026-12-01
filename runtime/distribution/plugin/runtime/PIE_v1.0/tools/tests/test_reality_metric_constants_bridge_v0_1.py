from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class RealityMetricConstantsBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metric_bridge = load_module(
            "test_reality_metric_constants_bridge",
            ROOT / "tools" / "run_reality_metric_constants_bridge_v0_1.py",
        )
        cls.failure = load_module(
            "test_failure_reintegrate_no_obstruction",
            ROOT / "tools" / "run_failure_reintegrate_v0_1.py",
        )
        cls.actuation = load_module(
            "test_close_one_actuation",
            ROOT / "orchestrator" / "run_pie_actuation_bridge_v0_1.py",
        )

    def test_bridge_seats_three_face_comparison_scale(self) -> None:
        receipt = self.metric_bridge.build_receipt(write=False)
        self.assertEqual(receipt["verdict"], "REALITY_METRIC_CONSTANTS_BRIDGE_SEATED")
        self.assertTrue(all(receipt["audit"].values()))
        seat = receipt["local_seat_instances"][0]
        self.assertEqual(seat["field_id"], "consequence_comparison_scale")
        self.assertEqual(seat["response"]["comparison_space"], "M_constants = M_m1 x M_m2 x M_m3")
        self.assertEqual(
            [row["face_id"] for row in seat["response"]["dimensions"]],
            ["m_1", "m_2", "m_3"],
        )

    def test_bridge_emits_law_governed_tamagotchi_packet(self) -> None:
        receipt = self.metric_bridge.build_receipt(write=False)
        packet = receipt["runtime_law_packet"]
        laws = {row["law_id"]: row for row in packet["laws"]}

        self.assertEqual(packet["operation_mode"], "LAW_GOVERNED_ROUTE_SYNTHESIS")
        self.assertEqual(
            packet["lost_equation_policy"],
            "DO_NOT_RECOVER_OR_INFER_AN_UNRECEIPTED_MASTER_EQUATION",
        )
        self.assertEqual(
            set(laws),
            {
                "complete_anchor_route_incidence",
                "shared_eleven_carrier_constraint",
                "bounded_readable_floor",
                "minimal_lawful_selection",
                "retained_whole_residue_carry",
            },
        )
        self.assertEqual(laws["shared_eleven_carrier_constraint"]["source_rule"], "11R = Omega")
        self.assertIn("every finite seated realization carries", laws["retained_whole_residue_carry"]["limit_read"])
        self.assertEqual(receipt["local_seat_instances"][0]["response"]["runtime_law_packet"], packet)

    def test_empty_failure_set_routes_to_close(self) -> None:
        receipt = self.failure.build_receipt(
            {
                "schema": "pie_residue_packet_v0_1",
                "residue_id": "rho_none",
                "source_domain": "language",
                "indicators": {},
            },
            "INLINE::TEST",
        )
        self.assertEqual(receipt["obstruction_classes"], [])
        self.assertEqual(receipt["next_action_class"], "close")
        self.assertEqual(receipt["verdict"], "NO_REINTEGRATION_REQUIRED")

    def test_close_one_accepts_only_filled_obstruction_free_face(self) -> None:
        receipt = self.actuation.build_receipt(
            "close",
            {"translation_form": {"domain_fields": []}, "residue_packet": None},
            {"seated": True, "carried_residue": []},
        )
        self.assertEqual(receipt["execution"]["primitive"], "Close_one")
        self.assertEqual(receipt["execution"]["closure"], "ACCEPTED")
        self.assertEqual(receipt["verdict"], "ACTUATED")


if __name__ == "__main__":
    unittest.main()

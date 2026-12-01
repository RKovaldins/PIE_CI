from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1] / "run_pie_repository_sort_v0_3.py"
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_3", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {TOOL}")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class RepositorySortV03Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        self.policy = self.root / "tools" / "policy.json"
        self.bindings = self.root / "tools" / "bindings.json"
        self.policy.write_text(
            json.dumps(
                {
                    "schema": "test",
                    "intent": {"system": "test", "sorting": "test", "compile_boundary": "test"},
                    "ignore": ["__pycache__"],
                    "declared_seats": [
                        {"id": "tools", "path": "tools", "role": "tools", "required": True}
                    ],
                    "allowed_root_files": [],
                    "provenance_prefixes": [],
                    "dynamic_rules": {
                        "epoch_tool_pattern": "^run_epoch_(\\d+)_.*\\.py$",
                        "theorem_pattern": "^THEOREM_(\\d+)_.*\\.(md|pdf)$",
                        "core_pattern": "^TYPED_OPERATOR_RING_.*\\.txt$",
                        "operator_pattern": "^pie_main_operator_.*\\.py$",
                    },
                    "mirror_registry": "tools/missing.json",
                    "large_file_hash_limit_bytes": 1000000,
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_binding(self, target: str, consumer: str) -> None:
        self.bindings.write_text(
            json.dumps(
                {
                    "bindings": [
                        {
                            "path": target,
                            "role": "active root contract",
                            "verified_consumers": [consumer],
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

    def test_verified_consumer_promotes_root_residue(self) -> None:
        (self.root / "anchor.md").write_text("anchor\n", encoding="utf-8")
        (self.root / "tools" / "consumer.py").write_text("open('anchor.md')\n", encoding="utf-8")
        self.write_binding("anchor.md", "tools/consumer.py")
        receipt = MODULE.build_receipt(self.root, self.policy, self.bindings)
        self.assertEqual(receipt["summary"]["sort_residue_count"], 0)
        self.assertEqual(receipt["summary"]["placement_counts"]["active_root_binding"], 1)

    def test_unverified_binding_does_not_erase_residue(self) -> None:
        (self.root / "anchor.md").write_text("anchor\n", encoding="utf-8")
        (self.root / "tools" / "consumer.py").write_text("pass\n", encoding="utf-8")
        self.write_binding("anchor.md", "tools/consumer.py")
        receipt = MODULE.build_receipt(self.root, self.policy, self.bindings)
        self.assertEqual(receipt["summary"]["sort_residue_count"], 1)

    def test_sorter_receipts_are_outside_the_candidate_field(self) -> None:
        run = self.root / "runs" / "pie_repository_sort_v0_99"
        run.mkdir(parents=True)
        (run / "self.json").write_text("{}\n", encoding="utf-8")
        self.bindings.write_text('{"bindings": []}\n', encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy, self.bindings)
        self.assertEqual(receipt["summary"]["artifact_count"], 2)

    def test_numbered_theorem_collision_receipt_stays_in_evidence(self) -> None:
        policy = json.loads(self.policy.read_text(encoding="utf-8"))
        policy["declared_seats"].append(
            {"id": "theorems", "path": "theorems", "role": "main theorem seat", "required": True}
        )
        self.policy.write_text(json.dumps(policy), encoding="utf-8")
        evidence = self.root / "theorems" / "evidence" / "collision"
        evidence.mkdir(parents=True)
        (evidence / "THEOREM_4_10_COLLISION_v0_1.md").write_text("evidence\n", encoding="utf-8")
        self.bindings.write_text('{"bindings": []}\n', encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy, self.bindings)
        self.assertEqual(receipt["summary"]["misplaced_count"], 0)
        self.assertEqual(receipt["summary"]["placement_counts"]["seated_evidence"], 1)


if __name__ == "__main__":
    unittest.main()

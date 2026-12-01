from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1] / "run_pie_repository_sort_v0_1.py"
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_1", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {TOOL}")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class RepositorySortTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        (self.root / "theorems").mkdir()
        self.policy_path = self.root / "tools" / "policy.json"
        policy = {
            "schema": "test",
            "intent": {"system": "test", "sorting": "test", "compile_boundary": "test"},
            "ignore": [".git", "tmp", "__pycache__"],
            "declared_seats": [
                {"id": "tools", "path": "tools", "role": "tools", "required": True},
                {"id": "theorems", "path": "theorems", "role": "theorems", "required": True},
                {"id": "exports", "path": "exports", "role": "exports", "required": False},
            ],
            "allowed_root_files": ["README.md"],
            "provenance_prefixes": ["CABBAGE UNIVERSE/theory"],
            "dynamic_rules": {
                "epoch_tool_pattern": "^run_epoch_(\\d+)_.*\\.py$",
                "theorem_pattern": "^THEOREM_(\\d+)_.*\\.(md|pdf)$",
                "core_pattern": "^TYPED_OPERATOR_RING_.*\\.txt$",
                "operator_pattern": "^pie_main_operator_.*\\.py$"
            },
            "mirror_registry": "tools/mirror.json",
            "large_file_hash_limit_bytes": 1000000,
        }
        self.policy_path.write_text(json.dumps(policy), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_epoch_tool_recovers_canonical_home(self) -> None:
        path = self.root / "tools" / "run_epoch_5_demo_v0_1.py"
        path.write_text("print('demo')\n", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        misplaced = receipt["misplaced_artifacts"]
        self.assertEqual(len(misplaced), 1)
        self.assertEqual(
            misplaced[0]["placement"]["canonical_path"],
            "EPOCH 5/specialized tools/run_epoch_5_demo_v0_1.py",
        )

    def test_declared_root_mirror_is_not_misplaced(self) -> None:
        path = self.root / "tools" / "run_epoch_5_demo_v0_1.py"
        path.write_text("print('demo')\n", encoding="utf-8")
        mirror = {
            "root_main_tool_duplicates": [
                {"duplicate_path": str(path)}
            ]
        }
        (self.root / "tools" / "mirror.json").write_text(json.dumps(mirror), encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        statuses = {
            item["placement"]["status"]
            for item in receipt["sort_residue"] + receipt["misplaced_artifacts"]
        }
        self.assertNotIn("misplaced", statuses)
        self.assertEqual(receipt["summary"]["placement_counts"]["lawful_mirror"], 1)

    def test_empty_seat_is_visible(self) -> None:
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        empty_paths = {item["path"] for item in receipt["empty_seats"]}
        self.assertIn("exports", empty_paths)
        self.assertEqual(
            next(item for item in receipt["empty_seats"] if item["path"] == "exports")["state"],
            "missing",
        )

    def test_exact_duplicates_and_real_same_name_distinctions_are_separate(self) -> None:
        left = self.root / "tools" / "same.txt"
        right_dir = self.root / "theorems" / "copy"
        right_dir.mkdir()
        right = right_dir / "same.txt"
        left.write_text("one", encoding="utf-8")
        right.write_text("one", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        self.assertEqual(receipt["summary"]["exact_content_class_count"], 1)

        right.write_text("two", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        self.assertEqual(receipt["summary"]["real_same_name_distinction_count"], 1)

    def test_version_family_exports_ancestry(self) -> None:
        (self.root / "tools" / "thing_v0_1.py").write_text("one", encoding="utf-8")
        (self.root / "tools" / "thing_v0_2.py").write_text("two", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        edges = receipt["sort_2"]["ancestry_edges"]
        self.assertTrue(any(edge["from_version"] == [0, 1] and edge["to_version"] == [0, 2] for edge in edges))


if __name__ == "__main__":
    unittest.main()

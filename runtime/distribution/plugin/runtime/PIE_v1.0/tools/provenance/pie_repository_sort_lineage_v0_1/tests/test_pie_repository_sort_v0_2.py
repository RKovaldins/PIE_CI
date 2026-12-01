from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[1] / "run_pie_repository_sort_v0_2.py"
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_2", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {TOOL}")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class RepositorySortV02Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        self.policy_path = self.root / "tools" / "policy.json"
        policy = {
            "schema": "test",
            "intent": {"system": "test", "sorting": "test", "compile_boundary": "test"},
            "ignore": [".git", "tmp", "__pycache__"],
            "declared_seats": [
                {"id": "tools", "path": "tools", "role": "tools", "required": True},
                {"id": "exports", "path": "exports", "role": "exports", "required": False},
            ],
            "allowed_root_files": ["README.md"],
            "provenance_prefixes": ["CABBAGE UNIVERSE/theory"],
            "dynamic_rules": {
                "epoch_tool_pattern": "^run_epoch_(\\d+)_.*\\.py$",
                "theorem_pattern": "^THEOREM_(\\d+)_.*\\.(md|pdf)$",
                "core_pattern": "^TYPED_OPERATOR_RING_.*\\.txt$",
                "operator_pattern": "^pie_main_operator_.*\\.py$",
            },
            "mirror_registry": "tools/mirror.json",
            "large_file_hash_limit_bytes": 1000000,
        }
        self.policy_path.write_text(json.dumps(policy), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_matching_epoch_runner_is_lawfully_seated(self) -> None:
        runner = self.root / "EPOCH 8" / "runner"
        runner.mkdir(parents=True)
        (runner / "run_epoch_8_cycle_v0_1.py").write_text("cycle\n", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        self.assertEqual(receipt["summary"]["placement_counts"]["epoch_local"], 1)
        self.assertEqual(receipt["summary"]["misplaced_count"], 0)
        self.assertEqual(receipt["summary"]["sort_residue_count"], 0)

    def test_epoch_core_candidate_is_not_promoted_to_root_core(self) -> None:
        core = self.root / "EPOCH 5" / "core"
        core.mkdir(parents=True)
        (core / "TYPED_OPERATOR_RING_v0_24_CANDIDATE.txt").write_text(
            "candidate\n", encoding="utf-8"
        )
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        self.assertEqual(receipt["summary"]["placement_counts"]["epoch_local"], 1)
        self.assertEqual(receipt["summary"]["misplaced_count"], 0)

    def test_cross_epoch_filename_is_a_real_separator(self) -> None:
        runner = self.root / "EPOCH 8" / "runner"
        runner.mkdir(parents=True)
        (runner / "run_epoch_9_cycle_v0_1.py").write_text("cycle\n", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        self.assertEqual(receipt["summary"]["misplaced_count"], 1)
        self.assertEqual(
            receipt["misplaced_artifacts"][0]["placement"]["canonical_path"],
            "EPOCH 9/specialized tools/run_epoch_9_cycle_v0_1.py",
        )

    def test_mirrors_do_not_create_fake_same_version_ancestry(self) -> None:
        (self.root / "tools" / "thing_v0_1.py").write_text("left\n", encoding="utf-8")
        mirror = self.root / "mirror"
        mirror.mkdir()
        (mirror / "thing_v0_1.py").write_text("left\n", encoding="utf-8")
        (self.root / "tools" / "thing_v0_2.py").write_text("right\n", encoding="utf-8")
        receipt = MODULE.build_receipt(self.root, self.policy_path)
        edges = receipt["sort_2"]["ancestry_edges"]
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["from_version"], [0, 1])
        self.assertEqual(len(edges[0]["from_paths"]), 2)
        self.assertEqual(edges[0]["to_version"], [0, 2])


if __name__ == "__main__":
    unittest.main()

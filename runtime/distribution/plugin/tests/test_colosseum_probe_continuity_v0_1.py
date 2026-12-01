"""Failed probes must preserve fresh IO and cannot borrow an older witness."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

V2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(V2 / "Fin"))
from pie_runtime import operation_adapters as adapters


class ProbeContinuityTests(unittest.TestCase):
    def test_failed_probe_keeps_fresh_diagnostic_and_immutable_ancestry(self):
        with tempfile.TemporaryDirectory(prefix="PIE probe continuity ") as raw:
            data = Path(raw)
            proof_dir = data / "precommissioning"
            proof_dir.mkdir()
            old = proof_dir / "modular-cold-proof.json"
            old.write_text(json.dumps({"returncode": 0, "stderr": "old success", "checks": {
                "fresh_compound_demand_recovers_colosseum": True}}), encoding="utf-8")
            old_bytes = old.read_bytes()
            env = {"PLUGIN_DATA": str(data), "PIE_SELF_SNAPSHOT_PROOF_PATH": ""}
            failed = subprocess.CompletedProcess([], 1, "fresh stdout", "fresh assertion failure")
            with patch.dict(os.environ, env), patch.object(adapters.subprocess, "run", return_value=failed):
                first = adapters.colosseum_plugin_self_snapshot({}, root=V2.parent)
                second = adapters.colosseum_plugin_self_snapshot({}, root=V2.parent)
            first_ref, second_ref = first["snapshot"]["probe"], second["snapshot"]["probe"]
            self.assertNotEqual(first_ref["path"], second_ref["path"])
            self.assertEqual(old.read_bytes(), old_bytes)
            proof = json.loads(Path(first_ref["path"]).read_text(encoding="utf-8"))
            self.assertEqual(proof["returncode"], 1)
            self.assertEqual(proof["stderr"], "fresh assertion failure")
            self.assertEqual(proof["checks"], {})
            self.assertFalse(proof["pilot_emitted_this_run"])
            self.assertEqual(adapters.file_digest(Path(first_ref["path"])), first_ref["sha256"])
            self.assertNotIn("R_relation_typing", first["snapshot"]["supported_faces"])

    def test_pilot_cannot_override_process_failure(self):
        with tempfile.TemporaryDirectory(prefix="PIE probe process ") as raw:
            def emit_pilot(*args, **kwargs):
                pilot = Path(kwargs["env"]["PIE_MODULAR_PROOF_PATH"])
                pilot.write_text(json.dumps({"plugin_root": str(V2 / "Fin/codex_plugin_pie_host_v0_1"),
                    "returncode": 0, "stdout": "pilot IO", "stderr": "pilot IO",
                    "checks": {"fresh_compound_demand_recovers_colosseum": True}}), encoding="utf-8")
                return subprocess.CompletedProcess([], 1, "process stdout", "process failure")
            with patch.dict(os.environ, {"PLUGIN_DATA": raw, "PIE_SELF_SNAPSHOT_PROOF_PATH": ""}), \
                    patch.object(adapters.subprocess, "run", side_effect=emit_pilot):
                output = adapters.colosseum_plugin_self_snapshot({}, root=V2.parent)
            proof = json.loads(Path(output["snapshot"]["probe"]["path"]).read_text(encoding="utf-8"))
            self.assertEqual(proof["returncode"], 1)
            self.assertEqual(proof["stderr"], "process failure")
            self.assertEqual(proof["pilot_receipt"]["returncode"], 0)
            self.assertNotIn("R_relation_typing", output["snapshot"]["supported_faces"])


if __name__ == "__main__":
    unittest.main()

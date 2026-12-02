"""Fixture controls for the adapter only; not a live relocation witness."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import bootstrap
import relocation_smoke
import runner

class RuntimeControls(unittest.TestCase):
    def test_checked_source_overlay_retains_binary_base(self):
        base, overlay = self.root / "base", self.root / "overlay"
        base.mkdir(); overlay.mkdir()
        (base / "model.bin").write_bytes(b"pinned model")
        (base / "TRANSFER_MANIFEST.json").write_text('{}')
        (overlay / "new.py").write_text("result = 7\n")
        manifest = {"schema":"pie-ci-source-overlay-v0.1","parent_archive_sha256":"a"*64,
                    "files":[{"path":"new.py","sha256":bootstrap.digest(overlay / "new.py")}]}
        (overlay / "OVERLAY_MANIFEST.json").write_text(json.dumps(manifest))
        receipt = bootstrap.apply_source_overlay(base,overlay,"a"*64)
        self.assertEqual((base / "model.bin").read_bytes(),b"pinned model")
        self.assertEqual((base / "new.py").read_text(),"result = 7\n")
        self.assertEqual(receipt["members"],1)

    def test_overlay_checks_all_sources_before_writing(self):
        base, overlay = self.root / "base", self.root / "overlay"
        base.mkdir(); overlay.mkdir()
        (overlay / "new.py").write_text("result = 7\n")
        manifest = {"schema":"pie-ci-source-overlay-v0.1","parent_archive_sha256":"a"*64,
                    "files":[{"path":"new.py","sha256":"0"*64}]}
        (overlay / "OVERLAY_MANIFEST.json").write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):
            bootstrap.apply_source_overlay(base,overlay,"a"*64)
        self.assertFalse((base / "new.py").exists())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_exact_authorized_envelope(self):
        q = {"question": "example", "scope": "owned", "context": {
            "execution_authorized": True, "intake": {"schema_id": "declared"}}}
        self.assertIs(runner.validate_request(q), q)
        for bad in [{}, {**q, "command": "invented"}, {**q, "context": {}},
                    {**q, "context": {"intake": {}, "execution_authorized": False}}]:
            with self.assertRaises(ValueError):
                runner.validate_request(bad)

    def test_preparation_is_not_execution(self):
        self.assertEqual(runner.result_state({"status": "NATIVE_ACTION_READY"}),
                         "NO_EXECUTION_WITNESS")
        self.assertEqual(runner.result_state({"routed_action": {"actual_consequence":
            {"passed": True, "executed_step_count": 0, "execution_witness": {"path": "x"}}}}),
            "NO_EXECUTION_WITNESS")

    def test_actual_success_and_failure(self):
        for passed, expected in [(True, "ACTUAL_RETURN"), (False, "ACTUAL_FAILURE")]:
            reply = {"routed_action": {"actual_consequence": {"passed": passed,
                "executed_step_count": 1, "execution_witness": {"path": "x", "sha256": "a"}}}}
            self.assertEqual(runner.result_state(reply), expected)

    def test_immutable_receipt(self):
        p = self.root / "receipt.json"
        runner.save_new(p, {"value": 1})
        with self.assertRaises(FileExistsError):
            runner.save_new(p, {"value": 2})
        self.assertEqual(runner.read(p), {"value": 1})

    def test_receiver_binding(self):
        plugin, field = self.root/"payload"/"plugin", self.root/"field"
        plugin.mkdir(parents=True)
        field.mkdir()
        (plugin/"mcp_proxy").mkdir()
        (plugin/"mcp_proxy/pie_mcp_proxy_v0_1.py").write_text("# fixture", encoding="utf-8")
        runner.save_new(plugin/"BUNDLE_MANIFEST.json", {"content_set_sha256": "fixture"})
        runner.save_new(plugin/"runtime.local.json", {"repository_root": str(field)})
        p = plugin/".mcp.json"
        server = {"command": "fixture", "args": [], "env": {
            "PLUGIN_ROOT": str(plugin), "PIE_REPOSITORY_ROOT": str(field)}}
        runner.save_new(p, {"mcpServers": {"pie-host-runtime": server}})
        self.assertEqual(runner.config(plugin)[2], field.resolve())
        server["env"]["PIE_REPOSITORY_ROOT"] = str(self.root/"wrong")
        p.write_text(json.dumps({"mcpServers": {"pie-host-runtime": server}}), encoding="utf-8")
        with self.assertRaises(ValueError):
            runner.config(plugin)

    def make_archive(self, extra=None):
        archive = self.root/"fixture.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for name in ("setup.py", "RELEASE.json", "plugin/BUNDLE_MANIFEST.json"):
                z.writestr("release/"+name, "fixture")
            if extra:
                z.writestr(extra, "bad")
        return archive, bootstrap.digest(archive)

    def test_verified_fresh_extraction(self):
        archive, expected = self.make_archive()
        dest = self.root/"new"
        self.assertEqual(bootstrap.stage(archive, expected, dest), dest/"release")
        with self.assertRaises(FileExistsError):
            bootstrap.stage(archive, expected, dest)

    def test_bad_archive_hash(self):
        archive, _ = self.make_archive()
        dest = self.root/"new"
        with self.assertRaises(ValueError):
            bootstrap.stage(archive, "0"*64, dest)
        self.assertFalse(dest.exists())

    def test_path_escape(self):
        archive, expected = self.make_archive("release/../../escape")
        dest = self.root/"new"
        with self.assertRaises(ValueError):
            bootstrap.stage(archive, expected, dest)
        self.assertFalse(dest.exists())

    def test_windows_path_escape(self):
        archive, expected = self.make_archive("release/..\\escape")
        with self.assertRaises(ValueError):
            bootstrap.stage(archive, expected, self.root/"new")

    def test_execution_receipt_hash_and_value(self):
        run_root = self.root/"run"
        run_root.mkdir()
        witness = run_root/"actual.json"
        witness.write_text("fixture witness", encoding="utf-8")
        expected = {"value": 11}
        ref = {"path": str(witness.resolve()), "sha256": bootstrap.digest(witness)}
        reply = {"state": "ACTUAL_RETURN", "reply": {"routed_action": {
            "actual_consequence": {"executed_step_count": 1, "passed": True,
                "execution_witness": ref, "output": {"output": expected}}}}}
        receipt = self.root/"receipt.json"
        runner.save_new(receipt, reply)
        self.assertEqual(relocation_smoke.actual_read(receipt, expected, run_root), ref)
        with self.assertRaises(RuntimeError):
            relocation_smoke.actual_read(receipt, {"value": 12}, run_root)
        witness.write_text("changed", encoding="utf-8")
        with self.assertRaises(RuntimeError):
            relocation_smoke.actual_read(receipt, expected, run_root)

if __name__ == "__main__":
    unittest.main()

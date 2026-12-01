import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "hooks/pie_startup_services_v0_1.py"
spec = importlib.util.spec_from_file_location("startup_services", MODULE)
startup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup)


class StartupTests(unittest.TestCase):
    def test_unconfigured_receivers_start_no_extra_services(self):
        with tempfile.TemporaryDirectory() as root, patch.object(startup.subprocess, "Popen") as spawn:
            self.assertEqual(startup.ensure_services(Path(root))["state"], "NOT_CONFIGURED")
            self.assertFalse(startup.kick_startup(Path(root), Path(root), "python"))
            spawn.assert_not_called()

    def test_existing_gremlin_is_reused(self):
        with patch.object(startup, "_gremlin_health", return_value={"identity":"resident", "pid":12}), patch.object(startup.subprocess,"Popen") as spawn:
            self.assertEqual(startup.ensure_gremlin({},Path("."))["action"],"REUSED")
            spawn.assert_not_called()

    def test_foreign_gremlin_refused(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root,"service.json").write_text(json.dumps({"pid":12,"identity":"owned"}))
            with patch.object(startup,"read_json",return_value={"pid":13,"identity":"other"}):
                with self.assertRaises(ValueError):startup._gremlin_health({"state_directory":root,"health_url":"http://127.0.0.1:1/health"})

    def test_running_tunnel_does_not_read_credential_or_spawn(self):
        status={"local":{"process_running":True},"runtime_state":"ready","healthy":True,"process":{"pid":42}}
        with patch.object(startup,"_tunnel_status",return_value=status), patch.object(startup,"protect_secret") as secret, patch.object(startup.subprocess,"run") as run:
            self.assertEqual(startup.ensure_tunnel({})["action"],"REUSED")
            secret.assert_not_called()
            run.assert_not_called()

    def test_foreign_tunnel_is_not_reused(self):
        returned=type("Return",(),{"returncode":0,"stdout":json.dumps({"process":{"tunnel_id":"other"}})})()
        with patch.object(startup.subprocess,"run",return_value=returned):
            with self.assertRaises(ValueError):
                startup._tunnel_status({"client":"client","alias":"pie","tunnel_id":"owned"})

    def test_one_service_failure_does_not_suppress_the_other(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root,"startup-services.json").write_text(json.dumps({"schema":"pie-codex-startup-services-v0.1","gremlin":{"enabled":True},"tunnel":{"enabled":True}}))
            with patch.object(startup,"ensure_gremlin",side_effect=RuntimeError("failed")), patch.object(startup,"ensure_tunnel",return_value={"state":"READY"}) as tunnel:
                result=startup.ensure_services(Path(root))
                self.assertEqual(result["state"],"DEGRADED")
                self.assertEqual(result["services"]["tunnel"]["state"],"READY")
                tunnel.assert_called_once()

    def test_health_cannot_target_external_hosts(self):
        with self.assertRaises(ValueError):startup.read_json("http://example.com/health")

    @unittest.skipUnless(os.name=="nt","Windows user-bound credential")
    def test_dpapi_roundtrip(self):
        clear=b"synthetic-test-credential"
        encrypted=startup.protect_secret(clear)
        self.assertNotIn(clear,encrypted)
        self.assertEqual(startup.protect_secret(encrypted,decrypt=True),clear)


if __name__ == "__main__":unittest.main()

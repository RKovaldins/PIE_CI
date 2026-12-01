from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
HOOK_PATH = PLUGIN_ROOT / "hooks" / "pie_session_start_v0_1.py"
LAUNCHER_PATH = PLUGIN_ROOT / "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SessionStartTests(unittest.TestCase):
    def test_session_start_builds_codex_owned_backend_command(self):
        hook = _load(HOOK_PATH, "pie_session_start_hook")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plugin_root = root / "plugin"
            plugin_root.mkdir()
            bundled_launcher = plugin_root / "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"
            bundled_launcher.parent.mkdir(parents=True)
            shutil.copy2(LAUNCHER_PATH, bundled_launcher)
            (plugin_root / "runtime.local.json").write_text(
                json.dumps({"python": sys.executable}), encoding="utf-8"
            )
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PIE_ASSISTANT_HOST", None)
                os.environ.pop("PIE_ASSISTANT_PORT", None)
                command = hook._backend_command(plugin_root, root / "plugin-data")

            self.assertEqual(command[1], str(bundled_launcher.resolve()))
            self.assertEqual(command[2:7], ["start", "--host", "127.0.0.1", "--port", "27631"])
            self.assertEqual(command[7], "--run-root")
            self.assertEqual(Path(command[8]), (root / "plugin-data" / "backend").resolve())

    def test_launcher_service_paths_are_disjoint(self):
        launcher = _load(LAUNCHER_PATH, "pie_backend_launcher")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            codex = launcher._service_paths(root / "codex")
            claude = launcher._service_paths(root / "claude")

            self.assertNotEqual(codex["state"], claude["state"])
            self.assertNotEqual(codex["stop"], claude["stop"])
            self.assertNotEqual(codex["stdout"], claude["stdout"])
            self.assertNotEqual(codex["stderr"], claude["stderr"])

    def test_stopped_receipt_cannot_become_alive_through_pid_reuse(self):
        launcher = _load(LAUNCHER_PATH, "pie_backend_launcher_stopped_state")
        self.assertFalse(launcher._service_alive({"state":"STOPPED", "pid":os.getpid()}))


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
HOOK_PATH = PLUGIN_ROOT / "hooks" / "pie_session_start_v0_1.py"
LAUNCHER_PATH = PLUGIN_ROOT.parent / "tools" / "run_pie_development_assistant_v0_1.py"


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
            (plugin_root / ".mcp.json").write_text(json.dumps({
                "mcpServers": {"pie-host-runtime": {"cwd": str(PLUGIN_ROOT.parents[1])}}
            }), encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PIE_ASSISTANT_HOST", None)
                os.environ.pop("PIE_ASSISTANT_PORT", None)
                command = hook._backend_command(plugin_root, root / "plugin-data")

            self.assertEqual(command[1], str(LAUNCHER_PATH))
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


if __name__ == "__main__":
    unittest.main()

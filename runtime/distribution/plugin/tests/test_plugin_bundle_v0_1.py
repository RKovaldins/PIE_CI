from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class PluginBundleTests(unittest.TestCase):
    def test_explicit_runtime_output_is_not_executable_source_ancestry(self):
        sys.path.insert(0, str(PLUGIN.parent))
        from pie_runtime.operation_catalogue import source_links
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            output, source = root / "live.json", root / "schema.json"
            output.write_text("{}")
            source.write_text("{}")
            script = root / "tool.py"
            script.write_text("from pathlib import Path\nHERE=Path(__file__).resolve().parent\n"
                              "HEARTBEAT=HERE / 'live.json'\nSCHEMA=HERE / 'schema.json'\n"
                              "PIE_OUTPUT_PATHS=('HEARTBEAT',)\n")
            _, links = source_links(script, root)
            self.assertEqual(links, [source.resolve()])

    def setUp(self):
        self.proxy = load(PLUGIN / "mcp_proxy/pie_mcp_proxy_v0_1.py", "pie_bundle_proxy_test")

    def test_entry_points_are_plugin_relative(self):
        config = json.loads((PLUGIN / ".mcp.json").read_text())
        for server in config["mcpServers"].values():
            self.assertEqual(server["cwd"], "./")
            for arg in server["args"]:
                self.assertTrue(arg.startswith("./"))
                self.assertTrue((PLUGIN / arg).is_file())

    def test_all_declared_execution_roots_are_present_in_bundle(self):
        source=PLUGIN.parents[1]
        for relative in ('tools','PIE_v2.0/tools','PIE_v2.0/Fin/tools'):
            location=source.parent/relative
            for path in location.glob('*.py'):
                with self.subTest(source=str(path)):
                    self.assertTrue((PLUGIN/'runtime/PIE_v1.0'/relative/path.name).is_file())

    def test_storage_cannot_select_source_tree(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            v1 = base / "real-plugin/runtime/PIE_v1.0"
            (v1 / "PIE_v2.0").mkdir(parents=True)
            run = base / "unrelated/AppData/LocalCache/backend"
            status = {"lemma_cache":{"index_path":str(run / "lemma-cache/index.json")},
                      "system_reference":{"core":{"path":str(v1 / "core/core.txt")},
                                          "operators":{"path":str(v1 / "operators/operators.py")}}}
            with patch.object(self.proxy, "_http", return_value=status):
                roots = self.proxy._backend_roots()
            self.assertEqual(roots, (run.resolve(), (v1 / "PIE_v2.0").resolve(), v1.resolve()))

    def test_storage_only_status_is_rejected(self):
        with patch.object(self.proxy, "_http", return_value={"lemma_cache":{"index_path":"arbitrary/cache/index.json"}}):
            with self.assertRaisesRegex(RuntimeError, "no source binding"):
                self.proxy._backend_roots()

    def test_mismatched_host_root_is_rejected(self):
        with patch.dict(os.environ, {"PLUGIN_ROOT":str(PLUGIN / "not-the-installed-plugin")}):
            with self.assertRaisesRegex(RuntimeError, "disagrees"):
                self.proxy._plugin_root()

    def test_no_escape_or_repository_fallback(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PLUGIN_ROOT", None)
            for name in ("../outside.py", "missing_component.py"):
                with self.assertRaisesRegex(RuntimeError, "missing/escaped"):
                    self.proxy._bundled_file(name)

    def test_relocated_translator_without_backend_or_source_repo(self):
        with tempfile.TemporaryDirectory(prefix="PIE unrelated AppData ") as raw:
            root = Path(raw) / "installed plugin"
            proxy_file = root / "mcp_proxy/pie_mcp_proxy_v0_1.py"
            proxy_file.parent.mkdir(parents=True)
            shutil.copy2(PLUGIN / "mcp_proxy/pie_mcp_proxy_v0_1.py", proxy_file)
            shutil.copy2(PLUGIN / "mcp_proxy/pie_native_capabilities_v0_1.py", proxy_file.with_name("pie_native_capabilities_v0_1.py"))
            shutil.copy2(PLUGIN / "mcp_proxy/pie_project_runtime_v0_1.py", proxy_file.with_name("pie_project_runtime_v0_1.py"))
            for relative in ("runtime/PIE_v1.0/PIE_v2.0/tools/run_pie_universal_translation_v0_1.py",
                             "runtime/PIE_v1.0/PIE_v2.0/piles/serena_nl_translation_v0_1/OPERATION_GLOSSARY_TYPED_v0_1.json"):
                dest = root / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PLUGIN / relative, dest)
            proxy = load(proxy_file, "pie_relocated_proxy_test")
            with patch.dict(os.environ, {"PLUGIN_ROOT":str(root), "PLUGIN_DATA":str(Path(raw) / "other-data")}), \
                 patch.object(proxy, "_http", side_effect=AssertionError("translator must not consult backend roots")):
                result = proxy._translate_packet({"mode":"operation", "query":"composition"})
            self.assertIn("translation", result)
            self.assertNotIn("failed", json.dumps(result).lower())

    def test_session_start_selects_bundled_launcher(self):
        hook = load(PLUGIN / "hooks/pie_session_start_v0_1.py", "pie_bundled_hook_test")
        with tempfile.TemporaryDirectory() as raw:
            with patch.dict(os.environ, {"PIE_RUNTIME_PYTHON":sys.executable}):
                command = hook._backend_command(PLUGIN, Path(raw))
            self.assertEqual(Path(command[1]), PLUGIN / "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py")
            self.assertEqual(Path(command[-1]), (Path(raw) / "backend").resolve())

    def test_field_binding_cannot_select_executable_implementations(self):
        backend = (PLUGIN / "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/development_assistant.py").read_text(encoding="utf-8")
        self.assertIn("FIELD_V1_ROOT = Path(os.environ.get('PIE_REPOSITORY_ROOT') or RUNTIME_V1_ROOT).resolve()", backend)
        self.assertIn('core_path = RUNTIME_V1_ROOT / "core/', backend)
        self.assertIn('operator_path = RUNTIME_V1_ROOT / "operators/', backend)
        self.assertIn('expected = RUNTIME_V1_ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py"', backend)
        self.assertIn('matched_chart_hessians(dict(step_context["chart_pair"]),root=RUNTIME_V1_ROOT)', backend)
        self.assertNotIn('expected = PIE_V1_ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py"', backend)

    def test_fresh_proxy_from_unrelated_cwd(self):
        messages = [{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}},
                    {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"pie_translate_packet","arguments":{"mode":"operation","query":"composition"}}}]
        env = dict(os.environ)
        env.pop("PLUGIN_ROOT", None)
        with tempfile.TemporaryDirectory() as raw:
            run = subprocess.run([sys.executable, str(PLUGIN / "mcp_proxy/pie_mcp_proxy_v0_1.py")],
                input="\n".join(map(json.dumps, messages))+"\n", text=True, encoding="utf-8", capture_output=True, cwd=raw, env=env, timeout=25)
        self.assertEqual(run.returncode, 0, run.stderr)
        replies = [json.loads(line) for line in run.stdout.splitlines()]
        response = next(row for row in replies if row.get("id") == 2)
        self.assertNotIn("error", response)
        self.assertFalse(response["result"].get("isError"), response)

    def test_relocated_protected_solver_and_its_worker(self):
        with tempfile.TemporaryDirectory(prefix="PIE ZP relocation ") as raw:
            root = (Path(raw) / "plugin").resolve()
            root.mkdir()
            for name in ("mcp_proxy",):
                shutil.copytree(PLUGIN / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))
            for name in (".mcp.json", "runtime.local.json"):
                shutil.copy2(PLUGIN / name, root / name)
            for name in ("runtime/tools/mcp-solver-v3/src", "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime", "runtime/PIE_v1.0/PIE_v2.0/Fin/factorio_factory"):
                shutil.copytree(PLUGIN / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))
            for name in ("core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt", "operators/pie_main_operator_v1_14.py"):
                target = root / "runtime/PIE_v1.0" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PLUGIN / "runtime/PIE_v1.0" / name, target)
            messages = [{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"relocated ZP test","version":"1"}}},
                        {"jsonrpc":"2.0","method":"notifications/initialized"},
                        {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_model","arguments":{"index":0}}},
                        {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"solve_model","arguments":{"timeout":10}}}]
            env = {**os.environ, "PLUGIN_ROOT":str(root)}
            run = subprocess.run([sys.executable, str(root / "mcp_proxy/pie_system_solver_v0_1.py")],
                input="\n".join(map(json.dumps,messages))+"\n", encoding="utf-8", capture_output=True, cwd=raw, env=env, timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            replies = {r["id"]:r for r in map(json.loads,run.stdout.splitlines()) if "id" in r}
            self.assertIn(str(root).replace("\\", "/"), replies[2]["result"]["content"][0]["text"].replace("\\\\", "/"))
            import ast
            solved = ast.literal_eval(replies[3]["result"]["content"][0]["text"])
            self.assertEqual(solved["status"],"success",solved)
            self.assertTrue(solved["satisfiable"])

    @unittest.skipUnless(os.environ.get("PIE_TEST_COLD_BACKEND") == "1", "explicit cold-start test")
    def test_cold_bundled_backend_from_unrelated_cwd(self):
        import urllib.request
        with tempfile.TemporaryDirectory(prefix="PIE cold backend ") as raw:
            with socket.socket() as listener:
                listener.bind(("127.0.0.1",0))
                port = listener.getsockname()[1]
            launcher = PLUGIN / "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"
            python = self.proxy._runtime_python()
            common = ["--host","127.0.0.1","--port",str(port),"--run-root",str(Path(raw) / "data")]
            env = {**os.environ, "PYTHONUTF8":"1", "PIE_BUNDLE_DIGEST":"cold-start-test"}
            try:
                run = subprocess.run([str(python),str(launcher),"start",*common,"--wait-seconds","180"],
                    cwd=raw,env=env,capture_output=True,encoding="utf-8",timeout=190)
                diagnostics = ""
                for name in ("service-state.json","service.stderr.log","service.stdout.log"):
                    path = Path(raw) / "data" / name
                    if path.is_file():
                        diagnostics += "\n" + name + "\n" + path.read_text(encoding="utf-8")[-4000:]
                self.assertEqual(run.returncode,0,run.stderr+run.stdout+diagnostics)
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/status",timeout=5) as response:
                    status=json.load(response)
                self.assertEqual(status["state"],"READY")
                self.assertEqual(Path(status["path_bindings"]["pie_v1_root"]),PLUGIN / "runtime/PIE_v1.0")
                self.assertEqual(status["path_bindings"]["bundle_sha256"],"cold-start-test")
                self.assertIn("dual_qwen",status["qwen_generation"])
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/query",
                    data=json.dumps({"question":"Route one bounded plugin test task", "scope":"cold_bundle_route", "context":{}, "execute_tools":False}).encode("utf-8"),
                    headers={"Content-Type":"application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(request,timeout=30) as response:
                    routed=json.load(response)
                self.assertEqual(routed.get("schema"),"pie-development-route-only-v0.1",routed)
                self.assertTrue(str(routed.get("cell_id") or "").startswith("pie-cell::"),routed)
                self.assertIn("cell_boundary",routed,routed)
                self.assertNotIn("error",routed,routed)
            finally:
                subprocess.run([str(python),str(launcher),"stop",*common,"--wait-seconds","30"],
                    cwd=raw,env=env,capture_output=True,encoding="utf-8",timeout=40)
                # STOPPED can be written before the interpreter releases its
                # inherited log handles. Await this test's process exit before
                # TemporaryDirectory tries to remove those files on Windows.
                state_path = Path(raw) / "data/service-state.json"
                if os.name == "nt" and state_path.is_file():
                    import ctypes
                    from ctypes import wintypes
                    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
                    kernel.OpenProcess.restype = wintypes.HANDLE
                    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
                    kernel.WaitForSingleObject.restype = wintypes.DWORD
                    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
                    state = json.loads(state_path.read_text(encoding="utf-8"))
                    handle = kernel.OpenProcess(0x00100000, False, int(state["pid"]))
                    if handle:
                        try:
                            self.assertEqual(kernel.WaitForSingleObject(handle, 60000), 0,
                                             "test backend did not exit after stop")
                        finally:
                            kernel.CloseHandle(handle)


if __name__ == "__main__":
    unittest.main()

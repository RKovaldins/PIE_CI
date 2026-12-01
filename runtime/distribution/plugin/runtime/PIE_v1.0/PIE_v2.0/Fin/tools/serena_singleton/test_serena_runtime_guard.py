"""Small regression set, no repo crawling or model generation."""
import concurrent.futures
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

spec = importlib.util.spec_from_file_location("serena_runtime_guard", Path(__file__).with_name("serena_runtime_guard.py"))
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class GuardTests(unittest.TestCase):
    def test_cache_read_never_restarts_dead_or_unrelated_servers(self):
        selected = Mock(); selected.is_running.return_value = True
        dead = Mock(); dead.is_running.return_value = False
        manager = SimpleNamespace(_language_servers={'selected': selected, 'dead': dead},
            _get_suitable_language_server=Mock(return_value=selected))
        token = guard.QUERY_SCOPE.set(('search_for_pattern', 'paper.pdf'))
        try:
            guard.save_running_caches(manager)
        finally:
            guard.QUERY_SCOPE.reset(token)
        selected.save_cache.assert_not_called()
        manager._get_suitable_language_server.assert_not_called()
        token = guard.QUERY_SCOPE.set(('find_symbol', 'source.py'))
        try:
            guard.save_running_caches(manager)
        finally:
            guard.QUERY_SCOPE.reset(token)
        selected.save_cache.assert_called_once()
        dead.save_cache.assert_not_called()
        manager._get_suitable_language_server.assert_called_once_with('source.py')
        guard.save_running_caches(manager)
        self.assertEqual(selected.save_cache.call_count, 2)
        dead.save_cache.assert_not_called()

    def powershell_functions(self, body):
        launcher = Path(__file__).with_name("ensure_serena.ps1").resolve()
        prefix = r'''
$ErrorActionPreference = 'Stop'
$path = '__SOURCE__'
$tokens = $null; $parseErrors = $null
$ast = [Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count) { throw ($parseErrors | Out-String) }
$definitions = $ast.FindAll({ param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] }, $true)
foreach ($definition in $definitions) { Invoke-Expression $definition.Extent.Text }
'''.replace("__SOURCE__", str(launcher).replace("'", "''"))
        run = subprocess.run(["powershell.exe", "-NoProfile", "-Command", prefix + body],
                             capture_output=True, text=True, timeout=25)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    @unittest.skipUnless(os.name == "nt", "Windows receiver startup")
    def test_startup_budget_preserves_other_configuration_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as raw:
            config = Path(raw) / "config.toml"
            original = '[other]\nvalue = "synthetic-preserve-me"\n\n[mcp_servers.serena]\nurl = "http://127.0.0.1:9121/mcp"\n\n[mcp_servers.other]\nurl = "https://example.invalid"\n'
            config.write_text(original)
            location = str(config).replace("'", "''")
            backup = str(Path(raw) / "before").replace("'", "''")
            self.powershell_functions(f"Set-SerenaStartupBudget -ConfigPath '{location}' -BackupRoot '{backup}'\nSet-SerenaStartupBudget -ConfigPath '{location}' -BackupRoot '{backup}'")
            changed = config.read_text()
            self.assertEqual(changed.replace('startup_timeout_sec = 240\n', ''), original)
            self.assertEqual((Path(raw) / 'before/config.toml.before').read_text(), original)
            config.write_text(original.replace('[mcp_servers.serena]\n', '[mcp_servers.serena]\nstartup_timeout_sec = 999\n'))
            before = config.read_bytes()
            self.powershell_functions(f"Set-SerenaStartupBudget -ConfigPath '{location}' -BackupRoot '{backup}'")
            self.assertEqual(config.read_bytes(), before)

    @unittest.skipUnless(os.name == "nt", "Windows receiver startup")
    def test_startup_budget_does_not_enable_disabled_or_retarget_foreign_serena(self):
        with tempfile.TemporaryDirectory() as raw:
            config = Path(raw) / "config.toml"
            for body in ['url = "http://127.0.0.1:9999/mcp"', 'url = "http://127.0.0.1:9121/mcp"\nenabled = false']:
                config.write_text('[mcp_servers.serena]\n' + body + '\n')
                before = config.read_bytes()
                location = str(config).replace("'", "''")
                backup = str(Path(raw) / "before").replace("'", "''")
                self.powershell_functions(f"$refused = $false; try {{ Set-SerenaStartupBudget -ConfigPath '{location}' -BackupRoot '{backup}' }} catch {{ $refused = $true }}; if (-not $refused) {{ throw 'expected refusal' }}")
                self.assertEqual(config.read_bytes(), before)

    @unittest.skipUnless(os.name == "nt", "Windows receiver startup")
    def test_scheduled_owner_is_per_user_non_elevated_and_single_instance(self):
        self.powershell_functions(r'''
Import-Module ScheduledTasks
$taskName = 'PIE-Serena-test-only'; $taskDescription = 'unit owner'; $script:PSCommandPath = $path
function Get-ScheduledTask { param($TaskName, $ErrorAction) return $null }
function Register-ScheduledTask {
    param($TaskName, $Action, $Trigger, $Principal, $Settings, $Description, [switch]$Force)
    $script:registered = $PSBoundParameters
}
Register-SerenaAutostart
$r = $script:registered
if ($r.TaskName -ne $taskName -or $r.Description -ne $taskDescription) { throw 'wrong task owner' }
$principalId = $r.Principal.UserId
$principalSid = if ($principalId -like 'S-1-*') { $principalId } else { ([Security.Principal.NTAccount]::new($principalId)).Translate([Security.Principal.SecurityIdentifier]).Value }
if ($principalSid -ne [Security.Principal.WindowsIdentity]::GetCurrent().User.Value) { throw 'wrong user' }
if ($r.Principal.RunLevel -eq 'Highest') { throw 'unnecessary elevation' }
if ($r.Settings.MultipleInstances -ne 'IgnoreNew') { throw 'duplicate owners allowed' }
if ($r.Settings.ExecutionTimeLimit -ne 'PT0S') { throw 'persistent owner has a kill deadline' }
if ($r.Action.Arguments -notmatch '-Serve$' -or $r.Action.Arguments -notmatch '-File "') { throw 'not the existing hidden HTTP owner' }
''')

    @unittest.skipUnless(os.name == "nt", "Windows receiver startup")
    def test_foreign_task_is_never_overwritten(self):
        self.powershell_functions(r'''
$taskName = 'PIE-Serena-test-only'; $taskDescription = 'unit owner'
function Get-ScheduledTask { param($TaskName, $ErrorAction) [pscustomobject]@{Description='foreign'} }
function Register-ScheduledTask { throw 'must not register' }
$refused = $false
try { Register-SerenaAutostart } catch { if ($_.Exception.Message -like 'Refusing to replace foreign*') { $refused = $true } else { throw } }
if (-not $refused) { throw 'foreign task was accepted' }
''')

    def test_scope_and_expansion(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            (root / "source").mkdir()
            (root / "source/a.py").write_text("def a(): pass\n")
            self.assertEqual(guard.validate_target(root, "source/a.py"), root / "source/a.py")
            self.assertEqual(guard.validate_target(root, "source"), root / "source")
            for bad in ("", ".", "../outside", str(root)):
                with self.assertRaises(ValueError):
                    guard.validate_target(root, bad)
            with self.assertRaisesRegex(ValueError, "SPLIT_SOURCE_CONE"):
                guard.validate_target(root, "source", max_files=0)
            (root / "source/runtime").mkdir()
            (root / "source/runtime/copy.py").write_text("# exact archived access remains possible")
            with self.assertRaisesRegex(ValueError, "runtime mirror"):
                guard.validate_target(root, "source")
            self.assertTrue(guard.validate_target(root, "source/runtime/copy.py").is_file())

    def test_timeout_does_not_release_real_worker(self):
        started, release = threading.Event(), threading.Event()
        calls = []
        def work():
            started.set()
            release.wait(2)
            calls.append("finished")
            return "actual result"
        task = SimpleNamespace(future=concurrent.futures.Future(), name="blocked", timeout=1, _function=work)
        guard.guarded_task_start(task)
        self.assertTrue(started.wait(1))
        with self.assertRaises(concurrent.futures.TimeoutError):
            task.future.result(timeout=0.01)
        self.assertFalse(task.future.cancel())
        self.assertFalse(task._pie_finished.is_set())
        waiter = threading.Thread(target=lambda: (guard.guarded_task_wait(task), calls.append("released")))
        waiter.start()
        time.sleep(0.02)
        self.assertEqual(calls, [])
        release.set()
        waiter.join(2)
        self.assertEqual(calls, ["finished", "released"])

    def test_cancelled_queued_task_has_no_effect(self):
        task = SimpleNamespace(future=concurrent.futures.Future(), name="cancelled", timeout=1,
                               _function=lambda: self.fail("cancelled work executed"))
        task.future.cancel()
        guard.guarded_task_start(task)
        self.assertTrue(guard.guarded_task_wait(task))

    def test_hard_timeout_requests_process_retirement(self):
        class NeverFinished:
            def wait(self, budget):
                self.budget = budget
                return False
        event = NeverFinished()
        codes = []
        self.assertFalse(guard.guarded_task_wait(SimpleNamespace(timeout=2, name="stuck", _pie_finished=event), codes.append))
        self.assertEqual(codes, [75])
        self.assertEqual(event.budget, 17)

    def test_installed_integration_contract(self):
        from serena.tools.tools_base import Tool
        guard.install_guards()
        fake = SimpleNamespace(get_name=lambda: "find_symbol",
                               agent=SimpleNamespace(get_active_project=lambda: SimpleNamespace(project_root=str(Path(__file__).parent))))
        self.assertIn("BIND_SOURCE_TARGET", Tool.apply_ex(fake, relative_path=""))
        from serena.task_executor import TaskExecutor
        executor = TaskExecutor("test-serial-dispatch")
        token = guard.QUERY_SCOPE.set(('find_symbol', 'request_A.py'))
        a = executor.issue_task(lambda: guard.QUERY_SCOPE.get(), name='context-A', timeout=1)
        guard.QUERY_SCOPE.reset(token)
        b = executor.issue_task(lambda: guard.QUERY_SCOPE.get(), name='context-B', timeout=1)
        self.assertEqual(a.result(timeout=2), ('find_symbol', 'request_A.py'))
        self.assertIsNone(b.result(timeout=2))
        released = threading.Event()
        first = executor.issue_task(lambda: (released.wait(2), "first"), name="first", timeout=0.02)
        with self.assertRaises(concurrent.futures.TimeoutError):
            first.result(timeout=0.03)
        second = executor.issue_task(lambda: "second", name="second", timeout=1)
        time.sleep(0.03)
        self.assertFalse(second.future.done())
        released.set()
        self.assertEqual(second.result(timeout=2), "second")

    def test_real_listener_loss_recovers_single_owned_tree(self):
        with tempfile.TemporaryDirectory() as raw:
            with socket.socket() as pick:
                pick.bind(("127.0.0.1", 0))
                port = pick.getsockname()[1]
            stop = threading.Event()
            errors, results = [], []
            command = [sys.executable, str(Path(__file__).resolve()), "fixture", str(port), raw]
            def run():
                try:
                    results.append(guard.supervise(command, "127.0.0.1", port, Path(raw),
                                                  startup_timeout=8, interval=0.05, max_restarts=1, stop=stop))
                except BaseException as exc:
                    errors.append(repr(exc))
            thread = threading.Thread(target=run)
            thread.start()
            deadline = time.monotonic() + 16
            marker = Path(raw) / "second"
            while time.monotonic() < deadline and not marker.exists() and not errors:
                time.sleep(0.05)
            try:
                self.assertTrue(marker.exists(), errors)
                self.assertTrue(guard.listener_present("127.0.0.1", port))
            finally:
                stop.set()
                thread.join(8)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual([e["reason"] for e in results[0]["events"]], ["listener_lost", "test_stop"])
            self.assertFalse(guard.listener_present("127.0.0.1", port))


def fixture(port, raw):
    # Isolated test worker deliberately closes only its own listener but stays alive.
    root = Path(raw)
    marker = root / "first"
    first = not marker.exists()
    server = socket.socket()
    server.bind(("127.0.0.1", port))
    server.listen()
    (marker if first else root / "second").write_text(str(__import__("os").getpid()))
    if first:
        time.sleep(0.8)
        server.close()
    while True:
        time.sleep(0.1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "fixture":
        fixture(int(sys.argv[2]), sys.argv[3])
    else:
        unittest.main(verbosity=2)

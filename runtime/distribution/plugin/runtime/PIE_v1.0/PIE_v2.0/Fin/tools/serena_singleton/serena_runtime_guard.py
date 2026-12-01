"""PIE's versioned Serena 1.7 integration. No installed-package edits.

Run with the Serena environment's Python. `serve` installs request/worker guards;
`supervise` owns exactly one server tree and recovers listener loss or hard timeout.
"""
from __future__ import annotations

import argparse
import ctypes
from contextvars import ContextVar, copy_context
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import socket
import subprocess
import struct
import sys
import threading
import time

VERSION = "pie-serena-reliability-v0.3-scoped-cache"
QUERY_SCOPE = ContextVar('pie_serena_query_scope', default=None)
PRUNED = {".git", ".serena", "node_modules", ".venv", "__pycache__"}
SCOPED_TOOLS = {"find_symbol", "get_symbols_overview", "search_for_pattern",
                "find_referencing_symbols", "find_implementations", "find_declaration",
                "get_diagnostics_for_file", "get_diagnostics_for_symbol"}


def validate_target(root: Path, value: object, max_files: int = 128) -> Path:
    """A query supplies its own cone. Never a shared, mutable per-client root.

    This is a resource/admission floor, not a claim of PIE semantic applicability.
    Larger discovery is split into explicit sub-cones; exact archived files remain usable.
    """
    if not isinstance(value, str) or not value.strip() or value in {".", "./", ".\\"}:
        raise ValueError("BIND_SOURCE_TARGET: supply an exact relative_path from the work cone; repository-root search is not admitted")
    relative = Path(value)
    if relative.is_absolute() or ".." in relative.parts or "\\" in value and os.name != "nt":
        raise ValueError("BIND_SOURCE_TARGET: target must be project-relative without parent traversal")
    root = root.resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ValueError("BIND_SOURCE_TARGET: target escapes the project or selects its root")
    if not target.exists():
        raise ValueError("BIND_SOURCE_TARGET: target does not exist")
    if target.is_dir():
        count = 0
        # Count traversal before dispatch, not after a language server has expanded it.
        # Refuse generated runtime mirrors by default; exact files within them still work.
        for folder, dirs, files in os.walk(target, followlinks=False):
            if "runtime" in Path(folder).relative_to(target).parts:
                raise ValueError("SPLIT_SOURCE_CONE: target contains a bundled runtime mirror; select a source sub-cone or exact file")
            dirs[:] = [d for d in dirs if d not in PRUNED]
            count += len(files)
            if count > max_files:
                raise ValueError(f"SPLIT_SOURCE_CONE: directory exceeds {max_files} files; select a narrower source target")
    return target


def guarded_task_start(task) -> None:
    """Keep Future cancellation distinct from real worker termination."""
    task._pie_finished = threading.Event()
    task._pie_started = time.monotonic()

    def run():
        try:
            if not task.future.set_running_or_notify_cancel():
                return
            try:
                result = task._function()
            except BaseException as exc:
                task.future.set_exception(exc)
            else:
                task.future.set_result(result)
        finally:
            task._pie_finished.set()

    threading.Thread(target=run, name=task.name, daemon=True).start()


def guarded_task_wait(task, fatal=None) -> bool:
    """Dispatcher retains exclusivity after caller timeout; no orphan overlap.

    Python threads cannot be killed safely. A hard overrun retires this owned
    process and its LSP children through the supervisor, never starts a rival worker.
    """
    budget = None if task.timeout is None else max(1.0, task.timeout) + 15.0
    if task._pie_finished.wait(budget):
        return True
    logging.getLogger(__name__).critical("WORKER_HARD_TIMEOUT: %s; retiring service, not overlapping tasks", task.name)
    (fatal or os._exit)(75)
    return False


def save_running_caches(manager) -> None:
    """Cache maintenance never starts an unrelated failed language server.

    The request scope follows its queued worker, rather than shared mutable
    project state. Literal text/document reads need no language-server cache.
    Initial indexing and cross-file freshness polling retain upstream behavior.
    """
    scope = QUERY_SCOPE.get()
    if scope is not None:
        tool, relative = scope
        if tool == 'search_for_pattern':
            return
        target = manager._get_suitable_language_server(relative)
        servers = [target] if target is not None else []
    else:
        servers = list(manager._language_servers.values())
    for server in servers:
        if server.is_running():
            server.save_cache()


def install_guards() -> None:
    version = importlib.metadata.version("serena-agent")
    if version != "1.7.0":
        raise RuntimeError(f"Unsupported Serena {version}; revalidate integration before updating")
    from serena.task_executor import TaskExecutor
    from serena.tools.tools_base import Tool, ToolCallError
    from serena.ls_manager import LanguageServerManager
    from document_packs import install_document_packs

    install_document_packs(Tool)

    original = Tool.apply_ex
    original_issue = TaskExecutor.issue_task

    def issue_task(self, task, *args, **kwargs):
        context = copy_context()
        return original_issue(self, lambda: context.run(task), *args, **kwargs)

    def apply_ex(self, *args, **kwargs):
        if self.get_name() in SCOPED_TOOLS:
            project = self.agent.get_active_project()
            if project is None:
                return "BIND_SOURCE_TARGET: no active project"
            try:
                validate_target(Path(project.project_root), kwargs.get("relative_path"))
            except ValueError as exc:
                if kwargs.get("catch_exceptions", True):
                    return str(exc)
                raise ToolCallError(str(exc)) from exc
        scope = (self.get_name(), kwargs.get('relative_path')) if self.get_name() in SCOPED_TOOLS else None
        token = QUERY_SCOPE.set(scope)
        try:
            return original(self, *args, **kwargs)
        finally:
            QUERY_SCOPE.reset(token)

    Tool.apply_ex = apply_ex
    TaskExecutor.issue_task = issue_task
    LanguageServerManager.save_all_caches = save_running_caches
    TaskExecutor.Task.start = guarded_task_start
    TaskExecutor.Task.wait_until_done = guarded_task_wait
    print(json.dumps({"integration": VERSION, "serena": version, "bounded_queries": True,
                      "real_worker_exclusivity": True}), flush=True)


def listener_present(host: str, port: int) -> bool:
    if os.name == "nt":
        # Inspect LISTEN state without opening/aborting probe connections. In
        # particular, don't create more IOCP accept errors while diagnosing one.
        from ctypes import wintypes
        size = wintypes.DWORD(0)
        api = ctypes.windll.iphlpapi.GetExtendedTcpTable
        api(None, ctypes.byref(size), False, socket.AF_INET, 5, 0)
        buf = ctypes.create_string_buffer(size.value)
        if api(buf, ctypes.byref(size), False, socket.AF_INET, 5, 0) != 0:
            raise OSError("Cannot inspect listener table")
        words = ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))
        address = int.from_bytes(socket.inet_aton(host), "little")
        return any(words[1 + i * 6] == 2 and words[2 + i * 6] == address
                   and socket.ntohs(words[3 + i * 6] & 0xffff) == port for i in range(words[0]))
    try:
        with socket.create_connection((host, port), timeout=0.3):
            return True
    except OSError:
        return False


def stop_owned_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        # Own child PID, not a search for every Python/Serena process.
        subprocess.run(["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    elif process.poll() is None:
        import signal
        os.killpg(process.pid, signal.SIGTERM)
    process.wait(timeout=15)


class OwnedJob:
    """Windows job keeps LSP descendants owned even after the Python parent dies."""
    def __init__(self, process):
        self.handle = None
        if os.name != "nt":
            return
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel = kernel
        handle = kernel.CreateJobObjectW(None, None)
        # Windows x64 JOBOBJECT_EXTENDED_LIMIT_INFORMATION: LimitFlags is at 16.
        # This integration is explicitly pinned to the installed x64 environment.
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            raise RuntimeError("Windows x64 required for job ownership")
        limits = ctypes.create_string_buffer(144)
        struct.pack_into("I", limits, 16, 0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if not kernel.SetInformationJobObject(handle, 9, limits, 144) or not kernel.AssignProcessToJobObject(handle, int(process._handle)):
            error = ctypes.get_last_error()
            kernel.CloseHandle(handle)
            raise ctypes.WinError(error)
        self.handle = handle

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def supervise(command: list[str], host: str, port: int, log_root: Path,
              startup_timeout: float = 150, interval: float = 2,
              max_restarts: int = 3, stop: threading.Event | None = None) -> dict:
    log_root.mkdir(parents=True, exist_ok=True)
    history = []
    if listener_present(host, port):
        raise RuntimeError("Refusing to supervise an already occupied listener")
    for attempt in range(max_restarts + 1):
        stamp = f"{time.time_ns()}-{attempt}"
        with (log_root / f"guard.{stamp}.stdout.log").open("ab", buffering=0) as out, \
             (log_root / f"guard.{stamp}.stderr.log").open("ab", buffering=0) as err:
            process = subprocess.Popen(command, stdout=out, stderr=err,
                                       start_new_session=os.name != "nt",
                                       creationflags=0x08000200 if os.name == "nt" else 0)
            try:
                job = OwnedJob(process)
            except BaseException:
                stop_owned_tree(process)
                raise
            started = time.monotonic()
            seen = False
            misses = 0
            reason = "child_exit"
            try:
                while process.poll() is None:
                    if stop is not None and stop.is_set():
                        reason = "test_stop"
                        break
                    present = listener_present(host, port)
                    seen |= present
                    misses = 0 if present else misses + 1
                    if seen and misses >= 3:
                        reason = "listener_lost"
                        break
                    if not seen and time.monotonic() - started > startup_timeout:
                        reason = "startup_timeout"
                        break
                    time.sleep(interval)
            finally:
                code = process.poll()
                job.close()
                stop_owned_tree(process)
            event = {"attempt": attempt, "pid": process.pid, "reason": reason,
                     "exit_code_before_cleanup": code, "listener_seen": seen}
            history.append(event)
            with (log_root / "supervisor.jsonl").open("a", encoding="utf-8") as events:
                events.write(json.dumps(event) + "\n")
            if reason == "test_stop":
                return {"events": history}
            if listener_present(host, port):
                raise RuntimeError("Listener remains after owned child cleanup; refusing duplicate")
            if attempt < max_restarts:
                time.sleep(min(2 ** attempt, 8))
    raise RuntimeError("Serena restart budget exhausted; inspect supervisor.jsonl and guard logs")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["serve", "supervise"])
    parser.add_argument("--project", required=True)
    parser.add_argument("--log-root", default=str(Path(__file__).parent))
    parser.add_argument("--port", type=int, default=9121)
    args = parser.parse_args()
    if args.mode == "supervise":
        supervise([sys.executable, "-u", str(Path(__file__).resolve()), "serve",
                   "--project", args.project, "--port", str(args.port)],
                  "127.0.0.1", args.port, Path(args.log_root))
    else:
        install_guards()
        from serena.cli import TopLevelCommands
        TopLevelCommands.start_mcp_server(["--transport", "streamable-http", "--host", "127.0.0.1",
                          "--port", str(args.port), "--context", "codex", "--project", args.project,
                          "--enable-web-dashboard", "False", "--enable-gui-log-window", "False",
                          "--open-web-dashboard", "False"])


if __name__ == "__main__":
    main()

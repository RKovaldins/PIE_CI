from __future__ import annotations

"""Start, query, inspect, or stop the resident PIE + dual-Qwen sidecar."""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve()
FIN_ROOT = HERE.parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from pie_runtime.development_assistant import (  # noqa: E402
    DEFAULT_ACTIVE_MANIFEST,
    DEFAULT_RUN_ROOT,
    PIEDevelopmentAssistant,
)


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 27631


def _service_paths(run_root: Path) -> dict[str, Path]:
    """Return the process-control files owned by one backend instance."""
    root = run_root.resolve()
    return {
        "run_root": root,
        "state": root / "service-state.json",
        "stop": root / "service.stop",
        "stdout": root / "service.stdout.log",
        "stderr": root / "service.stderr.log",
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(
        f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
    )
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for attempt in range(8):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.025 * (attempt + 1))


def _request(host: str, port: int, method: str, path: str, payload: Any = None, timeout: float = 10.0) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"http://{host}:{port}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body)
        except ValueError:
            payload = {"error": "HTTPError", "message": body or str(error)}
        raise RuntimeError(json.dumps(payload, ensure_ascii=False)) from error


def _read_state(run_root: Path = DEFAULT_RUN_ROOT) -> dict[str, Any]:
    state_path = _service_paths(run_root)["state"]
    if not state_path.is_file():
        return {"state": "STOPPED"}
    try:
        return json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"state": "STATE_UNREADABLE"}


def _service_alive(state: dict[str, Any]) -> bool:
    if state.get('state') in {'STOPPED', 'FAILED', 'STATE_UNREADABLE'}:
        return False
    pid = int(state.get("pid") or 0)
    if pid <= 0:
        return False
    if state.get('state') == 'READY':
        # PID reuse after a reboot is not evidence of an owned PIE service.
        # In particular, never treat a cached svchost/python PID as the backend.
        try:
            live = _request(state.get('host', DEFAULT_HOST), int(state.get('port') or DEFAULT_PORT),
                            'GET', '/status', timeout=3.0)
            run_root = (live.get('path_bindings') or {}).get('run_root')
            return live.get('pid') == pid and bool(run_root) and Path(run_root).resolve() == Path(state.get('run_root') or '').resolve()
        except (OSError, ValueError, TypeError, urllib.error.URLError):
            return False
    if os.name == "nt":
        import ctypes

        process_query_limited_information = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(
            process_query_limited_information,
            False,
            pid,
        )
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _terminal_launch_state(state: dict[str, Any], expected_launch_id: str) -> bool:
    """A stale terminal receipt from another process cannot close this launch."""
    return (
        state.get("launch_id") == expected_launch_id
        and state.get("state") in {"READY", "FAILED"}
    )


def _query_summary(result: dict[str, Any]) -> dict[str, Any]:
    """Proof-erased CLI view; the receipt path retains the complete record."""
    faces = []
    for face in result.get("faces") or ():
        emitted = face.get("emitted_face") or {}
        decode = face.get("decode") or {}
        faces.append({
            "guard_role": face.get("guard_role"),
            "hypothesis": face.get("hypothesis"),
            "relation": emitted.get("relation"),
            "target_path": emitted.get("target_path"),
            "input_token_count": decode.get("input_token_count"),
            "generated_token_count": decode.get("generated_token_count"),
            "sequence_log_probability": decode.get("sequence_log_probability"),
        })
    return {
        "schema": "pie-development-query-summary-v0.1",
        "transaction_id": result.get("transaction_id"),
        "qwen_generation": result.get("qwen_generation"),
        "faces": faces,
        "atlas_face_resolution": result.get("atlas_face_resolution") or [],
        "emission_errors": result.get("emission_errors") or [],
        "warden": result.get("warden"),
        "authority": result.get("authority"),
        "lemma_cache": result.get("lemma_cache"),
        "atlas_state": (result.get("derivation_atlas") or {}).get("atlas_state"),
        "receipt_path": result.get("receipt_path"),
    }


class Handler(BaseHTTPRequestHandler):
    assistant: PIEDevelopmentAssistant

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send(self, status: int, payload: Any) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:
        if self.path == "/status":
            self._send(200, self.assistant.status())
            return
        if self.path == "/active":
            active = self.assistant.run_root / "active-cell.json"
            if not active.is_file():
                self._send(200, {"active": False})
                return
            value = json.loads(active.read_text(encoding="utf-8"))
            self._send(200, {
                "active": value.get("state") == "ACTIVE",
                "cell_id": value.get("cell_id"),
                "state": value.get("state"),
                "boundary": value.get("boundary"),
            })
            return
        if self.path == "/packet-worker/status":
            self._send(200, self.assistant.semantic_packet_status())
            return
        else:
            self._send(404, {"error": "not_found"})
            return

    def do_POST(self) -> None:
        if self.path not in {"/query", "/return", "/packet-worker"}:
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > 64 * 1024:
                raise ValueError("request body must be between 1 and 65536 bytes")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if self.path == "/packet-worker":
                result = self.assistant.generate_semantic_packet(
                    payload.get("packet"),
                    payload.get("authorization"),
                    worker_token=str(self.headers.get("X-PIE-Worker-Token") or ""),
                )
            elif self.path == "/return":
                result = {"outcome": self.assistant.return_result(
                    active_cell_identity=str(payload.get("active_cell_identity") or ""),
                    files_changed=payload.get("files_changed") or (),
                    consequence=payload.get("result"),
                    unexpected_residue=payload.get("unexpected_residue") or (),
                )}
            else:
                result = self.assistant.query(
                    str(payload.get("question") or ""),
                    context=payload.get("context") or {},
                    scope=str(payload.get("scope") or "factorio_mod_development"),
                    execute_tools=bool(payload.get("execute_tools", True)),
                )
            self._send(200, result)
        except Exception as error:
            self._send(400, {"error": type(error).__name__, "message": str(error)})


def serve(args: argparse.Namespace) -> None:
    paths = _service_paths(args.run_root)
    paths["run_root"].mkdir(parents=True, exist_ok=True)
    if paths["stop"].exists():
        paths["stop"].unlink()
    started_at = time.time()

    def progress(stage: str) -> None:
        _write_json(paths["state"], {
            "state": stage,
            "pid": os.getpid(),
            "host": args.host,
            "port": args.port,
            "run_root": str(paths["run_root"]),
            "launch_id": args.launch_id,
            "started_at_unix": started_at,
        })

    progress("LOADING_QWEN_PAIR")
    assistant: PIEDevelopmentAssistant | None = None
    server: ThreadingHTTPServer | None = None
    try:
        assistant = PIEDevelopmentAssistant(
            run_root=paths["run_root"],
            active_manifest=args.active_manifest,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            progress=progress,
        )
        Handler.assistant = assistant
        server = ThreadingHTTPServer((args.host, args.port), Handler)
        server.timeout = 1.0
        state = assistant.status() | {
            "host": args.host,
            "port": args.port,
            "run_root": str(paths["run_root"]),
            "launch_id": args.launch_id,
            "started_at_unix": started_at,
        }
        _write_json(paths["state"], state)
        while not paths["stop"].exists():
            server.handle_request()
        _write_json(paths["state"], state | {"state": "STOPPED", "stopped_at_unix": time.time()})
    except Exception as error:
        _write_json(paths["state"], {
            "state": "FAILED",
            "pid": os.getpid(),
            "host": args.host,
            "port": args.port,
            "run_root": str(paths["run_root"]),
            "launch_id": args.launch_id,
            "error": type(error).__name__,
            "message": str(error),
        })
        raise
    finally:
        if server is not None:
            server.server_close()
        if assistant is not None:
            assistant.close()


def start(args: argparse.Namespace) -> None:
    paths = _service_paths(args.run_root)
    state = _read_state(paths["run_root"])
    if _service_alive(state):
        same_endpoint = state.get("host") == args.host and int(state.get("port") or 0) == args.port
        if same_endpoint:
            print(json.dumps(state | {"start": "ALREADY_RUNNING"}, indent=2))
            return
        print(json.dumps(state | {
            "start": "RUN_ROOT_ENDPOINT_CONFLICT",
            "requested_host": args.host,
            "requested_port": args.port,
        }, indent=2))
        raise SystemExit(1)
    paths["run_root"].mkdir(parents=True, exist_ok=True)
    if paths["stop"].exists():
        paths["stop"].unlink()
    launch_id = f"pie-launch::{time.time_ns()}::{os.getpid()}"
    command = [
        sys.executable,
        str(HERE),
        "serve",
        "--host", args.host,
        "--port", str(args.port),
        "--run-root", str(paths["run_root"]),
        "--launch-id", launch_id,
        "--active-manifest", str(args.active_manifest),
        "--max-new-tokens", str(args.max_new_tokens),
        "--temperature", str(args.temperature),
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    with paths["stdout"].open("a", encoding="utf-8") as stdout, paths["stderr"].open("a", encoding="utf-8") as stderr:
        process = subprocess.Popen(
            command,
            cwd=str(FIN_ROOT.parent),
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            creationflags=creationflags,
        )
    deadline = time.time() + args.wait_seconds
    last = {"state": "STARTING", "pid": process.pid, "launch_id": launch_id, "host": args.host, "port": args.port}
    while time.time() < deadline:
        observed = _read_state(paths["run_root"])
        # A prior service may have left a valid-looking READY receipt.  It is
        # not evidence about this launch until the receipt names this process.
        if observed.get("launch_id") == launch_id:
            last = observed
        if _terminal_launch_state(last, launch_id):
            break
        if process.poll() is not None:
            last = last | {"state": "FAILED", "return_code": process.returncode}
            break
        time.sleep(0.5)
    print(json.dumps(last, indent=2, ensure_ascii=False))
    if not _terminal_launch_state(last, launch_id):
        raise SystemExit(1)
    if last.get("state") != "READY":
        raise SystemExit(1)


def query(args: argparse.Namespace) -> None:
    context: dict[str, Any] = {}
    if args.context:
        context = json.loads(args.context.read_text(encoding="utf-8"))
        if not isinstance(context, dict):
            raise ValueError("context JSON must be an object")
    result = _request(
        args.host,
        args.port,
        "POST",
        "/query",
        {
            "question": args.text,
            "context": context,
            "scope": args.scope,
            "execute_tools": not args.route_only,
        },
        timeout=args.timeout,
    )
    output = result if args.full else _query_summary(result)
    print(json.dumps(output, indent=2, ensure_ascii=False))


def status(args: argparse.Namespace) -> None:
    state = _read_state(args.run_root)
    if _service_alive(state):
        try:
            state = _request(args.host, args.port, "GET", "/status", timeout=3.0)
        except (OSError, urllib.error.URLError):
            state = state | {"state": "PROCESS_ALIVE_ENDPOINT_UNAVAILABLE"}
    print(json.dumps(state, indent=2, ensure_ascii=False))


def stop(args: argparse.Namespace) -> None:
    paths = _service_paths(args.run_root)
    state = _read_state(paths["run_root"])
    if not _service_alive(state):
        print(json.dumps(state | {"stop": "ALREADY_STOPPED"}, indent=2))
        return
    paths["stop"].parent.mkdir(parents=True, exist_ok=True)
    paths["stop"].write_text("stop\n", encoding="utf-8")
    deadline = time.time() + args.wait_seconds
    while time.time() < deadline and _service_alive(_read_state(paths["run_root"])):
        time.sleep(0.25)
    print(json.dumps(_read_state(paths["run_root"]), indent=2, ensure_ascii=False))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="Resident PIE v1 + dual-Qwen development assistant")
    commands = root.add_subparsers(dest="command", required=True)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--host", default=DEFAULT_HOST)
    shared.add_argument("--port", type=int, default=DEFAULT_PORT)
    shared.add_argument(
        "--run-root",
        type=Path,
        default=DEFAULT_RUN_ROOT,
        help="instance-owned service state, logs, receipts, atlas, and cache root",
    )

    serve_parser = commands.add_parser("serve", parents=[shared])
    serve_parser.add_argument("--launch-id", required=True)
    serve_parser.add_argument("--active-manifest", type=Path, default=DEFAULT_ACTIVE_MANIFEST)
    serve_parser.add_argument("--max-new-tokens", type=int, default=768)
    serve_parser.add_argument("--temperature", type=float, default=0.8)
    serve_parser.set_defaults(func=serve)

    start_parser = commands.add_parser("start", parents=[shared])
    start_parser.add_argument("--active-manifest", type=Path, default=DEFAULT_ACTIVE_MANIFEST)
    start_parser.add_argument("--max-new-tokens", type=int, default=768)
    start_parser.add_argument("--temperature", type=float, default=0.8)
    start_parser.add_argument("--wait-seconds", type=float, default=180.0)
    start_parser.set_defaults(func=start)

    query_parser = commands.add_parser("query", parents=[shared])
    query_parser.add_argument("--text", required=True)
    query_parser.add_argument("--context", type=Path)
    query_parser.add_argument("--scope", default="factorio_mod_development")
    query_parser.add_argument("--route-only", action="store_true")
    query_parser.add_argument(
        "--full",
        action="store_true",
        help="print the complete compact receipt instead of its proof-erased summary",
    )
    query_parser.add_argument("--timeout", type=float, default=300.0)
    query_parser.set_defaults(func=query)

    status_parser = commands.add_parser("status", parents=[shared])
    status_parser.set_defaults(func=status)

    stop_parser = commands.add_parser("stop", parents=[shared])
    stop_parser.add_argument("--wait-seconds", type=float, default=15.0)
    stop_parser.set_defaults(func=stop)
    return root


def main() -> None:
    args = parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

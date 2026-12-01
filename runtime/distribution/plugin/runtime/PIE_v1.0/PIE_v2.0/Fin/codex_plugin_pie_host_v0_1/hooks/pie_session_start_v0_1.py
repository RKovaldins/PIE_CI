from __future__ import annotations

"""Start the Codex-owned PIE backend when a Codex session begins."""

import json
import os
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 27631


def _backend_command(plugin_root: Path, plugin_data: Path) -> list[str]:
    plugin_root = plugin_root.resolve()
    launcher = (plugin_root / "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py").resolve()
    if not launcher.is_relative_to(plugin_root):
        raise ValueError("PIE backend launcher escapes plugin root")
    if not launcher.is_file():
        raise FileNotFoundError(f"PIE backend launcher not found: {launcher}")
    local = plugin_root / "runtime.local.json"
    bindings = json.loads(local.read_text(encoding="utf-8")) if local.is_file() else {}
    host = os.environ.get("PIE_ASSISTANT_HOST") or bindings.get("backend_host") or DEFAULT_HOST
    port = int(os.environ.get("PIE_ASSISTANT_PORT") or bindings.get("backend_port") or DEFAULT_PORT)
    python = os.environ.get("PIE_RUNTIME_PYTHON") or bindings.get("python") or sys.executable
    return [
        python,
        str(launcher),
        "start",
        "--host",
        host,
        "--port",
        str(port),
        "--run-root",
        str((plugin_data / "backend").resolve()),
    ]


def _replace_old_owned_backend(command: list[str], plugin_root: Path, plugin_data: Path) -> None:
    """Do not let start's already-running shortcut retain an external old runner."""
    host, port = command[command.index("--host") + 1], command[command.index("--port") + 1]
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/status", timeout=3) as response:
            live = json.load(response)
    except (OSError, urllib.error.URLError):
        return
    expected = (plugin_root / "runtime/PIE_v1.0").resolve()
    bound = (live.get("path_bindings") or {}).get("runtime_root")
    manifest = json.loads((plugin_root / "BUNDLE_MANIFEST.json").read_text(encoding="utf-8"))
    bundle_id = manifest["content_set_sha256"]
    if bound and Path(bound).resolve() == expected and (live.get("path_bindings") or {}).get("bundle_sha256") == bundle_id:
        return
    state_path = plugin_data / "backend/service-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    if not live.get("pid") or live["pid"] != state.get("pid"):
        raise ValueError("PIE endpoint is not this plugin's owned process; refusing to replace it")
    if Path(str(state.get("run_root") or "")).resolve() != (plugin_data / "backend").resolve():
        raise ValueError("PIE saved service is bound to another data root; refusing to replace it")
    stopping = list(command)
    stopping[2] = "stop"
    stopped = subprocess.run(stopping, cwd=str(plugin_root), capture_output=True, text=True, encoding="utf-8", timeout=65)
    if stopped.returncode:
        raise RuntimeError("owned old PIE backend did not stop: " + stopped.stderr)


def main() -> int:
    # Consume the hook event without treating it as configuration authority.
    sys.stdin.read()
    plugin_root_raw = os.environ.get("PLUGIN_ROOT")
    plugin_data_raw = os.environ.get("PLUGIN_DATA")
    if not plugin_root_raw or not plugin_data_raw:
        print("PIE SessionStart requires PLUGIN_ROOT and PLUGIN_DATA", file=sys.stderr)
        return 1
    try:
        command = _backend_command(Path(plugin_root_raw), Path(plugin_data_raw))
        _replace_old_owned_backend(command, Path(plugin_root_raw), Path(plugin_data_raw))
        manifest = json.loads((Path(plugin_root_raw) / "BUNDLE_MANIFEST.json").read_text(encoding="utf-8"))
        local = json.loads((Path(plugin_root_raw) / "runtime.local.json").read_text(encoding="utf-8"))
        environment = {**os.environ, "PIE_BUNDLE_DIGEST": manifest["content_set_sha256"]}
        field = os.environ.get("PIE_REPOSITORY_ROOT") or local.get("repository_root")
        if field:
            if not (Path(field) / "PIE_v2.0").is_dir():
                raise ValueError("configured PIE repository field is unavailable; configure the receiver's repository root")
            environment["PIE_REPOSITORY_ROOT"] = str(Path(field).resolve())
        completed = subprocess.run(
            command,
            cwd=plugin_root_raw,
            text=True,
            encoding="utf-8",
            env=environment,
            capture_output=True,
            timeout=240.0,
            check=False,
        )
    except (OSError, RuntimeError, ValueError, KeyError, json.JSONDecodeError, subprocess.TimeoutExpired) as error:
        print(f"PIE SessionStart failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "backend launcher failed"
        print(f"PIE SessionStart failed: {detail}", file=sys.stderr)
        return completed.returncode
    # Optional receiver-owned services reuse the same resident state and aliases.
    # The worker is detached so network startup cannot hold the Codex hook open.
    from pie_startup_services_v0_1 import kick_startup
    kick_startup(Path(plugin_root_raw), Path(plugin_data_raw), command[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

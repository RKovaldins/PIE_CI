from __future__ import annotations

"""Start the Codex-owned PIE backend when a Codex session begins."""

import json
import os
import subprocess
import sys
from pathlib import Path


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 27631


def _backend_command(plugin_root: Path, plugin_data: Path) -> list[str]:
    manifest = json.loads((plugin_root / ".mcp.json").read_text(encoding="utf-8"))
    server = manifest["mcpServers"]["pie-host-runtime"]
    repository_root = Path(server["cwd"]).resolve()
    launcher = repository_root / "Fin" / "tools" / "run_pie_development_assistant_v0_1.py"
    if not launcher.is_file():
        raise FileNotFoundError(f"PIE backend launcher not found: {launcher}")
    host = os.environ.get("PIE_ASSISTANT_HOST", DEFAULT_HOST)
    port = int(os.environ.get("PIE_ASSISTANT_PORT", str(DEFAULT_PORT)))
    return [
        sys.executable,
        str(launcher),
        "start",
        "--host",
        host,
        "--port",
        str(port),
        "--run-root",
        str((plugin_data / "backend").resolve()),
    ]


def main() -> int:
    # Consume the hook event without treating it as configuration authority.
    sys.stdin.read()
    plugin_root_raw = os.environ.get("PLUGIN_ROOT")
    plugin_data_raw = os.environ.get("PLUGIN_DATA")
    if not plugin_root_raw or not plugin_data_raw:
        print("PIE SessionStart requires PLUGIN_ROOT and PLUGIN_DATA", file=sys.stderr)
        return 1
    try:
        completed = subprocess.run(
            _backend_command(Path(plugin_root_raw), Path(plugin_data_raw)),
            cwd=plugin_root_raw,
            text=True,
            capture_output=True,
            timeout=240.0,
            check=False,
        )
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.TimeoutExpired) as error:
        print(f"PIE SessionStart failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "backend launcher failed"
        print(f"PIE SessionStart failed: {detail}", file=sys.stderr)
        return completed.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

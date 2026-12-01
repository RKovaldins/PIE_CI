#!/usr/bin/env python3
"""Deny broad search/test commands when PIE has supplied an active cell.

This is deliberately one enforcement point for one demonstrated failure.  It
does not police edits, infer new authority, or widen a routed cell.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any, Mapping


SEARCH_RE = re.compile(
    r"(?:^|[\s;&|])(?:rg(?:\.exe)?|grep|findstr|find|"
    r"get-childitem|gci|select-string)(?=\s|$)",
    re.IGNORECASE,
)
TEST_RE = re.compile(
    r"(?:\bpytest\b|\bunittest\b|\bcargo\s+test\b|\bgo\s+test\b|"
    r"\bdotnet\s+test\b|\bnpm\s+(?:run\s+)?test\b)",
    re.IGNORECASE,
)


def _active_cell() -> dict[str, Any]:
    # Command hooks do not inherit the MCP server's configured environment.
    root = Path(os.environ.get("PLUGIN_ROOT") or Path(__file__).resolve().parents[1])
    local = root / "runtime.local.json"
    try:
        bindings = json.loads(local.read_text(encoding="utf-8")) if local.is_file() else {}
    except (OSError, ValueError):
        return {}
    host = os.environ.get("PIE_ASSISTANT_HOST") or bindings.get("backend_host") or "127.0.0.1"
    port = os.environ.get("PIE_ASSISTANT_PORT") or bindings.get("backend_port") or 27631
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/active", timeout=1.5) as response:
            value = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError):
        return {}
    return value if isinstance(value, dict) else {}


def _normalized(value: str) -> str:
    return value.replace("\\", "/").lower()


def _aliases(path_text: str) -> set[str]:
    normalized = _normalized(path_text).lstrip("./")
    aliases = {normalized}
    if normalized.startswith("pie_v2.0/"):
        aliases.add(normalized[len("pie_v2.0/") :])
    for path in tuple(aliases):
        if path.endswith(".py"):
            aliases.add(str(PurePosixPath(path).with_suffix("")).replace("/", "."))
    return {alias for alias in aliases if alias}


def _mentions_admitted_file(command: str, admitted_files: list[str]) -> bool:
    normalized_command = _normalized(command)
    return any(
        alias in normalized_command
        for admitted in admitted_files
        for alias in _aliases(str(admitted))
    )


def _deny(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def evaluate(payload: Mapping[str, Any], active: Mapping[str, Any]) -> dict[str, Any]:
    """Return a Codex hook decision for one proposed tool call."""

    if not active.get("active") or active.get("state") != "ACTIVE":
        return {}
    boundary = active.get("boundary")
    if not isinstance(boundary, Mapping):
        return {}
    admitted = [str(path) for path in boundary.get("admitted_files") or ()]
    if not admitted:
        return {}

    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, Mapping):
        return {}
    command_value = tool_input.get("command", "")
    command = (
        " ".join(str(item) for item in command_value)
        if isinstance(command_value, list)
        else str(command_value)
    )
    if not command:
        return {}
    bounded = _mentions_admitted_file(command, admitted)
    cell = str(active.get("cell_id") or boundary.get("active_cell_identity") or "active PIE cell")

    if SEARCH_RE.search(command) and not bounded:
        return _deny(
            f"{cell} already supplies an admitted file boundary; broad repository search is refused"
        )
    if TEST_RE.search(command) and not bounded:
        return _deny(
            f"{cell} already supplies an admitted file boundary; broad test execution is refused"
        )
    return {}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        payload = {}
    decision = evaluate(payload if isinstance(payload, dict) else {}, _active_cell())
    json.dump(decision, sys.stdout, separators=(",", ":"))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

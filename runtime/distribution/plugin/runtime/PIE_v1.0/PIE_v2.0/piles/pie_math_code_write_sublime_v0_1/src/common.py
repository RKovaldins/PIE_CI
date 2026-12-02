"""Shared source bindings, executable diagnostics and portable local roots."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
LEGACY = PACKAGE.parent / "sublime_mechanism_tools_v0_1"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def source(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    return source(path)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_legacy_math():
    # Source-bound parent tools, reused unchanged. No arbitrary Python input is
    # imported; the mathematical candidate uses the parent's restricted AST.
    path = LEGACY / "math_codegen.py"
    sys.path.insert(0, str(LEGACY))
    try:
        spec = importlib.util.spec_from_file_location("pie_existing_math_codegen", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def diagnostic(identity, observed, expected, *, evidence=None, scope="EXECUTED_PREDICATE"):
    return {"id": identity, "status": "PASS" if observed == expected else "FAIL", "observed": observed,
            "expected": expected, "scope": scope, "evidence": evidence}


def missing(identity, binding, *, evidence=None):
    return {"id": identity, "status": "NEEDS_BINDINGS", "required": binding, "evidence": evidence}


def run(argv, *, cwd=None, timeout=120):
    try:
        result = subprocess.run([str(x) for x in argv], cwd=cwd, capture_output=True, timeout=timeout)
        return {"argv": [str(x) for x in argv], "cwd": str(cwd) if cwd else None,
                "returncode": result.returncode, "stdout": result.stdout.decode("utf-8", errors="replace"),
                "stderr": result.stderr.decode("utf-8", errors="replace")}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"argv": [str(x) for x in argv], "returncode": None, "status": "EXECUTION_UNAVAILABLE", "error": str(exc)}

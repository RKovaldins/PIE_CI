"""Execute a source-bound, finite comparison of a candidate and its examiner.

One policy governs the host and CI projections. This is an execution/evidence
boundary, not a semantic oracle or a replacement for Colosseum's stages.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SCHEMA = "pie-coupled-review-case-v0.1"
RESULT = "pie-coupled-review-result-v0.1"
SEATS = ("candidate", "core", "examiner")


def file_ref(path):
    path = Path(path).resolve(strict=True)
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read_bound(binding, root):
    if not isinstance(binding, dict) or set(binding) != {"path", "sha256"}:
        raise ValueError("SOURCE_PATH_AND_SHA256_REQUIRED")
    path = Path(binding["path"])
    path = (root / path).resolve(strict=True) if not path.is_absolute() else path.resolve(strict=True)
    if file_ref(path)["sha256"] != binding["sha256"]:
        raise ValueError("STALE_SOURCE: " + str(path))
    return path


def compare_observations(expected, before, after):
    """Use the same finite questions on both snapshots; never accept verdicts."""
    if not isinstance(expected, dict) or not expected or len(expected) > 256:
        raise ValueError("BIND_ONE_TO_256_EXPECTED_OBSERVATIONS")
    if set(before) != set(expected) or set(after) != set(expected):
        raise ValueError("INCOMPARABLE_OBSERVATION_DOMAIN")
    rows = [{"id": key, "expected": value, "before": before[key], "after": after[key],
             "before_holds": type(before[key]) is type(value) and before[key] == value,
             "after_holds": type(after[key]) is type(value) and after[key] == value}
            for key, value in expected.items()]
    regressions = [r["id"] for r in rows if r["before_holds"] and not r["after_holds"]]
    unresolved = [r["id"] for r in rows if not r["after_holds"]]
    improved = [r["id"] for r in rows if not r["before_holds"] and r["after_holds"]]
    disposition = ("REGRESSED" if regressions else "OPEN" if unresolved else
                   "IMPROVED" if improved else "UNCHANGED")
    return {"disposition": disposition, "observations": rows, "improved": improved,
            "regressions": regressions, "unresolved": unresolved}


def closure_ready(receipt):
    """A coupled finite exit, including an evidenced unchanged side."""
    if not isinstance(receipt, dict) or receipt.get("schema") != RESULT:
        return False
    seats = receipt.get("seats", {})
    ready = (receipt.get("status") == "COUPLED_REVIEW_CLOSED" and set(seats) == set(SEATS)
            and all(s.get("disposition") in {"IMPROVED", "UNCHANGED"}
                    and s.get("observations") and not s.get("unresolved")
                    and not s.get("regressions") and len(s.get("executions", [])) == 2
                    for s in seats.values()))
    if not ready:
        return False
    try:
        for seat in seats.values():
            expected = {r["id"]: r["expected"] for r in seat["observations"]}
            executions = seat["executions"]
            if [r["phase"] for r in executions] != ["before", "after"] or any(
                    r["returncode"] != 0 for r in executions):
                return False
            measured = compare_observations(expected, *(json.loads(r["stdout"]) for r in executions))
            if any(seat.get(k) != v for k, v in measured.items()):
                return False
        return True
    except (ValueError, KeyError, TypeError):
        return False


def run_review(case_source, *, root=None, python=None, timeout_seconds=60):
    """Run host-authorized, byte-bound Python probes; derive each disposition.

    Probes receive only the selected source snapshot and fixture via stdin.
    Authorization belongs to the calling host; binding a file alone grants none.
    The sources are trusted executable inputs, not an OS sandbox.
    """
    root = Path(root or Path.cwd()).resolve()
    result = {"schema": RESULT, "status": "NEEDS_BINDINGS", "seats": {},
              "scope": "declared finite executable probes; general semantic recovery remains open",
              "new_mathematical_laws": 0, "source_bindings": [], "residue": []}
    started = time.monotonic()
    try:
        case_path = read_bound(case_source, root)
        case = json.loads(case_path.read_text(encoding="utf-8-sig"))
        result["case_source"] = file_ref(case_path)
        if case.get("schema") != SCHEMA or not case.get("iteration_id") or not case.get("undertaking"):
            raise ValueError("BIND_ITERATION_AND_UNDERTAKING")
        if set(case.get("seats", {})) != set(SEATS):
            raise ValueError("BIND_CANDIDATE_CORE_AND_EXAMINER_TOGETHER")
        if isinstance(timeout_seconds, bool) or not 1 <= timeout_seconds <= 180:
            raise ValueError("BOUNDED_EXECUTION_TIME_REQUIRED")
        result.update(iteration_id=case["iteration_id"], undertaking=case["undertaking"],
                      residue=case.get("residue", []))
        dependencies = case.get("dependencies", [])
        if not isinstance(dependencies, list) or len(dependencies) > 256:
            raise ValueError("BOUND_DEPENDENCY_APERTURE_EXCEEDED")
        for binding in dependencies:
            result["source_bindings"].append(file_ref(read_bound(binding, root)))
        env = {k: v for k, v in os.environ.items() if k.upper() in {
            "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT"}}
        env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        # Bind every source before any child executes.
        prepared = {}
        for seat in SEATS:
            spec = case["seats"][seat]
            paths = {k: read_bound(spec[k], root) for k in
                     ("probe", "fixture", "before", "after")}
            fixture = json.loads(paths["fixture"].read_text(encoding="utf-8-sig"))
            expected = fixture["expected"]
            if not isinstance(expected, dict) or not expected:
                raise ValueError("EXPECTED_OBSERVATIONS_REQUIRED")
            prepared[seat] = paths, fixture, expected
            result["source_bindings"].extend(file_ref(p) for p in paths.values())
        for seat, (paths, fixture, expected) in prepared.items():
            observed, executions = {}, []
            for phase in ("before", "after"):
                remaining = timeout_seconds - (time.monotonic() - started)
                if remaining <= 0:
                    raise ValueError("REVIEW_BUDGET_EXHAUSTED")
                packet = {"snapshot": file_ref(paths[phase]), "fixture": fixture,
                          "seat": seat, "phase": phase}
                argv = [str(python or sys.executable), "-B", str(paths["probe"])]
                process = subprocess.run(argv, input=json.dumps(packet), cwd=paths["probe"].parent,
                                         env=env, capture_output=True, text=True, encoding="utf-8",
                                         shell=False, timeout=remaining)
                execution = {"phase": phase, "argv": argv, "returncode": process.returncode,
                             "stdout": process.stdout, "stderr": process.stderr,
                             "snapshot": packet["snapshot"], "probe": file_ref(paths["probe"])}
                executions.append(execution)
                result["seats"][seat] = {"executions": executions}
                if process.returncode:
                    raise ValueError("PROBE_EXECUTION_FAILED: " + seat + ":" + phase)
                observed[phase] = json.loads(process.stdout)
                if not isinstance(observed[phase], dict):
                    raise ValueError("OBSERVATION_MAP_REQUIRED")
                # Detect source mutation by the probe or concurrent edits.
                for key, path in paths.items():
                    read_bound(case["seats"][seat][key], root)
                for binding in dependencies:
                    read_bound(binding, root)
            result["seats"][seat].update(compare_observations(
                expected, observed["before"], observed["after"]))
        result["status"] = ("COUPLED_REVIEW_CLOSED" if all(
            s["disposition"] in {"IMPROVED", "UNCHANGED"} for s in result["seats"].values())
            else "COUPLED_REVIEW_OPEN")
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        result["obstruction"] = str(error)
    result["elapsed_seconds"] = time.monotonic() - started
    return result

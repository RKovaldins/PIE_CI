"""Isolated Windows relocation/start/execute/restart witness for a sealed payload.

Uses the distribution's existing setup, launcher and MCP proxy. The caller
must supply a verified archive, runtime Python and Serena executable. Never
registers a host, starts Serena, dispatches an agent, or uses the live backend.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import urllib.request

from bootstrap import digest, save

IDENTITY = "tools.cycle_11_self_diagnostic_closure_check_v0_1::read_json"
SCOPE = "pie-ci-relocation-smoke"

def ports():
    sockets = []
    try:
        for _ in range(3):
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            sockets.append(s)
        return [s.getsockname()[1] for s in sockets]
    finally:
        for s in sockets:
            s.close()

def run(argv, env, cwd, out, timeout=600):
    r = subprocess.run([str(x) for x in argv], env=env, cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    save(out, {"argv": [str(x) for x in argv], "exit_code": r.returncode,
               "stdout": r.stdout, "stderr": r.stderr})
    if r.returncode:
        raise RuntimeError(f"Command failed; see {out}")

def get_status(port, plugin, field, run_root):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=10) as response:
        status = json.load(response)
    if status.get("state") != "READY":
        raise RuntimeError("Backend is not READY")
    bindings = status["path_bindings"]
    expected = {"pie_v1_root": field, "runtime_root": plugin/"runtime/PIE_v1.0",
                "run_root": run_root}
    for key, path in expected.items():
        if Path(bindings[key]).resolve() != path.resolve():
            raise RuntimeError(f"Unexpected {key}: {bindings[key]}")
    return status

def actual_read(receipt, expected, run_root):
    obj = json.loads(receipt.read_text(encoding="utf-8"))
    if obj["state"] != "ACTUAL_RETURN":
        raise RuntimeError("No executed read contract")
    actual = obj["reply"]["routed_action"]["actual_consequence"]
    if actual["executed_step_count"] != 1 or actual["passed"] is not True:
        raise RuntimeError("Bounded read failed")
    witness = actual["execution_witness"]
    path = Path(witness["path"]).resolve(strict=True)
    if not path.is_relative_to(run_root.resolve()):
        raise RuntimeError("Execution witness escaped isolated run root")
    if digest(path) != witness["sha256"]:
        raise RuntimeError("Actual execution witness hash mismatch")
    if actual["output"]["output"] != expected:
        raise RuntimeError("Actual read did not return the persisted fixture")
    return {"path": str(path), "sha256": witness["sha256"]}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--work", required=True, type=Path)
    p.add_argument("--serena", required=True, type=Path)
    a = p.parse_args(argv)
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    here = Path(__file__).resolve().parent
    py = Path(sys.executable).resolve()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PIE_", "PLUGIN_", "CODEX_", "OPENAI_"))
           and k not in {"GITHUB_TOKEN", "GH_TOKEN", "ACTIONS_RUNTIME_TOKEN",
                         "ACTIONS_ID_TOKEN_REQUEST_TOKEN"}}
    env["PYTHONUTF8"] = "1"
    result = {"schema": "pie-ci-runtime-relocation-v0.1", "verdict": "FAIL",
              "archive_sha256": a.sha256, "fresh_location": str(work),
              "existing_services_changed": False, "agent_dispatches": 0}
    started = False
    try:
        backend, opencode, serena = ports()
        extract, field, data = work/"relocated payload", work/"receiver field", work/"private data"
        boot = work/"bootstrap receipts"
        run([py, here/"bootstrap.py", "--archive", a.archive.resolve(strict=True),
             "--sha256", a.sha256, "--destination", extract, "--receipt-dir", boot,
             "--configure", "--repository-root", field, "--data-root", data,
             "--reuse-python", py, "--serena", a.serena.resolve(strict=True),
             "--backend-port", backend, "--opencode-backend-port", opencode,
             "--serena-port", serena], env, work, work/"bootstrap-command.json", 7200)
        root = Path(json.loads((boot/"RESULT.json").read_text(encoding="utf-8"))["distribution_root"])
        plugin = root/"plugin"
        local = json.loads((plugin/"runtime.local.json").read_text(encoding="utf-8"))
        server = json.loads((plugin/".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["pie-host-runtime"]
        service_env = {**env, **server["env"]}
        service_env["PIE_BUNDLE_DIGEST"] = json.loads((plugin/"BUNDLE_MANIFEST.json").read_text(encoding="utf-8"))["content_set_sha256"]
        launcher = plugin/"runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"
        run_root = Path(local["data_root"])/"backend"
        if not run_root.resolve().is_relative_to(data.resolve()):
            raise RuntimeError("Private run root escaped isolated data directory")
        start = [py, launcher, "start", "--port", backend, "--run-root", run_root, "--wait-seconds", "180"]
        stop = [py, launcher, "stop", "--port", backend, "--run-root", run_root]
        fixture = {"schema": "pie-ci-relocation-fixture-v0.1", "value": 11}
        fixture_rel = "PIE_v2.0/exchange/pie-ci-relocation-smoke/fixture.json"
        fixture_path = field/fixture_rel
        fixture_path.parent.mkdir(parents=True, exist_ok=False)
        save(fixture_path, fixture)
        request = {"question": IDENTITY, "scope": SCOPE,
                   "context": {"execution_authorized": True, "intake": {
                       "schema_id": "pie.intake."+IDENTITY,
                       "values": {"arguments": {"path": fixture_rel}, "bindings": {"use_defaults": True}}}}}
        req = work/"request.json"
        save(req, request)
        cmd = [py, here/"runner.py", "--plugin", plugin]
        started = True
        run(start, service_env, plugin, work/"start-before.json")
        before = get_status(backend, plugin, field, run_root)
        save(work/"status-before.json", before)
        run(cmd+["--receipt", work/"discovery.json", "discover", "--identity", IDENTITY],
            env, work, work/"discover-command.json")
        discovery = json.loads((work/"discovery.json").read_text(encoding="utf-8"))
        if discovery["reply"].get("status") != "DECLARED_TOOL_CONTRACT":
            raise RuntimeError("Tool contract discovery failed")
        skills_root = plugin/"skills"
        skills = sorted(x.parent.name for x in skills_root.glob("*/SKILL.md"))
        if not {"pie-tools", "pie-build", "pie-plan"}.issubset(skills):
            raise RuntimeError("Expected installed skills missing")
        run(cmd+["--receipt", work/"execution-before.json", "execute", "--request", req, "--authorize"],
            env, work, work/"execute-before-command.json")
        first = actual_read(work/"execution-before.json", fixture, run_root)
        run(stop, service_env, plugin, work/"stop-before.json", 60)
        started = False
        # The previous actual witness and receiver fixture must survive restart.
        if digest(Path(first["path"])) != first["sha256"]:
            raise RuntimeError("First receipt changed before restart")
        started = True
        run(start, service_env, plugin, work/"start-after.json")
        after = get_status(backend, plugin, field, run_root)
        save(work/"status-after.json", after)
        if before.get("pid") == after.get("pid"):
            raise RuntimeError("Restart not witnessed by a changed backend PID")
        if digest(Path(first["path"])) != first["sha256"]:
            raise RuntimeError("Persisted witness changed after restart")
        run(cmd+["--receipt", work/"execution-after.json", "execute", "--request", req, "--authorize"],
            env, work, work/"execute-after-command.json")
        second = actual_read(work/"execution-after.json", fixture, run_root)
        run([py, root/"setup.py", "verify", "--root", root], env, root,
            work/"verify-after-restart.json")
        result.update(verdict="PASS", skills=skills, backend_pids=[before.get("pid"),after.get("pid")],
                      bounded_operation=IDENTITY, execution_witnesses=[first,second],
                      fixture_sha256=digest(fixture_path),
                      scope="Isolated relocation, discovery, execution and restart; not whole workflow certification")
    except Exception as e:
        result["error"] = str(e)
    finally:
        if started:
            try:
                run(stop, service_env, plugin, work/"stop-final.json", 60)
            except Exception as e:
                result.update(verdict="FAIL", cleanup_error=str(e))
        save(work/"RESULT.json", result)
    print(json.dumps(result))
    return 0 if result["verdict"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())

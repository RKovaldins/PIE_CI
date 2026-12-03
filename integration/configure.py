"""Bind this checkout to an existing PIE installation and an explicit field."""
import argparse
import json
from pathlib import Path
import sys

from controller import new, ref


def configure(field, plugin, python, host, repository_id, routes=(), coupled_case=None, coding_request=None):
    repo = Path(__file__).resolve().parents[1]
    field, plugin, python = [Path(p).resolve(strict=True) for p in (field, plugin, python)]
    if coupled_case is None:
        raise ValueError("Bind the executed candidate/core/examiner comparison case")
    coupled_case = Path(coupled_case).resolve(strict=True)
    host = Path(host).resolve()
    host.mkdir(parents=True, exist_ok=False)
    workspace = host / "WORKSPACE.json"
    new(workspace, {"schema": "pie-receiver-workspace-v0.1",
                    "roots": {"workspace_root": str(field), "workspace": str(field)},
                    "roles": {"agent_projects": "PIE_v2.0/coordination/inbox/projects",
                              "inbox": "PIE_v2.0/coordination/inbox", "claims": "PIE_v2.0/claims",
                              "exchange": "PIE_v2.0/exchange"},
                    "scope": "EXPLICIT_FIELD; EXISTING_PIE_SERVICE_BINDING"})
    manifest = host / "INPUT_MANIFEST.json"
    inputs = [repo / n for n in ["integration/controller.py", "runtime/runner.py",
                                 ".github/PIE/adapter.py", "verification/verification_gate.py"]]
    new(manifest, {"schema": "pie-lane-exchange-v0.1", "artifacts": [ref(p) for p in inputs],
                   "parents": [], "dependencies": []})
    request = host / "APPROVED_REQUEST.json"
    new(request, {"question": "CheckEvidenceManifest", "scope": "pie-ci-integrated-software-source-check",
                  "context": {"execution_authorized": True,
                              "intake": {"schema_id": "pie.intake.evidence_manifest",
                                         "values": {"manifest_source": ref(manifest)}}}})
    selected = {"run": {"request_source": ref(request)}, "review": {"request_source": ref(request)}}
    for route in routes:
        name, path = route.split("=", 1)
        if name not in {"run", "review", "dream"}:
            raise ValueError("Route must select run, review or dream")
        selected[name] = {"request_source": ref(Path(path).resolve(strict=True))}
    if coding_request is not None:
        coding_request = Path(coding_request).resolve(strict=True)
        if json.loads(coding_request.read_text(encoding="utf-8")).get("schema") not in {
                'pie-ci-coding-controller-request-v0.1','pie-ci-self-construction-request-v0.1','pie-ci-pie-worker-request-v0.1'}:
            raise ValueError("Bind a CodingController request with an actual task grant")
        selected["run"] = {"worker": "CodingController", "request_source": ref(coding_request)}
    config = {"schema": "pie-ci-host-controller-v0.1", "repository_id": repository_id,
              "project_id": "pie-dev-repo-v1", "session_id": "pie-ci-host::" + host.name,
              "workspace_file": str(workspace), "plugin": str(plugin), "python": str(python),
              "runner_script": str(repo / "runtime/runner.py"), "journal_root": str(host / "journal"),
              "verification_root": str(host / "verification"),
              "coupled_review_case": ref(coupled_case),
              "method_state_root": str(host / "method-state"),
              "pile_root": str(host / "authority-pile"),
              "lease_file": str(field / "PIE_v2.0/claims/OPENCODE_RUNTIME.json"),
              "checkout": str(repo), "routes": selected,
              "software_checks": {k: [str(python), "-m", "unittest", "discover", "-s", s, "-p", p, "-v"]
                                  for k, s, p in [("runtime", "runtime", "test_runtime.py"),
                                                  ("github", ".github/tests", "test_adapter.py"),
                                                  ("verification", "verification", "test_verification_gate.py")]},
              "native_checks": {}}
    for part in ("journal", "verification"):
        (host / part).mkdir()
    (field / "PIE_v2.0/claims").mkdir(parents=True, exist_ok=True)
    config_file = host / "CONTROLLER.json"
    new(config_file, config)
    installed = json.loads((plugin / "runtime.local.json").read_text(encoding="utf-8-sig"))
    data = Path(installed.get("data_root") or installed.get("plugin_data") or host)
    # A caller may append the actual backend run root after observing status.
    binding = {"schema": "pie-github-runtime-binding-v0.1", "bound": True,
               "project_id": "pie-dev-repo-v1", "repository_id": repository_id,
               "workspace_file": str(workspace), "session_id": config["session_id"],
               "lease_interface": "EXCLUSIVE_CREATE_NEW_SHARED_OPENCODE_RUNTIME",
               "isolation_interface": "HOST_PINNED_NATIVE_REQUEST_AND_CREDENTIAL_FILTERED_CHILD",
               "argv": [str(python), str(repo / "integration/controller.py"), "--config", str(config_file),
                        "--request", "{request}", "--result", "{result}"],
               "sources": [ref(p) for p in [python, repo / "integration/controller.py",
                                            repo / "runtime/runner.py", repo / "runtime/coupled_review.py",
                                            repo / "runtime/repo_pile.py", coupled_case, config_file]],
               "receipt_roots": [str(host), str(data)],
               "budget_caps": {"seconds": 600, "model_tokens": 2048,
                               "tool_steps": 300 if coding_request is not None else 12, "candidates": 2},
               "allow_review_artifacts": False}
    new(host / "RUNTIME_BINDING.json", binding)
    return {"workspace_file": str(workspace), "runtime_config": str(host / "RUNTIME_BINDING.json"),
            "controller_config": str(config_file), "ledger_root": str(host / "github-ledger")}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("field", "plugin", "python", "host"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--repository-id", required=True, type=int)
    p.add_argument("--coupled-case", required=True, type=Path)
    p.add_argument("--route", action="append", default=[])
    p.add_argument("--coding-request", type=Path)
    a = p.parse_args()
    print(json.dumps(configure(a.field, a.plugin, a.python, a.host, a.repository_id,
        a.route, a.coupled_case, a.coding_request), indent=2))

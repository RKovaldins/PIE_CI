"""Exercise the browser adapter against real PIE, including crash/recovery.

These are explicitly local event stimuli. A GitHub-issued workflow event is a
separate final trial; the native operations here use the actual resident PIE.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.host = args.host.resolve(strict=True)
    repo = Path(__file__).resolve().parents[1]
    adapter = load("pie_github_adapter", repo / ".github/PIE/adapter.py")
    controller = load("pie_trusted_controller", repo / "integration/controller.py")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    checkout = out / "checkout"
    checkout.mkdir()
    config = controller.read(args.host / "CONTROLLER.json")
    binding_path = args.host / "RUNTIME_BINDING.json"
    ledger = adapter.Ledger(out / "ledger")
    records, checks = {}, []

    def request(label, operation="run", prior=None):
        raw = adapter.encoded({"schema": "pie-local-event-stimulus-v0.1", "label": label})
        return {"schema": adapter.REQUEST, "project_id": "pie-dev-repo-v1",
                "repository_id": config["repository_id"], "operation": operation,
                "kind": "repository", "number": 0, "target": "local-trial:" + ("crash" if prior or label == "crash" else label),
                "event_key": hashlib.sha256(raw + str(out).encode()).hexdigest(),
                "event_name": "workflow_dispatch", "event_sha256": adapter.sha(raw),
                "authority": {"schema": "pie-original-repo-authority-v0.1", "repository": "RKovaldins/PIE_CI",
                              "repository_id": config["repository_id"], "branch": "main", "revision": "a" * 40,
                              "source": "CONTROLLED_LOCAL_FIXTURE"},
                "authorization": "CURRENT_GITHUB_WRITE_PERMISSION", "publish_authorized": False,
                "prior_event_key": prior, "budget": {"seconds": 180, "model_tokens": 2048,
                                                       "tool_steps": 12, "candidates": 2}}, raw

    def execute(label, req, raw, binding=binding_path, db=ledger):
        result = adapter.run_event(req, raw, adapter.sha(adapter.encoded(req)), db,
                                   binding, checkout, out / "review")
        controller.new(out / (label + ".json"), result)
        records[label] = result
        return result

    def count_native():
        return len(list(Path(config["journal_root"]).glob("*/operation/native-return.json")))

    req, raw = request("normal")
    first = execute("normal", req, raw)
    checks.append({"id": "actual_native_execution", "passed": first["status"] == "EXECUTED"})
    before = count_native()
    duplicate = execute("duplicate", req, raw)
    checks.append({"id": "duplicate_no_redispatch", "passed": duplicate["status"] == "DUPLICATE" and before == count_native()})
    following, following_raw = request("continued")
    continued = execute("continued", following, following_raw)
    continued_native = controller.read(Path(config["journal_root"]) / following["event_key"] / "result.json")
    review = controller.bound(continued_native["coupled_review"])
    uptake = controller.bound(continued_native["method_uptake"])
    checks.append({"id": "next_event_consumes_prior_successor_as_its_baseline",
                   "passed": continued["status"] == "EXECUTED" and bool(uptake["prior_method_returns"])
                             and all(v["disposition"] == "UNCHANGED" for v in review["seats"].values())})
    crash_binding = controller.read(binding_path)
    crash_binding["argv"].append("--fault-after-native")
    controller.new(out / "crash-binding.json", crash_binding)
    crash, crash_raw = request("crash")
    failed = execute("crash", crash, crash_raw, out / "crash-binding.json")
    original = Path(config["journal_root"]) / crash["event_key"] / "executed.json"
    original_hash = controller.sha(original)
    checks.append({"id": "process_failure_after_real_native_return", "passed": failed["status"] == "INTERRUPTED" and original.is_file()})
    restarted = adapter.Ledger(out / "ledger")
    before = count_native()
    again = execute("restart-duplicate", crash, crash_raw, db=restarted)
    checks.append({"id": "restart_does_not_repeat_uncertain_work", "passed": again["status"] == "DUPLICATE" and count_native() == before})
    recovery, recovery_raw = request("recover", "recover", crash["event_key"])
    recovered = execute("recover", recovery, recovery_raw, db=restarted)
    checks.append({"id": "explicit_recovery_reuses_actual_consequence", "passed": recovered["status"] == "RECOVERED_EXECUTED" and controller.sha(original) == original_hash})
    prior = restarted.get(crash["event_key"])
    checks.append({"id": "recovered_consequence_changes_durable_event_state", "passed": prior["state"] == "EXECUTED"})
    checks.append({"id": "only_recovery_audit_is_new_execution", "passed": count_native() == before + 1})
    result = {"schema": "pie-ci-live-local-trial-v0.1", "event_origin": "EXPLICIT_LOCAL_CONTROLLED_STIMULI",
              "native_service": "ACTUAL_RESIDENT_PIE", "checks": checks,
              "passed": all(c["passed"] for c in checks),
              "reports": {k: {"status": v["status"], "reason": v["reason"]} for k, v in records.items()},
              "actual_receipts": [controller.ref(p) for p in sorted(Path(config["journal_root"]).glob("*/operation/native-return.json"))],
              "github_workflow_run": "SEPARATE_TRIAL_REQUIRED"}
    controller.new(out / "RESULT.json", result)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Finite executable probes. stdin binds the snapshot, fixture and comparison seat."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile


def load(path):
    spec = importlib.util.spec_from_file_location("examined_snapshot", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def closed_receipt(module):
    seat = module.compare_observations({"check": True}, {"check": True}, {"check": True})
    seat["executions"] = [{"phase": phase, "returncode": 0, "stdout": '{"check":true}'}
                          for phase in ("before", "after")]
    return {"schema": module.RESULT, "status": "COUPLED_REVIEW_CLOSED",
            "seats": {k: copy.deepcopy(seat) for k in module.SEATS}, "residue": [],
            "elapsed_seconds": 0}


def examine_reviewer(m):
    keys = ["unchanged", "improvement", "regression", "domain_mismatch", "typed_values",
            "missing_seat", "forged_verdict", "actual_output_controls_exit"]
    if not hasattr(m, "compare_observations"):
        return dict.fromkeys(keys, False)  # Actual absent capability in the parent.
    compare = m.compare_observations
    values = {"unchanged": compare({"x": True}, {"x": True}, {"x": True})["disposition"] == "UNCHANGED",
              "improvement": compare({"x": True}, {"x": False}, {"x": True})["disposition"] == "IMPROVED",
              "regression": compare({"x": True}, {"x": True}, {"x": False})["disposition"] == "REGRESSED",
              "typed_values": compare({"x": True}, {"x": True}, {"x": 1})["disposition"] == "REGRESSED"}
    try:
        compare({"x": True}, {"other": True}, {"x": True})
        values["domain_mismatch"] = False
    except ValueError:
        values["domain_mismatch"] = True
    receipt = closed_receipt(m)
    missing = copy.deepcopy(receipt)
    del missing["seats"]["core"]
    values["missing_seat"] = not m.closure_ready(missing)
    values["forged_verdict"] = not m.closure_ready({"schema": m.RESULT, "status": "COUPLED_REVIEW_CLOSED"})
    tampered = copy.deepcopy(receipt)
    tampered["seats"]["candidate"]["executions"][1]["stdout"] = '{"check":false}'
    values["actual_output_controls_exit"] = not m.closure_ready(tampered)
    return values


def examine_controller(m):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        route = root / "route.json"
        route.write_text("{}")
        count = []

        def native(config, request, work, seconds):
            count.append(True)
            work.mkdir()
            for name in ("native-return.json", "witness.json", "lease.json", "isolation.json"):
                m.new(work / name, {"fixture_only": True})
            return {"actual_consequence": {"passed": True, "executed_step_count": 1,
                        "execution_witness": m.ref(work / "witness.json")},
                    "native_return_ref": m.ref(work / "native-return.json"),
                    "lease_witness": m.ref(work / "lease.json"),
                    "isolation_witness": m.ref(work / "isolation.json"), "seconds": 1}
        m.native_call = native
        config = {"repository_id": 1, "project_id": "trial", "session_id": "trial",
                  "journal_root": str(root / "journal"), "routes": {"run": {"request_source": m.ref(route)}}}
        req = {"event_key": "a" * 64, "repository_id": 1, "project_id": "trial",
               "runtime_binding": {"session_id": "trial"}, "operation": "run", "budget": {"seconds": 60},
               "authority": {"schema": "pie-original-repo-authority-v0.1", "repository": "fixture/original",
                             "repository_id": 1, "branch": "main", "revision": "a" * 40,
                             "source": "CONTROLLED_LOCAL_FIXTURE"}}
        try:
            first = m.execute_event(config, req)
            withheld = first.get("status") != "EXECUTED"
        except ValueError:
            withheld = True
        retained = (root / "journal" / req["event_key"] / "consequence.json").exists()
        # Only the review boundary is stubbed here; the event controller is real.
        # A separate live trial exercises the complete native/backend path.
        if hasattr(m, "paired_review"):
            def finish(config, req, work):
                path = work / "trial-review.json"
                if not path.exists():
                    m.new(path, {"fixture_only": True, "elapsed_seconds": 0})
                return m.ref(path), m.ref(path)
            m.paired_review = finish
        try:
            resumed = m.execute_event(config, req)
            no_repeat = len(count) == 1 and resumed["status"] == "EXECUTED"
        except (ValueError, KeyError):
            no_repeat = False
        cancel = dict(req, event_key="b" * 64, operation="cancel")
        cancelled = m.execute_event(config, cancel)["status"] == "CANCEL_REQUESTED"
        return {"single_result_withheld": withheld, "consequence_retained": retained,
                "resume_without_reexecution": no_repeat, "cancel_preserved": cancelled}


def main():
    packet = json.load(sys.stdin)
    path = Path(packet["snapshot"]["path"])
    if hashlib.sha256(path.read_bytes()).hexdigest() != packet["snapshot"]["sha256"]:
        raise ValueError("snapshot changed")
    m = load(path)
    kind = packet["fixture"]["kind"]
    if kind == "controller":
        values = examine_controller(m)
    elif kind == "operator":
        classes = [v for k, v in vars(m).items() if k.startswith("PIEMainOperator") and isinstance(v, type)]
        owner = classes[-1]
        values = {"coupled_entry": hasattr(owner, "coupled_review"),
                  "projection_entry_retained": hasattr(owner, "projection_recovery"),
                  "inherited_mathematics": getattr(owner.fiber_audit, "__func__", owner.fiber_audit)
                    is getattr(classes[0].fiber_audit, "__func__", classes[0].fiber_audit)
                    if len(classes) > 1 else True}
    else:
        values = examine_reviewer(m)
    print(json.dumps(values))


if __name__ == "__main__":
    main()

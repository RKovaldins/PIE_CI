"""Trusted verification gate for PIE_CI. Native mathematics is delegated to PIE."""
import argparse
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PROJECT = "pie-dev-repo-v1"
SCHEMA = "pie-ci-verification-request-v0.1"
STAGES = ("freeze", "transport", "comparator", "hessian")
NATIVE = {"Verify": ("pie.intake.verify", 4),
          "CrossLaneRecoverableHessian": ("pie.intake.cross_lane_recoverable_hessian", 4),
          "CheckEvidenceManifest": ("pie.intake.evidence_manifest", 1)}


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_ref(ref, roots):
    path = Path(ref["path"])
    for root in map(lambda p: Path(p).resolve(), roots):
        target = (path if path.is_absolute() else root / path).resolve()
        if target.is_relative_to(root) and target.is_file():
            data = target.read_bytes()
            if digest(data) != ref["sha256"]:
                raise ValueError("STALE_SOURCE: " + str(path))
            return data
    raise ValueError("SOURCE_ABSENT_OR_OUTSIDE_BOUND_ROOT: " + str(path))


def pointer(obj, path):
    if not path:
        return obj
    if not path.startswith("/"):
        raise ValueError("INVALID_POINTER")
    for token in path[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        obj = obj[int(token)] if isinstance(obj, list) else obj[token]
    return obj


def select(req, policy, field):
    if req["schema"] != SCHEMA or req["project_id"] != PROJECT:
        raise ValueError("REQUEST_SCOPE_MISMATCH")
    if req["task_id"] not in ("runtime", "github", "generators", "verification",
                              "integration", "local-runner"):
        raise ValueError("UNKNOWN_TASK")
    for name in ("pile_ref", "plan_ref"):
        if req[name] != policy[name]:
            raise ValueError("PROJECT_PARENT_MISMATCH: " + name)
    for ref in [req["pile_ref"], req["plan_ref"], req["artifact"], *req["sources"]]:
        read_ref(ref, [field])
    paths = req["changed_paths"]
    if not paths or any(not p or Path(p).is_absolute() or ".." in Path(p).parts
                        or "\\" in p or ":" in p for p in paths):
        raise ValueError("INVALID_CHANGED_PATHS")
    ids = set()
    for p in paths:
        rules = [r for r in policy["routes"] if fnmatch.fnmatchcase(p, r["pattern"])]
        if not rules:
            raise ValueError("NEEDS_INTERFACE_CHECK_BINDING: " + p)
        for rule in rules:
            ids.update(rule["checks"])
    if not ids or not ids.issubset(policy["checks"]):
        raise ValueError("UNKNOWN_OR_EMPTY_CHECK_SET")
    return sorted(ids)


def native_request(kind, values, artifact, check_id):
    if kind == "Verify":
        if not all(values.get(k) for k in ("authority", "contestant", "parameters_source",
                                           "claim_scope", "claim_target")):
            raise ValueError("NEEDS_EXPLICIT_VERIFY_BINDINGS")
        if values["claim_target"] != {"kind": "artifact", "source": artifact}:
            raise ValueError("VERIFY_TARGET_MISMATCH")
    if kind == "CrossLaneRecoverableHessian":
        if (values.get("run_original_workflow") or not values.get("parameters") or
                set(values.get("lane_sources", {})) != {"left", "right"}):
            raise ValueError("NEEDS_PROJECT_COMMON_FRAME")
    return {"question": kind, "scope": PROJECT + "/verification/" + check_id,
            "context": {"execution_authorized": True,
                        "intake": {"schema_id": NATIVE[kind][0], "values": values}}}


def native_readout(kind, response, values, roots, expected):
    actual = response.get("routed_action", {}).get("actual_consequence", {})
    if (actual.get("passed") is not True or
            not actual.get("contract_identity", "").startswith(kind + "::") or
            actual.get("executed_step_count") != NATIVE[kind][1]):
        raise ValueError("NO_COMPLETE_NATIVE_EXECUTION_RETURN")
    witness = json.loads(read_ref(actual["execution_witness"], roots))
    stages = witness["actual_results"]
    if len(stages) != NATIVE[kind][1]:
        raise ValueError("WITNESS_STAGE_COUNT_MISMATCH")
    out = stages[-1]
    if kind == "Verify" and (out.get("verification_complete") is not True or
            out.get("certificate", {}).get("predicate_verdict") !=
            "SCOPED_EXECUTABLE_PREDICATES_PASSED"):
        raise ValueError("SCOPED_PREDICATES_OPEN")
    if kind == "CrossLaneRecoverableHessian":
        receipts = out["stage_receipts"]
        if (tuple(r["stage"] for r in receipts) != STAGES or
                not all(len(r["output_sha256"]) == 64 and len(r["source"]["sha256"]) == 64 for r in receipts) or
                out.get("lane_sources") != values["lane_sources"] or
                out.get("original_tool_outputs_overwritten") is not False or
                out.get("cross_lane_hessian_built") is not True):
            raise ValueError("INCOMPLETE_COLLISION_OR_WRONG_LANES")
    if not expected:
        raise ValueError("NEEDS_DECLARED_READOUT_ACCEPTANCE")
    for condition in expected:
        if pointer(out, condition["pointer"]) != condition["equals"]:
            raise ValueError("DECLARED_READOUT_NOT_MET: " + condition["pointer"])
    return {"status": "CHECK_PASSED", "scope": "SCOPED_NATIVE_READOUT",
            "witness": actual["execution_witness"]}


def write_new(path, obj):
    with path.open("xb") as f:
        f.write(encode(obj))
        f.flush()
        os.fsync(f.fileno())


def execute(packet, policy, timeout):
    argv = policy.get("executor_argv")
    if not argv:
        raise ValueError("NEEDS_TRUSTED_EXECUTOR_BINDING")
    proc = subprocess.run(argv, input=encode(packet), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=timeout, shell=False)
    return {"exit_code": proc.returncode, "stdout": proc.stdout.decode("utf-8", "replace"),
            "stderr": proc.stderr.decode("utf-8", "replace")}


def run(req, policy, field, journal):
    field, journal = Path(field).resolve(), Path(journal).resolve()
    ids = select(req, policy, field)
    inputs = {"request": req, "policy": policy}
    input_sha = digest(encode(inputs))
    identity = digest(encode([req["project_id"], req["task_id"], req["event_id"]]))
    journal.mkdir(parents=True, exist_ok=True)
    work = journal / identity
    try:
        work.mkdir()
    except FileExistsError:
        try:
            start = json.loads((work / "start.json").read_bytes())
        except (ValueError, OSError):
            return {"status": "RECOVERY_REQUIRED", "run": identity, "reason": "START_NOT_SEALED"}
        if start.get("input_sha256") != input_sha:
            return {"status": "EVENT_ID_CONFLICT", "run": identity}
        if (work / "return.json").exists():
            final = json.loads((work / "return.json").read_bytes())
            if final.get("input_sha256") != input_sha:
                raise ValueError("RETURN_INPUT_MISMATCH")
            for ref in final["step_refs"]:
                read_ref(ref, [work])
            return {"status": "DUPLICATE_REPLAY", "run": identity, "original_return": final}
        return {"status": "RECOVERY_REQUIRED", "run": identity,
                "retained_steps": sorted(p.name for p in work.glob("step-*.json")),
                "reason": "INTERRUPTED_OR_ACTIVE; NO AUTOMATIC_REDISPATCH"}
    write_new(work / "start.json", {"input_sha256": input_sha, "inputs": inputs, "selected_checks": ids})
    refs, verdicts = [], []
    roots = [field, *policy.get("evidence_roots", [])]
    for i, cid in enumerate(ids):
        check = policy["checks"][cid]
        kind = check["kind"]
        values = req.get("native_values", {}).get(cid, {})
        packet = {"check_id": cid, "kind": kind, "request": req, "check": check,
                  "input_sha256": input_sha}
        step = {"check_id": cid, "kind": kind, "input_sha256": input_sha}
        try:
            if kind in NATIVE:
                packet["native_request"] = native_request(kind, values, req["artifact"], cid)
            elif kind == "Lean":
                if not check.get("optional_formal_scope") or not values.get("expr") or not values.get("code"):
                    raise ValueError("NEEDS_SCOPED_LEAN_INPUT")
            elif kind != "software":
                raise ValueError("UNKNOWN_CHECK_KIND")
            packet["packet_sha256"] = digest(encode(packet))
            step["dispatch"] = packet
            write_new(work / ("dispatch-%03d.json" % i), packet)
            raw = execute(packet, policy, check["timeout_seconds"])
            step["raw_process_return"] = raw
            if raw["exit_code"] != 0:
                raise ValueError("TRUSTED_EXECUTOR_FAILED")
            response = json.loads(raw["stdout"])
            step["response"] = response
            if response.get("packet_sha256") != packet["packet_sha256"] or response.get("executed") is not True:
                raise ValueError("NO_CURRENT_EXECUTION_RECEIPT")
            if kind == "software":
                if response["exit_code"] != 0:
                    raise ValueError("SOFTWARE_CHECK_FAILED")
                result = {"status": "CHECK_PASSED", "scope": "OPERATIONAL_SOFTWARE_TRIAL"}
            elif kind == "Lean":
                formal = json.loads(read_ref(response["result_ref"], roots))
                if formal.get("formal_status") != "ORIGINAL_THREE_KERNELS_ACCEPTED":
                    raise ValueError("KERNEL_ACCEPTANCE_OPEN")
                result = {"status": "CHECK_PASSED", "scope": "KERNEL_ACCEPTANCE_ONLY",
                          "result_ref": response["result_ref"], "dependency_closure": "SEPARATE_VERIFY_OBLIGATION"}
            else:
                result = native_readout(kind, response["native_return"], values, roots, check.get("expect", []))
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as err:
            result = {"status": "WITHHELD", "reason": str(err)}
        step["result"] = result
        name = "step-%03d.json" % i
        write_new(work / name, step)
        refs.append({"path": name, "sha256": digest((work / name).read_bytes())})
        verdicts.append(result)
    final = {"schema": "pie-ci-verification-return-v0.1", "run": identity,
             "input_sha256": input_sha, "artifact": req["artifact"], "step_refs": refs,
             "verdicts": verdicts, "status": "SCOPED_CHECKS_PASSED" if all(
                 v["status"] == "CHECK_PASSED" for v in verdicts) else "WITHHELD",
             "certification": "NOT_GLOBAL_CERTIFICATION; CHECK_SCOPES_RETAINED"}
    write_new(work / "return.json", final)
    return final


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "policy", "field", "journal"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    try:
        result = run(json.loads(a.request.read_bytes()), json.loads(a.policy.read_bytes()), a.field, a.journal)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"status": "WITHHELD", "reason": str(exc)}
    print(json.dumps(result, indent=2))
    return 0 if result.get("original_return", result)["status"] == "SCOPED_CHECKS_PASSED" else 2


if __name__ == "__main__":
    sys.exit(main())

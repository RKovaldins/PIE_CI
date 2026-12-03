"""Trusted event-to-PIE controller. Host policy supplies the native requests.

No event body becomes code or an authorization. Results and dispatches are
retained before reporting, so recovery can reuse a witnessed consequence.
"""
import argparse
import copy
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HEX = re.compile(r"[0-9a-f]{64}\Z")
RESULT = "pie-github-runtime-result-v0.1"


def review_module():
    path = Path(__file__).resolve().parents[1] / "runtime/coupled_review.py"
    release = read(path.with_name("COUPLED_RELEASE.json"))
    if sha(path) != release["shared_implementation_sha256"]:
        raise ValueError("SHARED_REVIEW_RELEASE_MISMATCH")
    spec = importlib.util.spec_from_file_location("pie_ci_coupled_review", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reviewed(result):
    receipt = result.get("coupled_review")
    return bool(receipt and review_module().closure_ready(bound(receipt)))


def pile_module():
    path = Path(__file__).resolve().parents[1] / "runtime/repo_pile.py"
    release = read(path.with_name("COUPLED_RELEASE.json"))
    if sha(path) != release["repository_pile_sha256"]:
        raise ValueError("REPOSITORY_PILE_RELEASE_MISMATCH")
    spec = importlib.util.spec_from_file_location("pie_ci_repo_pile", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def freeze_comparison(config, source, work, previous):
    """The last actual successor becomes the next baseline, with owned bytes."""
    target = work / ("comparison-case-" + source["sha256"] + ".json")
    if target.exists():
        return ref(target)
    case = copy.deepcopy(bound(source))
    frozen = work / ("review-snapshot-" + source["sha256"])
    original_operator_dir = Path(case["seats"]["core"]["after"]["path"]).parent

    def freeze(binding, relative):
        # read_bound also verifies non-JSON executable sources.
        source_path = review_module().read_bound(binding, Path(config["checkout"]))
        destination = frozen / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if sha(destination) != binding["sha256"]:
                raise ValueError("FROZEN_REVIEW_SOURCE_CONFLICT")
        else:
            with destination.open("xb") as stream:
                stream.write(source_path.read_bytes())
        return ref(destination)

    for seat, relative in (("candidate", "integration/controller.py"),
                           ("core", "operators/" + Path(case["seats"]["core"]["after"]["path"]).name),
                           ("examiner", "runtime/coupled_review.py")):
        case["seats"][seat]["after"] = freeze(case["seats"][seat]["after"], relative)
    dependencies = []
    for binding in case.get("dependencies", []):
        path = Path(binding["path"])
        dependencies.append(freeze(binding, "operators/" + path.name)
                            if path.parent == original_operator_dir else binding)
    for name in ("coupled_review.py", "repo_pile.py", "COUPLED_RELEASE.json"):
        binding = ref(Path(__file__).resolve().parents[1] / "runtime" / name)
        dependencies.append(freeze(binding, "runtime/" + name))
    case["dependencies"] = dependencies
    if previous:
        last = bound(previous[-1])
        review = bound(last["review"])
        if review_module().closure_ready(review):
            for seat in review_module().SEATS:
                baseline = review["seats"][seat]["executions"][-1]["snapshot"]
                review_module().read_bound(baseline, Path(config["checkout"]))
                case["seats"][seat]["before"] = baseline
            case["prior_method_return"] = previous[-1]
    new(target, case)
    return ref(target)


def paired_review(config, req, work):
    """The trusted host binds the experiment; event text cannot replace it."""
    source = config.get("coupled_review_case")
    if not source:
        raise ValueError("NEEDS_BINDINGS: COUPLED_REVIEW_CASE; CONSEQUENCE_RETAINED")
    bound(source)
    release_file = Path(config["plugin"]) / "COUPLED_RELEASE.json"
    installed = read(release_file)
    local = read(Path(__file__).resolve().parents[1] / "runtime/COUPLED_RELEASE.json")
    if installed != local:
        raise ValueError("CI_AND_PLUGIN_RELEASE_MISMATCH")
    state = Path(config["method_state_root"])
    state.mkdir(parents=True, exist_ok=True)
    learned = state / (req["event_key"] + ".json")
    previous = [ref(p) for p in sorted(state.glob("*.json"), key=lambda p:p.stat().st_mtime_ns) if p != learned]
    comparison_source = freeze_comparison(config, source, work, previous)
    path = work / ("coupled-review-" + source["sha256"] + ".json")
    if path.exists():
        receipt = read(path)
    else:
        receipt = review_module().run_review(comparison_source, python=config["python"],
                                             timeout_seconds=min(60, req["budget"]["seconds"]))
        new(path, receipt)
    if not review_module().closure_ready(receipt):
        raise ValueError("COUPLED_REVIEW_OPEN; CONSEQUENCE_RETAINED")
    if not learned.exists():
        new(learned, {"schema": "pie-ci-method-uptake-v0.1", "event_key": req["event_key"],
                      "request": ref(work / "request.json"), "consequence": ref(work / "consequence.json"),
                      "review": ref(path), "comparison_case": comparison_source, "prior_method_returns": previous,
                      "dispositions": {k: v["disposition"] for k, v in receipt["seats"].items()},
                      "residue": receipt["residue"]})
    return ref(path), ref(learned)


def encoded(value):
    # Match the GitHub adapter's canonical bytes, including its final newline.
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ref(path):
    return {"path": str(Path(path).resolve()), "sha256": sha(path)}


def new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(value))
        stream.flush()
        os.fsync(stream.fileno())


def bound(source):
    path = Path(source["path"]).resolve(strict=True)
    if not HEX.fullmatch(source.get("sha256", "")) or sha(path) != source["sha256"]:
        raise ValueError("SOURCE_BINDING_STALE")
    return read(path)


def clean_env():
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME",
               "USERPROFILE", "LOCALAPPDATA", "APPDATA", "LANG", "LC_ALL", "COMSPEC", "PATHEXT"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def evidence_manifest(path, artifacts, dependencies=()):
    new(path, {"schema": "pie-lane-exchange-v0.1", "artifacts": [ref(x) for x in artifacts],
               "parents": [], "dependencies": [ref(x) for x in dependencies]})
    return {"question": "CheckEvidenceManifest", "scope": "pie-ci-recover-retained-consequence",
            "context": {"execution_authorized": True,
                        "intake": {"schema_id": "pie.intake.evidence_manifest",
                                   "values": {"manifest_source": ref(path)}}}}


@contextmanager
def lease(config, work):
    path = Path(config["lease_file"])
    owner = {"schema": "pie-owned-execution-lease-v0.1", "pid": os.getpid(),
             "session_id": config["session_id"], "work": str(work.resolve()),
             "created_unix": time.time()}
    try:
        new(path, owner)
    except FileExistsError:
        raise ValueError("SHARED_RUNTIME_LEASE_OCCUPIED")
    new(work / "lease-acquired.json", owner)
    try:
        yield ref(work / "lease-acquired.json")
    finally:
        # Release only the exact lease acquired by this invocation.
        if path.exists() and read(path) == owner:
            path.unlink()
            new(work / "lease-released.json", {"owner": owner, "released": True})


def native_call(config, native_request, work, seconds):
    work.mkdir(parents=True, exist_ok=False)
    if native_request.get("context", {}).get("execution_authorized") is not True:
        raise ValueError("NATIVE_EXECUTION_GRANT_MISSING")
    new(work / "native-request.json", native_request)
    isolation = {"schema": "pie-trusted-operation-boundary-v0.1",
                 "workspace_file": ref(config["workspace_file"]),
                 "working_directory": str(work.resolve()),
                 "runtime_runner": ref(config["runner_script"]),
                 "publishing_credentials_forwarded": False,
                 "contributor_checkout_executed": False,
                 "mechanism": "HOST_PINNED_NATIVE_REQUEST_AND_CREDENTIAL_FILTERED_CHILD",
                 "scope": "TRUSTED_OPERATION_BOUNDARY; NOT_AN_OS_SANDBOX"}
    new(work / "isolation.json", isolation)
    argv = [config["python"], config["runner_script"], "--plugin", config["plugin"],
            "--receipt", str(work / "native-return.json"), "--timeout", str(seconds),
            "execute", "--request", str(work / "native-request.json"), "--authorize"]
    with lease(config, work) as lease_ref:
        started = time.monotonic()
        with (work / "stdout.log").open("xb") as stdout, (work / "stderr.log").open("xb") as stderr:
            process = subprocess.Popen(argv, cwd=work, env=clean_env(), stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, shell=False)
            new(work / "dispatch.json", {"argv": argv, "pid": process.pid,
                                         "request_sha256": digest(encoded(native_request))})
            try:
                code = process.wait(timeout=seconds + 15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise ValueError("NATIVE_DISPATCH_INTERRUPTED_RECONCILIATION_REQUIRED")
        raw = read(work / "native-return.json")
        reply = raw.get("reply", {})
        consequence = reply.get("routed_action", {}).get("actual_consequence")
        if not isinstance(consequence, dict) or not consequence.get("execution_witness"):
            raise ValueError("NO_ACTUAL_NATIVE_CONSEQUENCE")
        bound(consequence["execution_witness"])
        if code != 0 or consequence.get("passed") is not True:
            raise ValueError("NATIVE_OPERATION_FAILED")
        return {"actual_consequence": consequence, "lease_witness": lease_ref,
                "isolation_witness": ref(work / "isolation.json"),
                "native_return_ref": ref(work / "native-return.json"),
                "seconds": max(1, math.ceil(time.monotonic() - started))}


def base_request(req):
    return {k: v for k, v in req.items() if k not in {
        "runtime_binding", "prior_request", "prior_request_sha256"}}


def coding_http(binding, path, body=None):
    """Use only the explicitly bound, existing local CodingController."""
    endpoint = binding["endpoint"]
    parsed = urllib.parse.urlsplit(endpoint)
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.username or parsed.password or parsed.path not in {"", "/"}
            or parsed.query or parsed.fragment or not parsed.port):
        raise ValueError("CODING_CONTROLLER_LOOPBACK_BINDING_REQUIRED")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError("CODING_CONTROLLER_REDIRECT_REFUSED")

    headers = {"Content-Type": "application/json"}
    if body is not None:
        token = Path(binding["token_file"]).read_text(encoding="utf-8").strip()
        if not token or len(token) > 1024 or any(c.isspace() for c in token):
            raise ValueError("CODING_CONTROLLER_CAPABILITY_INVALID")
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(endpoint.rstrip("/") + path,
        data=encoded(body) if body is not None else None, headers=headers)
    timeout = binding.get("timeout_seconds", 30)
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 1 <= timeout <= 60:
        raise ValueError("CODING_CONTROLLER_BOUNDED_TIMEOUT_REQUIRED")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        payload = response.read(4_000_001)
    if len(payload) > 4_000_000:
        raise ValueError("CODING_CONTROLLER_RETURN_TOO_LARGE")
    return json.loads(payload)


def coding_call(config, request, work, seconds):
    """Carry an actual CodingController task; do not generate its actions here."""
    if request.get('schema') in {'pie-ci-self-construction-request-v0.1','pie-ci-pie-worker-request-v0.1'}:
        return construction_call(config,request,work,seconds)
    if request.get("schema") != "pie-ci-coding-controller-request-v0.1":
        raise ValueError("CODING_CONTROLLER_REQUEST_UNBOUND")
    binding, grant = request["runtime"], bound(request["grant_source"])
    if grant.get("execution_authorized") is not True:
        raise ValueError("CODING_CONTROLLER_EXECUTION_GRANT_MISSING")
    for name in ("python", "evaluator", "executor_binding"):
        source = grant[name]
        if sha(Path(source["path"])) != source["sha256"]:
            raise ValueError("CODING_CONTROLLER_GRANT_SOURCE_CHANGED")
    for source in grant.get("model_sources", []):
        if sha(Path(source["path"])) != source["sha256"]:
            raise ValueError("CODING_CONTROLLER_MODEL_SOURCE_CHANGED")
    work.mkdir(parents=True, exist_ok=True)
    request_path = work / "coding-request.json"
    if request_path.exists():
        if read(request_path) != request:
            raise ValueError("CODING_CONTROLLER_REQUEST_CONFLICT")
    else:
        new(request_path, request)
    final = work / "coding-result.json"
    if final.exists():
        result = read(final)
        bound(result["actual_consequence"]["execution_witness"])
        for artifact in result["actual_consequence"]["produced_artifacts"]:
            if sha(Path(artifact["path"])) != artifact["sha256"]:
                raise ValueError("CODING_CONTROLLER_ARTIFACT_CHANGED")
        return result

    def observe():
        health = coding_http(binding, "/health")
        if health.get("identity") != binding["identity"]:
            raise ValueError("CODING_CONTROLLER_IDENTITY_CHANGED")
        expected = binding.get("implementation", {})
        if not expected or any(health.get("implementation", {}).get(k) != v for k, v in expected.items()):
            raise ValueError("CODING_CONTROLLER_IMPLEMENTATION_CHANGED")
        return coding_http(binding, "/coding")

    started = time.monotonic()
    acknowledgement = work / "coding-acknowledgement.json"
    intent = work / "coding-intent.json"
    lease_work = work / ("lease-%d-%d" % (os.getpid(), time.time_ns()))
    lease_work.mkdir()
    with lease(config, lease_work) as lease_ref:
        state = observe()
        if acknowledgement.exists():
            ack = read(acknowledgement)
            if ack["request_sha256"] != digest(encoded(request)):
                raise ValueError("CODING_CONTROLLER_ACKNOWLEDGEMENT_CONFLICT")
            task_id = ack["task_id"]
        else:
            if intent.exists():
                raise ValueError("CODING_CONTROLLER_DISPATCH_AMBIGUOUS; ORIGINAL_NOT_REPLAYED")
            if any(t.get("status") == "running" for t in state["tasks"].values()):
                raise ValueError("CODING_CONTROLLER_BUSY")
            new(intent, {"request_sha256": digest(encoded(request)), "runtime_identity": binding["identity"]})
            returned = coding_http(binding, "/coding/start", grant)
            task_id = returned.get("task_id", "")
            if not re.fullmatch(r"[0-9a-f]{32}", task_id):
                raise ValueError("CODING_CONTROLLER_TASK_ACKNOWLEDGEMENT_INVALID")
            new(acknowledgement, {"request_sha256": digest(encoded(request)), "task_id": task_id})
        sequence = len(list(work.glob("coding-observation-*.json")))
        while True:
            state = observe()
            task = state["tasks"].get(task_id)
            if not task or task.get("domain") != grant["domain"]:
                raise ValueError("CODING_CONTROLLER_ACKNOWLEDGED_TASK_MISMATCH")
            new(work / ("coding-observation-%06d.json" % sequence), state)
            sequence += 1
            if task["status"] == "completed":
                break
            if task["status"] != "running":
                raise ValueError("CODING_CONTROLLER_TASK_OPEN: " + task["status"])
            if time.monotonic() - started >= seconds:
                raise ValueError("CODING_CONTROLLER_DEADLINE; ACKNOWLEDGED_TASK_RETAINED")
            time.sleep(min(0.25, max(0.001, seconds - (time.monotonic() - started))))
        solution = task.get("solution") or {}
        directory = Path(grant["directory"]).resolve(strict=True)
        artifact = (directory / solution["path"]).resolve(strict=True)
        if not artifact.is_relative_to(directory):
            raise ValueError("CODING_CONTROLLER_ARTIFACT_OUTSIDE_TASK")
        witness = work / "coding-return.json"
        new(witness, {"schema": "pie-ci-coding-controller-return-v0.1", "task_id": task_id,
            "request": ref(request_path), "acknowledgement": ref(acknowledgement),
            "runtime_identity": binding["identity"], "actual_task": task,
            "artifact": ref(artifact), "observation_count": sequence,
            "scope": "ACTUAL_CODING_CONTROLLER_CONSTRUCTION; NOT_FORMAL_CERTIFICATION"})
        isolation = work / "isolation.json"
        if not isolation.exists():
            new(isolation, {"schema": "pie-trusted-operation-boundary-v0.1",
                "mechanism": "HOST_PINNED_EXISTING_CODING_CONTROLLER", "publishing_credentials_forwarded": False,
                "contributor_checkout_executed": False, "scope": "EXISTING_OWNED_CODING_WORKSPACE"})
        consequence = {"executed_step_count": task["operations"], "execution_witness": ref(witness),
            "contract_identity":"CodingController::"+grant['domain']+'::'+sha(artifact),
            "passed": True, "readout_verdict": "CODING_CONTROLLER_TASK_COMPLETED",
            "scope": "ACTUAL_FINITE_DOMAIN_CONSTRUCTION_NOT_SOURCE_ADMISSION", "produced_artifacts": [ref(artifact)]}
        returned = {"actual_consequence": consequence, "lease_witness": lease_ref,
            "isolation_witness": ref(isolation), "native_return_ref": ref(witness),
            "worker_kind": "CodingController", "seconds": max(1, math.ceil(time.monotonic() - started))}
        # Retain the same envelope used by recovery-manifest construction.
        native_return = work / "native-return.json"
        if not native_return.exists():
            new(native_return, {"schema": "pie-ci-worker-return-v0.1", "worker_kind": "CodingController", **returned})
        new(final, returned)
        return returned


def construction_call(config,request,work,seconds):
    """Project the host-pinned constructor into the existing event workflow."""
    policy=bound(request['policy_source'])
    if policy.get('worker')!='CodingController' or policy.get('LLM') is not False:
        raise ValueError('NON_LLM_CONSTRUCTOR_POLICY_REQUIRED')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generators'))
    work.mkdir(parents=True,exist_ok=True)
    trigger=request.get('trigger','manual')
    started=time.monotonic()
    native_worker=policy.get('pipeline')=='PIE_WORKER'
    if native_worker:
        from pie_worker import tick
    else:
        from self_construct import tick
    with lease(config,work) as lease_ref:
        returned=tick(policy,trigger)
    if returned.get('status') not in {'EXECUTED','REUSED'}:
        raise ValueError('CONSTRUCTOR_REMAINS_OPEN: '+returned.get('status','NILL'))
    if native_worker:
        if returned.get('passed') is not True:raise ValueError('NATIVE_WORKER_GOAL_NOT_PASSED')
        program={'path':str(Path(policy['directory'])/returned['solution']['path']),
                 'sha256':returned['solution']['id']}
    else:
        retained=bound(returned['prior']) if returned['status']=='REUSED' else returned
        program=retained['construction']['program']
    if sha(Path(program['path']))!=program['sha256']:raise ValueError('CONSTRUCTOR_PROGRAM_CHANGED')
    witness=work/'construction-return.json'
    if witness.exists():
        if read(witness)!=returned:raise ValueError('CONSTRUCTOR_RETURN_CONFLICT')
    else:new(witness,returned)
    isolation=work/'isolation.json'
    if not isolation.exists():new(isolation,{'schema':'pie-trusted-operation-boundary-v0.1',
        'mechanism':'SOURCE_BOUND_CODING_CONTROLLER_CONSTRUCTOR','publishing_credentials_forwarded':False,
        'contributor_checkout_executed':False,'scope':'FINITE_GENERATED_PROGRAM_AND_ACTUAL_OPENCODE_RETURNS'})
    def controller_operations(value):
        return value['operations']+sum(controller_operations(item['child_return']) for item in
            value['solution']['native_return']['consequence']['actual_results'] if 'child_return' in item)
    witnessed_steps=controller_operations(returned) if native_worker else sum(
        item['actual_consequence']['executed_step_count'] for item in retained['returns'])
    new_dispatches=0 if returned['status']=='REUSED' else witnessed_steps
    result={'worker_kind':'CodingController','actual_consequence':{'passed':True,
        'contract_identity':(returned['solution']['native_return']['consequence']['contract_identity'] if native_worker else
                             'CodingController::repository_projection_program_v0_1::'+program['sha256']),
        'executed_step_count':witnessed_steps,'actual_new_dispatches':new_dispatches,
        'execution_witness':ref(witness),'produced_artifacts':[program],
        'readout_verdict':'CONSTRUCTOR_EXECUTED' if returned['status']=='EXECUTED' else 'CONSTRUCTOR_CONSEQUENCE_REUSED',
        'scope':('SOURCE_BOUND_NATIVE_PIE_WORKER; CANONICAL_SOURCE_ADMISSION_REMAINS_SEPARATE' if native_worker else
                 'FINITE_LOCAL_SELF_CONSTRUCTION; CANONICAL_SOURCE_ADMISSION_REMAINS_SEPARATE')},
        'lease_witness':lease_ref,'isolation_witness':ref(isolation),'native_return_ref':ref(witness),
        'seconds':max(1,math.ceil(time.monotonic()-started))}
    native=work/'native-return.json'
    if not native.exists():new(native,{'schema':'pie-ci-worker-return-v0.1',**result})
    return result


def execute_event(config, req, fault_after_native=False):
    authority = pile_module().check_authority(req.get("authority"))
    key = req.get("event_key", "")
    if not HEX.fullmatch(key) or req.get("repository_id") != config["repository_id"]:
        raise ValueError("EVENT_OR_REPOSITORY_UNBOUND")
    if req.get("project_id") != config["project_id"]:
        raise ValueError("PROJECT_MISMATCH")
    runtime_binding = req.get("runtime_binding", {})
    if runtime_binding.get("session_id") != config["session_id"]:
        raise ValueError("RUNTIME_SESSION_MISMATCH")
    work = Path(config["journal_root"]) / key
    work.mkdir(parents=True, exist_ok=True)
    request_path = work / "request.json"
    if request_path.exists():
        if read(request_path) != req:
            raise ValueError("EVENT_INPUT_CONFLICT")
    else:
        new(request_path, req)
    done = work / "result.json"
    if done.exists():
        result = read(done)
        if result.get("status") in {"EXECUTED", "RECOVERED_EXECUTED"} and not reviewed(result):
            raise ValueError("LEGACY_RESULT_NEEDS_COUPLED_REVIEW")
        return result
    recorded = work / "executed.json"
    if recorded.exists():
        result = read(recorded)
        if not reviewed(result):
            raise ValueError("RETAINED_RESULT_NEEDS_COUPLED_REVIEW")
        new(done, result)
        return result
    consequence_path = work / "consequence.json"
    operation = req.get("operation")
    route = config.get("routes", {}).get(operation, {})
    coding = route.get("worker") == "CodingController"
    if (work / "operation").exists() and not consequence_path.exists() and not coding:
        raise ValueError("AMBIGUOUS_DISPATCH_REQUIRES_EXPLICIT_RECOVERY")
    if operation == "cancel":
        result = {"schema": RESULT, "event_key": key, "status": "CANCEL_REQUESTED",
                  "prior_event_key": req.get("prior_event_key"), "request_sha256": digest(encoded(base_request(req)))}
        new(work / "cancel-request.json", result)
        new(done, result)
        return result
    recovered = None
    if operation == "recover":
        prior_key = req.get("prior_event_key", "")
        if not HEX.fullmatch(prior_key):
            raise ValueError("RECOVERY_TARGET_UNBOUND")
        prior = Path(config["journal_root"]) / prior_key
        original = prior / "executed.json"
        if not original.exists() and (prior / "consequence.json").exists():
            # Resume the missing review, using the retained original operation.
            execute_event(config, read(prior / "request.json"))
        if not original.exists():
            result = {"schema": RESULT, "event_key": key, "status": "RECOVERY_OPEN",
                      "prior_event_key": prior_key, "reason": "NO_RETAINED_EXECUTION; ORIGINAL_NOT_REPLAYED"}
            new(done, result)
            return result
        recovered = read(original)
        if recovered["request_sha256"] != req.get("prior_request_sha256"):
            raise ValueError("RECOVERY_ORIGINAL_REQUEST_MISMATCH")
        bound(recovered["actual_consequence"]["execution_witness"])
        native_request = evidence_manifest(work / "recovery-manifest.json",
                                           [original, prior / "operation/native-return.json"])
    else:
        route = config.get("routes", {}).get(operation)
        if not route:
            raise ValueError("NEEDS_BINDINGS: APPROVED_OPERATION_ROUTE")
        native_request = bound(route["request_source"])
    if consequence_path.exists():
        retained = read(consequence_path)
        actual, usage = retained["actual"], retained["usage"]
        bound(actual["actual_consequence"]["execution_witness"])
    else:
        actual = (coding_call if coding else native_call)(config, native_request,
            work / "operation", req["budget"]["seconds"])
        usage = {"seconds": actual.pop("seconds"), "tool_steps": actual["actual_consequence"].get('actual_new_dispatches',actual["actual_consequence"]["executed_step_count"]),
                 "model_tokens": 0, "candidates": 0}
        new(consequence_path, {"actual": actual, "usage": usage})
    pile_root = Path(config.get("pile_root") or Path(config["journal_root"]).parent / "authority-pile")
    consequence_record = pile_module().record(pile_root, authority, "experiment",
        [ref(request_path), ref(consequence_path), actual["actual_consequence"]["execution_witness"]],
        question=req.get("target") or "Repository operation and its consequences")
    # Model-free audit routes have exact zero model use. Generator routes bind
    # their own measured token/candidate counters rather than inventing them.
    if operation == "dream":
        full = bound(actual["actual_consequence"]["execution_witness"])
        workers = [row["worker_return"] for row in full.get("actual_results", []) if "worker_return" in row]
        if not workers:
            raise ValueError("GENERATOR_ACCOUNTING_NEEDS_BINDINGS")
        usage.update(model_tokens=sum(row.get("provenance", {}).get("generated_token_count", 0) for row in workers),
                     candidates=sum(row.get("candidate") is not None for row in workers))
    review_ref, uptake_ref = paired_review(config, req, work)
    review_record = pile_module().record(pile_root, authority, "review", [review_ref, uptake_ref],
        question="What changed in the candidate and the machinery examining it?", parents=[consequence_record])
    usage["seconds"] += math.ceil(bound(review_ref)["elapsed_seconds"])
    result = {"schema": RESULT, "event_key": key,
              "status": "RECOVERED_EXECUTED" if recovered else "EXECUTED",
              "request_sha256": digest(encoded(base_request(req))), "budget_usage": usage,
              "artifacts": [], "authority": authority, "pile_records": [consequence_record, review_record],
              "coupled_review": review_ref, "method_uptake": uptake_ref, **actual}
    if recovered:
        result.update(prior_event_key=req["prior_event_key"], recovered=recovered)
    if operation == "dream":
        result["proposal_only"] = True
    new(recorded, result)
    if fault_after_native:
        # Explicit adversarial trial: the actual consequence is durable, but
        # this process dies before delivering the caller's result file.
        os._exit(71)
    new(done, result)
    return result


def verification_packet(config, packet):
    check_id = packet["check_id"]
    answer = {"packet_sha256": packet["packet_sha256"], "executed": True}
    work = Path(config["verification_root"]) / packet["packet_sha256"]
    if packet["kind"] == "software":
        argv = config.get("software_checks", {}).get(check_id)
        if not argv:
            raise ValueError("UNBOUND_TRUSTED_SOFTWARE_CHECK")
        work.mkdir(parents=True, exist_ok=False)
        process = subprocess.run(argv, cwd=config["checkout"], env=clean_env(),
                                 capture_output=True, text=True, timeout=packet["check"]["timeout_seconds"])
        answer.update(exit_code=process.returncode, stdout=process.stdout, stderr=process.stderr)
    else:
        expected = config.get("native_checks", {}).get(check_id)
        native_request = packet["native_request"]
        if not expected or encoded(bound(expected)) != encoded(native_request):
            raise ValueError("UNBOUND_TRUSTED_NATIVE_CHECK")
        actual = native_call(config, native_request, work, packet["check"]["timeout_seconds"])
        answer["native_return"] = bound(actual["native_return_ref"])["reply"]
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--verification-stdin", action="store_true")
    parser.add_argument("--fault-after-native", action="store_true")
    args = parser.parse_args(argv)
    config = read(args.config)
    if args.verification_stdin:
        packet = json.load(sys.stdin)
        result = verification_packet(config, packet)
        print(json.dumps(result))
        return 0
    if not args.request or not args.result:
        parser.error("--request and --result are required")
    req = read(args.request)
    try:
        result = execute_event(config, req, args.fault_after_native)
    except Exception as error:
        uncertain = (Path(config["journal_root"]) / req.get("event_key", "") / "operation").exists()
        result = {"schema": RESULT, "event_key": req.get("event_key"), "status": "INTERRUPTED" if uncertain else "BLOCKED",
                  "reason": str(error)}
        if req.get("operation") in {"recover", "cancel"}:
            result["prior_event_key"] = req.get("prior_event_key")
    new(args.result, result)
    print(json.dumps({"status": result["status"], "event_key": result["event_key"]}))
    return 0 if result["status"] in {"EXECUTED", "RECOVERED_EXECUTED", "CANCEL_REQUESTED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())

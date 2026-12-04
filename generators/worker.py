"""Bounded dreaming-derived worker over PIE's existing resident model.

Triggers, pressure identity, alternatives, actual native returns and subsequent
trial returns are persistent. Missing construction bindings remain explicit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integration"))
from controller import bound, encoded, native_call, new, read, ref


def tick(policy, trigger):
    if policy.get('worker') == 'CodingController':
        if policy.get('pipeline')=='PIE_WORKER':
            from pie_worker import tick as pie_tick
            return pie_tick(policy,trigger)
        from self_construct import tick as construct_tick
        return construct_tick(policy,trigger)
    if policy.get('LLM') is False:
        raise ValueError('LLM disabled: bind the CodingController construction route')
    config = bound(policy["controller_config"])
    native_request = bound(policy["generation_request"])
    pressure = {"generation_request": policy["generation_request"],
                "sources": policy.get("pressure_sources", []), "trigger": trigger}
    for source in pressure["sources"]:
        bound(source)
    pressure_id = hashlib.sha256(encoded(pressure)).hexdigest()
    journal = Path(policy["journal_root"])
    journal.mkdir(parents=True, exist_ok=True)
    work = journal / pressure_id
    if work.exists():
        final = work / "RESULT.json"
        return {"status": "REUSED", "prior": ref(final)} if final.exists() else {
            "status": "RECOVERY_REQUIRED", "work": str(work)}
    work.mkdir()
    new(work / "pressure.json", pressure)
    alternatives = []
    count = policy["max_candidates"]
    if not isinstance(count, int) or not 1 <= count <= 8:
        raise ValueError("Explicit candidate budget between one and eight required")
    for index in range(count):
        request = json.loads(json.dumps(native_request))
        grant = request["context"]["intake"]["values"]["authorization"]
        grant["request_id"] = pressure_id + ":" + str(index)
        returned = native_call(config, request, work / ("proposal-%02d" % index), policy["seconds_per_candidate"])
        full = bound(returned["actual_consequence"]["execution_witness"])
        rows = [r for r in full.get("actual_results", []) if "worker_return" in r]
        alternatives.append({"native_return": returned, "workers": [r["worker_return"] for r in rows]})
    new(work / "ALTERNATIVES.json", alternatives)
    # These are typed source-bound continuation requests, not prose selected
    # by a model. Each real construction/trial return remains separately bound.
    follow = []
    for index, source in enumerate(policy.get("construction_and_trial_requests", [])):
        follow.append(native_call(config, bound(source), work / ("follow-%02d" % index), policy["seconds_per_candidate"]))
    result = {"schema": "pie-hallucinating-worker-return-v0.1", "pressure_id": pressure_id,
              "alternatives": ref(work / "ALTERNATIVES.json"), "follow_up_returns": follow,
              "status": "ACTUAL_GENERATION_AND_TRIAL_RETURNS" if follow else "GENERATION_RETAINED_CONSTRUCTION_BINDINGS_OPEN",
              "candidate_count": count, "evidence_rank_delta": 0,
              "canonical_changes": False, "next_pressure": "Actual trial consequences and unresolved construction bindings"}
    new(work / "RESULT.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", required=True, type=Path)
    p.add_argument("--trigger", choices=["manual", "source-change", "interval"], default="manual")
    p.add_argument("--once", action="store_true")
    a = p.parse_args()
    while True:
        policy = read(a.policy)
        if a.trigger not in policy.get("enabled_triggers", []):
            raise SystemExit("Trigger is not enabled by this host policy")
        if (Path(policy['journal_root']) / 'STOP').exists():
            break
        try:
            result = tick(policy, a.trigger)
        except Exception as error:
            result = {'status':'NEEDS_BINDINGS','worker_kind':policy.get('worker'),
                      'error':type(error).__name__+': '+str(error),'effect_replay_authorized':False}
        if policy.get('worker')=='CodingController':
            from self_construct import save
            import os
            save(Path(policy['journal_root'])/'WORKER_STATUS.json',
                 {'pid':os.getpid(),'observed_at':time.time(),'status':'RUNNING',
                  'policy':str(a.policy.resolve()),'last_result':result,
                  'LLM':False,'next_tick_seconds':policy.get('interval_seconds')})
        print(json.dumps(result), flush=True)
        if a.once:
            if result.get('status')=='NEEDS_BINDINGS':raise SystemExit(1)
            break
        interval = policy.get("interval_seconds")
        if not isinstance(interval, int) or interval < 60:
            raise SystemExit("Explicit interval of at least sixty seconds required")
        time.sleep(interval)

"""Evaluator side of the finite prose experiment. Expected targets stay here.

No scalar score combines rhetorical annotations, parsing coverage and aesthetic
response. A target score measures only scoped relation recovery by this receiver.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import time

from contracts import digest, source

RECEIVER = Path(__file__).with_name("prose_receiver.py")


def run_receiver(text, state):
    payload = {"text": text, "initial_state": state}
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start = time.perf_counter()
    execution = subprocess.run([sys.executable, "-I", "-X", "utf8", str(RECEIVER)], input=encoded,
                               capture_output=True, timeout=60, cwd=RECEIVER.parent)
    elapsed = time.perf_counter()-start
    if execution.returncode:
        raise RuntimeError(execution.stderr.decode("utf-8", errors="replace"))
    result = json.loads(execution.stdout)
    return {"result": result, "execution": {"argv": [sys.executable, "-I", "-X", "utf8", str(RECEIVER)],
            "exit_code": execution.returncode, "seconds": elapsed, "stdin_keys": sorted(payload),
            "stdin_sha256": digest(payload), "stdin_utf8_bytes": len(encoded),
            "stdout_utf8_bytes": len(execution.stdout), "receiver_source": source(RECEIVER),
            "isolation": "isolated Python subprocess, post-import audit hook; not an OS security sandbox"}}


def query(receiver, target):
    required = {"id", "kind"}
    if not required <= set(target):
        raise ValueError("query id and kind required")
    if target["kind"] != "scoped_relation":
        return {"id": target["id"], "status": "NEEDS_BINDINGS", "missing": target.get("missing", "no admitted query decoder"), "matches": []}
    fields = ["subject", "relation", "object"]
    if not all(k in target for k in fields):
        raise ValueError("scoped relation requires subject/relation/object")
    matches, conflicts, wrong_scope = [], [], []
    for i, row in enumerate(receiver["export"]["assertions"]):
        if not all(row[k] == target[k] for k in fields):
            continue
        if row["scope"]["polarity"] != target.get("polarity", 1):
            conflicts.append(i)
        elif row["scope"]["mode"] not in target.get("modes", ["asserted"]):
            wrong_scope.append(i)
        else:
            matches.append(i)
    return {"id": target["id"], "status": "RECOVERED_ASSERTION" if matches else "NOT_RECOVERED",
            "matches": matches, "opposite_polarity": conflicts, "different_scope": wrong_scope,
            "authority": "FINITE_RECEIVER_STATEMENT_RECOVERY; ENGLISH_ENTAILMENT_UNESTABLISHED"}


def evaluate(receiver, contract):
    if contract.get("schema") != "prose-recovery-contract-v0.2":
        raise ValueError("expected prose-recovery-contract-v0.2")
    readings = [query(receiver, t) for t in contract["targets"]]
    implemented = [r for r in readings if r["status"] != "NEEDS_BINDINGS"]
    recovered = sum(r["status"] == "RECOVERED_ASSERTION" for r in implemented)
    missing = len(readings)-len(implemented)
    sentences = receiver["export"]["sentences"]
    represented = {a["sentence"] for a in receiver["export"]["assertions"]}
    return {"schema": "prose-recovery-assessment-v0.2", "status": "NEEDS_BINDINGS",
            "undertaking": contract["undertaking"], "readings": readings,
            "scoped_relation_recovery_score": 100*recovered/len(implemented) if implemented else None,
            "score_kind": "PERCENT_OF_DECLARED_IMPLEMENTED_RELATION_QUERIES; NOT_AESTHETIC_OR_TRUTH_SCORE",
            "target_counts": {"total": len(readings), "implemented": len(implemented), "recovered": recovered, "missing_decoder": missing},
            "unimplemented_target_ids": [r["id"] for r in readings if r["status"] == "NEEDS_BINDINGS"],
            "score_qualification": "Observed retrieval of the declared assertion queries only; unsupported semantic/aesthetic targets are not averaged into this number.",
            "sentence_parse_coverage": len(represented)/len(sentences) if sentences else 0,
            "sublime_score": None, "human_aesthetic_score": None,
            "Valere": {"logical": {"status": "NEEDS_BINDINGS", "missing": "English assertions -> admitted entailment / task truth"},
                       "structural": {"status": "MEASURABLE_BY_RECEIVER_ABLATION", "scope": "relative to this receiver and query"},
                       "discriminatory": {"status": "MEASURABLE_BY_MATCHED_PERTURBATION"},
                       "causal": {"status": "NEEDS_OBSERVATIONS", "missing": "independent human/receiver effects beyond this authored grammar"}},
            "Abstract_Y": receiver["Abstract_Y"], "cost": receiver["cost"],
            "residue": ["Literal relation recovery is not recovery of a generating mechanism or proof of intended understanding.",
                        "Finite grammar can misbind roles, coordination, modality or negation outside its tested fragment.",
                        "Vocabulary aliases are disclosed authored background; their semantic adequacy remains conditional.",
                        "Runtime answer separation does not erase coordinator exposure during development.",
                        "Full prose rhythm, passion, grandeur and human transport have no calibrated scalar here."]}


def assess(text, state, contract, *, ablate=False):
    run = run_receiver(text, state)
    result = run["result"]
    report = evaluate(result, contract)
    report["receiver_execution"] = run["execution"]
    report["receiver_return"] = result
    report["contract_sha256"] = digest(contract)
    if ablate:
        witnesses = []
        for reading in report["readings"]:
            if not reading["matches"]:
                continue
            sids = sorted({result["export"]["assertions"][i]["sentence"] for i in reading["matches"]})
            # Remove ALL supporting sentences; leaving another carrier is not
            # evidence that a constituent is unnecessary.
            chars = list(text)
            for sid in sids:
                row = result["export"]["sentences"][sid]
                chars[row["start"]:row["end"]] = " "*(row["end"]-row["start"])
            altered = run_receiver("".join(chars), state)
            target = next(t for t in contract["targets"] if t["id"] == reading["id"])
            after = query(altered["result"], target)
            witnesses.append({"target": reading["id"], "removed_sentences": sids, "before": reading["status"],
                              "after": after["status"], "actual_execution": altered["execution"],
                              "scope": "structural dependency of this decoder's reading, not universal necessity"})
        report["ablations"] = witnesses
    return report

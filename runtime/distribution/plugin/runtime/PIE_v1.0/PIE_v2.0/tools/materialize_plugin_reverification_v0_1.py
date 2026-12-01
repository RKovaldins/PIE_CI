"""Recover exact trial/Hessian outputs and compare them with the frozen baseline."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil

V2 = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(path, expected):
    if sha(path) != expected:
        raise ValueError("Receipt changed: " + str(path))
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--trial-sha", required=True)
    parser.add_argument("--hessian", type=Path, required=True)
    parser.add_argument("--hessian-sha", required=True)
    parser.add_argument("--baseline-hessian", type=Path, required=True)
    parser.add_argument("--baseline-hessian-sha", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    trial_receipt = checked(args.trial, args.trial_sha)
    trial = trial_receipt["actual_results"][2]
    hessian = checked(args.hessian, args.hessian_sha)["actual_results"][0]
    baseline_hessian = checked(args.baseline_hessian, args.baseline_hessian_sha)["actual_results"][0]
    baseline_path = V2 / "piles/compare_verify/LIVE_COLOSSEUM_COMPARISON_v0_1.json"
    baseline = checked(baseline_path, "7dcfe450112f9da351a6b5dd4d09aa7b89fe28ec2f576089d9542491f9ee29fc")
    ids = [axis["id"] for axis in trial["comparison_chart"]["axes"]]
    assert ids == [axis["id"] for axis in baseline["comparison_chart"]["axes"]]
    assert trial["authority_chart"] == baseline["authority_chart"]
    old_values = baseline["comparison_chart"]["values"]
    new_values = trial["comparison_chart"]["values"]
    delta = [[float(new) - float(old) for old, new in zip(old_row, new_row)]
             for old_row, new_row in zip(baseline_hessian["delta_H"], hessian["delta_H"])]
    incident = [{"axis": identity, "absolute_incident_delta": sum(abs(value) for value in delta[i])}
                for i, identity in enumerate(ids)]
    incident.sort(key=lambda row: row["absolute_incident_delta"], reverse=True)
    source = {"path": str(args.trial.resolve()), "sha256": args.trial_sha}
    comparison = {"schema": "pie-live-colosseum-comparison-materialization-v0.1", "source_witness": source,
        **{key: trial[key] for key in ("authority_chart", "comparison_chart", "comparison_scratchpad",
                                       "result_hyperedges", "recoverability", "certificate_scope")},
        "materialization_law": "Exact extraction from /actual_results/2; no chart authored by the model."}
    write(output / "comparison.json", comparison)
    write(output / "hessian.json", hessian)
    write(output / "hessian_delta_from_baseline.json", {"axes": ids, "delta_H_new_minus_old": delta,
        "frobenius": math.sqrt(sum(value * value for row in delta for value in row)),
        "incident_coordinates": incident,
        "meaning": "Difference between the same executor's declared support-score Hessians; not code edit authority."})
    proof_source = trial_receipt["actual_results"][0]["snapshot"]["probe"]
    proof_path = Path(proof_source["path"])
    proof = checked(proof_path, proof_source["sha256"])
    shutil.copy2(proof_path, output / "probe.json")
    shutil.copy2(args.trial, output / "trial_witness.json")
    shutil.copy2(args.hessian, output / "hessian_witness.json")
    counts = {}
    for row in trial["comparison_scratchpad"]:
        counts[row["classification"]] = counts.get(row["classification"], 0) + 1
    result = {"schema": "pie-post-update-verification-observation-v0.1", "axes": len(ids),
        "trial_witness": source, "hessian_witness": {"path": str(args.hessian.resolve()), "sha256": args.hessian_sha},
        "baseline_chart_sha256": sha(baseline_path), "classification_counts": counts,
        "recoverability": trial["recoverability"], "probe_source": proof_source,
        "probe_returncode": proof["returncode"], "checks": proof.get("checks", {}),
        "probe_id": proof.get("probe_id"),
        "score_changes": [{"id": identity, "before": before, "after": after}
                          for identity, before, after in zip(ids, old_values, new_values) if before != after],
        "hessian_frobenius_before": baseline_hessian["frobenius_delta"],
        "hessian_frobenius_after": hessian["frobenius_delta"],
        "hessian_change_frobenius": math.sqrt(sum(value * value for row in delta for value in row)),
        "top_incident_coordinates": incident[:8], "core_promoted": False}
    write(output / "observation.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Proposed one-shot orchestrator (draft).

- Reads manifest.yaml (or provided --manifest)
- Runs lanes in parallel (subprocess)
- If all lanes succeed, runs collision step
- Writes JSON receipts to orchestrator/log/<timestamp>/

This file is a minimal, reviewable starting point intended to be fed into PIE runner scripts.
"""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
LOG_ROOT = Path("orchestrator") / "log"

def now_ts() -> str:
    return datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

def load_manifest(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def run_cmd_list(cmd_list, cwd=None, env=None, timeout=None):
    start = time.time()
    proc = subprocess.run(cmd_list, cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    end = time.time()
    return {
        "cmd_list": cmd_list,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "duration_sec": end - start,
    }

def write_receipt(log_dir: Path, name: str, data: dict):
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"{name}_receipt.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return path

def normalize_entry_path(entry: str) -> str:
    # Keep spaces in path safe by using exact path strings for subprocess
    return entry

def run_lanes_parallel(lanes: list[dict], log_dir: Path):
    results = {}
    with ThreadPoolExecutor(max_workers=max(1, len(lanes))) as ex:
        futures = {}
        for lane in lanes:
            entry = normalize_entry_path(lane["entry"])
            # Build command to run with repo python
            # Use absolute path resolution to the repo root when possible
            script_path = Path(entry)
            if not script_path.is_absolute():
                # resolve relative to repo root (assume running from repo root)
                script_path = (Path.cwd() / entry).resolve()
            cmd = ["python", str(script_path)]
            futures[ex.submit(run_cmd_list, cmd)] = lane
        for fut in as_completed(futures):
            lane = futures[fut]
            try:
                res = fut.result()
            except Exception as e:
                res = {"cmd": lane.get("entry"), "exception": str(e), "returncode": 1}
            results[lane["name"]] = res
            write_receipt(log_dir, lane["name"], res)
    return results

def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", default=str(BASE / "manifest.yaml"))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--log-root", default=str(LOG_ROOT))
    args = p.parse_args(argv)

    manifest = load_manifest(Path(args.manifest))
    ts = now_ts()
    log_dir = Path(args.log_root) / ts
    log_dir.mkdir(parents=True, exist_ok=True)
    meta = {"manifest": str(args.manifest), "timestamp": ts}
    write_receipt(log_dir, "orchestrator_meta", meta)

    lanes = manifest.get("default_run", {}).get("lanes", [])
    collision = manifest.get("default_run", {}).get("collision")

    if args.dry_run:
        print("Dry run: lanes to run:", [l["name"] for l in lanes])
        print("Collision defined:", bool(collision))
        return 0

    lane_results = run_lanes_parallel(lanes, log_dir)

    # Decide whether to run collision
    if collision:
        ok = all(r.get("returncode", 1) == 0 for r in lane_results.values())
        if ok:
            entry = collision["entry"]
            script_path = (Path.cwd() / entry).resolve()
            res = run_cmd_list(["python", str(script_path)])
            write_receipt(log_dir, collision["name"], res)
        else:
            write_receipt(log_dir, "collision_skipped", {"reason": "lane failure", "lane_results": lane_results})

    write_receipt(log_dir, "final_summary", {"lanes": lane_results})
    print("Orchestration complete. See receipts in", str(log_dir))
    return 0

if __name__ == "__main__":
    sys.exit(main() or 0)

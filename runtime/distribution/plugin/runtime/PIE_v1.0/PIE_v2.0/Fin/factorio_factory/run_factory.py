from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIN = HERE.parent
sys.path.insert(0, str(FIN / "factorio_bridge"))
sys.path.insert(0, str(FIN))

from fin_factorio import FinClient, Rcon
from factorio_factory.dual_qwen_lineage import resolve_active_dual_qwen_pair
from factorio_factory.factory import FactoryOrchestrator
from factorio_factory.qwen_guard import load_resident_qwen_pair
from factorio_factory.resident_array import ResidentDualQwenArray


HEARTBEAT = FIN / "runs" / "factorio_factory_v0_1" / "observer-heartbeat.json"
PIE_OUTPUT_PATHS = ("HEARTBEAT",)  # Runtime output, not executable-source ancestry.
DEFAULT_BASE_MODEL = FIN / "models" / "base" / "Qwen3-0.6B"
DEFAULT_MODEL_ROOT = FIN / "models" / "dual_qwen_v0_1_bootstrap_r3"
DEFAULT_TRAINING_ROOT = FIN / "training" / "dual_qwen_v0_1"
DEFAULT_ACTIVE_MODEL_MANIFEST = FIN / "models" / "resident-dual-qwen-active.json"


def pulse(stop: threading.Event, state: dict[str, object]) -> None:
    """Publish process life independently of the duration of one thought."""
    HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    while not stop.is_set():
        temporary = HEARTBEAT.with_suffix(".tmp")
        temporary.write_text(json.dumps({
            "schema": "fin-observer-process-heartbeat-v0.1",
            "pid": os.getpid(), "observed_at_unix": time.time(),
            "stage": state.get("stage"),
            "stage_started_at_unix": state.get("stage_started_at_unix"),
            "detail": state.get("detail") or {},
        }, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, HEARTBEAT)
        stop.wait(2.0)


def main() -> None:
    global HEARTBEAT
    parser = argparse.ArgumentParser(description="Run PIE's resident observer/training lane against the Fin world lane.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27411)
    parser.add_argument("--password", default=os.environ.get("FIN_RCON_PASSWORD"))
    parser.add_argument("--password-file", type=Path, help="receiver-local private RCON credential; never a tool output")
    parser.add_argument("--task-file", type=Path, help="fin-player-assist-task-v0.1 JSON; exact player/target, goal, authority and budget")
    parser.add_argument("--state-dir", type=Path, help="writable receiver task/lineage storage, separate from executable source")
    parser.add_argument("--cycles", type=int, help="maximum native cycles; task-file defaults to one; zero explicitly runs until task close or stop")
    parser.add_argument("--observe-only", action="store_true", help="read task/world/transport health without model loading or world actions")
    parser.add_argument("--interval", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--stop-file", type=Path, default=FIN / "factorio" / "runtime" / "factory.stop")
    parser.add_argument("--legacy-cortex", action="store_true", help="explicitly run the superseded 749k selector path")
    parser.add_argument(
        "--active-model-manifest", type=Path, default=DEFAULT_ACTIVE_MODEL_MANIFEST,
        help="hash-addressed resident Q_sys/Q_dom lineage selected when no explicit model paths are supplied",
    )
    parser.add_argument("--base-model", type=Path)
    parser.add_argument("--model-root", type=Path)
    parser.add_argument("--training-root", type=Path)
    parser.add_argument("--qwen-max-new-tokens", type=int, default=1152)
    parser.add_argument("--qwen-temperature", type=float, default=0.8)
    parser.add_argument("--qwen-input-tokens", type=int, default=8192, help="model input budget; no truncation")
    parser.add_argument("--qwen-page-reads", type=int, default=4, help="exact source reads per guard emission")
    parser.add_argument("--qwen-generation-seconds", type=float, default=30, help="whole guard emission budget, including page rounds")
    parser.add_argument(
        "--require-qualified-guards", action="store_true",
        help="refuse bootstrap checkpoints whose training receipts retain deployment_eligible=false",
    )
    args = parser.parse_args()
    if args.password_file:
        args.password = args.password_file.read_text(encoding="utf-8").strip()
    if args.cycles is not None and args.cycles < 0:
        parser.error("--cycles must be nonnegative")
    if args.task_file and args.legacy_cortex:
        parser.error("player assistance requires the native guarded array, not legacy cortex")
    if args.state_dir:
        HEARTBEAT = args.state_dir / "observer-heartbeat.json"
        import factorio_factory.factory as receiver_factory
        for name, relative in (("STATE_PATH", "factory-state.json"), ("CURVATURE_PATH", "curvature.json"),
                               ("CHECKPOINT_PATH", "factory-checkpoint.pt"), ("RECEIPTS_PATH", "factory-receipts.jsonl"),
                               ("ANCESTRY_PATH", "ancestry.jsonl"), ("HEALTH_PATH", "live-health.json"),
                               ("CORTEX_TRAJECTORIES_PATH", "cortex-trajectories.jsonl")):
            setattr(receiver_factory, name, args.state_dir / relative)
    if not args.password:
        parser.error("supply --password or FIN_RCON_PASSWORD")
    explicit_model_paths = (args.base_model, args.model_root, args.training_root)
    if any(explicit_model_paths) and not all(explicit_model_paths):
        parser.error("--base-model, --model-root, and --training-root must be supplied together")
    active_pair = None
    if not args.observe_only and not args.legacy_cortex and not all(explicit_model_paths):
        active_pair = resolve_active_dual_qwen_pair(
            args.active_model_manifest,
            fin_root=FIN,
        )
        args.base_model = active_pair.base_model
        args.model_root = active_pair.model_root
        args.training_root = active_pair.training_root
    heartbeat_stop = threading.Event()
    heartbeat_state: dict[str, object] = {
        "stage": "PROCESS_START", "stage_started_at_unix": time.time(), "detail": {},
    }

    def progress(stage: str, detail: dict[str, object]) -> None:
        heartbeat_state.update({
            "stage": stage, "stage_started_at_unix": time.time(), "detail": detail,
        })

    heartbeat = threading.Thread(target=pulse, args=(heartbeat_stop, heartbeat_state), daemon=True)
    heartbeat.start()
    try:
        with Rcon(args.host, args.port, args.password, timeout=10) as rcon:
            client = FinClient(rcon)
            client.connect()
            task = json.loads(args.task_file.read_text(encoding="utf-8")) if args.task_file else None
            if args.observe_only:
                snapshots = []
                for aperture in client.apertures():
                    observed = client.observe(int(aperture["terminal_unit"]))
                    snapshots.append({"terminal_unit": observed["terminal_unit"], "tick": observed["tick"],
                                      "generation": observed["generation"], "entity_count": observed["entity_count"], "task": observed.get("task")})
                print(json.dumps({"verdict": "OBSERVED_NOT_ACTUATED", "snapshots": snapshots, "transport": client.transport_metrics, "rcon": rcon.metrics}))
                return
            array_runtime = None
            if not args.legacy_cortex:
                heartbeat_state.update({
                    "stage": "LOAD_RESIDENT_DUAL_QWEN",
                    "stage_started_at_unix": time.time(),
                    "detail": {
                        "base_model": str(args.base_model),
                        "model_root": str(args.model_root),
                        "active_manifest": str(active_pair.manifest_path) if active_pair else None,
                        "active_manifest_sha256": active_pair.manifest_sha256 if active_pair else None,
                        "generation_id": active_pair.generation_id if active_pair else "EXPLICIT_PATH_OVERRIDE",
                    },
                })
                q_sys, q_dom = load_resident_qwen_pair(
                    base_model=args.base_model,
                    model_root=args.model_root,
                    training_root=args.training_root,
                    max_new_tokens=args.qwen_max_new_tokens,
                    temperature=args.qwen_temperature,
                    allow_unqualified=not args.require_qualified_guards,
                    max_input_tokens=args.qwen_input_tokens,
                    max_page_reads=args.qwen_page_reads,
                    max_generation_seconds=args.qwen_generation_seconds,
                )
                state_options = {}
                if args.state_dir:
                    for name, relative in (("state_path", "resident-array-state.json"), ("ledger_path", "guard-world-ledger.json"),
                                           ("receipt_path", "resident-array-receipts.jsonl"), ("trajectory_root", "trajectories")):
                        state_options[name] = args.state_dir / relative
                array_runtime = ResidentDualQwenArray(client, q_sys, q_dom, **state_options)
                client.connect()  # Recover the durable session before world binding.
                if task:
                    array_runtime.bind_task(int(task["world"]["terminal_unit"]), task)
                    client.bind_task(int(task["world"]["terminal_unit"]), task)
            runner = FactoryOrchestrator(
                client,
                interval=args.interval,
                seed=args.seed,
                progress=progress,
                array_runtime=array_runtime,
            )
            cycles = args.cycles if args.cycles is not None else (1 if task else 0)
            if cycles:
                for _ in range(cycles):
                    if args.stop_file.exists(): break
                    runner.cycle()
                    if array_runtime and array_runtime.task_stop_reason(): break
                    if array_runtime and array_runtime.tasks and all(row["status"] != "ACTIVE" for row in array_runtime.tasks.values()): break
                    time.sleep(args.interval)
                print(json.dumps({"verdict": "BOUNDED_CYCLES_RETURNED", "tasks": array_runtime.tasks if array_runtime else {},
                    "stop_reason": array_runtime.task_stop_reason() if array_runtime else None,
                    "terminal_returns": array_runtime.last_terminal_returns if array_runtime else {},
                    "native_pending": list(array_runtime.native_pending) if array_runtime else [],
                    "transport": client.transport_metrics, "rcon": rcon.metrics}))
            else:
                runner.run(args.stop_file)
    finally:
        heartbeat_stop.set()
        heartbeat.join(timeout=3)


if __name__ == "__main__":
    main()

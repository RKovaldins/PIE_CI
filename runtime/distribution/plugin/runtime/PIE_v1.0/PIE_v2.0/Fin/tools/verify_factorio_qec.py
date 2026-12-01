from __future__ import annotations

"""Prove that a Fin close belongs to the Factorio world, not only a receipt.

The canary freezes the live world, snapshots its observable logical structure,
crosses a real Factorio save boundary, reloads that save in an isolated server,
and compares the reloaded structure.  It also verifies that the active protected
model structure remained byte-identical across the crossing.
"""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterable

import torch


FIN = Path(__file__).resolve().parents[1]
ROOT = FIN.parent
sys.path.insert(0, str(FIN / "factorio_bridge"))
sys.path.insert(0, str(FIN / "tools"))

from fin_factorio import FinClient, Rcon  # noqa: E402
import fin_server  # noqa: E402


RUN_ROOT = FIN / "runs" / "factorio_qec_canary_v0_1"
ANCESTRY = FIN / "runs" / "factorio_factory_v0_1" / "blueprint-ancestry.jsonl"
CHECKPOINT = FIN / "runs" / "factorio_factory_v0_1" / "factorio-cortex-live.pt"
RESIDENT_RECEIPTS = FIN / "runs" / "factorio_factory_v0_1" / "resident-array-receipts.jsonl"
RESIDENT_STATE = FIN / "runs" / "factorio_factory_v0_1" / "resident-array-state.json"
WARDEN_SOURCE = FIN / "factorio_factory" / "guard_array.py"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stable_entity(row: dict[str, Any]) -> dict[str, Any]:
    """Keep persistent physical identity; exclude time-dependent telemetry."""
    position = row.get("position") or {}
    return {
        "unit_number": int(row["unit_number"]),
        "name": row.get("name"),
        "type": row.get("type"),
        "position": {
            "x": round(float(position.get("x") or 0.0), 6),
            "y": round(float(position.get("y") or 0.0), 6),
        },
        "direction": int(row.get("direction") or 0),
        "recipe": row.get("recipe"),
        "source_resource": row.get("source_resource"),
    }


def world_manifest(observation: dict[str, Any], units: Iterable[int]) -> dict[str, Any]:
    requested = sorted({int(unit) for unit in units})
    world = {
        int(row["unit_number"]): row
        for row in observation.get("world_entities") or []
        if row.get("unit_number") is not None
    }
    rows = [stable_entity(world[unit]) for unit in requested if unit in world]
    missing = [unit for unit in requested if unit not in world]
    wire = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "requested_units": requested,
        "present_units": [row["unit_number"] for row in rows],
        "missing_units": missing,
        "entities": rows,
        "sha256": hashlib.sha256(wire).hexdigest(),
    }


def parse_units(value: str) -> list[int]:
    result: set[int] = set()
    for part in value.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            left, right = token.split("-", 1)
            low, high = int(left), int(right)
            if high < low or high - low > 1024:
                raise argparse.ArgumentTypeError(f"invalid unit range: {token}")
            result.update(range(low, high + 1))
        else:
            result.add(int(token))
    if not result:
        raise argparse.ArgumentTypeError("at least one unit number is required")
    return sorted(result)


def reverse_jsonl(path: Path, block_size: int = 64 * 1024):
    """Yield JSON objects newest-first without loading an unbounded ledger."""
    if not path.is_file():
        return
    with path.open("rb") as handle:
        handle.seek(0, os.SEEK_END)
        position = handle.tell()
        remainder = b""
        while position:
            size = min(block_size, position)
            position -= size
            handle.seek(position)
            remainder = handle.read(size) + remainder
            lines = remainder.split(b"\n")
            remainder = lines[0]
            for raw in reversed(lines[1:]):
                if raw.strip():
                    try:
                        yield json.loads(raw)
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
        if remainder.strip():
            try:
                yield json.loads(remainder)
            except (UnicodeDecodeError, json.JSONDecodeError):
                pass


def matching_lineage(units: Iterable[int]) -> tuple[dict[str, Any] | None, str | None]:
    target = set(int(unit) for unit in units)
    for path in (RESIDENT_RECEIPTS, ANCESTRY):
        for row in reverse_jsonl(path):
            world_close = row.get("world_close") or {}
            built = {int(unit) for unit in world_close.get("built_units") or []}
            if built and target.issubset(built):
                return row, "present"
            removed = {int(unit) for unit in world_close.get("removed_units") or []}
            if removed and target.issubset(removed):
                return row, "absent"
    return None, None


def model_code_receipt() -> dict[str, Any]:
    if RESIDENT_STATE.is_file():
        state = json.loads(RESIDENT_STATE.read_text(encoding="utf-8"))
        identities = list(state.get("guard_identities") or [])
        if len(identities) == 2 and {row.get("role") for row in identities} == {"Q_sys", "Q_dom"}:
            guards: dict[str, Any] = {}
            for identity in identities:
                role = str(identity["role"])
                checkpoint = Path(str(identity.get("checkpoint_path") or ""))
                manifest = Path(str(identity.get("training_manifest_path") or ""))
                actual_checkpoint = sha256_file(checkpoint) if checkpoint.is_file() else None
                actual_manifest = sha256_file(manifest) if manifest.is_file() else None
                guards[role] = {
                    "checkpoint": str(checkpoint),
                    "recorded_checkpoint_sha256": identity.get("checkpoint_sha256"),
                    "actual_checkpoint_sha256": actual_checkpoint,
                    "training_manifest": str(manifest),
                    "recorded_training_manifest_sha256": identity.get("training_manifest_sha256"),
                    "actual_training_manifest_sha256": actual_manifest,
                    "byte_identical": bool(
                        actual_checkpoint
                        and actual_checkpoint == identity.get("checkpoint_sha256")
                        and actual_manifest
                        and actual_manifest == identity.get("training_manifest_sha256")
                    ),
                }
            recorded_warden = str(state.get("warden_sha256") or "")
            actual_warden = sha256_file(WARDEN_SOURCE)
            protected = bool(
                recorded_warden
                and recorded_warden == actual_warden
                and all(row["byte_identical"] for row in guards.values())
            )
            return {
                "mode": "RESIDENT_DUAL_QWEN_ARRAY",
                "A_0": {
                    "warden_source": str(WARDEN_SOURCE),
                    "recorded_sha256": recorded_warden,
                    "actual_sha256": actual_warden,
                    "byte_identical": recorded_warden == actual_warden,
                },
                **guards,
                "protected_coordinate_intact": protected,
                "R_F": (
                    "recover the same fixed warden plus separately hash-addressed "
                    "Q_sys and Q_dom descendants"
                ),
            }

    payload = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    parent = payload.get("parent") or {}
    parent_path = Path(str(parent.get("parent_checkpoint") or ""))
    recorded = str(parent.get("parent_checkpoint_sha256") or "")
    actual = sha256_file(parent_path) if parent_path.is_file() else None
    result = {
        "mode": "LEGACY_SCRATCH_PARENT_FACTORIO_ADAPTER",
        "G_0": {
            "path": str(parent_path),
            "recorded_sha256": recorded,
            "actual_sha256": actual,
            "byte_identical": bool(actual and actual == recorded),
            "parameters": parent.get("parent_parameters"),
        },
        "A_F": {
            "checkpoint": str(CHECKPOINT),
            "checkpoint_sha256": sha256_file(CHECKPOINT),
            "weight_sha256": parent.get("factorio_cortex_weight_sha256"),
            "parameters": parent.get("factorio_cortex_parameters"),
        },
        "R_F": "delete the Factorio descendant and recover the byte-identical G_0 checkpoint",
    }
    result["protected_coordinate_intact"] = result["G_0"]["byte_identical"]
    return result


def choose_target_units(observation: dict[str, Any], explicit: list[int] | None) -> list[int]:
    if explicit:
        return explicit
    authored = observation.get("authored_units") or {}
    world_units = {
        int(row["unit_number"])
        for row in observation.get("world_entities") or []
        if row.get("unit_number") is not None
    }
    live = sorted(int(unit) for unit in authored if int(unit) in world_units)
    if not live:
        raise RuntimeError("the live world contains no extant Fin-authored units to certify")
    return live


def free_port(sock_type: int) -> int:
    with socket.socket(socket.AF_INET, sock_type) as handle:
        handle.bind(("127.0.0.1", 0))
        return int(handle.getsockname()[1])


def wait_rcon(port: int, secret: str, process: subprocess.Popen[Any], timeout: float = 90.0) -> Rcon:
    deadline = time.monotonic() + timeout
    residue: BaseException | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"isolated Factorio reload exited with code {process.returncode}")
        try:
            return Rcon("127.0.0.1", port, secret, timeout=2)
        except (OSError, PermissionError, TimeoutError) as error:
            residue = error
            time.sleep(0.25)
    raise RuntimeError(f"isolated Factorio reload did not open RCON: {residue}")


def stop_observer(record: dict[str, Any]) -> bool:
    pid = int(record.get("factory_pid") or 0)
    if not pid or not fin_server.process_exists(pid):
        return False
    fin_server.FACTORY_STOP.write_text("stop\n", encoding="utf-8")
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline and fin_server.process_exists(pid):
        time.sleep(0.2)
    if fin_server.process_exists(pid):
        fin_server.terminate_exact_process(pid)
    return True


def start_isolated_reload(save: Path, run_dir: Path, *, mod_directory: Path | None = None) -> tuple[subprocess.Popen[Any], int, str, Path]:
    write_data = run_dir / "runtime"
    for child in ("archive", "blueprints", "crashes", "mods", "saves", "scenarios", "script-output", "temp"):
        (write_data / child).mkdir(parents=True, exist_ok=True)
    config = run_dir / "config.ini"
    config.write_text(
        "[path]\n"
        f"read-data={str(fin_server.FACTORIO.parent.parent.parent / 'data').replace(os.sep, '/')}\n"
        f"write-data={str(write_data).replace(os.sep, '/')}\n\n"
        "[other]\ncheck-updates=false\n",
        encoding="utf-8",
    )
    game_port = free_port(socket.SOCK_DGRAM)
    rcon_port = free_port(socket.SOCK_STREAM)
    secret = secrets.token_urlsafe(32)
    log_path = run_dir / "reload-factorio.log"
    command = [
        str(fin_server.FACTORIO), "--config", str(config),
        "--mod-directory", str(mod_directory or fin_server.MODS), "--start-server", str(save),
        "--server-settings", str(fin_server.SETTINGS),
        "--bind", f"127.0.0.1:{game_port}",
        "--rcon-bind", f"127.0.0.1:{rcon_port}", "--rcon-password", secret,
    ]
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    log = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
        stderr=subprocess.STDOUT, creationflags=flags,
    )
    log.close()
    return process, rcon_port, secret, log_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automate the Fin QEC persistence proof across a real Factorio save/reload boundary.",
    )
    parser.add_argument(
        "--units", type=parse_units,
        help="Optional comma/range unit set, e.g. 4529-4536. Default: all extant Fin-authored units.",
    )
    parser.add_argument(
        "--expect", choices=("present", "absent"),
        help="Expected persistent physical state. Default: infer it from the matching lineage action.",
    )
    args = parser.parse_args()

    record = fin_server.load_state()
    if not fin_server.managed_server_running(record):
        raise SystemExit("managed Factorio world is not live; run fin_server.py supervise --once first")
    run_id = time.strftime("%Y%m%d-%H%M%S", time.localtime()) + "-" + secrets.token_hex(3)
    run_dir = RUN_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    proof_save = run_dir / "proof-save.zip"
    observer_was_running = stop_observer(record)
    main_rcon: Rcon | None = None
    shadow: subprocess.Popen[Any] | None = None
    paused = False
    try:
        main_rcon = Rcon(record["host"], int(record["rcon_port"]), fin_server.password(), timeout=60)
        main_rcon.command('/c game.tick_paused=true; rcon.print("QEC_WORLD_PAUSED")')
        paused = True
        live_client = FinClient(main_rcon)
        apertures = live_client.connect().get("apertures") or []
        if not apertures:
            raise RuntimeError("live world contains no Fin aperture")
        terminal = int(apertures[0]["terminal_unit"])
        before = live_client.observe(terminal)
        units = choose_target_units(before, args.units)
        before_manifest = world_manifest(before, units)
        save_path = Path(record.get("source_save") or fin_server.LIVE_SAVE)
        prior_mtime = save_path.stat().st_mtime_ns if save_path.is_file() else 0
        main_rcon.command("/server-save")
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if save_path.is_file() and save_path.stat().st_mtime_ns > prior_mtime:
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("Factorio did not complete a new save boundary within 60 seconds")
        shutil.copy2(save_path, proof_save)
        save_hash = sha256_file(proof_save)
        main_rcon.command('/c game.tick_paused=false; rcon.print("QEC_WORLD_RESUMED")')
        paused = False
        main_rcon.close()
        main_rcon = None

        shadow, shadow_rcon_port, shadow_secret, shadow_log = start_isolated_reload(proof_save, run_dir)
        shadow_rcon = wait_rcon(shadow_rcon_port, shadow_secret, shadow)
        try:
            shadow_client = FinClient(shadow_rcon)
            shadow_apertures = shadow_client.connect().get("apertures") or []
            matching_aperture = next(
                (row for row in shadow_apertures if int(row.get("terminal_unit") or 0) == terminal), None,
            )
            if not matching_aperture:
                raise RuntimeError(f"reloaded world did not recover aperture {terminal}")
            after = shadow_client.observe(terminal)
            after_manifest = world_manifest(after, units)
            shadow_rcon.send_no_reply("/quit")
        finally:
            shadow_rcon.close()
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline and shadow.poll() is None:
            time.sleep(0.2)
        if shadow.poll() is None:
            shadow.terminate()
            shadow.wait(timeout=10)

        lineage, inferred_expectation = matching_lineage(units)
        expectation = args.expect or inferred_expectation or "present"
        F_before = lineage.get("F_before") if lineage else None
        F_after = lineage.get("F_at_seat") if lineage else None
        world_close = (lineage or {}).get("world_close") or {}
        before_expected = (
            not before_manifest["missing_units"]
            if expectation == "present" else not before_manifest["present_units"]
        )
        after_expected = (
            not after_manifest["missing_units"]
            if expectation == "present" else not after_manifest["present_units"]
        )
        persistent = (
            before_expected
            and after_expected
            and before_manifest["sha256"] == after_manifest["sha256"]
        )
        resident_lineage = bool(
            lineage
            and lineage.get("schema") == "fin-resident-dual-qwen-construction-close-v0.1"
        )
        curvature_descended = bool(
            lineage
            and F_before is not None
            and F_after is not None
            and float(F_after) <= float(F_before) + 1e-12
        )
        # In the prison-array contract H/F is world-chart telemetry, not the
        # reward or certification authority.  Legacy continuation still owns
        # its historical curvature gate; resident output must not fabricate a
        # curvature result merely to reuse that schema.
        learning_gate_valid = resident_lineage or curvature_descended
        causal_units = {
            int(unit) for unit in world_close.get(
                "built_units" if expectation == "present" else "removed_units",
            ) or []
        }
        world_caused = bool(
            lineage and world_close.get("decision") == "SEATED" and set(units).issubset(causal_units)
        )
        code = model_code_receipt()
        passed = bool(
            code["protected_coordinate_intact"]
            and persistent
            and world_caused
            and learning_gate_valid
        )
        if code.get("mode") == "RESIDENT_DUAL_QWEN_ARRAY":
            mapping = {
                "G_0": "frozen shared Qwen base plus fixed A_0/warden protected coordinates",
                "A_F": "physically separate removable Q_sys/Q_dom adapters and persistent Factorio cell state",
                "rho": "typed mismatch measured from the Factorio world; generated faces add no rank",
                "R_F": "verify base and warden unchanged while retaining each adapter, cell, trajectory, and lineage separately",
            }
        else:
            mapping = {
                "G_0": "immutable scratch PIE parent / protected logical coordinate",
                "A_F": "mutable Factorio cortex / environment-written ancilla coordinate",
                "rho": "typed mismatch measured from the Factorio world",
                "R_F": "exact recovery of G_0 plus retained descendant lineage",
            }
        receipt = {
            "schema": "fin-factorio-qec-persistence-canary-v0.1",
            "status": "PASS" if passed else "FAIL_WITH_TYPED_RESIDUE",
            "mapping": mapping,
            "logical_code": code,
            "world_before_save": {
                "terminal_unit": terminal,
                "tick": before.get("tick"),
                "generation": before.get("generation"),
                "expected_state": expectation,
                "manifest": before_manifest,
            },
            "save_boundary": {
                "path": str(proof_save), "sha256": save_hash,
                "bytes": proof_save.stat().st_size,
            },
            "world_after_isolated_reload": {
                "terminal_unit": terminal,
                "tick": after.get("tick"),
                "generation": after.get("generation"),
                "manifest": after_manifest,
                "factorio_log": str(shadow_log),
            },
            "lineage": lineage,
            "checks": {
                "protected_model_structure_byte_identical": code["protected_coordinate_intact"],
                "target_matches_expected_state_before_save": before_expected,
                "target_matches_expected_state_after_reload": after_expected,
                "persistent_expected_world_state": persistent,
                "world_close_caused_target": world_caused,
                "curvature_descended_on_that_lineage": (
                    None if resident_lineage else curvature_descended
                ),
                "learning_gate": (
                    "WORLD_CERTIFICATION_NOT_CURVATURE"
                    if resident_lineage else "LEGACY_CURVATURE_DESCENT"
                ),
                "learning_gate_valid": learning_gate_valid,
            },
            "rho": [
                name for name, admitted in {
                    "PROTECTED_MODEL_STRUCTURE_MUTATED": code["protected_coordinate_intact"],
                    "TARGET_STATE_WRONG_BEFORE_SAVE": before_expected,
                    "TARGET_STATE_WRONG_AFTER_RELOAD": after_expected,
                    "RELOADED_WORLD_DIFFERS": persistent,
                    "NO_WORLD_CAUSAL_LINEAGE": world_caused,
                    "LEARNING_GATE_INVALID": learning_gate_valid,
                }.items() if not admitted
            ],
        }
        receipt_path = run_dir / "qec-persistence-receipt.json"
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        latest = RUN_ROOT / "latest.json"
        temporary = latest.with_suffix(".tmp")
        temporary.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, latest)
        print(json.dumps({
            "status": receipt["status"], "receipt": str(receipt_path),
            "units": units, "checks": receipt["checks"], "rho": receipt["rho"],
        }, indent=2))
        raise SystemExit(0 if passed else 2)
    finally:
        if shadow is not None and shadow.poll() is None:
            shadow.terminate()
            try:
                shadow.wait(timeout=10)
            except subprocess.TimeoutExpired:
                shadow.kill()
        if main_rcon is not None:
            if paused:
                try:
                    main_rcon.command('/c game.tick_paused=false; rcon.print("QEC_WORLD_RESUMED_AFTER_RESIDUE")')
                except (OSError, TimeoutError, ConnectionError, ValueError):
                    pass
            main_rcon.close()
        if observer_was_running and fin_server.STATE.is_file():
            try:
                fin_server.restart_factory(argparse.Namespace())
            except (OSError, RuntimeError, SystemExit) as error:
                fin_server._supervisor_receipt(
                    "QEC_CANARY_OBSERVER_RESTART_RESIDUE", error=str(error),
                )


if __name__ == "__main__":
    main()

from __future__ import annotations

"""Run one real dual-Qwen -> visible Factorio -> output-faithfulness episode."""

import argparse
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))
if str(FIN_ROOT / "factorio_bridge") not in sys.path:
    sys.path.insert(0, str(FIN_ROOT / "factorio_bridge"))

from factorio_factory.factory import sort_world  # noqa: E402
from factorio_factory.guard_array import CellProblem, GuardFace, digest, project_cell_for_guard  # noqa: E402
from factorio_factory.static_operator_algebra import WORLD_GAUGE, fixed_algebra  # noqa: E402
from factorio_factory.static_representation import recover_static_output  # noqa: E402
from factorio_factory.world_model_output import evaluate_output_episode  # noqa: E402
from fin_factorio import FinClient, Rcon  # noqa: E402
from qualify_dual_qwen_composition_v0_1 import _emit  # noqa: E402


DEFAULT_MODEL_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_bootstrap_r3"
DEFAULT_TRAINING_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
DEFAULT_BASE = FIN_ROOT / "models" / "base" / "Qwen3-0.6B"
DEFAULT_OUTPUT = FIN_ROOT / "runs" / "world_model_output_v0_1" / "live-latest.json"


def _context(observation: Mapping[str, Any]) -> dict[str, Any]:
    ledger = sort_world(dict(observation))
    entities = [
        [
            row.get("name"),
            (row.get("position") or {}).get("x"),
            (row.get("position") or {}).get("y"),
            row.get("direction"),
            row.get("type"),
        ]
        for row in (ledger.get("entities") or [])[:8]
    ]
    ports = [
        [
            row.get("kind"), row.get("owner_name"),
            (row.get("position") or {}).get("x"),
            (row.get("position") or {}).get("y"), row.get("direction"),
        ]
        for row in (ledger.get("open_ports") or [])[:8]
    ]
    reservoir = [
        [row.get("name"), row.get("count"), row.get("quality")]
        for row in (observation.get("reservoir") or [])
    ]
    return {
        "world_fingerprint": ledger["fingerprint"],
        "center": ledger["center"],
        "radius": ledger["radius"],
        "entity_fields": ["name", "x", "y", "direction", "type"],
        "entities": entities,
        "open_port_fields": ["kind", "owner_name", "x", "y", "direction"],
        "open_ports": ports,
        "reservoir_fields": ["name", "count", "quality"],
        "reservoir": reservoir,
        "generation": observation.get("generation"),
        "carrier_flux": observation.get("carrier_flux"),
    }


def _wait_close(client: FinClient, terminal: int, proposal_id: str, timeout: float) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        observed = client.observe(terminal)
        close = dict(observed.get("last_ferment") or {})
        if observed.get("pending_structures") == 0 and close.get("proposal_id") == proposal_id:
            return observed
        time.sleep(0.25)
    raise TimeoutError(f"Factorio did not close proposal {proposal_id} in {timeout}s")


def _delta(predicted: Mapping[str, Any], observed: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: {"predicted": predicted.get(key), "observed": observed.get(key)}
        for key in ("seated",)
        if predicted.get(key) != observed.get(key)
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27411)
    parser.add_argument("--password", default=os.environ.get("FIN_RCON_PASSWORD"))
    parser.add_argument("--terminal", type=int)
    parser.add_argument("--model-root", type=Path, default=DEFAULT_MODEL_ROOT)
    parser.add_argument("--training-root", type=Path, default=DEFAULT_TRAINING_ROOT)
    parser.add_argument("--base-model", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--max-new-tokens", type=int, default=1152)
    parser.add_argument("--close-timeout", type=float, default=45.0)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.password:
        parser.error("supply --password or FIN_RCON_PASSWORD")

    algebra = fixed_algebra()
    before_hash = algebra.sha256
    with Rcon(args.host, args.port, args.password, timeout=60) as rcon:
        client = FinClient(rcon)
        connected = client.connect()
        apertures = connected.get("apertures") or []
        if not apertures:
            raise RuntimeError("the visible Factorio world has no Fin aperture")
        terminal = int(args.terminal or apertures[0]["terminal_unit"])
        before = client.observe(terminal)
        if before.get("pending_structures"):
            raise RuntimeError("Factorio already has a pending structure")
        payload = _context(before)
        cell = CellProblem(
            cell_id=f"factorio-live::{payload['world_fingerprint']}",
            pressure_id=f"world::{payload['world_fingerprint']}",
            kind="FACTORIO_BLUEPRINT_PROPOSAL",
            payload=payload,
            model_dimension=2,
            gauge=WORLD_GAUGE,
            world_discriminable_keys=("seated",),
        )
        faces: list[GuardFace] = []
        diagnostics = []
        for role in ("Q_sys", "Q_dom"):
            _identity, face, diagnostic = _emit(
                role, cell,
                model_root=args.model_root,
                training_root=args.training_root,
                base_model=args.base_model,
                max_new_tokens=args.max_new_tokens,
            )
            diagnostics.append(diagnostic)
            if face is None:
                raise RuntimeError(f"{role} failed to emit a typed face: {diagnostic.get('error')}")
            faces.append(face)

        recovered = recover_static_output(cell, faces, tau_paths={})
        if str(recovered.proposal.get("kind") or "").upper() != "BLUEPRINT":
            raise RuntimeError(f"first visible episode requires BLUEPRINT, got {recovered.proposal.get('kind')}")
        blueprint = dict(recovered.proposal.get("blueprint") or {})
        proposal_id = digest({"r": recovered.face_id, "generation": before.get("generation")})[:32]
        opened = client.project_blueprint(
            terminal, int(before["generation"]), blueprint, proposal_id,
        )
        after = _wait_close(client, terminal, proposal_id, args.close_timeout)

    close = dict(after.get("last_ferment") or {})
    world_observed = {"seated": close.get("decision") == "SEATED"}
    delta = _delta(recovered.predicted_world, world_observed)
    computed_c = int(not delta)
    typed_residue = list(recovered.source_residue)
    typed_residue.extend(f"rho_world_mismatch::{key}" for key in delta)
    witness_id = f"factorio::{proposal_id}::{close.get('tick')}"
    episode = {
        "schema": "fin-live-dual-qwen-world-output-v0.1",
        "algebra": {"before_sha256": before_hash, "after_sha256": fixed_algebra().sha256},
        "facets": {face.guard_role: asdict(face) for face in faces},
        "recovered_r": asdict(recovered),
        "world_action": dict(recovered.proposal),
        "world_return": {
            "source": "Factorio", "supplied_by": "Factorio",
            "witness_id": witness_id, "gauge": WORLD_GAUGE,
            "observed": world_observed, "open": opened, "close": close,
        },
        "world_discriminable_keys": ["seated"],
        "tau_paths": {},
        "comparison_gauge": WORLD_GAUGE,
        "declared_c": computed_c,
        "certificate": ({"world_witness_id": witness_id} if computed_c else None),
        "I_X": {
            "delta": delta,
            "world_mismatches": sorted(delta),
            "typed_residue": typed_residue,
            "source_facets": {face.guard_role: face.face_id for face in faces},
        },
        "optimizer_gradient_owners": ["Q_sys.theta", "Q_dom.theta"],
        "structural_update_targets": [],
        "generated_evidence_rank_delta": 0,
        "decode_diagnostics": diagnostics,
    }
    test = evaluate_output_episode(episode)
    receipt = {"episode": episode, "test": test.to_mapping()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({
        "status": test.verdict,
        "output": str(args.out.resolve()),
        "proposal_id": proposal_id,
        "predicted_world": dict(recovered.predicted_world),
        "world_observed": world_observed,
        "delta": delta,
        "factorio_close": close,
    }, indent=2, sort_keys=True))
    return 0 if test.verdict.startswith("FAITHFUL_") else 1


if __name__ == "__main__":
    raise SystemExit(main())

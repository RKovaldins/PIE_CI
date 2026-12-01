from __future__ import annotations

"""Replay one learned Q_dom face and prove materialized cells survive its old timeout."""

import argparse
import json
import os
import sys
import time
from pathlib import Path


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))
if str(FIN_ROOT / "factorio_bridge") not in sys.path:
    sys.path.insert(0, str(FIN_ROOT / "factorio_bridge"))

from factorio_factory.guard_array import digest  # noqa: E402
from fin_factorio import FinClient, Rcon  # noqa: E402


DEFAULT_SOURCE = FIN_ROOT / "runs" / "world_model_output_v0_1" / "live-latest.json"
DEFAULT_OUTPUT = FIN_ROOT / "runs" / "world_model_output_v0_1" / "experiment-retention-latest.json"


def _wait_close(client: FinClient, terminal: int, proposal_id: str, timeout: float) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        observed = client.observe(terminal)
        close = observed.get("last_ferment") or {}
        if observed.get("pending_structures") == 0 and close.get("proposal_id") == proposal_id:
            return observed
        time.sleep(0.25)
    raise TimeoutError(f"Factorio did not close retained experiment {proposal_id}")


def _wait_ticks(client: FinClient, terminal: int, after_tick: int, ticks: int, timeout: float) -> dict:
    deadline = time.monotonic() + timeout
    latest = client.observe(terminal)
    while int(latest.get("tick") or 0) < after_tick + ticks:
        if time.monotonic() >= deadline:
            raise TimeoutError("Factorio did not advance through the persistence witness window")
        time.sleep(0.25)
        latest = client.observe(terminal)
    return latest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27411)
    parser.add_argument("--password", default=os.environ.get("FIN_RCON_PASSWORD"))
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--post-close-ticks", type=int, default=240)
    args = parser.parse_args()
    if not args.password:
        parser.error("supply --password or FIN_RCON_PASSWORD")

    source = json.loads(args.source.read_text(encoding="utf-8"))
    episode = source.get("episode") or source
    action = dict(episode.get("world_action") or {})
    if str(action.get("kind") or "").upper() != "BLUEPRINT":
        raise RuntimeError("source receipt does not carry a Q_dom blueprint")
    blueprint = dict(action.get("blueprint") or {})

    with Rcon(args.host, args.port, args.password, timeout=60) as rcon:
        client = FinClient(rcon)
        apertures = (client.connect().get("apertures") or [])
        if not apertures:
            raise RuntimeError("live world has no Fin aperture")
        terminal = int(apertures[0]["terminal_unit"])
        before = client.observe(terminal)
        if before.get("pending_structures"):
            raise RuntimeError("live world already has pending construction")
        proposal_id = digest({
            "source": str(args.source.resolve()),
            "generation": before.get("generation"),
            "tick": before.get("tick"),
        })[:32]
        opened = client.project_blueprint(
            terminal, int(before["generation"]), blueprint, proposal_id,
        )
        closed = _wait_close(client, terminal, proposal_id, timeout=45)
        close = dict(closed.get("last_ferment") or {})
        built_units = {int(unit) for unit in close.get("built_units") or []}
        later = _wait_ticks(
            client, terminal, int(closed.get("tick") or 0),
            max(1, args.post_close_ticks), timeout=30,
        )

    live_units = {
        int(row["unit_number"]) for row in later.get("world_entities") or []
        if row.get("unit_number") is not None
    }
    retained = sorted(built_units.intersection(live_units))
    missing = sorted(built_units - live_units)
    passed = bool(
        close.get("decision") == "SEATED"
        and close.get("evaluation_state") == "OBSERVING"
        and built_units
        and not missing
    )
    receipt = {
        "schema": "fin-experiment-retention-proof-v0.1",
        "status": "PERSISTENCE_WITNESSED" if passed else "PERSISTENCE_FAILED",
        "source_q_dom_receipt": str(args.source.resolve()),
        "proposal_id": proposal_id,
        "blueprint_name": blueprint.get("name"),
        "opened": opened,
        "close": close,
        "post_close_ticks": int(later.get("tick") or 0) - int(closed.get("tick") or 0),
        "retained_units": retained,
        "missing_units": missing,
        "entity_count_before": before.get("entity_count"),
        "entity_count_after": later.get("entity_count"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

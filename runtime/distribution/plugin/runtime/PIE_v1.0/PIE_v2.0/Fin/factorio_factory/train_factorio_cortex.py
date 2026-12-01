from __future__ import annotations

"""Bootstrap the Factorio specialist with the original PIE potato loop.

Player structures are admitted action-language examples.  Fin's world-refuted
births are negative consequence examples.  The model is initialized by the
scratch PIE transformer's compatible tensors, trained locally, and written as
a separate recoverable descendant.
"""

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

import torch

from factorio_factory.factorio_cortex import (
    EncodedTrajectory,
    FactorioCortex,
    canonical,
    file_sha256,
    rotate_cells,
    tensor_state_sha256,
)


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
DEMONSTRATIONS = RUN_DIR / "player-blueprint-demonstrations-v0.2.json"
ANCESTRY = RUN_DIR / "blueprint-ancestry.jsonl"
THOUGHTS = RUN_DIR / "growth-thinking.jsonl"
CORPUS = RUN_DIR / "factorio-cortex-trajectories.jsonl"
CHECKPOINT = RUN_DIR / "factorio-cortex.pt"
RECEIPT = RUN_DIR / "factorio-cortex.receipt.json"
SEED = 11


def _read_jsonl(path: Path):
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _thought_index() -> tuple[dict[str, dict[str, Any]], list[tuple[int, dict[str, Any]]]]:
    by_pressure: dict[str, dict[str, Any]] = {}
    by_tick: list[tuple[int, dict[str, Any]]] = []
    for row in _read_jsonl(THOUGHTS) or []:
        pressure = str(row.get("pressure_id") or "")
        if pressure:
            by_pressure[pressure] = row
        by_tick.append((int(row.get("tick") or 0), row))
    by_tick.sort(key=lambda pair: pair[0])
    return by_pressure, by_tick


def _nearest_thought(index: list[tuple[int, dict[str, Any]]], tick: int) -> dict[str, Any]:
    if not index:
        return {"governing_pressure": "THE FACTORY MUST GROW"}
    ticks = [row[0] for row in index]
    import bisect
    offset = bisect.bisect_left(ticks, int(tick))
    choices = index[max(0, offset - 1):min(len(index), offset + 1)]
    return min(choices, key=lambda row: abs(row[0] - int(tick)))[1]


def build_corpus(model: FactorioCortex) -> tuple[list[EncodedTrajectory], dict[str, Any]]:
    by_pressure, by_tick = _thought_index()
    rows: list[EncodedTrajectory] = []
    positive = 0
    negative = 0
    demonstrations = 0
    if DEMONSTRATIONS.exists():
        payload = json.loads(DEMONSTRATIONS.read_text(encoding="utf-8"))
        for template in (payload.get("demonstrations") or {}).values():
            cells = template.get("cells") or []
            if len(cells) < 2:
                continue
            thought = _nearest_thought(by_tick, int(template.get("captured_tick") or 0))
            observation = {
                "tick": template.get("captured_tick"),
                "generation": 0,
                "position": {"x": 0.0, "y": 0.0},
                "reservoir": [
                    {"name": name, "count": count}
                    for name, count in sorted((thought.get("available_inventory") or {}).items())
                ],
            }
            for turns in range(4):
                candidate = {
                    "candidate_id": f"demo:{template.get('template_id')}:{turns}",
                    "move_type": "BIRTH",
                    "blueprint": {
                        "name": "player-experience",
                        "cells": rotate_cells(cells, turns),
                    },
                }
                rows.append(model.codec.trajectory(
                    observation, thought, {}, candidate,
                    label=1.0, source="PLAYER_STRUCTURE_EXPERIENCE",
                ))
                positive += 1
            demonstrations += 1

    seen_negative: set[str] = set()
    for ancestry in _read_jsonl(ANCESTRY) or []:
        if str(ancestry.get("move_type") or "") != "BIRTH":
            continue
        action = ancestry.get("action") or {}
        cells = action.get("cells") or []
        if len(cells) < 2:
            continue
        seated = bool(ancestry.get("seated"))
        # Existing generated descendants supplied only one positive birth and
        # hundreds of repeated pullbacks.  Preserve each distinct failure once
        # so frequency bugs in the old loop do not become the new blob's law.
        action_hash = hashlib.sha256(canonical(action).encode("utf-8")).hexdigest()
        if not seated and action_hash in seen_negative:
            continue
        if not seated:
            seen_negative.add(action_hash)
        pressure = str(ancestry.get("pressure_id") or "")
        thought = by_pressure.get(pressure) or {
            "governing_pressure": "THE FACTORY MUST GROW",
            "pressure_receipt": ancestry.get("pressure_receipt"),
            "recipe_flow_plan": {
                "root_demands": (ancestry.get("pressure_receipt") or {}).get("root_demands"),
                "next_family": (ancestry.get("pressure_receipt") or {}).get("next_family"),
                "typed_residues": (ancestry.get("pressure_receipt") or {}).get("typed_residues"),
            },
        }
        observation = {
            "tick": (ancestry.get("world_close") or {}).get("tick"),
            "generation": (ancestry.get("pressure_receipt") or {}).get("generation"),
            "position": {"x": 0.0, "y": 0.0},
            "reservoir": [
                {"name": name, "count": count}
                for name, count in sorted((thought.get("available_inventory") or {}).items())
            ],
        }
        candidate = {
            "candidate_id": ancestry.get("candidate_id"),
            "move_type": "BIRTH",
            "blueprint": action,
        }
        label = 1.0 if seated else 0.0
        rows.append(model.codec.trajectory(
            observation, thought, {}, candidate,
            label=label, source="FIN_WORLD_CONSEQUENCE",
        ))
        positive += int(seated)
        negative += int(not seated)

    unique: dict[str, EncodedTrajectory] = {}
    for row in rows:
        key = hashlib.sha256(bytes().join(int(token).to_bytes(2, "little") for token in row.ids)).hexdigest()
        # A world consequence overrides a duplicate demonstration label.
        previous = unique.get(key)
        if previous is None or row.source == "FIN_WORLD_CONSEQUENCE":
            unique[key] = row
    rows = [unique[key] for key in sorted(unique)]
    return rows, {
        "player_templates": demonstrations,
        "positive_trajectories_before_dedup": positive,
        "negative_trajectories_before_dedup": negative,
        "unique_trajectories": len(rows),
        "action_language": "typed blueprint cell programs",
        "world_authority": "Factorio receipts and player-observed structures",
    }


@torch.no_grad()
def evaluate(model: FactorioCortex, rows: list[EncodedTrajectory], batch_size: int = 16) -> dict[str, float]:
    model.eval()
    total = language = consequence = 0.0
    batches = 0
    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]
        loss, parts = model.supervised_loss(batch)
        total += float(loss)
        language += parts["language"]
        consequence += parts["consequence"]
        batches += 1
    return {
        "loss": total / max(1, batches),
        "language_loss": language / max(1, batches),
        "consequence_loss": consequence / max(1, batches),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Grow the first trainable Factorio cortex from typed experience.")
    parser.add_argument("--steps", type=int, default=600)
    parser.add_argument("--batch-size", type=int, default=12)
    parser.add_argument("--lr", type=float, default=8e-4)
    parser.add_argument("--checkpoint", type=Path, default=CHECKPOINT)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--receipt", type=Path, default=RECEIPT)
    args = parser.parse_args()

    random.seed(SEED)
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = FactorioCortex(seed=SEED).to(device)
    birth_hash = tensor_state_sha256(model.state_dict())
    rows, corpus_receipt = build_corpus(model)
    if len(rows) < 8:
        raise RuntimeError("not enough typed Factorio experience to grow a cortex")
    args.corpus.parent.mkdir(parents=True, exist_ok=True)
    with args.corpus.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(canonical(row.json()) + "\n")

    def row_digest(row: EncodedTrajectory) -> str:
        payload = b"".join(int(token).to_bytes(2, "little") for token in row.ids)
        return hashlib.sha256(payload).hexdigest()

    train_rows = [row for row in rows if int(row_digest(row), 16) % 10]
    held_rows = [row for row in rows if row not in train_rows]
    before = evaluate(model, held_rows, args.batch_size)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    model.train()
    generator = random.Random(SEED)
    last: dict[str, float] = {}
    for step in range(max(0, args.steps)):
        batch = [train_rows[generator.randrange(len(train_rows))] for _ in range(args.batch_size)]
        loss, parts = model.supervised_loss(batch)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        last = {"loss": float(loss.detach().cpu()), **parts}
        if step % 100 == 0 or step == args.steps - 1:
            print(f"step {step:4d} loss {last['loss']:.4f} language {last['language']:.4f} consequence {last['consequence']:.4f}", flush=True)
    after = evaluate(model, held_rows, args.batch_size)
    trained_hash = tensor_state_sha256(model.state_dict())
    lineage = {
        "operation": "scratch PIE potato -> shape-compatible transfer -> typed Factorio experience -> specialist descendant",
        "parent": model.recoverability_receipt(),
        "corpus": str(args.corpus.resolve()),
        "corpus_sha256": file_sha256(args.corpus),
    }
    model.save_checkpoint(
        args.checkpoint,
        optimizer=optimizer,
        lineage=lineage,
        metrics={"before": before, "after": after, "last_train": last, "steps": args.steps},
    )
    receipt = {
        "schema": "fin-factorio-cortex-training-receipt-v0.1",
        "status": "SPECIALIZED_FACTORIO_CORTEX_TRAINED" if birth_hash != trained_hash else "NO_WEIGHT_CHANGE",
        "device": str(device),
        "steps": args.steps,
        "parameter_count": model.parameter_count,
        "birth_weight_sha256": birth_hash,
        "trained_weight_sha256": trained_hash,
        "checkpoint": str(args.checkpoint.resolve()),
        "checkpoint_sha256": file_sha256(args.checkpoint),
        "corpus": corpus_receipt,
        "train_rows": len(train_rows),
        "held_rows": len(held_rows),
        "before": before,
        "after": after,
        "recoverability": model.recoverability_receipt(),
        "truth_boundary": "the checkpoint learns the observed trajectory distribution; Factorio remains the postcondition oracle",
    }
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()

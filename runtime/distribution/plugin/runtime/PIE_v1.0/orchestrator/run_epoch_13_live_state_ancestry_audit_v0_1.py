from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CHAT_PATH = PIE_ROOT / "orchestrator" / "run_tamagotchi_chat_loop_v0_1.py"
RUN_DIR = PIE_ROOT / "runs" / "epoch_13_live_state_ancestry_audit_v0_1"


def load_chat():
    spec = importlib.util.spec_from_file_location("epoch_13_live_state_ancestry_target_v0_1", CHAT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load chat orchestrator from {CHAT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    chat = load_chat()
    chat.ensure_epoch_13_workspace()
    paths = chat.live_state_generation_paths()
    rows = []
    for index, path in enumerate(paths):
        payload = chat.read_json(path)
        ancestry = payload.get("live_state_ancestry") or {}
        parent_path = paths[index - 1] if index else None
        parent_payload = chat.read_json(parent_path) if parent_path else None
        checks = {
            "filename_generation_matches_payload": chat.live_state_generation(path) == ancestry.get("generation"),
            "generation_is_contiguous": chat.live_state_generation(path) == index + 1,
            "parent_path_matches_previous_generation": ancestry.get("parent_state_path") == (str(parent_path) if parent_path else None),
            "parent_hash_matches_previous_generation": ancestry.get("parent_state_hash") == (chat.live_state_hash(parent_payload) if parent_payload else None),
            "projection_law_carried": ancestry.get("projection_law") == "Pi_n K_(n+1) = K_n",
        }
        rows.append({
            "path": str(path),
            "generation": chat.live_state_generation(path),
            "checks": checks,
            "passed": all(checks.values()),
        })

    manifest = chat.read_json(chat.EPOCH_13_LIVE_STATE_MANIFEST_PATH)
    latest_path = paths[-1] if paths else None
    latest_payload = chat.read_json(latest_path) if latest_path else {}
    manifest_checks = {
        "manifest_schema": manifest.get("schema") == "epoch-13-chat-surface-live-state-manifest-v0.1",
        "manifest_points_to_latest": manifest.get("latest_state_path") == (str(latest_path) if latest_path else None),
        "manifest_generation_matches_latest": manifest.get("latest_generation") == (chat.live_state_generation(latest_path) if latest_path else None),
        "manifest_hash_matches_latest": manifest.get("latest_state_hash") == (chat.live_state_hash(latest_payload) if latest_path else None),
    }
    passed = bool(rows) and all(row["passed"] for row in rows) and all(manifest_checks.values())
    payload = {
        "schema": "epoch-13-live-state-ancestry-audit-v0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_count": len(rows),
        "rows": rows,
        "manifest_path": str(chat.EPOCH_13_LIVE_STATE_MANIFEST_PATH),
        "manifest_checks": manifest_checks,
        "ancestry_read": "Each immutable live state projects to the immediately prior state by path and content hash.",
        "verdict": "CLOSED_EXACT" if passed else "ANCESTRY_AUDIT_FAILED",
    }
    write_json(RUN_DIR / "EPOCH_13_LIVE_STATE_ANCESTRY_AUDIT_v0_1.json", payload)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

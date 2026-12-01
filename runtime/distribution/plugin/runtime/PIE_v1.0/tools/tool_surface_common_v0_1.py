from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def abs_path(relative: str) -> str:
    return str((ROOT / relative).resolve())


def emit_surface(surface: dict[str, Any]) -> None:
    print(json.dumps(surface, indent=2, ensure_ascii=False))

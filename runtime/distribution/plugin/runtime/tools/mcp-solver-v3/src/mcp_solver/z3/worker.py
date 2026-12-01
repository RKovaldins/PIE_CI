from __future__ import annotations

import json
import sys

from .environment import _execute_z3_code_local


def main() -> None:
    payload = json.loads(sys.stdin.read())
    result = _execute_z3_code_local(
        payload["code"],
        timeout=0.0,
        auto_extract=bool(payload.get("auto_extract", True)),
    )
    sys.stdout.write(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()

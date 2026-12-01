"""Seal or check byte-bound lane exchange packets; no semantic certification."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

FIELD = Path(__file__).resolve().parents[2]


def reference(raw, role):
    path = Path(raw)
    path = (path if path.is_absolute() else FIELD / path).resolve()
    if not path.is_file():
        raise ValueError(f"missing file: {path}")
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "role": role}


def verify(manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    changes = []
    for group in ("dependencies", "artifacts", "parents"):
        for item in data.get(group, []):
            path = Path(item["path"])
            if not path.is_absolute():
                raise ValueError("sealed references must be absolute")
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if actual != item["sha256"]:
                changes.append({"group": group, "path": str(path), "role": item["role"],
                                "expected": item["sha256"], "actual": actual})
    return {"byte_bindings_current": not changes, "changes": changes,
            "manifest": reference(manifest, "exchange_manifest"),
            "scope": "BYTE_BINDINGS_ONLY_NOT_EXECUTION_OR_SEMANTIC_CERTIFICATION"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("verify")
    check.add_argument("manifest", type=Path)
    seal = sub.add_parser("seal")
    seal.add_argument("manifest", type=Path)
    seal.add_argument("--assignment", required=True)
    seal.add_argument("--lane", choices=["codex", "opencode"], required=True)
    seal.add_argument("--status", choices=["ASSIGNED", "RESULT_READY", "INTEGRATION_RECORDED"], required=True)
    seal.add_argument("--input", action="append", nargs=2, metavar=("ROLE", "PATH"), default=[])
    seal.add_argument("--artifact", action="append", nargs=2, metavar=("ROLE", "PATH"), default=[])
    seal.add_argument("--parent", action="append", default=[])
    seal.add_argument("--residue", action="append", default=[])
    args = parser.parse_args()
    manifest = (args.manifest if args.manifest.is_absolute() else FIELD / args.manifest).resolve()
    if args.command == "verify":
        result = verify(manifest)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["byte_bindings_current"] else 2
    exchange = Path(__file__).resolve().parent
    if not manifest.is_relative_to(exchange) or manifest.name != "MANIFEST.json":
        raise ValueError("write only a named MANIFEST.json inside this exchange")
    if not args.input or not args.artifact:
        raise ValueError("a sealed packet needs explicit dependencies and actual products")
    data = {"schema": "pie-lane-exchange-v0.1", "assignment": args.assignment,
            "lane": args.lane, "status": args.status,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "dependencies": [reference(path, role) for role, path in args.input],
            "artifacts": [reference(path, role) for role, path in args.artifact],
            "parents": [reference(path, "parent_manifest") for path in args.parent],
            "residue": args.residue,
            "authority": "EXCHANGE_RECORD_NOT_EXECUTION_AUTHORITY_OR_CERTIFICATION"}
    # A consumer must see either no manifest or a complete parseable manifest.
    # Write a unique staging sibling first, then rename without replacement.
    manifest.parent.mkdir(parents=True, exist_ok=True)
    from uuid import uuid4
    staging = manifest.with_name(".manifest-" + uuid4().hex + ".tmp")
    with staging.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    try:
        # Windows rename rejects an existing target, preserving sealed history.
        if manifest.exists():
            raise FileExistsError("sealed packet already exists: " + str(manifest))
        staging.rename(manifest)
    finally:
        if staging.exists():
            staging.unlink()
    result = verify(manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["byte_bindings_current"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

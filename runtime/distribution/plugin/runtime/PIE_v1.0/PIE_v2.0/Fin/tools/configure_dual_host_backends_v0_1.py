"""Apply receiver-local Codex bindings without moving or merging host histories."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", required=True, type=Path)
    parser.add_argument("--codex-data-root", required=True, type=Path)
    parser.add_argument("--receipt-root", required=True, type=Path)
    parser.add_argument("--codex-port", type=int, default=27632)
    args = parser.parse_args()
    bundle = args.bundle_root.resolve()
    data = args.codex_data_root.resolve()
    source = Path(__file__).resolve().parents[1] / "codex_plugin_pie_host_v0_1"
    if not 1 <= args.codex_port <= 65535 or args.codex_port in (27631, 9121):
        raise ValueError("Codex needs its own valid PIE port")
    if data == bundle or data.is_relative_to(bundle):
        raise ValueError("Host state must remain outside the executable bundle")
    manifest_path = bundle / "BUNDLE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parent_digest = manifest["content_set_sha256"]
    if hashlib.sha256(canonical(manifest["files"])).hexdigest() != parent_digest:
        raise ValueError("Parent manifest digest mismatch")
    rows = {row["path"]: row for row in manifest["files"]}
    members = [".mcp.json", "runtime.local.json", "hooks/pie_session_start_v0_1.py", "hooks/pie_pre_tool_use_v0_1.py"]
    for name in members:
        if sha(bundle / name) != rows[name]["sha256"]:
            raise ValueError("Unrecorded installed edit: " + name)
    local = json.loads((bundle / "runtime.local.json").read_text(encoding="utf-8"))
    python = Path(local["python"]).resolve()
    if not python.is_file():
        raise ValueError("Bound Python is unavailable")
    mcp = json.loads((bundle / ".mcp.json").read_text(encoding="utf-8"))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    receipt_root = args.receipt_root.resolve() / stamp
    before = receipt_root / "before"
    before.mkdir(parents=True, exist_ok=False)
    for name in members + ["BUNDLE_MANIFEST.json"]:
        dest = before / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bundle / name, dest)
    # Native command hooks read this same binding; MCP processes receive an
    # explicit environment so OpenCode's separately bound proxy is unaffected.
    local.update(backend_host="127.0.0.1", backend_port=args.codex_port, data_root=str(data))
    write_json(bundle / "runtime.local.json", local)
    for server in mcp["mcpServers"].values():
        if "command" not in server:
            continue
        server["command"] = str(python)
        server.setdefault("env", {}).update({
            "PLUGIN_ROOT": str(bundle), "PLUGIN_DATA": str(data),
            "PIE_RUNTIME_PYTHON": str(python), "PIE_ASSISTANT_HOST": "127.0.0.1",
            "PIE_ASSISTANT_PORT": str(args.codex_port),
            "PIE_HOST_XI_ROOT": str(data / "backend/plugin-host-runtime"),
        })
    write_json(bundle / ".mcp.json", mcp)
    for name in members[2:]:
        shutil.copy2(source / name, bundle / name)
    changes = []
    for name in members:
        row = rows[name]
        old_hash, new_hash = row["sha256"], sha(bundle / name)
        row.update(sha256=new_hash, pre_receiver_sha256=old_hash,
                   receiver_transform="independent-codex-opencode-backend-binding")
        changes.append({"path": name, "before_sha256": old_hash, "after_sha256": new_hash})
    manifest["receiver_parent_content_set_sha256"] = parent_digest
    manifest["content_set_sha256"] = hashlib.sha256(canonical(manifest["files"])).hexdigest()
    write_json(manifest_path, manifest)
    receipt = {
        "schema": "pie-dual-host-receiver-binding-v0.1", "bundle_root": str(bundle),
        "parent_bundle_sha256": parent_digest, "bundle_sha256": manifest["content_set_sha256"],
        "codex": {"port": args.codex_port, "data_root": str(data), "xi_root": str(data / "backend/plugin-host-runtime")},
        "opencode": {"port": 27631, "configuration_changed_by_this_installer": False},
        "serena": {"url": "http://127.0.0.1:9121/mcp", "configuration_changed": False},
        "state_merged": False, "state_moved": False, "services_restarted": False,
        "core_runtime_files_changed": False, "changes": changes, "backup_root": str(before),
        "next": "Restart only the Codex-owned backend on its new port; reload Codex MCP connections.",
    }
    write_json(receipt_root / "receipt.json", receipt)
    print(json.dumps({"receipt": str(receipt_root / "receipt.json"), **receipt}, indent=2))


if __name__ == "__main__":
    main()

"""Install the two evidence-path corrections while preserving receiver bindings."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess

V2 = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", required=True, type=Path)
    parser.add_argument("--receipt-root", required=True, type=Path)
    args = parser.parse_args()
    bundle = args.bundle_root.resolve()
    manifest = json.loads((bundle / "BUNDLE_MANIFEST.json").read_text(encoding="utf-8"))
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    parent = manifest["content_set_sha256"]
    if hashlib.sha256(canonical(manifest["files"])).hexdigest() != parent:
        raise ValueError("Parent manifest is not coherent")
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    replacements = {
        "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/operation_adapters.py": V2 / "Fin/pie_runtime/operation_adapters.py",
        "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/modular_operations.py": V2 / "Fin/pie_runtime/modular_operations.py",
        "tests/test_modular_cold_v0_1.py": V2 / "Fin/codex_plugin_pie_host_v0_1/tests/test_modular_cold_v0_1.py",
    }
    for row in manifest["files"]:
        if row["path"].endswith("/tests/test_modular_cold_v0_1.py"):
            replacements[row["path"]] = replacements["tests/test_modular_cold_v0_1.py"]
    catalogue = "runtime/PIE_v1.0/PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
    rows = {row["path"]: row for row in manifest["files"]}
    for relative in [*replacements, catalogue]:
        if sha(bundle / relative) != rows[relative]["sha256"]:
            raise ValueError("Unrecorded bundle modification: " + relative)
    root = args.receipt_root.resolve() / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    root.mkdir(parents=True, exist_ok=False)
    for relative in [*replacements, catalogue, "BUNDLE_MANIFEST.json"]:
        target = root / "before" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bundle / relative, target)
    controls = {name: sha(bundle / name) for name in (".mcp.json", "runtime.local.json", "hooks/hooks.json")}
    for relative, source in replacements.items():
        shutil.copy2(source, bundle / relative)
    local = json.loads((bundle / "runtime.local.json").read_text(encoding="utf-8"))
    deployed = bundle / "runtime/PIE_v1.0"
    result = subprocess.run([local["python"], "-m", "pie_runtime.operation_catalogue", "--root", str(deployed),
        "--proxy", str(deployed / "PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py"),
        "--output", str(bundle / catalogue)],
        env={**os.environ, "PYTHONPATH": str(deployed / "PIE_v2.0/Fin"), "PYTHONUTF8": "1"},
        cwd=bundle, capture_output=True, text=True, encoding="utf-8", timeout=90)
    if result.returncode:
        for relative in [*replacements, catalogue]:
            shutil.copy2(root / "before" / relative, bundle / relative)
        raise RuntimeError(result.stderr[-4000:])
    changes = []
    for relative in [*replacements, catalogue]:
        row = rows[relative]
        before, after = row["sha256"], sha(bundle / relative)
        row.update(pre_verification_sha256=before, sha256=after,
                   verification_transform="fresh-probe-provenance-and-positive-role-regression")
        if relative in replacements:
            row["pre_verification_source_sha256"] = row.get("source_sha256")
            row["source_sha256"] = sha(replacements[relative])
        changes.append({"path": relative, "before_sha256": before, "after_sha256": after})
    manifest["verification_parent_content_set_sha256"] = parent
    manifest["content_set_sha256"] = hashlib.sha256(canonical(manifest["files"])).hexdigest()
    (bundle / "BUNDLE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    assert all(sha(bundle / name) == value for name, value in controls.items())
    receipt = {"schema": "pie-verification-localized-install-v0.1", "parent_bundle_sha256": parent,
        "bundle_sha256": manifest["content_set_sha256"], "changes": changes,
        "receiver_controls_unchanged": controls, "backup_root": str(root / "before"),
        "core_promoted": False, "host_state_merged": False, "services_restarted": False}
    (root / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(root / "receipt.json"), **receipt}, indent=2))


if __name__ == "__main__":
    main()

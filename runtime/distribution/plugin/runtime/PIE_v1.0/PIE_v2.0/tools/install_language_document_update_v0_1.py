"""Selected language/document overlay through PIE's existing rollback installer."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

V2 = Path(__file__).resolve().parents[1]
PACK = V2 / "Fin/tools/serena_singleton"
PACK_FILES = ("serena_runtime_guard.py", "document_packs.py", "document_packs.json", "requirements-document-packs.txt")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replacements():
    selected = ["tools/run_pie_universal_translation_v0_1.py", "tools/pie_language_index_v0_1.py",
        "tools/build_language_index_v0_1.py", "tools/install_language_document_update_v0_1.py",
        "tools/build_language_document_update_archive_v0_1.py",
        "tools/probe_language_document_mcp_v0_1.py",
        "Fin/tests/test_language_index_v0_1.py", "architecture/LANGUAGE_INDEX_AND_DOCUMENT_PACKS_v0_1.md",
        "piles/serena_nl_translation_v0_1/LANGUAGE_INDEX_v0_1.json"]
    selected += ["Fin/tools/serena_singleton/" + name for name in (*PACK_FILES, "test_document_packs.py", "reload_owned_serena.ps1", "README.md")]
    selected += [p.relative_to(V2).as_posix() for p in sorted((V2 / "piles/serena_nl_translation_v0_1/language_sources").rglob("*")) if p.is_file()]
    selected += [p.relative_to(V2).as_posix() for p in sorted((PACK / "fixtures").glob("pack_probe.*")) if p.is_file()]
    mapping = {"runtime/PIE_v1.0/PIE_v2.0/" + rel: V2 / rel for rel in selected}
    plugin = V2 / "Fin/codex_plugin_pie_host_v0_1"
    for name in ("tools/build_plugin_bundle_v0_1.py", "mcp_proxy/pie_mcp_proxy_v0_1.py"):
        mapping[name] = plugin / name
        mapping["runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/" + name] = plugin / name
    return mapping


def deploy_serena(target, receipts, python, dry_run=False):
    """An explicit existing service directory, not global package edits."""
    target = target.resolve()
    if not (target / "serena_runtime_guard.py").is_file():
        raise ValueError("Bind the existing custom Serena singleton directory")
    check = subprocess.run([str(python), "-c", "import importlib.metadata; assert importlib.metadata.version('serena-agent')=='1.7.0'; assert importlib.metadata.version('pypdf')=='6.4.1'"], capture_output=True, text=True, timeout=30)
    if check.returncode:
        raise RuntimeError("Serena requires its existing 1.7.0 environment and pypdf==6.4.1: " + check.stderr)
    files = (*PACK_FILES, "reload_owned_serena.ps1")
    changes = [{"path": name, "before": hashlib.sha256((target / name).read_bytes()).hexdigest() if (target / name).is_file() else None,
                "after": hashlib.sha256((PACK / name).read_bytes()).hexdigest()} for name in files]
    if dry_run:
        return {"dry_run": True, "target": str(target), "changes": changes}
    backup = receipts / ("serena_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    backup.mkdir(parents=True)
    saved = {}
    try:
        for name in files:
            path = target / name
            saved[name] = path.read_bytes() if path.is_file() else None
            if saved[name] is not None:
                (backup / name).write_bytes(saved[name])
            temporary = target / (name + ".update-tmp")
            shutil.copyfile(PACK / name, temporary)
            temporary.replace(path)
        for row in changes:
            if hashlib.sha256((target / row["path"]).read_bytes()).hexdigest() != row["after"]:
                raise ValueError("Installed Serena member mismatch")
    except BaseException:
        for name, raw in saved.items():
            if raw is None:
                (target / name).unlink(missing_ok=True)
            else:
                (target / name).write_bytes(raw)
        raise
    result = {"installed": True, "target": str(target), "backup": str(backup), "changes": changes, "site_packages_modified": False}
    (backup / "RECEIPT.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--receipt-root", type=Path, required=True)
    parser.add_argument("--serena-root", type=Path)
    parser.add_argument("--serena-python", type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--reload-serena", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.serena_root and not args.serena_python:
        parser.error("--serena-root requires the existing --serena-python")
    if args.reload_serena and not args.serena_root:
        parser.error("--reload-serena requires --serena-root")
    installer = load("_pie_rollback_installer", V2 / "tools/install_calibration_update_v0_1.py")
    result = installer.install(args.bundle_root, args.receipt_root, [], dry_run=args.dry_run,
        replacement_sources=replacements(), skill_names=(), update_name="language_documents",
        capability={"gateway": "pie_translate_packet", "language_index": "runtime/PIE_v1.0/PIE_v2.0/piles/serena_nl_translation_v0_1/LANGUAGE_INDEX_v0_1.json",
                    "document_packs": ["pdf", "word"], "scope": "Source-bound lexical candidates and read-only document projections"})
    if args.serena_root:
        result["serena"] = deploy_serena(args.serena_root, args.receipt_root, args.serena_python, args.dry_run)
    if args.reload_serena and not args.dry_run:
        reload = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
            str(args.serena_root / "reload_owned_serena.ps1"), "-SerenaRoot", str(args.serena_root),
            "-ProjectRoot", str(args.project_root or json.loads((args.bundle_root / "runtime.local.json").read_text(encoding="utf-8"))["repository_root"])], capture_output=True, text=True, timeout=60)
        if reload.returncode:
            raise RuntimeError("Files installed; owned reload requires recovery using the retained backup: " + reload.stderr)
        result["serena_reload"] = json.loads(reload.stdout)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

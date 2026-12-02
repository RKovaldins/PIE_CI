"""Stage a sealed PIE distribution and invoke its original setup.

An explicit archive/hash pair is required. The November release is a baseline,
not evidence that the current installed successor has been packaged.
No archive is downloaded, model acquired, host registered, or service started.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import zipfile

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")

def stage(archive, expected, dest):
    if not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
        raise ValueError("An exact SHA-256 is required")
    if digest(archive) != expected.lower():
        raise ValueError("Archive SHA-256 mismatch")
    with zipfile.ZipFile(archive) as z:
        seen = set()
        roots = set()
        for member in z.infolist():
            name = member.filename
            p = PurePosixPath(name)
            if (not p.parts or p.is_absolute() or "\\" in name
                or any(x in (".", "..") or ":" in x for x in p.parts)
                or stat.S_ISLNK(member.external_attr >> 16)):
                raise ValueError(f"Unsafe archive member: {name}")
            key = p.as_posix().casefold()
            if key in seen:
                raise ValueError(f"Duplicate archive member: {name}")
            seen.add(key)
            roots.add(p.parts[0])
        if len(roots) != 1:
            raise ValueError("Expected one distribution root")
        dest.mkdir(parents=True, exist_ok=False)
        z.extractall(dest)
    root = dest / next(iter(roots))
    for p in (root / "setup.py", root / "RELEASE.json",
              root / "plugin/BUNDLE_MANIFEST.json"):
        if not p.is_file():
            raise ValueError(f"Incomplete release layout: {p}")
    return root

def apply_source_overlay(root, overlay, parent_sha256):
    """Apply checked repo sources to a fresh, hash-verified binary base."""
    root, overlay = root.resolve(strict=True), overlay.resolve(strict=True)
    manifest = json.loads((overlay / "OVERLAY_MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != "pie-ci-source-overlay-v0.1" or manifest.get("parent_archive_sha256") != parent_sha256:
        raise ValueError("Source overlay does not bind this binary base")
    sources, seen = [], set()
    for row in manifest["files"]:
        relative = PurePosixPath(row["path"])
        source, target = (overlay / relative).resolve(strict=True), (root / relative).resolve()
        key = row["path"].casefold()
        if (relative.is_absolute() or ".." in relative.parts or key in seen or
            not source.is_relative_to(overlay) or not target.is_relative_to(root) or digest(source) != row["sha256"]):
            raise ValueError("Unbound source overlay member")
        seen.add(key)
        sources.append((source, target))
    # Validate every input before changing the fresh staging tree.
    old = root / "TRANSFER_MANIFEST.json"
    if old.exists():
        shutil.copy2(old, root / "BASE_TRANSFER_MANIFEST.json")
    for source, target in sources:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    shutil.copy2(overlay / "OVERLAY_MANIFEST.json", root / "OVERLAY_MANIFEST.json")
    entries = [{"path":p.relative_to(root).as_posix(),"sha256":digest(p),"role":"materialized-base-plus-source-successor"}
               for p in sorted(root.rglob("*")) if p.is_file() and p != old]
    encoded = json.dumps(entries,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    old.write_text(json.dumps({"schema":"pie-materialized-transfer-v0.1","files":entries,
        "content_set_sha256":hashlib.sha256(encoded).hexdigest()},indent=2)+"\n",encoding="utf-8")
    return {"overlay_manifest_sha256":digest(overlay / "OVERLAY_MANIFEST.json"),"members":len(sources),
            "parent_archive_sha256":parent_sha256,"transfer_manifest_sha256":digest(old)}


def run(argv, env, cwd, out):
    r = subprocess.run([str(x) for x in argv], cwd=cwd, env=env,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=3600)
    save(out, {"argv": [str(x) for x in argv], "exit_code": r.returncode,
               "stdout": r.stdout, "stderr": r.stderr})
    if r.returncode:
        raise RuntimeError(f"Original setup failed; see {out}")
    return r

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--destination", required=True, type=Path)
    p.add_argument("--receipt-dir", required=True, type=Path)
    p.add_argument("--configure", action="store_true")
    p.add_argument("--repository-root", type=Path)
    p.add_argument("--data-root", type=Path)
    p.add_argument("--reuse-python", type=Path)
    p.add_argument("--serena", type=Path)
    p.add_argument("--backend-port", type=int)
    p.add_argument("--opencode-backend-port", type=int)
    p.add_argument("--serena-port", type=int)
    p.add_argument("--source-overlay", type=Path, help="Checked successor sources; binary base stays explicitly hash-bound")
    a = p.parse_args(argv)
    dest = a.destination.resolve()
    receipts = a.receipt_dir.resolve()
    if dest.exists() or receipts.exists() or receipts.is_relative_to(dest) or dest.is_relative_to(receipts):
        p.error("Use separate, new staging and receipt directories")
    if a.configure:
        vals = [a.repository_root, a.data_root, a.reuse_python, a.serena,
                a.backend_port, a.opencode_backend_port, a.serena_port]
        if any(v is None for v in vals):
            p.error("Configure requires explicit receiver/data/Python/Serena/three ports")
        ports = vals[-3:]
        if len(set(ports)) != 3 or not all(1024 <= v <= 65535 for v in ports):
            p.error("Three distinct nonprivileged ports required")
        field, data = a.repository_root.resolve(), a.data_root.resolve()
        roots = [field, data, dest, receipts]
        if any(x == y or x.is_relative_to(y) or y.is_relative_to(x)
               for i, x in enumerate(roots) for y in roots[i+1:]):
            p.error("Receiver, private data, payload and receipts must be separate")
        if field.exists() or data.exists():
            p.error("Fresh isolated receiver and private data paths required")
    receipts.mkdir(parents=True, exist_ok=False)
    result = {"schema": "pie-ci-bootstrap-return-v0.1",
              "archive": str(a.archive.resolve()),
              "expected_sha256": a.sha256.lower(),
              "destination": str(dest),
              "state": "INCOMPLETE"}
    try:
        root = stage(a.archive.resolve(strict=True), a.sha256, dest)
        result["distribution_root"] = str(root)
        result["actual_archive_sha256"] = digest(a.archive)
        if a.source_overlay:
            result["source_overlay"] = apply_source_overlay(root, a.source_overlay, result["actual_archive_sha256"])
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("PIE_", "PLUGIN_", "CODEX_", "OPENAI_"))
               and k not in {"GITHUB_TOKEN", "GH_TOKEN", "ACTIONS_RUNTIME_TOKEN",
                             "ACTIONS_ID_TOKEN_REQUEST_TOKEN"}}
        env["PYTHONUTF8"] = "1"
        python = Path(sys.executable).resolve()
        run([python, root/"setup.py", "verify", "--root", root],
            env, root, receipts/"verify-before.json")
        result["state"] = "VERIFIED_PAYLOAD"
        if a.configure:
            run([python, root/"setup.py", "configure", "--root", root,
                 "--repository-root", field, "--data-root", data,
                 "--reuse-python", a.reuse_python.resolve(strict=True),
                 "--serena", a.serena.resolve(strict=True),
                 "--backend-port", a.backend_port,
                 "--opencode-backend-port", a.opencode_backend_port,
                 "--serena-port", a.serena_port],
                env, root, receipts/"configure.json")
            run([python, root/"setup.py", "verify", "--root", root],
                env, root, receipts/"verify-after.json")
            result["state"] = "CONFIGURED_PAYLOAD"
    except Exception as e:
        result.update(state="FAILED", error=str(e))
    save(receipts/"RESULT.json", result)
    print(json.dumps(result))
    return 0 if result["state"] in {"VERIFIED_PAYLOAD", "CONFIGURED_PAYLOAD"} else 1

if __name__ == "__main__":
    raise SystemExit(main())

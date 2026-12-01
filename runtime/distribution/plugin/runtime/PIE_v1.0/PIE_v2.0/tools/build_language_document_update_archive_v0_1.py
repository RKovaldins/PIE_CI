"""Package a small installable overlay instead of duplicating the 1.4 GB base."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from install_language_document_update_v0_1 import replacements, V2


def build(output, wheels=None):
    selected = replacements()
    selected["runtime/PIE_v1.0/PIE_v2.0/tools/install_calibration_update_v0_1.py"] = V2 / "tools/install_calibration_update_v0_1.py"
    if wheels:
        for wheel in sorted(Path(wheels).glob("pypdf-6.4.1-*.whl")):
            selected["wheels/" + wheel.name] = wheel
    manifest = {"schema": "pie-language-document-update-archive-v0.1", "version": "20261118.01",
        "base": "An existing manifest-verified PIE executable bundle; does not include weights or host state",
        "files": [{"path": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                  for relative, path in sorted(selected.items())]}
    entry = '''from pathlib import Path
import runpy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'runtime/PIE_v1.0/PIE_v2.0/tools'))
runpy.run_module('install_language_document_update_v0_1',run_name='__main__')
'''
    readme = '''# PIE language and document update — 20261118.01

This is an incremental installer for an existing PIE bundle, not another copy of
the model weights. It uses the base installation's exact-manifest/rollback path.
Extract this archive, then use the existing PIE runtime Python:

    python APPLY_UPDATE.py --bundle-root PATH_TO_EXISTING_PLUGIN --receipt-root PATH_FOR_BACKUPS --dry-run
    python APPLY_UPDATE.py --bundle-root PATH_TO_EXISTING_PLUGIN --receipt-root PATH_FOR_BACKUPS

For the existing custom Serena singleton, install pypdf==6.4.1 in its own Serena
1.7.0 Python environment. A wheel is included under wheels when packaged with
--wheel-directory. No Word parser dependency is required.

    uv pip install --python SERENA_PYTHON --no-index --find-links wheels pypdf==6.4.1

Append --serena-root EXISTING_SINGLETON --serena-python SERENA_PYTHON
--project-root EXISTING_PROJECT --reload-serena to the installer command to
copy the packs and retire only the verified child of its existing supervisor.
It does not create another Serena, change its shared project, or enable JSON.

Reconnect MCP clients that already cached the predecessor proxy implementation.
New clients receive the new translator; it checks translator bytes before reuse.
PDFs expose extractable text and pages. Word .docx/.docm expose OOXML paragraphs,
tables and retained equation XML. Legacy .doc needs explicit conversion; scanned
pages remain NO_EXTRACTABLE_TEXT rather than a false no-match.

MANIFEST.json binds the payload files. The original English/Latin source rows
are retained in the payload. No live chats, API keys or service state are shipped.
'''
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for relative, path in sorted(selected.items()):
            archive.write(path, relative)
        archive.writestr("APPLY_UPDATE.py", entry)
        archive.writestr("README.md", readme)
        archive.writestr("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    sha = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(output.suffix + ".sha256").write_text(sha + "  " + output.name + "\n", encoding="ascii")
    with zipfile.ZipFile(output) as archive:
        if archive.testzip():
            raise ValueError("archive CRC failed")
        for row in manifest["files"]:
            if hashlib.sha256(archive.read(row["path"])).hexdigest() != row["sha256"]:
                raise ValueError("archive payload identity mismatch")
    return {"path": str(output), "sha256": sha, "bytes": output.stat().st_size,
            "verified_payload_members": len(manifest["files"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--wheel-directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.wheel_directory), indent=2))

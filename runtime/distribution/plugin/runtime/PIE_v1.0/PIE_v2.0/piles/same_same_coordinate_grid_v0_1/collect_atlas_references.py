"""Replayable literal inventory; this is intake, not semantic classification."""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[3]
EXCLUDES = [".git", ".venv", "venv", "node_modules", "__pycache__"]


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()


def main() -> None:
    globs = [arg for name in EXCLUDES for arg in ("-g", f"!**/{name}/**")]
    globs += ["-g", "!**/piles/same_same_coordinate_grid_v0_1/**"]
    command = ["rg", "--json", "--hidden", "--no-ignore", "-i", "atlas", *globs, "."]
    counts: Counter[str] = Counter()
    line_counts: Counter[str] = Counter()
    errors = []
    error_log = (OUT / "ATLAS_SEARCH_ERRORS_v0_1.txt").open("w", encoding="utf-8")
    process = subprocess.Popen(command, cwd=REPO, stdout=subprocess.PIPE,
                               stderr=error_log, text=True, encoding="utf-8", errors="replace")
    assert process.stdout is not None
    with (OUT / "ATLAS_REFERENCES_v0_1.jsonl").open("w", encoding="utf-8") as output:
        for raw in process.stdout:
            event = json.loads(raw)
            if event["type"] != "match":
                continue
            row = event["data"]
            path = row["path"].get("text")
            if path is None:
                errors.append({"state": "NON_UTF8_PATH", "path": row["path"]})
                continue
            path = path.removeprefix(".\\").removeprefix("./").replace("\\", "/")
            line_counts[path] += 1
            content = row["lines"].get("text", "").encode("utf-8")
            for match in row["submatches"]:
                counts[path] += 1
                start, end = match["start"], match["end"]
                output.write(json.dumps({
                    "path": path, "line_number": row["line_number"],
                    "absolute_byte_offset": row["absolute_offset"] + start,
                    "match_byte_length": end - start,
                    "excerpt": content[max(0, start - 110):end + 170].decode("utf-8", "replace"),
                }, ensure_ascii=False) + "\n")
    return_code = process.wait()
    error_log.close()
    stderr = (OUT / "ATLAS_SEARCH_ERRORS_v0_1.txt").read_text(encoding="utf-8")
    listing = subprocess.run(["rg", "--files", "--hidden", "--no-ignore", *globs, "."],
                             cwd=REPO, text=True, encoding="utf-8", capture_output=True)
    all_paths = listing.stdout.splitlines()
    named = sorted(p.removeprefix(".\\").removeprefix("./").replace("\\", "/")
                   for p in all_paths if "atlas" in p.lower())
    files = []
    for relative in sorted(set(counts) | set(named)):
        path = REPO / relative
        stat = path.stat()
        files.append({"path": relative, "sha256": digest(path), "size_bytes": stat.st_size,
                      "mtime_ns": stat.st_mtime_ns, "text_occurrences": counts[relative],
                      "matching_lines": line_counts[relative], "atlas_in_path": relative in named})
    manifest = {
        "schema": "pie-literal-atlas-intake-v0.1", "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(REPO), "query": "case-insensitive literal atlas", "command": command,
        "coverage": "All rg-searchable files, including hidden/ignored first-party history and receipts; filenames also inventoried. Binary/archive/PDF interiors are not decoded.",
        "excluded_directory_names": EXCLUDES, "excluded_self": str(OUT),
        "rg_exit_code": return_code, "stderr": stderr, "errors": errors,
        "filename_inventory_exit_code": listing.returncode,
        "filename_inventory_stderr": listing.stderr,
        "discovered_file_count": len(all_paths), "matching_text_file_count": len(counts),
        "occurrence_count": sum(counts.values()), "atlas_named_path_count": len(named),
        "content_identity_count": len({r["sha256"] for r in files}),
        "references_sha256": digest(OUT / "ATLAS_REFERENCES_v0_1.jsonl"), "files": files,
    }
    (OUT / "ATLAS_REFERENCE_MANIFEST_v0_1.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k not in {"files", "command", "stderr", "filename_inventory_stderr"}}, ensure_ascii=False))


if __name__ == "__main__":
    main()

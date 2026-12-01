"""Assemble existing lane products without editing their source directories."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def assemble(staging, archive, expected, destination):
    staging, archive, destination = map(lambda p: Path(p).resolve(), (staging, archive, destination))
    if destination.exists():
        raise ValueError("Assembly destination must be fresh; preserve existing builds")
    if sha(archive) != expected:
        raise ValueError("Distribution archive digest mismatch")
    destination.mkdir(parents=True)
    parents = []
    for source in sorted(staging.rglob("*")):
        relative = source.relative_to(staging)
        if not source.is_file() or any(p in {".git", "__pycache__"} for p in relative.parts):
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        parents.append({"path": relative.as_posix(), "sha256": sha(source), "origin": "BROWSER_STAGING_OR_INTEGRATION_SOURCE"})
    external = []
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            path = PurePosixPath(item.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in item.filename:
                raise ValueError("Unsafe archive path")
            if item.is_dir():
                continue
            relative = Path(*path.parts[1:])
            if relative.suffix.lower() in {".safetensors", ".pt", ".bin", ".onnx"}:
                external.append({"member": item.filename, "bytes": item.file_size,
                                 "role": "MODEL_OR_TRAINING_BINARY", "source_archive_sha256": expected})
                continue
            target = destination / "runtime" / "distribution" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(item) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
    provenance = {"schema": "pie-ci-source-assembly-v0.1", "lane_sources": parents,
                  "distribution_archive_sha256": expected, "external_binary_members": external,
                  "external_binary_acquisition": "Use runtime/bootstrap.py with the complete pinned distribution archive.",
                  "source_attribution": "Original browser products remain unchanged; integration changes are separate successors."}
    (destination / "SOURCE_ASSEMBLY.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    return provenance


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staging", "archive", "sha256", "destination"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    result = assemble(args.staging, args.archive, args.sha256, args.destination)
    print(json.dumps({"lane_files": len(result["lane_sources"]), "external_binaries": len(result["external_binary_members"])}))

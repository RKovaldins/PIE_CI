from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "factorio" / "fin_universe_0.1.0"
STATE = ROOT / "dist" / "fin_universe.package-state.json"


def source_digest(source: Path) -> str:
    """Name the complete mod body, including relative paths and bytes."""
    digest = hashlib.sha256()
    for path in sorted(candidate for candidate in source.rglob("*") if candidate.is_file()):
        relative = path.relative_to(source).as_posix().encode("utf-8")
        body = path.read_bytes()
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        digest.update(len(body).to_bytes(8, "big"))
        digest.update(body)
    return digest.hexdigest()


def build(
    source: Path = SOURCE,
    *,
    output_dir: Path | None = None,
    server_dir: Path | None = None,
    state_path: Path | None = None,
) -> dict[str, object]:
    """Package one admitted identity/body pair.

    A Factorio save keys runtime control state by mod identity.  Therefore a
    changed source body under an unchanged name/version is not a new object the
    save can admit.  Refuse that ambiguous state instead of silently emitting a
    ZIP whose visible identity lies about its body.
    """
    info = json.loads((source / "info.json").read_text(encoding="utf-8"))
    package_name = f"{info['name']}_{info['version']}"
    output_dir = output_dir or ROOT / "dist"
    server_dir = server_dir or ROOT / "factorio" / "server-mods"
    state_path = state_path or output_dir / "fin_universe.package-state.json"
    output = output_dir / f"{package_name}.zip"
    server_output = server_dir / f"{package_name}.zip"
    body_sha256 = source_digest(source)
    if state_path.exists():
        previous = json.loads(state_path.read_text(encoding="utf-8"))
        if previous.get("name") == info["name"] and previous.get("version") == info["version"]:
            previous_body = previous.get("source_sha256")
            if previous_body and previous_body != body_sha256:
                raise RuntimeError(
                    "identity law rejected this package: the mod body changed while "
                    f"identity remained {package_name}; increment info.json version"
                )

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                arcname = Path(package_name) / path.relative_to(source)
                info = zipfile.ZipInfo(arcname.as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, path.read_bytes())
    server_output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(output, server_output)
    package_state = {
        "schema": "fin-factorio-package-identity-v0.1",
        "name": json.loads((source / "info.json").read_text(encoding="utf-8"))["name"],
        "version": json.loads((source / "info.json").read_text(encoding="utf-8"))["version"],
        "source_sha256": body_sha256,
    }
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(package_state, indent=2) + "\n", encoding="utf-8")
    return {
        "schema": "fin-factorio-package-v0.1",
        "source": str(source),
        "identity": package_name,
        "source_sha256": body_sha256,
        "artifact": str(output),
        "server_artifact": str(server_output),
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "bytes": output.stat().st_size,
        "identity_law": "changed body under unchanged identity is rejected",
    }


def main() -> None:
    receipt = build()
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()

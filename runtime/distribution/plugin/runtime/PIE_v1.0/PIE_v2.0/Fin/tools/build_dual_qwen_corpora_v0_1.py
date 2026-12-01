from __future__ import annotations

"""Compile disjoint PIE-system and Factorio-domain corpora for Fin's guards."""

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


FIN_ROOT = Path(__file__).resolve().parents[1]
V2_ROOT = FIN_ROOT.parent
PIE_ROOT = V2_ROOT.parent
DEFAULT_OUT = FIN_ROOT / "training" / "dual_qwen_v0_1"
TEXT_SUFFIXES = {".md", ".py", ".json", ".jsonl", ".lua", ".txt"}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


@dataclass(frozen=True)
class Source:
    role: str
    authority: str
    path: Path


def _files(root: Path, *, suffixes: set[str] = TEXT_SUFFIXES) -> Iterable[Path]:
    if not root.exists():
        return ()
    return (
        path for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in suffixes
        and "__pycache__" not in path.parts
    )


def system_sources() -> list[Source]:
    rows: list[Source] = []
    for path in _files(PIE_ROOT / "theorems", suffixes={".md", ".py"}):
        rows.append(Source("Q_sys", "PIE_THEOREM", path))
    for path in _files(PIE_ROOT / "operators", suffixes={".py"}):
        rows.append(Source("Q_sys", "PIE_OPERATOR_HISTORY", path))
    for path in _files(V2_ROOT / "architecture", suffixes={".md", ".json"}):
        rows.append(Source("Q_sys", "PIE_ARCHITECTURE", path))
    pipeline = PIE_ROOT / "LLM TRAINING PIPELINE"
    for child in ("kernel", "tasks", "contracts", "theory"):
        for path in _files(pipeline / child):
            rows.append(Source("Q_sys", "PIE_LEARNER_PIPELINE", path))
    for name in (
        "FIN_MULTI_FACETED_HOLONOMY_v0_1.md",
        "FIN_PRISON_ARRAY_FACTORIO_v0_1.md",
        "FIN_DUAL_QWEN_WORLD_ARRAY_BUILD_PLAN_v0_1.md",
    ):
        path = FIN_ROOT / "spec" / name
        if path.is_file():
            rows.append(Source("Q_sys", "FIN_SYSTEM_BINDING", path))
    return rows


def domain_sources() -> list[Source]:
    rows: list[Source] = []
    system_boundary_files = {
        "guard_array.py",
        "qwen_guard.py",
        "test_guard_array.py",
        "test_qwen_guard.py",
        "test_dual_qwen_corpus.py",
    }
    for name in (
        "FACTORIO_CARRIER_ARCHITECTURE_v0_1.md",
        "FIN_CURVATURE_METABOLISM_v0_1.md",
        "FIN_FACTORIO_CALIBRATION_v0_1.md",
        "FIN_FACTORIO_CAUSAL_PLAY_MODEL_v0_1.md",
        "FIN_FACTORIO_PLAYS_ITSELF_v0_1.md",
        "FIN_RESIDENT_DEVELOPMENT_RECOVERY_MODEL_v0_1.md",
        "FIN_STATIONARY_SELF_ACTION_v0_1.md",
        "fin_factorio_protocol_v0_1.schema.json",
    ):
        path = FIN_ROOT / "spec" / name
        if path.is_file():
            rows.append(Source("Q_dom", "FACTORIO_DOMAIN_SPEC", path))
    for root, authority in (
        (FIN_ROOT / "factorio_factory", "FACTORIO_ADAPTER_CODE"),
        (FIN_ROOT / "factorio_bridge", "FACTORIO_BRIDGE_CODE"),
        (FIN_ROOT / "factorio" / "mods", "FACTORIO_MOD_CODE"),
        (FIN_ROOT / "tests", "FACTORIO_EXECUTABLE_EXAMPLES"),
        (FIN_ROOT / "intake" / "factorio_play_v0_1", "FACTORIO_INTAKE"),
        (FIN_ROOT / "runs" / "factorio_pie_v1_domain_cycle_v0_1", "FACTORIO_INTAKE_RECEIPT"),
    ):
        for path in _files(root):
            if path.name in system_boundary_files:
                continue
            rows.append(Source("Q_dom", authority, path))
    for name in (
        "factorio-cortex-trajectories.jsonl",
        "factorio-cortex-online-trajectories.jsonl",
        "player-blueprint-demonstrations.json",
        "blueprint-ancestry.jsonl",
    ):
        path = FIN_ROOT / "runs" / "factorio_factory_v0_1" / name
        if path.is_file():
            rows.append(Source("Q_dom", "FACTORIO_WORLD_TRAJECTORY", path))
    return rows


def sampled_text(path: Path, max_source_bytes: int) -> tuple[str, str]:
    raw = path.read_bytes()
    if len(raw) <= max_source_bytes:
        return raw.decode("utf-8-sig", errors="replace"), "FULL"
    if path.suffix.lower() == ".jsonl":
        candidates = []
        for index, line in enumerate(raw.splitlines()):
            if not line.strip():
                continue
            candidates.append((sha256_bytes(line), index, line))
        selected = []
        used = 0
        for _, index, line in sorted(candidates):
            if used + len(line) + 1 > max_source_bytes:
                continue
            selected.append((index, line))
            used += len(line) + 1
        payload = b"\n".join(line for _, line in sorted(selected))
        return payload.decode("utf-8", errors="replace"), "HASH_STRATIFIED_JSONL"
    half = max_source_bytes // 2
    payload = raw[:half] + b"\n<RECOVERABLE_SOURCE_CUT>\n" + raw[-half:]
    return payload.decode("utf-8-sig", errors="replace"), "HEAD_TAIL"


def chunks(text: str, *, width: int, overlap: int) -> Iterable[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return
    cursor = 0
    while cursor < len(text):
        end = min(len(text), cursor + width)
        if end < len(text):
            boundary = text.rfind("\n", cursor + width // 2, end)
            if boundary > cursor:
                end = boundary
        yield text[cursor:end].strip()
        if end >= len(text):
            break
        cursor = max(cursor + 1, end - overlap)


def compile_role(
    role: str,
    sources: list[Source],
    output: Path,
    *,
    chunk_chars: int,
    overlap_chars: int,
    max_source_bytes: int,
) -> dict[str, Any]:
    records: dict[str, dict[str, Any]] = {}
    source_manifest = []
    for source in sources:
        if source.role != role:
            raise ValueError("source routed to the wrong guard")
        resolved = source.path.resolve(strict=True)
        text, sampling = sampled_text(resolved, max_source_bytes)
        source_hash = sha256_file(resolved)
        try:
            source_label = str(resolved.relative_to(PIE_ROOT)).replace("\\", "/")
        except ValueError:
            # Tests and deliberately supplied external corpora retain an exact
            # absolute source label instead of being falsely re-parented.
            source_label = str(resolved).replace("\\", "/")
        count_before = len(records)
        for index, body in enumerate(chunks(text, width=chunk_chars, overlap=overlap_chars)):
            content = (
                f"[GUARD={role}]\n[SOURCE_AUTHORITY={source.authority}]\n"
                f"[SOURCE={source_label}]\n{body}"
            )
            record_id = sha256_bytes(content.encode("utf-8"))
            records.setdefault(record_id, {
                "schema": "fin-dual-qwen-domain-chunk-v0.1",
                "record_id": record_id,
                "guard_role": role,
                "authority": source.authority,
                "source": source_label,
                "source_sha256": source_hash,
                "chunk_index": index,
                "text": content,
            })
        source_manifest.append({
            "path": source_label,
            "sha256": source_hash,
            "bytes": resolved.stat().st_size,
            "sampling": sampling,
            "records": len(records) - count_before,
        })
    train = []
    held = []
    for record_id in sorted(records):
        target = held if int(record_id, 16) % 20 == 0 else train
        target.append(records[record_id])
    role_dir = output / role
    role_dir.mkdir(parents=True, exist_ok=True)
    for name, values in (("train.jsonl", train), ("eval.jsonl", held)):
        path = role_dir / name
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for value in values:
                handle.write(canonical(value) + "\n")
    manifest = {
        "schema": "fin-dual-qwen-training-manifest-v0.1",
        "guard_role": role,
        "training_kind": "CAUSAL_DOMAIN_ADAPTATION_THEN_TYPED_FACE_SFT",
        "source_policy": "role-disjoint source paths; immutable shared runtime grammar is not evidence",
        "source_count": len(source_manifest),
        "sources": source_manifest,
        "records": {"train": len(train), "eval": len(held)},
        "train_sha256": sha256_file(role_dir / "train.jsonl"),
        "eval_sha256": sha256_file(role_dir / "eval.jsonl"),
        "base_model": "Qwen/Qwen3-0.6B",
        "adapter": "separate LoRA checkpoint",
        "world_authority": "none of these chunks supplies a Factorio world witness at inference",
    }
    manifest_path = role_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["manifest_sha256"] = sha256_file(manifest_path)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build disjoint Q_sys/Q_dom training corpora.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--chunk-chars", type=int, default=2400)
    parser.add_argument("--overlap-chars", type=int, default=192)
    parser.add_argument("--max-source-bytes", type=int, default=2_000_000)
    args = parser.parse_args()
    if args.overlap_chars < 0 or args.overlap_chars >= args.chunk_chars:
        parser.error("overlap must be nonnegative and smaller than chunk width")
    system = system_sources()
    domain = domain_sources()
    system_paths = {row.path.resolve() for row in system}
    domain_paths = {row.path.resolve() for row in domain}
    overlap = sorted(str(path) for path in system_paths.intersection(domain_paths))
    if overlap:
        raise RuntimeError(f"Q_sys/Q_dom source overlap: {overlap}")
    args.out.mkdir(parents=True, exist_ok=True)
    manifests = {
        "Q_sys": compile_role(
            "Q_sys", system, args.out,
            chunk_chars=args.chunk_chars,
            overlap_chars=args.overlap_chars,
            max_source_bytes=args.max_source_bytes,
        ),
        "Q_dom": compile_role(
            "Q_dom", domain, args.out,
            chunk_chars=args.chunk_chars,
            overlap_chars=args.overlap_chars,
            max_source_bytes=args.max_source_bytes,
        ),
    }
    sys_ids = {
        json.loads(line)["record_id"]
        for line in (args.out / "Q_sys" / "train.jsonl").read_text(encoding="utf-8").splitlines()
    }
    dom_ids = {
        json.loads(line)["record_id"]
        for line in (args.out / "Q_dom" / "train.jsonl").read_text(encoding="utf-8").splitlines()
    }
    receipt = {
        "schema": "fin-dual-qwen-corpus-build-v0.1",
        "status": "DISJOINT_CORPORA_COMPILED",
        "output": str(args.out.resolve()),
        "source_path_overlap": overlap,
        "train_record_overlap": sorted(sys_ids.intersection(dom_ids)),
        "manifests": manifests,
    }
    receipt_path = args.out / "build-receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": receipt["status"],
        "output": receipt["output"],
        "records": {role: value["records"] for role, value in manifests.items()},
        "source_path_overlap": overlap,
        "train_record_overlap": receipt["train_record_overlap"],
    }, indent=2))


if __name__ == "__main__":
    main()

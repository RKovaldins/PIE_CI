from __future__ import annotations

"""Incremental structural coordinates over the PIE derivation repository.

This is deliberately not a semantic embedding service.  An artifact receives
coordinates only from recoverable repository facts: exact content, structural
symbols, explicit references, witnessed ancestry, and carried structural
fields.  The existing repository Sort/Sort_2 receipt supplies the initial
artifact and ancestry surface.  Later filesystem changes update only the
changed artifacts and the interfaces reachable from them.

The atlas is an index over one evolving derivation, not a classifier over a bag
of documents.  Q_sys/Q_dom may read bounded neighborhoods from it; generated
faces cannot write coordinates or create evidence.
"""

import ast
import hashlib
import importlib.util
import json
import os
import re
import threading
import time
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from .runtime_contracts import resolve_path, source_current


ATLAS_SCHEMA = "pie-derivation-atlas-v0.1"
DELTA_SCHEMA = "pie-derivation-atlas-delta-v0.1"
NEIGHBORHOOD_SCHEMA = "pie-derivation-atlas-neighborhood-v0.1"
MAX_HASH_BYTES = 16 * 1024 * 1024
MAX_EXTRACT_BYTES = 512 * 1024
MAX_REFERENCE_TEXT = 192
MAX_COORDINATES = 192
MAX_REFERENCE_STRINGS = 128
MAX_MANIFEST_COORDINATES = 32
RELATIONAL_COORDINATE_KINDS = {
    "ancestor", "code-symbol", "equation-line", "equation-symbol",
    "exact-content", "residue", "structural-value", "transform-orbit",
    "same-operation", "operation-identity", "contract-condition",
    "forcing-parent", "composition-interface",
}
MAX_ANCESTRY_DEPTH = 32

# This is an intake boundary, not a filename-derived family classifier.  A
# file enters because it is under one of the declared executable surfaces or
# because one of those files explicitly references/imports it.
EXECUTABLE_SEED_ROOTS = (
    "core", "operators", "tools", "orchestrator", "runtime", "runtimes",
    "server", "servers", "monitor", "monitors", "registries", "contracts",
    "PIE_v2.0/Fin/pie_runtime", "PIE_v2.0/Fin/tools",
)
EXECUTABLE_SUFFIXES = {
    ".c", ".cc", ".cfg", ".cmd", ".cpp", ".h", ".hpp", ".ini", ".java",
    ".js", ".json", ".lua", ".md", ".ps1", ".py", ".rs", ".sh",
    ".toml", ".ts", ".xml", ".yaml", ".yml",
}
DECLARED_OUTPUT_ROOTS = {"runs"}

TEXT_SUFFIXES = {
    ".c", ".cc", ".cfg", ".cmd", ".cpp", ".csv", ".h", ".hpp",
    ".ini", ".java", ".js", ".json", ".jsonl", ".lua", ".md",
    ".ps1", ".py", ".rs", ".sh", ".toml", ".ts", ".txt", ".xml",
    ".yaml", ".yml",
}
STRUCTURAL_VALUE_KEYS = {
    "action_class", "ancestor", "ancestry", "closure", "constraint",
    "constraints", "family", "gauge", "invariant", "invariants", "operator",
    "owner", "parent", "parents", "primitive", "relation", "residue", "rho",
    "route", "schema", "seat", "source", "status", "tau", "transform",
    "verdict", "witness",
}
IGNORED_DIRECTORY_NAMES = {
    ".git", ".hg", ".mypy_cache", ".pytest_cache", ".svn", "__pycache__",
    "node_modules",
}
# Generated weights/corpora remain content-addressed lineage artifacts, but
# their payloads cannot manufacture derivation coordinates or witnessed edges.
METADATA_ONLY_DIRECTORY_NAMES = {"vendor", "models", "training"}
REFERENCE_PATTERN = re.compile(
    r"(?P<path>[A-Za-z0-9_ .()\-\\/]{1,180}\.(?:jsonl?|md|py|txt|lua|toml|ya?ml|csv|js|ts|cmd|ps1))",
    re.IGNORECASE,
)
IDENTIFIER_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,127}")
RHO_PATTERN = re.compile(r"(?:rho|ρ)[_:A-Za-z0-9.\-]{1,127}", re.IGNORECASE)
VERSION_PATTERN = re.compile(r"_v(?P<major>\d+)(?:_(?P<minor>\d+))?", re.IGNORECASE)


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
    ).encode("utf-8") + b"\n")
    temporary.replace(path)


def _normalize_path(value: str) -> str:
    normalized = value.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def _coordinate(kind: str, label: str) -> tuple[str, str]:
    normalized = " ".join(str(label).strip().split())[:512]
    identity = f"{kind}::{normalized}"
    return f"coord::{kind}::{_sha_bytes(identity.encode('utf-8'))[:24]}", normalized


def _bounded_read(path: Path, size: int) -> tuple[str | None, str]:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return None, "BINARY_METADATA_ONLY"
    if any(part.lower() in METADATA_ONLY_DIRECTORY_NAMES for part in path.parts):
        return None, "DECLARED_METADATA_ONLY"
    try:
        if size <= MAX_EXTRACT_BYTES:
            return path.read_text(encoding="utf-8-sig"), "TEXT_COMPLETE"
        with path.open("rb") as handle:
            head = handle.read(MAX_EXTRACT_BYTES // 2)
            handle.seek(max(0, size - MAX_EXTRACT_BYTES // 2))
            tail = handle.read(MAX_EXTRACT_BYTES // 2)
        return (head + b"\n...<bounded-middle>...\n" + tail).decode(
            "utf-8-sig", errors="replace"
        ), "TEXT_HEAD_TAIL"
    except OSError:
        return None, "UNREADABLE_CARRIED"


def _walk_json(value: Any, path: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], Any]]:
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = path + (str(key),)
            yield child_path, child
            yield from _walk_json(child, child_path)
    elif isinstance(value, list):
        for child in value[:4096]:
            yield from _walk_json(child, path + ("[]",))


def _python_symbols(text: str) -> set[str]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    symbols: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.Import):
            symbols.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            symbols.add(node.module)
        elif isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Name):
                symbols.add(target.id)
            elif isinstance(target, ast.Attribute):
                symbols.add(target.attr)
    return symbols


def _python_import_candidates(source: Path, text: str, pie_root: Path,
                              *, resolver: Callable[[Path], Path] | None = None) -> set[Path]:
    """Resolve only import statements that name files inside this PIE tree."""
    resolve_candidate = resolver or Path.resolve
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    candidates: set[Path] = set()
    for node in ast.walk(tree):
        modules: list[tuple[str, int]] = []
        if isinstance(node, ast.Import):
            modules.extend((alias.name, 0) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.append((node.module or "", int(node.level or 0)))
        else:
            continue
        for module, level in modules:
            parts = [part for part in module.split(".") if part]
            bases: list[Path] = []
            if level:
                base = source.parent
                for _ in range(max(0, level - 1)):
                    base = base.parent
                bases.append(base)
            else:
                bases.extend([source.parent, *source.parents])
            for base in bases:
                candidate = base.joinpath(*parts) if parts else base
                for resolved in (candidate.with_suffix(".py"), candidate / "__init__.py"):
                    try:
                        resolved = resolve_candidate(resolved)
                        resolved.relative_to(pie_root)
                    except (OSError, ValueError):
                        continue
                    if resolved.is_file():
                        candidates.add(resolved)
                        break
                else:
                    continue
                break
    return candidates


def _equation_lines(text: str) -> list[str]:
    rows: list[str] = []
    fenced = False
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        equation_like = any(marker in stripped for marker in (
            "=", "→", "->", "=>", "⟹", "::", "∈", "⊕", "Π", "ρ", "†",
        ))
        if stripped and len(stripped) <= 512 and (fenced or equation_like):
            rows.append(" ".join(stripped.split()))
        if len(rows) >= 512:
            break
    return rows


@dataclass(frozen=True)
class AtlasDelta:
    added: tuple[str, ...]
    modified: tuple[str, ...]
    deleted: tuple[str, ...]
    affected: tuple[str, ...]
    coordinate_changes: int
    generated_at: str

    @property
    def changed(self) -> bool:
        return bool(self.added or self.modified or self.deleted)


class PIEDerivationAtlas:
    """Content-addressed, incrementally updated PIE derivation atlas."""

    def __init__(
        self,
        *,
        pie_root: Path,
        atlas_root: Path,
        sort_receipt: Path | None = None,
        sort_2_runner: Callable[[Sequence[str]], Mapping[str, Any]] | None = None,
    ) -> None:
        self.pie_root = Path(pie_root).resolve(strict=True)
        self.atlas_root = Path(atlas_root).resolve()
        self.atlas_root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.atlas_root / "atlas-index.json"
        self.record_root = self.atlas_root / "artifacts"
        self.delta_path = self.atlas_root / "latest-delta.json"
        self.changed_intake_path = self.atlas_root / "sort-intake.jsonl"
        self.incremental_sort_path = self.atlas_root / "incremental-sort-latest.json"
        self.sort_receipt = Path(sort_receipt).resolve() if sort_receipt else (
            self.pie_root / "runs" / "pie_repository_sort_v0_4"
            / "pie_repository_sort_receipt_v0_4.json"
        )
        self._lock = threading.RLock()
        self._records: dict[str, dict[str, Any]] = {}
        self._manifest_records: dict[str, dict[str, Any]] = {}
        self._details_loaded = False
        self._needs_migration = False
        self._dirty_records: set[str] = set()
        self._deleted_records: set[str] = set()
        self._sort_hash: str | None = None
        self._sort_fingerprint: str | None = None
        self._last_delta: AtlasDelta | None = None
        self._state = "UNINITIALIZED"
        self._last_error: str | None = None
        self._cone_roles: dict[str, str] = {}
        self._sort_2_runner = sort_2_runner or self._native_sort_2
        self._sort_2_module: Any = None
        self._load()

    def _empty(self) -> dict[str, Any]:
        return {
            "schema": ATLAS_SCHEMA,
            "pie_root": str(self.pie_root),
            "sort_receipt": str(self.sort_receipt),
            "sort_receipt_sha256": None,
            "records": {},
            "stats": {
                "refreshes": 0,
                "added": 0,
                "modified": 0,
                "deleted": 0,
            },
        }

    def _load(self) -> None:
        if not self.index_path.is_file():
            return
        try:
            value = json.loads(self.index_path.read_text(encoding="utf-8"))
            if value.get("schema") != ATLAS_SCHEMA:
                raise ValueError("wrong atlas schema")
            if Path(str(value.get("pie_root"))).resolve() != self.pie_root:
                raise ValueError("atlas root mismatch")
            raw_records = {
                _normalize_path(path): dict(record)
                for path, record in (value.get("records") or {}).items()
            }
            # v0.1 briefly wrote every coordinate into one monolithic index.
            # Detect and migrate that representation into per-artifact shards.
            if any("coordinates" in row for row in raw_records.values()):
                self._records = raw_records
                self._details_loaded = True
                self._needs_migration = True
                self._dirty_records = set(raw_records)
                self._manifest_records = {
                    path: self._manifest_row(record) for path, record in raw_records.items()
                }
            else:
                self._manifest_records = raw_records
            self._sort_hash = value.get("sort_receipt_sha256")
            self._sort_fingerprint = value.get("sort_receipt_fingerprint")
            if (
                not self._sort_fingerprint
                and self._sort_hash
                and self.sort_receipt.is_file()
                and _sha_file(self.sort_receipt) == self._sort_hash
            ):
                self._sort_fingerprint = self._fingerprint(self.sort_receipt.stat())
            self._state = "READY" if raw_records else "EMPTY"
        except (OSError, ValueError, json.JSONDecodeError) as error:
            self._state = "INVALID_CARRIED"
            self._last_error = f"{type(error).__name__}: {error}"

    def _record_relative_path(self, path: str) -> Path:
        digest = _sha_bytes(path.encode("utf-8"))
        return Path("artifacts") / digest[:2] / f"{digest}.json"

    def _manifest_row(self, record: Mapping[str, Any]) -> dict[str, Any]:
        path = str(record.get("path") or "")
        return {
            "artifact_id": record.get("artifact_id"),
            "path": path,
            "size": record.get("size"),
            "mtime_ns": record.get("mtime_ns"),
            "fingerprint": record.get("fingerprint"),
            "content_sha256": record.get("content_sha256"),
            "hash_state": record.get("hash_state"),
            "payload_state": record.get("payload_state"),
            "intake_role": record.get("intake_role"),
            "sort_state": record.get("sort_state"),
            "coordinate_count": len(record.get("coordinates") or {}),
            "coordinate_sketch": self._coordinate_sketch(record),
            "contract_sketch_version": 1,
            "references_out": list(record.get("references_out") or []),
            "reference_kinds": dict(record.get("reference_kinds") or {}),
            "ancestry_parents": list(record.get("ancestry_parents") or []),
            "ancestry_children": list(record.get("ancestry_children") or []),
            "record_path": self._record_relative_path(path).as_posix(),
        }

    @staticmethod
    def _coordinate_sketch(record: Mapping[str, Any]) -> list[str]:
        path = str(record.get("path") or "").lower()
        labels = record.get("coordinate_labels") or {}
        selected: list[str] = []
        keys = list(record.get("coordinates") or {})
        keys.sort(key=lambda key: (labels.get(key) or {}).get("kind") not in {
            "operation-identity", "contract-condition", "forcing-parent", "composition-interface"})
        for coordinate_id in keys:
            kind = str((labels.get(coordinate_id) or {}).get("kind") or "")
            if kind not in RELATIONAL_COORDINATE_KINDS:
                continue
            if path.endswith(".py") and kind in {"equation-line", "equation-symbol"}:
                continue
            selected.append(coordinate_id)
            if len(selected) >= MAX_MANIFEST_COORDINATES:
                break
        return selected

    @staticmethod
    def _compact_record(record: dict[str, Any]) -> None:
        coordinates = Counter(record.get("coordinates") or {})
        kept = dict(coordinates.most_common(MAX_COORDINATES))
        labels = record.get("coordinate_labels") or {}
        record["coordinates"] = kept
        record["coordinate_labels"] = {
            coordinate_id: labels[coordinate_id]
            for coordinate_id in kept if coordinate_id in labels
        }
        record["reference_strings"] = list(record.get("reference_strings") or [])[
            :MAX_REFERENCE_STRINGS
        ]

    def _ensure_records(self) -> None:
        if self._details_loaded:
            return
        records: dict[str, dict[str, Any]] = {}
        for path, manifest in self._manifest_records.items():
            record_path = self.atlas_root / str(manifest.get("record_path") or "")
            if not record_path.is_file():
                continue
            record = json.loads(record_path.read_text(encoding="utf-8"))
            self._compact_record(record)
            records[path] = record
        self._records = records
        self._details_loaded = True

    def ensure_manifest_sketches(self) -> int:
        """Backfill bounded coordinate sketches without rewriting shards."""
        with self._lock:
            missing = [
                path for path, row in self._manifest_records.items()
                if "coordinate_sketch" not in row or (path.endswith(".json") and row.get("contract_sketch_version") != 1)
            ]
            if not missing:
                return 0
            for path in missing:
                self._manifest_records[path]["contract_sketch_version"] = 1
                record = self._load_record(path)
                if record is None:
                    self._manifest_records[path]["coordinate_sketch"] = []
                    continue
                self._manifest_records[path]["coordinate_sketch"] = self._coordinate_sketch(record)
                self._manifest_records[path]["coordinate_count"] = len(
                    record.get("coordinates") or {}
                )
            value = json.loads(self.index_path.read_text(encoding="utf-8"))
            value["generated_at"] = _iso()
            value["records"] = self._manifest_records
            _atomic_json(self.index_path, value)
            return len(missing)

    def _save(self, previous_stats: Mapping[str, Any] | None = None) -> None:
        previous_stats = dict(previous_stats or {})
        delta = self._last_delta
        stats = {
            "refreshes": int(previous_stats.get("refreshes") or 0) + 1,
            "added": int(previous_stats.get("added") or 0) + (len(delta.added) if delta else 0),
            "modified": int(previous_stats.get("modified") or 0) + (len(delta.modified) if delta else 0),
            "deleted": int(previous_stats.get("deleted") or 0) + (len(delta.deleted) if delta else 0),
        }
        for path in sorted(self._dirty_records):
            record = self._records.get(path)
            if record is None:
                continue
            self._compact_record(record)
            relative = self._record_relative_path(path)
            _atomic_json(self.atlas_root / relative, record)
        if self._needs_migration:
            self._manifest_records = {
                path: self._manifest_row(record) for path, record in self._records.items()
            }
        else:
            for path in self._dirty_records:
                record = self._records.get(path)
                if record is not None:
                    self._manifest_records[path] = self._manifest_row(record)
        for path in self._deleted_records:
            self._manifest_records.pop(path, None)
        _atomic_json(self.index_path, {
            "schema": ATLAS_SCHEMA,
            "generated_at": _iso(),
            "pie_root": str(self.pie_root),
            "sort_receipt": str(self.sort_receipt),
            "sort_receipt_sha256": self._sort_hash,
            "sort_receipt_fingerprint": self._sort_fingerprint,
            "storage": "COMPACT_MANIFEST_PLUS_PER_ARTIFACT_SHARDS",
            "records": self._manifest_records,
            "stats": stats,
        })
        self._dirty_records.clear()
        self._deleted_records.clear()
        self._needs_migration = False

    def _ignored(self, path: Path) -> bool:
        relative = path.relative_to(self.pie_root)
        lowered = tuple(part.lower() for part in relative.parts)
        if any(part in IGNORED_DIRECTORY_NAMES for part in lowered[:-1]):
            return True
        normalized = "/".join(lowered)
        own = _normalize_path(str(self.atlas_root.relative_to(self.pie_root))).lower() \
            if self.atlas_root.is_relative_to(self.pie_root) else ""
        if own and (normalized == own or normalized.startswith(own + "/")):
            return True
        return normalized.startswith("runs/pie_repository_sort_v")

    def _declared_targets(self, source: Path, text: str,
                          *, resolver: Callable[[Path], Path] | None = None) -> set[Path]:
        resolve_candidate = resolver or Path.resolve
        targets = _python_import_candidates(source, text, self.pie_root, resolver=resolve_candidate)
        for match in REFERENCE_PATTERN.finditer(text):
            raw = match.group("path").strip(" '`\"")
            value = Path(raw.replace("\\", "/"))
            candidates = [
                value if value.is_absolute() else self.pie_root / value,
                source.parent / value,
            ]
            for candidate in candidates:
                try:
                    candidate = resolve_candidate(candidate)
                    candidate.relative_to(self.pie_root)
                except (OSError, ValueError):
                    continue
                if candidate.is_file():
                    targets.add(candidate)
                    break
        return targets

    def _filesystem(self) -> dict[str, os.stat_result]:
        """Return the executable ancestry cone; never walk the repository root."""
        # Windows resolution is expensive and many files name the same imports
        # and references. Reuse it only in this scan; the next scan starts fresh.
        resolved_paths: dict[Path, Path] = {}

        def resolve_candidate(candidate: Path) -> Path:
            if candidate not in resolved_paths:
                resolved_paths[candidate] = candidate.resolve()
            return resolved_paths[candidate]

        rows: dict[str, os.stat_result] = {}
        roles: dict[str, str] = {}
        queue: deque[Path] = deque()
        for relative_root in EXECUTABLE_SEED_ROOTS:
            root = self.pie_root / relative_root
            if not root.is_dir():
                continue
            for directory, directory_names, file_names in os.walk(root, topdown=True):
                directory_names[:] = [
                    name for name in directory_names
                    if name.lower() not in IGNORED_DIRECTORY_NAMES
                ]
                for name in file_names:
                    path = Path(directory) / name
                    if path.suffix.lower() in EXECUTABLE_SUFFIXES:
                        queue.append(path)

        visited: set[Path] = set()
        while queue:
            path = queue.popleft()
            try:
                path = resolve_candidate(path)
                relative = path.relative_to(self.pie_root).as_posix()
                stat = path.stat()
            except (OSError, ValueError):
                continue
            if path in visited or self._ignored(path):
                continue
            visited.add(path)
            rows[relative] = stat
            first = relative.split("/", 1)[0].lower()
            role = "DECLARED_OUTPUT" if first in DECLARED_OUTPUT_ROOTS else "EXECUTABLE"
            roles[relative] = role
            if role != "EXECUTABLE":
                continue
            text, _ = _bounded_read(path, int(stat.st_size))
            if text is None:
                continue
            for target in self._declared_targets(path, text, resolver=resolve_candidate):
                queue.append(target)
        self._cone_roles = roles
        return rows

    def _sort_seed(self) -> tuple[dict[str, str], list[dict[str, Any]]]:
        hashes: dict[str, str] = {}
        ancestry: list[dict[str, Any]] = []
        if not self.sort_receipt.is_file():
            self._sort_hash = None
            return hashes, ancestry
        payload = self.sort_receipt.read_bytes()
        self._sort_hash = _sha_bytes(payload)
        sort_stat = self.sort_receipt.stat()
        self._sort_fingerprint = self._fingerprint(sort_stat)
        receipt = json.loads(payload.decode("utf-8"))

        for row in ((receipt.get("sort_2") or {}).get("same_operation_classes") or []):
            content_hash = str(row.get("sha256") or "")
            for path in row.get("paths") or []:
                if content_hash:
                    hashes[_normalize_path(str(path))] = content_hash
        for row in ((receipt.get("sort_2") or {}).get("real_distinctions") or []):
            for item in row.get("presentations") or []:
                if item.get("path") and item.get("sha256"):
                    hashes[_normalize_path(str(item["path"]))] = str(item["sha256"])
        for field in (
            "active_binding_artifacts", "theorem_evidence_artifacts",
            "misplaced_artifacts", "sort_residue",
        ):
            for row in receipt.get(field) or []:
                if row.get("path") and row.get("sha256"):
                    hashes[_normalize_path(str(row["path"]))] = str(row["sha256"])
        ancestry = list((receipt.get("sort_2") or {}).get("ancestry_edges") or [])
        return hashes, ancestry

    @staticmethod
    def _fingerprint(stat: os.stat_result) -> str:
        return f"{stat.st_size}:{stat.st_mtime_ns}"

    def _extract(
        self,
        path: Path,
        relative: str,
        stat: os.stat_result,
        seeded_hash: str | None,
    ) -> dict[str, Any]:
        size = int(stat.st_size)
        declared_metadata_only = any(
            part.lower() in METADATA_ONLY_DIRECTORY_NAMES for part in path.parts
        )
        if declared_metadata_only:
            content_hash = seeded_hash
            hash_state = (
                "DECLARED_METADATA_ONLY_USING_SORT_HASH"
                if seeded_hash else "DECLARED_METADATA_ONLY"
            )
        elif size <= MAX_HASH_BYTES:
            try:
                content_hash = _sha_file(path)
                hash_state = "HASHED_CURRENT"
            except OSError:
                content_hash = seeded_hash
                hash_state = (
                    "UNREADABLE_USING_SEATED_SORT_HASH"
                    if seeded_hash else "UNREADABLE_HASH_CARRIED"
                )
        else:
            content_hash = None
            hash_state = "LARGE_CONTENT_HASH_DEFERRED"
        coordinates: Counter[str] = Counter()
        labels: dict[str, dict[str, str]] = {}

        def add(kind: str, label: str, count: int = 1) -> None:
            coordinate_id, normalized = _coordinate(kind, label)
            coordinates[coordinate_id] += int(count)
            labels[coordinate_id] = {"kind": kind, "label": normalized}

        add("suffix", path.suffix.lower() or "<none>")
        if content_hash:
            add("exact-content", content_hash)
        text, payload_state = _bounded_read(path, size)
        reference_strings: set[str] = set()
        if text is not None:
            for match in REFERENCE_PATTERN.finditer(text):
                reference_strings.add(_normalize_path(match.group("path").strip(" '`\"")))
            parsed_json: Any = None
            if path.suffix.lower() in {".json", ".jsonl"}:
                try:
                    if path.suffix.lower() == ".json":
                        parsed_json = json.loads(text)
                    else:
                        parsed_json = [
                            json.loads(line) for line in text.splitlines()[:1024]
                            if line.strip() and not line.startswith("...<bounded-middle>")
                        ]
                except (ValueError, json.JSONDecodeError):
                    parsed_json = None
            if parsed_json is not None:
                if isinstance(parsed_json, dict) and parsed_json.get("schema") == "pie-runtime-contract-v0.1":
                    add("operation-identity", str(parsed_json.get("identity")))
                    for key in ("precondition", "transition", "consequence"):
                        add("contract-condition", json.dumps({key: parsed_json.get(key)}, sort_keys=True))
                    for row in parsed_json.get("parents") or []:
                        add("forcing-parent", str(row.get("path")))
                    for edge in (parsed_json.get("mechanism") or {}).get("interfaces") or []:
                        add("composition-interface", str(edge.get("from")) + "->" + str(edge.get("to")))
                for pointer, value in _walk_json(parsed_json):
                    if not pointer:
                        continue
                    key = pointer[-1]
                    add("json-key", key)
                    if isinstance(value, str):
                        if len(value) <= MAX_REFERENCE_TEXT:
                            reference_strings.add(_normalize_path(value))
                        if key.lower() in STRUCTURAL_VALUE_KEYS and len(value) <= 256:
                            add("structural-value", f"{key}={value}")
                        for rho in RHO_PATTERN.findall(value):
                            add("residue", rho)
                    elif key.lower() in STRUCTURAL_VALUE_KEYS and isinstance(value, (int, float, bool)):
                        add("structural-value", f"{key}={value}")
            if path.suffix.lower() == ".py":
                for imported in _python_import_candidates(path, text, self.pie_root):
                    reference_strings.add(imported.relative_to(self.pie_root).as_posix())
                for symbol in sorted(_python_symbols(text)):
                    add("code-symbol", symbol)
            if path.suffix.lower() != ".py":
                for row in _equation_lines(text):
                    add("equation-line", row)
                    for symbol in IDENTIFIER_PATTERN.findall(row):
                        add("equation-symbol", symbol)
                    for rho in RHO_PATTERN.findall(row):
                        add("residue", rho)

        most_common = coordinates.most_common(MAX_COORDINATES)
        kept = {coordinate_id: count for coordinate_id, count in most_common}
        kept_labels = {coordinate_id: labels[coordinate_id] for coordinate_id in kept}
        artifact_identity = content_hash or _sha_bytes(
            f"{relative}:{size}:{stat.st_mtime_ns}".encode("utf-8")
        )
        return {
            "artifact_id": f"artifact::{artifact_identity}",
            "path": relative,
            "size": size,
            "mtime_ns": int(stat.st_mtime_ns),
            "fingerprint": self._fingerprint(stat),
            "content_sha256": content_hash,
            "sort_seed_sha256": seeded_hash,
            "hash_state": hash_state,
            "payload_state": payload_state,
            "intake_role": self._cone_roles.get(relative, "EXECUTABLE"),
            "coordinates": kept,
            "coordinate_labels": kept_labels,
            "reference_strings": sorted(reference_strings)[:MAX_REFERENCE_STRINGS],
            "references_out": [],
            "reference_kinds": {
                imported.relative_to(self.pie_root).as_posix(): "EXECUTABLE_DEPENDENCY"
                for imported in _python_import_candidates(path, text or "", self.pie_root)
            } if path.suffix.lower() == ".py" else {},
            "ancestry_parents": [],
            "ancestry_children": [],
            "ancestor_distances": {},
            "sort_state": "SORTED_FROM_EXISTING_RECEIPT" if seeded_hash else "PENDING_INCREMENTAL_SORT",
        }

    @staticmethod
    def _resolve_references(records: Mapping[str, Mapping[str, Any]]) -> dict[str, list[str]]:
        paths_lower = {_normalize_path(path).lower(): path for path in records}
        basenames: dict[str, list[str]] = defaultdict(list)
        for path in records:
            basenames[Path(path).name.lower()].append(path)
        resolved: dict[str, list[str]] = {}
        for source, record in records.items():
            targets: set[str] = set()
            for raw in record.get("reference_strings") or []:
                candidate = _normalize_path(str(raw)).lower()
                if candidate in paths_lower:
                    targets.add(paths_lower[candidate])
                    continue
                basename = Path(candidate).name.lower()
                matches = basenames.get(basename) or []
                if len(matches) == 1:
                    targets.add(matches[0])
            targets.discard(source)
            resolved[source] = sorted(targets)
        return resolved

    @staticmethod
    def _resolve_reference_strings(
        values: Iterable[str],
        paths: Iterable[str],
    ) -> list[str]:
        present = sorted(set(paths))
        paths_lower = {_normalize_path(path).lower(): path for path in present}
        basenames: dict[str, list[str]] = defaultdict(list)
        for path in present:
            basenames[Path(path).name.lower()].append(path)
        targets: set[str] = set()
        for raw in values:
            candidate = _normalize_path(str(raw)).lower()
            if candidate in paths_lower:
                targets.add(paths_lower[candidate])
                continue
            matches = basenames.get(Path(candidate).name.lower()) or []
            if len(matches) == 1:
                targets.add(matches[0])
        return sorted(targets)

    def _load_record(self, path: str) -> dict[str, Any] | None:
        if path in self._records:
            return self._records[path]
        manifest = self._manifest_records.get(path)
        if not manifest:
            return None
        record_path = self.atlas_root / str(manifest.get("record_path") or "")
        if not record_path.is_file():
            return None
        record = json.loads(record_path.read_text(encoding="utf-8"))
        self._compact_record(record)
        self._records[path] = record
        return record

    def _native_sort_2(self, paths: Sequence[str]) -> Mapping[str, Any]:
        """Invoke the seated exact-content Sort_2 face on a bounded path set.

        The repository sort's filename placement and version-family ancestry
        are deliberately not imported.  Exact-content classes come from its
        existing Sort_2 implementation; ancestry comes from witnessed
        executable references in the atlas.
        """
        if self._sort_2_module is None:
            implementation = (
                self.pie_root / "tools" / "provenance"
                / "pie_repository_sort_lineage_v0_1"
                / "run_pie_repository_sort_v0_2.py"
            )
            if not implementation.is_file():
                return {
                    "status": "SORT_2_IMPLEMENTATION_UNAVAILABLE",
                    "sort_2": {"same_operation_classes": []},
                }
            spec = importlib.util.spec_from_file_location(
                "pie_atlas_incremental_sort_2_v0_2", implementation
            )
            if spec is None or spec.loader is None:
                raise RuntimeError(f"cannot load Sort_2 implementation from {implementation}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self._sort_2_module = module

        records: list[dict[str, Any]] = []
        for path in sorted(set(paths)):
            record = self._load_record(path)
            if record is None:
                continue
            records.append({
                "name": Path(path).name,
                "path": path,
                "size": record.get("size"),
                "sha256": record.get("content_sha256"),
                "hash_status": record.get("hash_state"),
                "placement": {"status": "EXECUTABLE_CONE"},
            })
        exact_classes, _path_name_distinctions = (
            self._sort_2_module.BASE.content_and_name_classes(records)
        )
        edges: list[dict[str, Any]] = []
        selected = {record["path"] for record in records}
        for source in sorted(selected):
            record = self._load_record(source) or {}
            for target in record.get("references_out") or ():
                if target not in selected:
                    continue
                edges.append({
                    "family": (record.get("reference_kinds") or {}).get(target, "explicit-executable-reference"),
                    "from_paths": [target],
                    "to_paths": [source],
                    "witness": "references_out",
                })
        return {
            "schema": "pie-atlas-incremental-sort-2-v0.1",
            "status": "SORT_2_APPLIED",
            "sort_2": {
                "same_operation_classes": exact_classes,
                "real_distinctions": [],
                "ancestry_edges": edges,
            },
            "rejected_scaffolding": [
                "filename-derived real distinctions",
                "version-name ancestry families",
            ],
        }

    def _apply_incremental_sort_2(self, paths: Sequence[str]) -> int:
        selected = sorted({path for path in paths if path in self._manifest_records or path in self._records})
        if not selected:
            return 0
        for path in selected:
            self._load_record(path)
        receipt = dict(self._sort_2_runner(selected))
        receipt["generated_at"] = _iso()
        receipt["input_paths"] = selected
        _atomic_json(self.incremental_sort_path, receipt)
        sort_face = receipt.get("sort_2") or {}
        parents, children, families = self._ancestry_maps(
            self._records,
            list(sort_face.get("ancestry_edges") or ()),
        )
        for path in selected:
            for parent in (self._load_record(path) or {}).get("constructor_parents") or []:
                parents.setdefault(path,set()).add(parent)
                children.setdefault(parent,set()).add(path)
                families[(parent,path)] = "RETURNED_CONSTRUCTION_PARENT"
        class_by_path: dict[str, str] = {}
        for row in sort_face.get("same_operation_classes") or ():
            identity = str(row.get("sha256") or "")
            if not identity:
                continue
            for path in row.get("paths") or ():
                class_by_path[_normalize_path(str(path))] = identity

        coordinate_changes = 0
        touched = set(selected)
        touched.update(path for path in parents if path in self._records)
        touched.update(path for path in children if path in self._records)
        for path in sorted(touched):
            record = self._load_record(path)
            if record is None:
                continue
            old_coordinates = dict(record.get("coordinates") or {})
            coordinates = Counter(old_coordinates)
            labels = dict(record.get("coordinate_labels") or {})
            for coordinate_id in list(coordinates):
                if (labels.get(coordinate_id) or {}).get("kind") in {
                    "ancestor", "transform-orbit", "same-operation", "version-family",
                }:
                    coordinates.pop(coordinate_id, None)
                    labels.pop(coordinate_id, None)
            record["ancestry_parents"] = sorted(parents.get(path, set()))
            record["ancestry_children"] = sorted(children.get(path, set()))
            distances = self._ancestor_distances(path, parents)
            record["ancestor_distances"] = dict(sorted(distances.items()))
            for ancestor, depth in distances.items():
                coordinate_id, label = _coordinate("ancestor", ancestor)
                coordinates[coordinate_id] = 1
                labels[coordinate_id] = {"kind": "ancestor", "label": label, "depth": depth}
            for parent in parents.get(path, set()):
                family = families.get((parent, path)) or "explicit-executable-reference"
                coordinate_id, label = _coordinate("transform-orbit", family)
                coordinates[coordinate_id] += 1
                labels[coordinate_id] = {"kind": "transform-orbit", "label": label}
            if path in class_by_path:
                coordinate_id, label = _coordinate("same-operation", class_by_path[path])
                coordinates[coordinate_id] += 1
                labels[coordinate_id] = {"kind": "same-operation", "label": label}
            record["coordinates"] = dict(coordinates.most_common(MAX_COORDINATES))
            record["coordinate_labels"] = {
                key: labels[key] for key in record["coordinates"] if key in labels
            }
            record["sort_state"] = "SORTED_INCREMENTALLY"
            self._dirty_records.add(path)
            if record["coordinates"] != old_coordinates:
                coordinate_changes += 1
        return coordinate_changes

    def _partial_refresh(
        self,
        *,
        filesystem: Mapping[str, os.stat_result],
        added: Sequence[str],
        modified: Sequence[str],
        deleted: Sequence[str],
        previous_stats: Mapping[str, Any],
        construction_parents: Mapping[str, Sequence[str]] | None = None,
    ) -> AtlasDelta:
        """Update only changed shards while the seated Sort receipt is stable."""
        present_paths = (
            set(self._manifest_records).union(added).difference(deleted)
        )
        previous_rows = {
            path: dict(self._manifest_records.get(path) or {})
            for path in set(added).union(modified).union(deleted)
        }
        inverse_references: dict[str, set[str]] = defaultdict(set)
        for source, row in self._manifest_records.items():
            for target in row.get("references_out") or []:
                inverse_references[str(target)].add(source)

        affected = set(added).union(modified).union(deleted)
        coordinate_changes = 0
        for path in added + modified:
            record = self._extract(
                self.pie_root / path,
                path,
                filesystem[path],
                None,
            )
            old = previous_rows.get(path) or {}
            record["references_out"] = [
                target for target in self._resolve_reference_strings(
                    record.get("reference_strings") or [], present_paths,
                ) if target != path
            ]
            bound_parents = list((construction_parents or {}).get(path) or [])
            if bound_parents:
                record["constructor_parents"] = bound_parents
                record["references_out"] = sorted(set(record["references_out"]).union(bound_parents))
                record.setdefault("reference_kinds", {}).update({parent:"RETURNED_CONSTRUCTION_PARENT" for parent in bound_parents})
            # Existing ancestry remains seated until Sort/Sort_2 refreshes it.
            # New artifacts enter as explicit pending residue rather than
            # acquiring a filename-derived parent.
            record["ancestry_parents"] = list(old.get("ancestry_parents") or [])
            record["ancestry_children"] = list(old.get("ancestry_children") or [])
            old_detail = self._load_record(path) if path in modified else None
            record["ancestor_distances"] = dict(
                (old_detail or {}).get("ancestor_distances") or {}
            )
            if old_detail and record["coordinates"] != old_detail.get("coordinates"):
                coordinate_changes += 1
            elif path in added:
                coordinate_changes += 1
            self._records[path] = record
            self._dirty_records.add(path)
            affected.update(old.get("references_out") or [])
            affected.update(old.get("ancestry_parents") or [])
            affected.update(old.get("ancestry_children") or [])
            affected.update(record.get("references_out") or [])
            affected.update(inverse_references.get(path) or [])

        for path in deleted:
            old = previous_rows.get(path) or {}
            affected.update(old.get("references_out") or [])
            affected.update(old.get("ancestry_parents") or [])
            affected.update(old.get("ancestry_children") or [])
            affected.update(inverse_references.get(path) or [])
            self._records.pop(path, None)
            self._deleted_records.add(path)

        generated_at = _iso()
        delta = AtlasDelta(
            added=tuple(added), modified=tuple(modified), deleted=tuple(deleted),
            affected=tuple(sorted(path for path in affected if path in present_paths)),
            coordinate_changes=coordinate_changes, generated_at=generated_at,
        )
        sort_changes = self._apply_incremental_sort_2(delta.affected)
        if sort_changes:
            delta = AtlasDelta(
                added=delta.added,
                modified=delta.modified,
                deleted=delta.deleted,
                affected=delta.affected,
                coordinate_changes=delta.coordinate_changes + sort_changes,
                generated_at=delta.generated_at,
            )
        self._last_delta = delta
        self._save(previous_stats)
        self._write_delta_and_intake(delta, previous_rows=previous_rows)
        self._state = "READY"
        self._last_error = None
        return delta

    def refresh_changed(self, changed_paths: Sequence[str | Path], *, construction_bindings: Sequence[Mapping[str, Any]] = ()) -> AtlasDelta:
        """Refresh only caller-returned artifacts and their cached interfaces."""
        with self._lock:
            previous_value = self._empty()
            if self.index_path.is_file():
                previous_value = json.loads(self.index_path.read_text(encoding="utf-8"))
            previous_manifest = self._manifest_records
            added: list[str] = []
            modified: list[str] = []
            deleted: list[str] = []
            filesystem: dict[str, os.stat_result] = {}
            referenced = {
                str(target)
                for row in previous_manifest.values()
                for target in (row.get("references_out") or ())
            }
            construction_parents: dict[str, list[str]] = {}
            for binding in construction_bindings:
                child = binding.get("child") or {}
                if not source_current(child,self.pie_root):
                    continue
                parents = binding.get("parents") or []
                if not parents or not all(source_current(parent,self.pie_root) for parent in parents):
                    continue
                try:
                    child_id = resolve_path(child["path"],self.pie_root).relative_to(self.pie_root).as_posix()
                    parent_ids = [resolve_path(parent["path"],self.pie_root).relative_to(self.pie_root).as_posix() for parent in parents]
                except ValueError:
                    continue
                if all(parent in previous_manifest or any(parent.startswith(seed+"/") for seed in EXECUTABLE_SEED_ROOTS) for parent in parent_ids):
                    construction_parents[child_id] = parent_ids
            for value in changed_paths:
                path = Path(value)
                if not path.is_absolute():
                    path = self.pie_root / path
                try:
                    path = path.resolve()
                    relative = path.relative_to(self.pie_root).as_posix()
                except (OSError, ValueError):
                    continue
                under_seed = any(
                    relative == root or relative.startswith(root + "/")
                    for root in EXECUTABLE_SEED_ROOTS
                )
                eligible = relative in previous_manifest or under_seed or relative in referenced or relative in construction_parents
                if not eligible:
                    continue
                if path.is_file():
                    filesystem[relative] = path.stat()
                    self._cone_roles[relative] = "EXECUTABLE"
                    if relative not in previous_manifest:
                        added.append(relative)
                    elif previous_manifest[relative].get("fingerprint") != self._fingerprint(filesystem[relative]):
                        modified.append(relative)
                elif relative in previous_manifest:
                    deleted.append(relative)
            if not (added or modified or deleted):
                delta = AtlasDelta((), (), (), (), 0, _iso())
                self._last_delta = delta
                self._state = "READY"
                return delta
            return self._partial_refresh(
                filesystem=filesystem,
                added=sorted(added),
                modified=sorted(modified),
                deleted=sorted(deleted),
                previous_stats=previous_value.get("stats") or {},
                construction_parents=construction_parents,
            )

    def _write_delta_and_intake(
        self,
        delta: AtlasDelta,
        *,
        previous_rows: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> None:
        delta_value = {
            "schema": DELTA_SCHEMA,
            "generated_at": delta.generated_at,
            "added": list(delta.added),
            "modified": list(delta.modified),
            "deleted": list(delta.deleted),
            "affected_interfaces": list(delta.affected),
            "coordinate_changes": delta.coordinate_changes,
            "sort_policy": (
                "only changed artifacts are queued; exact ancestry from the last seated "
                "Sort/Sort_2 receipt remains active until refreshed"
            ),
        }
        _atomic_json(self.delta_path, delta_value)
        if not delta.changed:
            return
        with self.changed_intake_path.open("a", encoding="utf-8") as handle:
            for path in delta.added + delta.modified:
                record = self._records[path]
                handle.write(json.dumps({
                    "schema": "pie-derivation-sort-intake-v0.1",
                    "observed_at": delta.generated_at,
                    "change": "ADDED" if path in delta.added else "MODIFIED",
                    "path": path,
                    "artifact_id": record["artifact_id"],
                    "content_sha256": record.get("content_sha256"),
                    "coordinates_sha256": _sha_bytes(_canonical(record.get("coordinates") or {})),
                    "current_sort_state": record.get("sort_state"),
                }, ensure_ascii=False, sort_keys=True) + "\n")
            for path in delta.deleted:
                prior = (previous_rows or {}).get(path) or {}
                handle.write(json.dumps({
                    "schema": "pie-derivation-sort-intake-v0.1",
                    "observed_at": delta.generated_at,
                    "change": "DELETED",
                    "path": path,
                    "artifact_id": prior.get("artifact_id"),
                }, ensure_ascii=False, sort_keys=True) + "\n")

    @staticmethod
    def _ancestry_maps(
        records: Mapping[str, Mapping[str, Any]],
        edges: Sequence[Mapping[str, Any]],
    ) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[tuple[str, str], str]]:
        parents: dict[str, set[str]] = defaultdict(set)
        children: dict[str, set[str]] = defaultdict(set)
        families: dict[tuple[str, str], str] = {}
        present = set(records)
        for edge in edges:
            family = str(edge.get("family") or "untyped")
            for left in edge.get("from_paths") or []:
                left = _normalize_path(str(left))
                if left not in present:
                    continue
                for right in edge.get("to_paths") or []:
                    right = _normalize_path(str(right))
                    if right not in present or right == left:
                        continue
                    parents[right].add(left)
                    children[left].add(right)
                    families[(left, right)] = family
        return parents, children, families

    @staticmethod
    def _ancestor_distances(path: str, parents: Mapping[str, set[str]]) -> dict[str, int]:
        distances: dict[str, int] = {}
        queue: deque[tuple[str, int]] = deque((parent, 1) for parent in parents.get(path, set()))
        while queue:
            node, depth = queue.popleft()
            if depth > MAX_ANCESTRY_DEPTH or depth >= distances.get(node, MAX_ANCESTRY_DEPTH + 1):
                continue
            distances[node] = depth
            queue.extend((parent, depth + 1) for parent in parents.get(node, set()))
        return distances

    def refresh(self) -> AtlasDelta:
        """Index current files and rewrite only changed/affected records."""
        with self._lock:
            self._state = "SCANNING"
            try:
                previous_value = self._empty()
                if self.index_path.is_file():
                    previous_value = json.loads(self.index_path.read_text(encoding="utf-8"))
                previous_manifest = (
                    self._manifest_records
                    if self._manifest_records
                    else {path: self._manifest_row(row) for path, row in self._records.items()}
                )
                filesystem = self._filesystem()
                added = sorted(set(filesystem) - set(previous_manifest))
                deleted = sorted(set(previous_manifest) - set(filesystem))
                modified = sorted(
                    path for path in set(filesystem).intersection(previous_manifest)
                    if previous_manifest[path].get("fingerprint") != self._fingerprint(filesystem[path])
                )
                # Extraction-policy migrations are evidence-boundary changes,
                # not filesystem changes.  Re-extract only records that would
                # now be metadata-only; this removes any previously parsed
                # generated-training references without reopening the repo.
                modified = sorted(set(modified).union(
                    path for path in set(filesystem).intersection(previous_manifest)
                    if any(
                        part.lower() in METADATA_ONLY_DIRECTORY_NAMES
                        for part in Path(path).parts[:-1]
                    )
                    and previous_manifest[path].get("payload_state")
                    != "DECLARED_METADATA_ONLY"
                ))
                current_sort_fingerprint = None
                if self.sort_receipt.is_file():
                    current_sort_fingerprint = self._fingerprint(self.sort_receipt.stat())
                if (
                    not added and not modified and not deleted
                    and current_sort_fingerprint == self._sort_fingerprint
                    and not self._needs_migration
                ):
                    self._last_delta = AtlasDelta(
                        added=(), modified=(), deleted=(), affected=(),
                        coordinate_changes=0, generated_at=_iso(),
                    )
                    self._write_delta_and_intake(self._last_delta)
                    self._state = "READY"
                    self._last_error = None
                    return self._last_delta

                sort_changed = current_sort_fingerprint != self._sort_fingerprint
                if (
                    not sort_changed
                    and not self._needs_migration
                ):
                    return self._partial_refresh(
                        filesystem=filesystem,
                        added=added,
                        modified=modified,
                        deleted=deleted,
                        previous_stats=previous_value.get("stats") or {},
                    )

                seeded_hashes, ancestry_edges = self._sort_seed()
                self._ensure_records()
                previous = {path: dict(row) for path, row in self._records.items()}

                records = {
                    path: dict(row) for path, row in previous.items() if path not in deleted
                }
                for relative in added + modified:
                    records[relative] = self._extract(
                        self.pie_root / relative,
                        relative,
                        filesystem[relative],
                        seeded_hashes.get(relative),
                    )
                # A refreshed Sort receipt can attach an exact existing hash to
                # unchanged records without reopening their payload.
                for relative, seeded_hash in seeded_hashes.items():
                    if relative in records:
                        records[relative]["sort_seed_sha256"] = seeded_hash
                        if records[relative].get("sort_state") == "PENDING_INCREMENTAL_SORT":
                            records[relative]["sort_state"] = "SORTED_FROM_EXISTING_RECEIPT"

                references = self._resolve_references(records)
                parents, children, families = self._ancestry_maps(records, ancestry_edges)
                inverse_references: dict[str, set[str]] = defaultdict(set)
                for source, targets in references.items():
                    for target in targets:
                        inverse_references[target].add(source)

                changed_set = set(added + modified + deleted)
                affected = set(changed_set)
                for path in changed_set:
                    old = previous.get(path) or {}
                    affected.update(old.get("references_out") or [])
                    affected.update(old.get("ancestry_parents") or [])
                    affected.update(old.get("ancestry_children") or [])
                    affected.update(references.get(path) or [])
                    affected.update(inverse_references.get(path) or [])
                    affected.update(parents.get(path) or [])
                    affected.update(children.get(path) or [])

                coordinate_changes = 0
                for path, record in records.items():
                    old_coordinates = dict(record.get("coordinates") or {})
                    coordinates = Counter(old_coordinates)
                    labels = dict(record.get("coordinate_labels") or {})
                    # Remove prior derived ancestry/orbit coordinates before
                    # rebuilding them from the present witnessed DAG.
                    for coordinate_id in list(coordinates):
                        kind = (labels.get(coordinate_id) or {}).get("kind")
                        if kind in {"ancestor", "transform-orbit"}:
                            coordinates.pop(coordinate_id, None)
                            labels.pop(coordinate_id, None)
                    distances = self._ancestor_distances(path, parents)
                    for ancestor, depth in distances.items():
                        coordinate_id, label = _coordinate("ancestor", ancestor)
                        coordinates[coordinate_id] = 1
                        labels[coordinate_id] = {
                            "kind": "ancestor", "label": label, "depth": depth,
                        }
                    for parent in parents.get(path, set()):
                        family = families.get((parent, path))
                        if family:
                            coordinate_id, label = _coordinate("transform-orbit", family)
                            coordinates[coordinate_id] += 1
                            labels[coordinate_id] = {"kind": "transform-orbit", "label": label}
                    record["coordinates"] = dict(coordinates.most_common(MAX_COORDINATES))
                    record["coordinate_labels"] = {
                        key: labels[key] for key in record["coordinates"] if key in labels
                    }
                    record["references_out"] = references.get(path, [])
                    record["ancestry_parents"] = sorted(parents.get(path, set()))
                    record["ancestry_children"] = sorted(children.get(path, set()))
                    record["ancestor_distances"] = dict(sorted(distances.items()))
                    if record["coordinates"] != old_coordinates:
                        coordinate_changes += 1
                        affected.add(path)

                generated_at = _iso()
                self._records = records
                self._last_delta = AtlasDelta(
                    added=tuple(added), modified=tuple(modified), deleted=tuple(deleted),
                    affected=tuple(sorted(path for path in affected if path in records)),
                    coordinate_changes=coordinate_changes, generated_at=generated_at,
                )
                self._dirty_records.update(self._last_delta.affected)
                self._dirty_records.update(added)
                self._dirty_records.update(modified)
                if self._needs_migration:
                    self._dirty_records.update(records)
                self._save(previous_value.get("stats") or {})
                self._write_delta_and_intake(
                    self._last_delta,
                    previous_rows=previous,
                )
                self._state = "READY"
                self._last_error = None
                return self._last_delta
            except Exception as error:
                self._state = "ERROR_CARRIED"
                self._last_error = f"{type(error).__name__}: {error}"
                raise

    def _inverse(self) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
        references_in: dict[str, set[str]] = defaultdict(set)
        ancestry_children: dict[str, set[str]] = defaultdict(set)
        source = self._records if self._details_loaded else self._manifest_records
        for path, record in source.items():
            for target in record.get("references_out") or []:
                references_in[target].add(path)
            for parent in record.get("ancestry_parents") or []:
                ancestry_children[parent].add(path)
        return references_in, ancestry_children

    def neighborhood(
        self,
        seed_paths: Iterable[str | Path],
        *,
        max_artifacts: int = 24,
        max_coordinates: int = 96,
        max_ancestry_per_artifact: int = 8,
        max_references_per_artifact: int = 8,
        max_residue_per_artifact: int = 12,
        max_common_pairs: int = 10,
        max_common_descendants: int = 8,
        executable_only: bool = False,
        include_coordinate_overlap: bool = True,
    ) -> dict[str, Any]:
        """Return a bounded multi-faceted neighborhood; never a transcript dump."""
        with self._lock:
            self.ensure_manifest_sketches()
            graph_records = self._manifest_records
            normalized_seeds: list[str] = []
            for value in seed_paths:
                path = Path(value)
                if path.is_absolute():
                    try:
                        candidate = path.resolve().relative_to(self.pie_root).as_posix()
                    except (OSError, ValueError):
                        continue
                else:
                    candidate = _normalize_path(str(value))
                if (
                    candidate in graph_records
                    and (not executable_only or graph_records[candidate].get("intake_role") == "EXECUTABLE")
                    and candidate not in normalized_seeds
                ):
                    normalized_seeds.append(candidate)
            references_in, ancestry_children = self._inverse()
            selected: list[str] = []
            reasons: dict[str, set[str]] = defaultdict(set)
            queue: deque[tuple[str, str]] = deque(
                (path, "seed") for path in normalized_seeds
            )
            while queue and len(selected) < max_artifacts:
                path, reason = queue.popleft()
                if path not in graph_records:
                    continue
                reasons[path].add(reason)
                if path in selected:
                    continue
                selected.append(path)
                record = graph_records[path]
                neighbors = [
                    *((p, "ancestor-parent") for p in record.get("ancestry_parents") or []),
                    *((p, "ancestry-child") for p in ancestry_children.get(path, set())),
                    *((p, "explicit-reference") for p in record.get("references_out") or []),
                    *((p, "referenced-by") for p in references_in.get(path, set())),
                ]
                reason_order = {
                    "ancestor-parent": 0,
                    "ancestry-child": 1,
                    "explicit-reference": 2,
                    "referenced-by": 3,
                }
                for neighbor, edge_reason in sorted(
                    neighbors,
                    key=lambda row: (
                        reason_order[row[1]],
                        graph_records.get(row[0], {}).get("sort_state") == "PENDING_INCREMENTAL_SORT",
                        row[0],
                    ),
                ):
                    if (
                        neighbor in graph_records
                        and (not executable_only or graph_records[neighbor].get("intake_role") == "EXECUTABLE")
                    ):
                        reasons[neighbor].add(edge_reason)
                        queue.append((neighbor, edge_reason))

            # Structural overlap is a separate face, not collapsed into the
            # graph traversal score.  Use only witnessed coordinate IDs.
            seed_coordinates = set()
            for path in normalized_seeds:
                seed_coordinates.update(graph_records[path].get("coordinate_sketch") or [])
            if include_coordinate_overlap:
                overlaps: list[tuple[int, str]] = []
                for path, record in graph_records.items():
                    if path in selected:
                        continue
                    if executable_only and record.get("intake_role") != "EXECUTABLE":
                        continue
                    overlap = len(seed_coordinates.intersection(record.get("coordinate_sketch") or []))
                    if overlap:
                        overlaps.append((overlap, path))
                for overlap, path in sorted(overlaps, key=lambda row: (-row[0], row[1])):
                    if len(selected) >= max_artifacts:
                        break
                    selected.append(path)
                    reasons[path].add(f"structural-coordinate-overlap::{overlap}")

            common_descendants: dict[str, list[str]] = {}
            for left_index, left in enumerate(normalized_seeds):
                left_desc = set(ancestry_children.get(left, set())) | references_in.get(left, set())
                for right in normalized_seeds[left_index + 1:]:
                    right_desc = set(ancestry_children.get(right, set())) | references_in.get(right, set())
                    common = sorted(left_desc.intersection(right_desc))
                    if common:
                        if len(common_descendants) >= max_common_pairs:
                            break
                        common_descendants[f"{left} × {right}"] = common[
                            :max_common_descendants
                        ]
                if len(common_descendants) >= max_common_pairs:
                    break

            coordinate_counts: Counter[str] = Counter()
            coordinate_labels: dict[str, Mapping[str, Any]] = {}
            artifacts = []
            for path in selected:
                record = self._load_record(path) or graph_records[path]
                for coordinate_id, count in (record.get("coordinates") or {}).items():
                    label = (record.get("coordinate_labels") or {}).get(coordinate_id)
                    kind = str((label or {}).get("kind") or "")
                    if kind not in RELATIONAL_COORDINATE_KINDS:
                        continue
                    if path.lower().endswith(".py") and kind in {"equation-line", "equation-symbol"}:
                        continue
                    coordinate_counts[coordinate_id] += int(count)
                    if label:
                        coordinate_labels[coordinate_id] = label
                artifacts.append({
                    "path": path,
                    "artifact_id": record.get("artifact_id"),
                    "content_sha256": record.get("content_sha256"),
                    "sort_state": record.get("sort_state"),
                    "intake_role": record.get("intake_role"),
                    "reasons": sorted(reasons[path]),
                    "ancestry_parents": list(record.get("ancestry_parents") or [
                    ])[:max_ancestry_per_artifact],
                    "references_out": list(record.get("references_out") or [
                    ])[:max_references_per_artifact],
                    "residue_coordinates": [
                        value.get("label")
                        for coordinate_id, value in (record.get("coordinate_labels") or {}).items()
                        if value.get("kind") == "residue" and coordinate_id in (record.get("coordinates") or {})
                    ][:max_residue_per_artifact],
                })
            coordinates = [
                {
                    "coordinate_id": coordinate_id,
                    "count": count,
                    **dict(coordinate_labels.get(coordinate_id) or {}),
                }
                for coordinate_id, count in coordinate_counts.most_common(max_coordinates)
            ]
            return {
                "schema": NEIGHBORHOOD_SCHEMA,
                "atlas_state": self._state,
                "seed_paths": normalized_seeds,
                "artifacts": artifacts,
                "coordinates": coordinates,
                "common_descendants": common_descendants,
                "comparison_law": (
                    "coordinates are witnessed structural incidence; missing common chart is "
                    "non-comparability, not low semantic similarity"
                ),
            }

    def continuation_payload(
        self,
        source_path: str | Path,
        *,
        max_coordinates: int = 8,
        max_visible_relations: int = 4,
    ) -> dict[str, Any]:
        """Render one atlas artifact in the exact chart used for Qwen SFT.

        The question-to-tool router chooses the source artifact.  The model is
        then asked only for a continuation from that bounded structural face;
        it never receives the repository transcript or the complete atlas.
        """
        with self._lock:
            self.ensure_manifest_sketches()
            path = Path(source_path)
            if path.is_absolute():
                normalized = path.resolve().relative_to(self.pie_root).as_posix()
            else:
                normalized = _normalize_path(str(source_path))
            record = self._load_record(normalized)
            if record is None:
                raise KeyError(f"artifact is absent from derivation atlas: {normalized}")
            labels = record.get("coordinate_labels") or {}
            counts = record.get("coordinates") or {}
            coordinates = [
                {
                    "coordinate_id": coordinate_id.rsplit("::", 1)[-1],
                    "count": counts.get(coordinate_id),
                    "kind": label.get("kind"),
                    "label": str(label.get("label") or "")[:96],
                }
                for coordinate_id, label in sorted(labels.items())
                if coordinate_id in counts
                and str(label.get("kind") or "") in RELATIONAL_COORDINATE_KINDS
                and not (
                    normalized.lower().endswith(".py")
                    and str(label.get("kind") or "") in {"equation-line", "equation-symbol"}
                )
            ][:max_coordinates]
            return {
                "schema": "pie-derivation-continuation-cell-v0.1",
                "current_artifact": {
                    "source_ref": "CURRENT_ARTIFACT",
                    "path": normalized,
                    "coordinates": coordinates,
                    "ancestry_parents": list(record.get("ancestry_parents") or [])[:4],
                    "references_out_except_target": list(
                        record.get("references_out") or []
                    )[:max_visible_relations],
                },
                "comparison_law": (
                    "recover the next witnessed derivation interface from structural "
                    "coordinates; do not invent semantic evidence"
                ),
                "reference_contract": (
                    "emit CURRENT_ARTIFACT plus target_path; the deterministic atlas "
                    "resolves content hashes after decoding"
                ),
                "target_hidden_from_request": True,
            }

    def resolve_continuation(
        self,
        *,
        source_path: str | Path,
        target_path: str | Path,
        relation: str,
    ) -> dict[str, Any]:
        """Resolve a generated edge against exact atlas identities and edges."""
        with self._lock:
            self.ensure_manifest_sketches()

            def normalize(value: str | Path) -> str:
                path = Path(value)
                if path.is_absolute():
                    return path.resolve().relative_to(self.pie_root).as_posix()
                return _normalize_path(str(value))

            source = normalize(source_path)
            target = normalize(target_path)
            source_record = self._load_record(source)
            target_record = self._load_record(target)
            if source_record is None:
                return {
                    "status": "SOURCE_ABSENT_FROM_ATLAS",
                    "source_path": source,
                    "target_path": target,
                    "relation": relation,
                    "witnessed": False,
                }
            if target_record is None:
                return {
                    "status": "TARGET_ABSENT_FROM_ATLAS",
                    "source_path": source,
                    "target_path": target,
                    "relation": relation,
                    "witnessed": False,
                }
            relation = str(relation or "").upper()
            if relation == "EXPLICIT_REFERENCE":
                witnessed = target in (source_record.get("references_out") or ())
            elif relation == "ANCESTRY_CHILD":
                witnessed = source in (target_record.get("ancestry_parents") or ())
            else:
                witnessed = False
            return {
                "status": (
                    "WITNESSED_DERIVATION_EDGE"
                    if witnessed else "TARGET_EXISTS_RELATION_UNWITNESSED"
                ),
                "source_path": source,
                "target_path": target,
                "target_artifact_id": target_record.get("artifact_id"),
                "target_content_sha256": target_record.get("content_sha256"),
                "relation": relation,
                "witnessed": witnessed,
            }

    def contract_candidates(self, seed_paths, *, goal, limit=24):
        """Locate by witnessed ancestry/condition coordinates; never select by score."""
        from .runtime_contracts import CONTRACT_SCHEMA
        neighborhood = self.neighborhood(seed_paths, max_artifacts=limit)
        located = []
        condition, _ = _coordinate("contract-condition", json.dumps({"consequence": goal}, sort_keys=True))
        with self._lock:
            self.ensure_manifest_sketches()
            for path, record in self._manifest_records.items():
                if condition in (record.get("coordinate_sketch") or []):
                    located.append(path)
                if len(located) >= limit: break
        located += [row["path"] for row in neighborhood["artifacts"] if row["path"] not in located]
        packets = []
        for raw in located[:limit]:
            path = self.pie_root / raw
            if path.suffix != ".json" or not path.is_file() or path.stat().st_size > 256 * 1024: continue
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError): continue
            if isinstance(value, dict) and value.get("schema") == CONTRACT_SCHEMA:
                packets.append(value)
        neighborhood = dict(neighborhood, contract_candidate_paths=located[:limit])
        return {"packets": packets, "neighborhood": neighborhood,
                "authority": "CANDIDATE_LOCATION_ONLY_REQUIRES_FORCING_CHECK"}

    def status(self) -> dict[str, Any]:
        if not self._lock.acquire(blocking=False):
            return {"schema":ATLAS_SCHEMA,"state":"REFRESH_IN_PROGRESS",
                    "artifact_count":len(self._manifest_records),"coordinate_count":None,
                    "coordinate_count_state":"BUSY_NOT_READ","index_path":str(self.index_path),
                    "last_error":self._last_error}
        try:
            coordinate_count = (
                len({
                    coordinate_id
                    for record in self._records.values()
                    for coordinate_id in (record.get("coordinates") or {})
                })
                if self._details_loaded else None
            )
            pending = sum(
                1 for record in (
                    self._records.values() if self._details_loaded
                    else self._manifest_records.values()
                )
                if record.get("sort_state") == "PENDING_INCREMENTAL_SORT"
            )
            return {
                "schema": ATLAS_SCHEMA,
                "state": self._state,
                "artifact_count": len(
                    self._records if self._details_loaded else self._manifest_records
                ),
                "coordinate_count": coordinate_count,
                "coordinate_count_state": (
                    "LOADED_EXACT" if coordinate_count is not None else "LAZY_NOT_LOADED"
                ),
                "pending_incremental_sort": pending,
                "sort_receipt_sha256": self._sort_hash,
                "index_path": str(self.index_path),
                "sort_intake_path": str(self.changed_intake_path),
                "incremental_sort_path": str(self.incremental_sort_path),
                "last_delta": (
                    {
                        "added": len(self._last_delta.added),
                        "modified": len(self._last_delta.modified),
                        "deleted": len(self._last_delta.deleted),
                        "affected": len(self._last_delta.affected),
                        "coordinate_changes": self._last_delta.coordinate_changes,
                        "generated_at": self._last_delta.generated_at,
                    }
                    if self._last_delta else None
                ),
                "last_error": self._last_error,
            }
        finally:
            self._lock.release()


class DerivationAtlasMonitor:
    """Daemon monitor that incrementally refreshes the atlas beside PIE."""

    def __init__(
        self,
        atlas: PIEDerivationAtlas,
        *,
        interval_seconds: float = 60.0,
        initial_delay_seconds: float = 0.0,
        on_delta: Callable[[AtlasDelta], None] | None = None,
    ) -> None:
        self.atlas = atlas
        self.interval_seconds = max(5.0, float(interval_seconds))
        self.initial_delay_seconds = max(0.0, float(initial_delay_seconds))
        self.on_delta = on_delta
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="pie-derivation-atlas-monitor",
            daemon=True,
        )
        self._thread.start()

    def _run(self) -> None:
        if self._stop.wait(self.initial_delay_seconds):
            return
        while not self._stop.is_set():
            try:
                delta = self.atlas.refresh()
                if delta.changed and self.on_delta:
                    self.on_delta(delta)
            except Exception:
                # The atlas exposes ERROR_CARRIED and the exact exception via
                # status.  A monitor failure never kills the resident Qwens.
                pass
            self._stop.wait(self.interval_seconds)

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)

    def status(self) -> dict[str, Any]:
        return {
            "running": bool(self._thread and self._thread.is_alive()),
            "interval_seconds": self.interval_seconds,
            "initial_delay_seconds": self.initial_delay_seconds,
        }

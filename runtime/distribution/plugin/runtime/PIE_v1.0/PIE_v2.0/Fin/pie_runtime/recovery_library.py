"""Source-bound recovery knowledge; deliberately separate from executable contracts."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import threading
import uuid

from .runtime_contracts import content_digest, file_digest, source_current

RUNTIME_ROOT = Path(__file__).resolve().parents[3]
LIBRARY = "PIE_v2.0/Fin/spec/recovery_library_v0_1.json"
SCOPE = "RECOVERY_KNOWLEDGE_NOT_APPLICABILITY_EXECUTION_OR_CERTIFICATION"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _atomic(path, data):
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temp.open("xb") as stream:
            stream.write(data)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


class RecoveryLibrary:
    """Cache family for derivation records, not a backdoor into contract admission."""

    def __init__(self, cache_root, *, source_root=RUNTIME_ROOT, manifest=None):
        self.root = Path(cache_root).resolve()
        self.source_root = Path(source_root).resolve()
        self.manifest = Path(manifest) if manifest else self.source_root / LIBRARY
        self._lock = threading.RLock()

    def _load(self):
        if not self.manifest.is_file():
            return None, [{"role": "construction_obligation", "required_relation": "SEAT_RECOVERY_LIBRARY_MANIFEST"}]
        library = json.loads(self.manifest.read_text(encoding="utf-8"))
        if library.get("schema") != "pie-recovery-library-v0.1":
            raise ValueError("unsupported recovery library schema")
        stale = [row["path"] for row in library["parents"] if not source_current(row, self.source_root)]
        if stale:
            return library, [{"role": "construction_obligation", "required_relation": "RECOVER_OR_RECOMPILE_LIBRARY_BINDINGS", "sources": stale}]
        ids = [entry["id"] for entry in library["entries"]]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate recovery knowledge identity")
        return library, []

    def status(self):
        library, residue = self._load()
        return {"family": "RECOVERY_DERIVATION_LIBRARY", "scope": SCOPE,
                "state": "READY" if library is not None and not residue else "NEEDS_BINDINGS",
                "entries": len(library["entries"]) if library else 0,
                "manifest": str(self.manifest), "residue": residue}

    def lookup(self, *, entry_ids=None, kind="all", details=False):
        with self._lock:
            library, residue = self._load()
            if library is None or residue:
                return {"verdict": "NEEDS_BINDINGS", "entries": [], "residue": residue,
                        "certificate_scope": SCOPE, "execution_authorized": False}
            ids = set(entry_ids or [])
            unknown = ids - {entry["id"] for entry in library["entries"]}
            if unknown:
                return {"verdict": "NEEDS_BINDINGS", "entries": [], "residue": [{"role": "construction_obligation", "required_relation": "BIND_KNOWN_LIBRARY_ENTRY", "unknown_ids": sorted(unknown)}], "certificate_scope": SCOPE, "execution_authorized": False}
            if kind not in ("all", "path", "adapter_contract"):
                raise ValueError("unknown recovery knowledge kind")
            selected = [row for row in library["entries"] if (not ids or row["id"] in ids) and (kind == "all" or row["kind"] == kind)]
            self.root.mkdir(parents=True, exist_ok=True)
            hits = writes = 0
            result = []
            for entry in selected:
                record = {"schema": "pie-recovery-knowledge-certificate-v0.1", "entry": entry,
                          "library_sha256": file_digest(self.manifest), "parents": library["parents"],
                          "certificate_scope": SCOPE, "execution_authorized": False}
                data = _canonical(record)
                identity = hashlib.sha256(data).hexdigest()
                decoded, hexadecimal = self.root / (identity + ".dec.json"), self.root / (identity + ".hex")
                valid = False
                if decoded.is_file() and hexadecimal.is_file():
                    try:
                        valid = decoded.read_bytes() == data == bytes.fromhex(hexadecimal.read_text(encoding="ascii"))
                    except (OSError, ValueError):
                        pass
                if valid:
                    hits += 1
                else:
                    _atomic(decoded, data)
                    _atomic(hexadecimal, data.hex().encode("ascii"))
                    writes += 1
                item = copy.deepcopy(entry) if details else {key: copy.deepcopy(entry[key]) for key in ("id", "kind", "relation", "scope", "operational_role")}
                item["recovery_certificate"] = {"path": str(decoded), "sha256": identity}
                item["realization_references"] = self._realizations(entry)
                result.append(item)
            return {"verdict": "RECOVERED_KNOWLEDGE", "entries": result,
                    "cache": {"hits": hits, "writes": writes}, "residue": [],
                    "manifest_source": {"path": str(self.manifest), "sha256": file_digest(self.manifest)},
                    "certificate_scope": SCOPE, "execution_authorized": False,
                    "next_relation": "knowledge + current domain bindings -> candidate construction/check -> actual return -> executable contract cache"}

    def _realizations(self, entry):
        path = self.source_root / "PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
        if not path.is_file():
            return []
        catalogue = json.loads(path.read_text(encoding="utf-8"))
        requested = set(entry.get("operation_ids") or [])
        return [{"identity": row["identity"], "source": {"path": str(path), "sha256": file_digest(path), "pointer": "/operations/"+str(index)},
                 "role": "DECLARATION_REFERENCE_NOT_APPLICABILITY_OR_EXECUTION"}
                for index,row in enumerate(catalogue["operations"]) if row["identity"] in requested]


def recover_library(payload, *, root, runtime_python=None):
    """Recover typed path/adapter knowledge without admitting executable capabilities."""
    data = Path(os.environ.get("PLUGIN_DATA") or root / "PIE_v2.0/runs/recovery_library_v0_1")
    library = RecoveryLibrary(data / "backend/lemma-cache/recovery")
    result = library.lookup(entry_ids=payload.get("entry_ids"), kind=payload.get("kind") or "all", details=bool(payload.get("details")))
    return dict(result, port="RecoveryKnowledge", recovered=result["verdict"] == "RECOVERED_KNOWLEDGE")

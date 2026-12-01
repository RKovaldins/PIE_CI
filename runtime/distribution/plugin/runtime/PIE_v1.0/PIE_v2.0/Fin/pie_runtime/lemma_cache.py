from __future__ import annotations

"""Proof-erased cache for certified PIE development-tool routes.

The cache does not treat a PRECOL11 archive, a generated guard face, or a
successful tool route as a theorem about Factorio.  It stores one narrower
lemma: for a stable obstruction/demand signature, the seated PIE tool route was
successfully actuated under the recorded authority-file hashes.

Each lemma has two exact representations:

* ``*.dec.json`` -- canonical decoded certificate bytes;
* ``*.hex``      -- hexadecimal encoding of those same bytes.

Lookup verifies both representations and every dependency hash.  It never
opens the originating transaction or the large append-only receipt ledgers.
"""

import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .runtime_contracts import CONTRACT_SCHEMA, CONTRACT_SCOPE, contract_residue, resolve_path, source_current


CACHE_SCHEMA = "pie-development-lemma-cache-v0.1"
LEMMA_SCHEMA = "pie-development-tool-route-lemma-v0.1"
MAX_CERTIFICATE_BYTES = 256 * 1024


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)


def obstruction_signature(scope: str, route: Mapping[str, Any]) -> dict[str, Any]:
    """Return the question-independent class PIE derived for this demand."""
    failure = route.get("failure") or {}
    translation = route.get("translation") or {}
    tool_route = route.get("tool_route") or {}
    indicators = translation.get("residue") or {}
    return {
        "schema": "pie-development-obstruction-signature-v0.1",
        "scope": str(scope),
        "primary_obstruction": failure.get("primary_obstruction"),
        "next_action_class": failure.get("next_action_class"),
        "routed_surface": tool_route.get("routed_surface"),
        "primitive": tool_route.get("primitive"),
        "deepest_stage": translation.get("deepest_stage"),
        "requested_fields": [
            {
                "field_id": row.get("field_id"),
                "state": row.get("state"),
                "diagnostic": row.get("diagnostic"),
            }
            for row in (translation.get("requested_fields") or ())
        ],
        "active_residue": sorted(
            str(key) for key, value in indicators.items() if bool(value)
        ),
    }


def signature_id(signature: Mapping[str, Any]) -> str:
    return "lemma-key::" + sha256_bytes(canonical_bytes(signature))


def dependency_rows(paths: Iterable[str | Path]) -> list[dict[str, str]]:
    unique: dict[str, Path] = {}
    for value in paths:
        if not value:
            continue
        path = Path(value).resolve()
        if path.is_file():
            unique[str(path)] = path
    return [
        {"path": key, "sha256": file_sha256(path)}
        for key, path in sorted(unique.items())
    ]


def route_admission(route: Mapping[str, Any]) -> dict[str, Any]:
    """Check the narrow claim that the PIE route executed successfully."""
    tool_route = route.get("tool_route") or {}
    active = route.get("active_tool_return") or {}
    script_results = list(active.get("script_results") or ())
    scripts_ok = all(
        row.get("return_code") == 0
        and str(row.get("status") or "").upper() not in {"FAILED", "ERROR"}
        for row in script_results
    )
    active_ok = active.get("verdict") == "ACTIVE_FOLLOW_ON_EXECUTED"
    route_ok = tool_route.get("verdict") == "ACTUATED"
    invoked = bool(tool_route.get("executed_inline")) or bool(script_results) or bool(
        active.get("core_pull_up_verdict")
    )
    admitted = bool(route_ok and active_ok and scripts_ok and invoked)
    return {
        "verdict": "ROUTE_LEMMA_ADMITTED" if admitted else "ROUTE_LEMMA_NOT_ADMITTED",
        "admitted": admitted,
        "route_actuated": route_ok,
        "active_follow_on_executed": active_ok,
        "scripts_ok": scripts_ok,
        "invocation_observed": invoked,
        "world_claim": "NONE",
        "factorio_claim": "NONE",
    }


def compact_certified_route(route: Mapping[str, Any]) -> dict[str, Any]:
    failure = route.get("failure") or {}
    tool_route = route.get("tool_route") or {}
    active = route.get("active_tool_return") or {}
    return {
        "primary_obstruction": failure.get("primary_obstruction"),
        "next_action_class": failure.get("next_action_class"),
        "routed_surface": tool_route.get("routed_surface"),
        "primitive": tool_route.get("primitive"),
        "route_verdict": tool_route.get("verdict"),
        "executed_inline": bool(tool_route.get("executed_inline")),
        "authoritative_scripts": list(tool_route.get("authoritative_scripts") or ()),
        "active_verdict": active.get("verdict"),
        "core_pull_up_verdict": active.get("core_pull_up_verdict"),
        "script_results": [
            {
                "script": row.get("script"),
                "return_code": row.get("return_code"),
                "status": row.get("status"),
                "named_outputs": [
                    {
                        "path": item.get("path"),
                        "verdict": item.get("verdict"),
                    }
                    for item in (row.get("named_outputs") or ())
                ],
            }
            for row in (active.get("script_results") or ())
        ],
    }


@dataclass(frozen=True)
class LemmaHit:
    signature_id: str
    certificate_sha256: str
    certificate: Mapping[str, Any]
    decoded_path: Path
    hex_path: Path


class HexDecLemmaCache:
    """Small content-addressed index over exact hex/decoded certificates."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.artifact_root = self.root / "artifacts"
        self.index_path = self.root / "index.json"
        self._lock = threading.RLock()
        self.root.mkdir(parents=True, exist_ok=True)
        from .recovery_library import RecoveryLibrary
        self.recovery_library = RecoveryLibrary(self.root / "recovery")

    def recover_knowledge(self, *, entry_ids=None, kind="all", details=False):
        """Recover derivation knowledge without route/contract admission authority."""
        return self.recovery_library.lookup(entry_ids=entry_ids, kind=kind, details=details)

    @staticmethod
    def _empty_index() -> dict[str, Any]:
        return {
            "schema": CACHE_SCHEMA,
            "entries": {},
            "stats": {"hits": 0, "misses": 0, "writes": 0, "invalid": 0},
        }

    def _read_index(self) -> dict[str, Any]:
        if not self.index_path.is_file():
            return self._empty_index()
        value = json.loads(self.index_path.read_text(encoding="utf-8"))
        if value.get("schema") != CACHE_SCHEMA or not isinstance(value.get("entries"), dict):
            raise ValueError("lemma cache index has the wrong schema")
        value.setdefault("stats", {})
        for key in ("hits", "misses", "writes", "invalid"):
            value["stats"].setdefault(key, 0)
        value.setdefault("contracts", {})
        return value

    def _write_index(self, value: Mapping[str, Any]) -> None:
        _atomic_write(self.index_path, json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        ).encode("utf-8") + b"\n")

    @staticmethod
    def _dependencies_current(rows: Sequence[Mapping[str, Any]]) -> bool:
        for row in rows:
            path = Path(str(row.get("path") or ""))
            expected = str(row.get("sha256") or "")
            if not path.is_file() or not expected or file_sha256(path) != expected:
                return False
        return True

    def lookup(self, signature: Mapping[str, Any]) -> LemmaHit | None:
        key = signature_id(signature)
        with self._lock:
            index = self._read_index()
            entry = (index.get("entries") or {}).get(key)
            if not entry:
                index["stats"]["misses"] += 1
                self._write_index(index)
                return None
            decoded_path = self.root / str(entry.get("decoded_path") or "")
            hex_path = self.root / str(entry.get("hex_path") or "")
            try:
                decoded = decoded_path.read_bytes()
                if len(decoded) > MAX_CERTIFICATE_BYTES:
                    raise ValueError("lemma certificate exceeds size bound")
                expected = str(entry.get("certificate_sha256") or "")
                if sha256_bytes(decoded) != expected:
                    raise ValueError("decoded lemma hash mismatch")
                recovered = bytes.fromhex(hex_path.read_text(encoding="ascii").strip())
                if recovered != decoded:
                    raise ValueError("hex and decoded lemma representations differ")
                certificate = json.loads(decoded.decode("utf-8"))
                if certificate.get("schema") != LEMMA_SCHEMA:
                    raise ValueError("lemma certificate has the wrong schema")
                if certificate.get("signature_id") != key:
                    raise ValueError("lemma signature id mismatch")
                if certificate.get("signature") != dict(signature):
                    raise ValueError("lemma signature content mismatch")
                if not self._dependencies_current(certificate.get("dependencies") or ()):
                    raise ValueError("lemma authority dependency changed")
                if not (certificate.get("admission") or {}).get("admitted"):
                    raise ValueError("lemma was not admitted")
            except (OSError, ValueError, json.JSONDecodeError):
                index["stats"]["invalid"] += 1
                index["stats"]["misses"] += 1
                self._write_index(index)
                return None
            index["stats"]["hits"] += 1
            self._write_index(index)
            return LemmaHit(key, expected, certificate, decoded_path, hex_path)

    def admit(
        self,
        *,
        signature: Mapping[str, Any],
        route: Mapping[str, Any],
        dependency_paths: Iterable[str | Path],
    ) -> LemmaHit | None:
        admission = route_admission(route)
        if not admission["admitted"]:
            return None
        key = signature_id(signature)
        certificate = {
            "schema": LEMMA_SCHEMA,
            "kind": "PIE_TOOL_ROUTE_LEMMA",
            "certificate_scope": (
                "The obstruction/demand class maps to this successfully actuated PIE tool route. "
                "It makes no claim that a code change, runtime, or Factorio world is correct."
            ),
            "created_at": _iso(),
            "signature_id": key,
            "signature": dict(signature),
            "certified_route": compact_certified_route(route),
            "admission": admission,
            "dependencies": dependency_rows(dependency_paths),
        }
        decoded = canonical_bytes(certificate)
        if len(decoded) > MAX_CERTIFICATE_BYTES:
            raise ValueError("lemma certificate exceeds size bound")
        certificate_sha = sha256_bytes(decoded)
        relative_decoded = Path("artifacts") / f"{certificate_sha}.dec.json"
        relative_hex = Path("artifacts") / f"{certificate_sha}.hex"
        decoded_path = self.root / relative_decoded
        hex_path = self.root / relative_hex
        with self._lock:
            _atomic_write(decoded_path, decoded)
            _atomic_write(hex_path, decoded.hex().encode("ascii") + b"\n")
            index = self._read_index()
            index["entries"][key] = {
                "certificate_sha256": certificate_sha,
                "decoded_path": str(relative_decoded),
                "hex_path": str(relative_hex),
                "verdict": admission["verdict"],
                "action_class": (route.get("failure") or {}).get("next_action_class"),
                "routed_surface": (route.get("tool_route") or {}).get("routed_surface"),
            }
            index["stats"]["writes"] += 1
            self._write_index(index)
        return LemmaHit(key, certificate_sha, certificate, decoded_path, hex_path)

    def status(self) -> dict[str, Any]:
        with self._lock:
            index = self._read_index()
        return {
            "schema": CACHE_SCHEMA,
            "entries": len(index.get("entries") or {}),
            "contract_entries": len(index.get("contracts") or {}),
            "stats": dict(index.get("stats") or {}),
            "index_path": str(self.index_path),
            "recovery_library": self.recovery_library.status(),
        }

    def admit_contract(self, packet: Mapping[str, Any], *, source_root: Path) -> LemmaHit:
        residue = contract_residue(packet, source_root)
        if residue:
            raise ValueError("contract not executable: " + ", ".join(residue))
        certificate = {"schema": CONTRACT_SCHEMA, "kind": "SOURCE_BOUND_RUNTIME_CONTRACT",
                       "certificate_scope": CONTRACT_SCOPE, "packet": dict(packet)}
        decoded = canonical_bytes(certificate)
        if len(decoded) > MAX_CERTIFICATE_BYTES:
            raise ValueError("contract certificate exceeds size bound")
        digest = sha256_bytes(decoded)
        dec = Path("artifacts") / f"{digest}.dec.json"
        hex_path = Path("artifacts") / f"{digest}.hex"
        key = str(packet["identity"])
        with self._lock:
            _atomic_write(self.root / dec, decoded)
            _atomic_write(self.root / hex_path, decoded.hex().encode("ascii") + b"\n")
            index = self._read_index()
            index.setdefault("contracts", {})[key] = {"certificate_sha256": digest,
                "decoded_path": str(dec), "hex_path": str(hex_path), "scope": packet["scope"],
                "dependencies": packet["dependencies"], "entry_kind": "SOURCE_BOUND_RUNTIME_CONTRACT"}
            index["stats"]["writes"] += 1
            self._write_index(index)
        return LemmaHit(key, digest, certificate, self.root / dec, self.root / hex_path)

    def contract_ids(self, *, scope: str) -> list[str]:
        with self._lock:
            return sorted(key for key, row in self._read_index().get("contracts", {}).items() if row.get("scope") == scope and not row.get("invalidated"))

    def related_contract_ids(self, sources: Sequence[Mapping[str, Any]], *, limit: int = 64) -> list[str]:
        """Bounded ancestry lookup across host scopes; it grants no applicability."""
        paths = {str(row.get("path")) for row in sources}
        with self._lock:
            index = self._read_index()
            return sorted(key for key, row in index.get("contracts", {}).items()
                if not row.get("invalidated") and any(str(dep.get("path")) in paths for dep in row.get("dependencies", [])))[:limit]

    def invalidate_changed(self, paths: Sequence[str], *, source_root: Path) -> dict:
        """Recheck only contracts incident to a returned/monitored file delta."""
        changed = {resolve_path(path, source_root) for path in paths}
        invalidated, checked = [], []
        with self._lock:
            index = self._read_index()
            for identity, entry in index.get("contracts", {}).items():
                dependencies = entry.get("dependencies") or []
                if not any(resolve_path(row["path"], source_root) in changed for row in dependencies):
                    continue
                checked.append(identity)
                if not all(source_current(row, source_root) for row in dependencies):
                    entry["invalidated"] = {"changed_paths": sorted(map(str, changed)), "at": _iso()}
                    invalidated.append(identity)
            if checked:
                self._write_index(index)
        return {"checked": checked, "invalidated": invalidated}

    def lookup_contract(self, identity: str, *, source_root: Path) -> LemmaHit | None:
        return self.lookup_contracts([identity], source_root=source_root).get(identity)

    def lookup_contracts(self, identities: Sequence[str], *, source_root: Path) -> dict[str, LemmaHit]:
        """Validate each requested contract, persisting index statistics once.

        Missing/invalidated entries remain misses without a counter update, as
        in single lookup. Repeated identities still undergo repeated checks.
        """
        hits: dict[str, LemmaHit] = {}
        with self._lock:
            index = self._read_index()
            touched = False
            for identity in identities:
                entry = index.get("contracts", {}).get(identity)
                if not entry or entry.get("invalidated"):
                    continue
                dec, hex_path = self.root / entry["decoded_path"], self.root / entry["hex_path"]
                touched = True
                try:
                    if not dec.resolve().is_relative_to(self.root) or not hex_path.resolve().is_relative_to(self.root):
                        raise ValueError("cache path escaped")
                    decoded = dec.read_bytes()
                    if len(decoded) > MAX_CERTIFICATE_BYTES or sha256_bytes(decoded) != entry["certificate_sha256"]:
                        raise ValueError("contract hash mismatch")
                    if bytes.fromhex(hex_path.read_text(encoding="ascii")) != decoded:
                        raise ValueError("contract hex mismatch")
                    certificate = json.loads(decoded)
                    packet = certificate["packet"]
                    if certificate.get("kind") != "SOURCE_BOUND_RUNTIME_CONTRACT" or certificate.get("certificate_scope") != CONTRACT_SCOPE or packet.get("identity") != identity:
                        raise ValueError("contract kind/identity/scope mismatch")
                    if contract_residue(packet, source_root):
                        raise ValueError("contract source/interface changed")
                except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
                    index["stats"]["invalid"] += 1
                    continue
                index["stats"]["hits"] += 1
                hits[identity] = LemmaHit(identity, entry["certificate_sha256"], certificate, dec, hex_path)
            if touched:
                self._write_index(index)
        return hits

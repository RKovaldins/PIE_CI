"""Recover navigation handles without executing their referenced operations."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

_UNSET = object()


class RecoveryError(Exception):
    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code, self.message, self.details = code, message, details

    def as_dict(self):
        return {"status": "ERROR", "code": self.code, "message": self.message, **self.details}


def select_pointer(value, pointer: str):
    """Select an RFC 6901 JSON Pointer; null is a valid selected value."""
    if not isinstance(pointer, str) or (pointer and not pointer.startswith("/")):
        raise RecoveryError("INVALID_POINTER", "A pointer must be empty or start with '/'.", pointer=pointer)
    if pointer == "":
        return value
    for encoded in pointer[1:].split("/"):
        if re.search(r"~(?![01])", encoded):
            raise RecoveryError("INVALID_POINTER", "Only ~0 and ~1 are valid pointer escapes.", pointer=pointer)
        token = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            if token not in value:
                raise RecoveryError("POINTER_NOT_FOUND", "Object member is absent.", pointer=pointer, token=token)
            value = value[token]
        elif isinstance(value, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", token) or int(token) >= len(value):
                raise RecoveryError("POINTER_NOT_FOUND", "Array index is absent or invalid.", pointer=pointer, token=token)
            value = value[int(token)]
        else:
            raise RecoveryError("POINTER_NOT_FOUND", "A pointer cannot descend through a scalar.", pointer=pointer, token=token)
    return value


class PacketRecovery:
    def __init__(self, packet_path, expected_sha256=None):
        self.packet_path = Path(packet_path).resolve()
        try:
            raw = self.packet_path.read_bytes()
        except OSError as exc:
            raise RecoveryError("PACKET_UNAVAILABLE", str(exc), path=str(self.packet_path)) from exc
        self.packet_digest = hashlib.sha256(raw).hexdigest()
        if expected_sha256 is not None and expected_sha256.lower() != self.packet_digest:
            raise RecoveryError("PACKET_HASH_MISMATCH", "Packet bytes do not match the supplied digest.",
                                expected_sha256=expected_sha256, actual_sha256=self.packet_digest)
        try:
            self.packet = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeError) as exc:
            raise RecoveryError("INVALID_PACKET", str(exc)) from exc
        if not isinstance(self.packet, dict) or not isinstance(self.packet.get("handles"), dict):
            raise RecoveryError("INVALID_PACKET", "A packet must contain an object named handles.")
        self.packet_pinned = expected_sha256 is not None
        roots = self.packet.get("roots", {})
        workspace = roots.get("workspace", str(self.packet_path.parent)) if isinstance(roots, dict) else str(self.packet_path.parent)
        self.workspace = Path(workspace)
        if not self.workspace.is_absolute():
            self.workspace = (self.packet_path.parent / self.workspace).resolve()

    def _source(self, descriptor, pointer=_UNSET):
        if not isinstance(descriptor, dict):
            raise RecoveryError("INVALID_SOURCE", "A source descriptor must be an object.")
        source_path = descriptor.get("path")
        if not isinstance(source_path, str) or not source_path:
            raise RecoveryError("INVALID_SOURCE", "A source needs a nonempty path.")
        path = Path(source_path)
        if not path.is_absolute():
            path = self.workspace / path
        path = path.resolve()
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise RecoveryError("SOURCE_UNAVAILABLE", str(exc), path=str(path)) from exc
        actual = hashlib.sha256(raw).hexdigest()
        expected = descriptor.get("sha256")
        if expected is not None:
            if not isinstance(expected, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
                raise RecoveryError("INVALID_SOURCE_HASH", "Expected SHA-256 must contain 64 hexadecimal characters.", path=str(path))
            if actual != expected.lower():
                raise RecoveryError("SOURCE_HASH_MISMATCH", "Source bytes changed; content was withheld.",
                                    path=str(path), expected_sha256=expected, actual_sha256=actual)
        selected_pointer = descriptor.get("pointer", _UNSET) if pointer is _UNSET else pointer
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeError as exc:
            raise RecoveryError("SOURCE_ENCODING", "Source is not UTF-8 text.", path=str(path)) from exc
        if selected_pointer is not _UNSET or path.suffix.lower() == ".json":
            try:
                content = json.loads(content)
            except ValueError as exc:
                raise RecoveryError("SOURCE_NOT_JSON", str(exc), path=str(path)) from exc
        if selected_pointer is not _UNSET:
            content = select_pointer(content, selected_pointer)
        result = {"path": str(path), "actual_sha256": actual, "expected_sha256": expected,
                  "integrity": "MATCH" if expected is not None else "UNPINNED",
                  "content": content}
        if selected_pointer is not _UNSET:
            result["pointer"] = selected_pointer
        if "retained_ancestor_digest" in descriptor:
            result["ancestry"] = {"status": "NOT_VERIFIED", "retained_ancestor_digest": descriptor["retained_ancestor_digest"],
                                  "reason": "An ancestor digest is not a current whole-file digest."}
        return result

    def recover(self, handle, role=None, pointer=_UNSET, chain=()):
        try:
            return self._recover(handle, role, pointer, chain)
        except RecoveryError as exc:
            return {"handle": handle, **exc.as_dict(), "executed": False, "current_applicability": "NOT_CHECKED"}

    def _recover(self, handle, role, pointer, chain):
        if handle in chain:
            raise RecoveryError("HANDLE_CYCLE", "Handle support contains a cycle.", chain=[*chain, handle])
        descriptor = self.packet["handles"].get(handle)
        if not isinstance(descriptor, dict):
            raise RecoveryError("HANDLE_NOT_FOUND", "No object is declared for this handle.")
        chain = (*chain, handle)
        kind = descriptor.get("kind")
        result = {"handle": handle, "kind": kind, "executed": False, "current_applicability": "NOT_CHECKED",
                  "authority": "SOURCE_RECOVERY_NOT_SEMANTIC_TRUTH_OR_EXECUTION_AUTHORIZATION"}
        if kind in {"file", "receipt", "live_record"}:
            return {**result, "status": "RECOVERED", "source": self._source(descriptor, pointer),
                    "declared_role": descriptor.get("role", descriptor.get("label"))}
        if kind == "ambiguous_alias":
            variants = descriptor.get("variants", [])
            if not isinstance(variants, list) or not all(isinstance(v, dict) for v in variants):
                raise RecoveryError("INVALID_ALIAS", "Alias variants must be an array of source objects.")
            if role is None:
                return {**result, "status": "AMBIGUOUS", "selection": descriptor.get("selection"), "variants": variants}
            matches = [variant for variant in variants if variant.get("role") == role]
            if len(matches) != 1:
                raise RecoveryError("ROLE_NOT_UNIQUE", "Select one exact declared role.", requested_role=role,
                                    available_roles=[variant.get("role") for variant in variants])
            return {**result, "status": "RECOVERED", "role": role, "role_status": matches[0].get("role_status"),
                    "source": self._source(matches[0], pointer)}
        if kind == "source_family":
            sources = descriptor.get("sources", [])
            if not isinstance(sources, list) or not sources:
                raise RecoveryError("INVALID_SOURCE_FAMILY", "A source family needs a nonempty sources array.")
            recovered = []
            for source in sources:
                try:
                    recovered.append({"status": "RECOVERED", "source": self._source(source)})
                except RecoveryError as exc:
                    recovered.append(exc.as_dict())
            return {**result, "status": "PARTIAL" if any(x["status"] == "ERROR" for x in recovered) else "RECOVERED",
                    "sources": recovered, "live_service_status": "NOT_CHECKED"}
        if kind in {"declared_operation", "diagnostic", "conversation"}:
            resolver = descriptor.get("resolver", descriptor.get("contract_resolver"))
            fallback = descriptor.get("fallback")
            if kind == "conversation" and descriptor.get("fallback_handle"):
                fallback = {"handle": descriptor["fallback_handle"]}
            if not isinstance(fallback, dict) or not isinstance(fallback.get("handle"), str):
                return {**result, "status": "NEEDS_CURRENT_BINDING", "resolver": resolver,
                        "declaration": descriptor}
            recovered = self.recover(fallback["handle"], pointer=fallback.get("pointer", _UNSET), chain=chain)
            if recovered["status"] in {"ERROR", "PARTIAL", "NEEDS_CURRENT_BINDING", "AMBIGUOUS"}:
                return {**result, "status": "ERROR", "code": "FALLBACK_UNAVAILABLE", "evidence": recovered}
            return {**result, "status": "CONVERSATION_SNAPSHOT" if kind == "conversation" else "DECLARATION_SNAPSHOT",
                    "resolver": resolver, "evidence": recovered, "input_boundary": descriptor.get("input_boundary"),
                    "binding_requirement": "Recover a fresh current native binding before any native execution."}
        if kind == "user_defined_process_reference":
            support = self.recover(descriptor["support_handle"], chain=chain) if "support_handle" in descriptor else None
            status = "SEMANTIC_REFERENCE"
            if support is not None and support["status"] in {"ERROR", "PARTIAL"}:
                status = "PARTIAL"
            elif support is not None and support["status"] in {"AMBIGUOUS", "NEEDS_CURRENT_BINDING"}:
                status = "NEEDS_CURRENT_BINDING"
            return {**result, "status": status, "meaning": descriptor.get("meaning"),
                    "native_operator_identity": descriptor.get("native_operator_identity"), "support": support}
        raise RecoveryError("UNSUPPORTED_HANDLE_KIND", "No recovery behavior is defined for this kind.", kind=kind)

    def readout(self, handles, role=None):
        if role is not None and len(handles) != 1:
            raise RecoveryError("ROLE_REQUIRES_ONE_HANDLE", "A role-qualified request must select one handle.")
        recoveries = [self.recover(handle, role=role) for handle in handles]
        errors = any(item["status"] in {"ERROR", "PARTIAL"} for item in recoveries)
        unresolved = any(item["status"] in {"AMBIGUOUS", "NEEDS_CURRENT_BINDING"} for item in recoveries)
        return {"schema": "pie-navigation-recovery-readout-v0.1",
                "status": "RECOVERY_ERRORS" if errors else "OPEN_SELECTION" if unresolved else "RECOVERED",
                "packet_source": {"path": str(self.packet_path), "sha256": self.packet_digest,
                                  "integrity": "MATCH" if self.packet_pinned else "UNPINNED"},
                "packet_claims": {key: self.packet[key] for key in ("live_demand", "synthesis", "completed", "present_arms_status") if key in self.packet},
                "packet_claims_verdict": "NOT_VALIDATED_BY_RESOLUTION",
                "execution_authority": "NOT_GRANTED_BY_RESOLUTION",
                "recoveries": recoveries}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", required=True)
    parser.add_argument("--expected-packet-sha256")
    parser.add_argument("--handle", action="append", required=True)
    parser.add_argument("--role", help="Select one exact declared role of one ambiguous handle.")
    args = parser.parse_args(argv)
    try:
        readout = PacketRecovery(args.packet, args.expected_packet_sha256).readout(args.handle, args.role)
    except RecoveryError as exc:
        readout = {"schema": "pie-navigation-recovery-readout-v0.1", **exc.as_dict()}
    print(json.dumps(readout, ensure_ascii=True, indent=2))
    return 2 if readout["status"] in {"ERROR", "RECOVERY_ERRORS"} else 3 if readout["status"] == "OPEN_SELECTION" else 0


if __name__ == "__main__":
    raise SystemExit(main())


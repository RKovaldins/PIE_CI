"""Task-relative retained faces, receiver recovery and observed continuation.

Semantic candidates are supplied by a human/model producer. This module checks
their declared transport and executes only a caller-supplied operation callable;
it does not infer semantic truth, dispatch model commands or inherit authority.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA = "pie-recoverable-understanding-candidate-v0.1"
PROPOSAL_AUTHORITY = "RECOVERY_PROPOSAL_NOT_EXECUTION_AUTHORIZATION"
_ROOT = Path(__file__).resolve().parents[3]
_NAVIGATION = _ROOT / "PIE_v2.0/piles/present_arms_onboarding/construction/present-arms-navigation-v0.1/scripts/navigation.py"
_NAVIGATION_SHA256 = "502191572368573e70f6406d7fb2caa209ec3894c50dd6748f5190a28f372f3f"
_FIBRE_PARENT = _ROOT / "operators/pie_main_operator_v1_2.py"
_FIBRE_SHA256 = "af47906f198626209c170caf23b78f81ef305670784ddfd14b7b64adb694e865"
_OBSERVED = object()
SourceLoader = Callable[[str], bytes]


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _copy(value: Any) -> Any:
    return json.loads(_json(value))


def candidate_digest(candidate: Mapping[str, Any]) -> str:
    return hashlib.sha256(_json(candidate).encode("utf-8")).hexdigest()


def _issue(code: str, location: str, detail: str) -> dict[str, str]:
    return {"code": code, "location": location, "detail": detail}


def _names(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) and bool(x) for x in value) and len(value) == len(set(value))


def _pointer(value: Any, pointer: str) -> Any:
    """RFC 6901 selection, retaining the legacy navigation null/missing split."""
    if not isinstance(pointer, str) or (pointer and not pointer.startswith("/")):
        raise ValueError("INVALID_POINTER")
    if not pointer:
        return value
    for encoded in pointer[1:].split("/"):
        if re.search(r"~(?![01])", encoded):
            raise ValueError("INVALID_POINTER")
        token = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", token) and int(token) < len(value):
            value = value[int(token)]
        else:
            raise KeyError("POINTER_NOT_FOUND")
    return value


def _inspect(candidate: Mapping[str, Any], source_loader: SourceLoader | None) -> tuple[dict[str, Any], dict[str, bytes]]:
    issues: list[dict[str, str]] = []
    try:
        item = _copy(candidate)
        if not isinstance(item, dict):
            raise TypeError("A candidate must be a JSON object")
    except (TypeError, ValueError) as exc:
        return {"status": "INVALID", "passed": False, "issues": [_issue("INVALID_JSON_CANDIDATE", "/", str(exc))], "source_checks": [], "semantic_claims_verified": False}, {}
    task = item.get("task")
    if item.get("schema") != SCHEMA:
        issues.append(_issue("INVALID_SCHEMA", "/schema", SCHEMA))
    if not isinstance(task, dict):
        issues.append(_issue("INVALID_TASK", "/task", "A task object is required"))
        task = {}
    for key in ("task_id", "role", "family"):
        if not isinstance(task.get(key), str) or not task[key]:
            issues.append(_issue("INVALID_TASK", "/task/" + key, "A nonempty string is required"))
    for key in ("required_channels", "allowed_operations"):
        if not _names(task.get(key)):
            issues.append(_issue("INVALID_TASK", "/task/" + key, "A list of unique nonempty strings is required"))
    channels = item.get("channels")
    if not isinstance(channels, dict):
        issues.append(_issue("INVALID_CHANNELS", "/channels", "An object is required"))
        channels = {}
    sources = item.get("sources")
    if not isinstance(sources, list):
        issues.append(_issue("INVALID_SOURCES", "/sources", "A list is required"))
        sources = []
    source_ids: set[str] = set()
    for i, row in enumerate(sources):
        location = "/sources/" + str(i)
        if not isinstance(row, dict) or not isinstance(row.get("source_id"), str) or not row.get("source_id"):
            issues.append(_issue("INVALID_SOURCE", location, "A source_id is required"))
            continue
        if row["source_id"] in source_ids:
            issues.append(_issue("DUPLICATE_SOURCE", location, row["source_id"]))
        source_ids.add(row["source_id"])
        if not isinstance(row.get("path"), str) or not Path(row["path"]).is_absolute():
            issues.append(_issue("INVALID_SOURCE_PATH", location, "An absolute path is required"))
        if not isinstance(row.get("sha256"), str) or not re.fullmatch(r"[a-fA-F0-9]{64}", row["sha256"]):
            issues.append(_issue("INVALID_SOURCE_HASH", location, "A whole-file SHA-256 is required"))
        if "pointer" in row and not isinstance(row["pointer"], str):
            issues.append(_issue("INVALID_POINTER", location, "A pointer is a string; null is not absence"))
    for name, row in channels.items():
        if not isinstance(row, dict) or not isinstance(row.get("kind"), str) or row["kind"] not in {"value", "source"}:
            issues.append(_issue("INVALID_CHANNEL", "/channels/" + name, "kind must be value or source"))
        elif row["kind"] == "source" and (not isinstance(row.get("source_id"), str) or row["source_id"] not in source_ids):
            issues.append(_issue("UNBOUND_SOURCE", "/channels/" + name, "source_id is not bound"))
    producer = item.get("producer", {})
    if not isinstance(producer, dict) or not isinstance(producer.get("kind"), str) or not producer["kind"]:
        issues.append(_issue("INVALID_PRODUCER", "/producer", "A producer object is required"))
    elif "receipt_source_id" in producer and (not isinstance(producer["receipt_source_id"], str) or producer["receipt_source_id"] not in source_ids):
        issues.append(_issue("UNBOUND_PRODUCER_RECEIPT", "/producer/receipt_source_id", "Bind the actual raw receipt as a source"))
    elif producer.get("kind") == "semantic_candidate" and "receipt_source_id" not in producer:
        issues.append(_issue("MISSING_PRODUCER_RECEIPT", "/producer/receipt_source_id", "A model candidate requires its actual raw receipt source"))
    for field in ("claims", "residue", "feedback"):
        if field in item and not isinstance(item[field], list):
            issues.append(_issue("INVALID_COLLECTION", "/" + field, "A list is required"))
    for i, row in enumerate(item.get("residue", []) if isinstance(item.get("residue", []), list) else []):
        if not isinstance(row, dict) or not isinstance(row.get("kind"), str) or not row["kind"]:
            issues.append(_issue("UNTYPED_RESIDUE", "/residue/" + str(i), "A residue record requires a nonempty kind"))
    for i, row in enumerate(item.get("claims", []) if isinstance(item.get("claims", []), list) else []):
        if not isinstance(row, dict) or any(not isinstance(row.get(key), str) or not row[key] for key in ("claim_id", "scope", "status")) or not _names(row.get("channel_names")):
            issues.append(_issue("INVALID_CLAIM_BINDING", "/claims/" + str(i), "Bind claim_id, channel_names, scope and attributed status"))
        elif any(name not in channels for name in row["channel_names"]):
            issues.append(_issue("UNBOUND_CLAIM_CHANNEL", "/claims/" + str(i), "A claim refers to an absent channel"))
    missing = [name for name in task.get("required_channels", []) if name not in channels] if _names(task.get("required_channels")) else []
    result = {"status": "INVALID" if issues else "VALID", "passed": not issues, "issues": issues, "task": task,
              "candidate_digest": candidate_digest(item), "source_checks": [], "semantic_claims_verified": False,
              "authority": {"inherited": False, "packet_role": PROPOSAL_AUTHORITY}}
    if issues:
        return result, {}
    loader = source_loader or (lambda path: Path(path).read_bytes())
    raw_sources: dict[str, bytes] = {}
    for row in sources:
        check = {"source_id": row["source_id"], "path": row["path"], "expected_sha256": row["sha256"].lower()}
        try:
            raw = loader(row["path"])
            if not isinstance(raw, (bytes, bytearray)):
                raise TypeError("source_loader must return bytes")
            actual = hashlib.sha256(raw).hexdigest()
            check["actual_sha256"] = actual
            check["status"] = "CURRENT" if actual == check["expected_sha256"] else "STALE"
            if check["status"] == "CURRENT":
                raw_sources[row["source_id"]] = bytes(raw)
            else:
                issues.append(_issue("SOURCE_HASH_MISMATCH", row["source_id"], "Changed source content was withheld"))
        except Exception as exc:
            check["status"] = "ERROR"
            issues.append(_issue("SOURCE_UNAVAILABLE", row["source_id"], type(exc).__name__ + ": " + str(exc)))
        result["source_checks"].append(check)
    if issues:
        result.update(status="STALE_SOURCES" if any(x["status"] == "STALE" for x in result["source_checks"]) else "RECOVERY_ERROR", passed=False)
    elif missing:
        result.update(status="NEEDS_BINDINGS", passed=False)
        issues.extend(_issue("MISSING_REQUIRED_CHANNEL", "/channels/" + name, "The task requires this retained channel") for name in missing)
    return result, raw_sources


def validate_candidate(candidate: Mapping[str, Any], *, source_loader: SourceLoader | None = None) -> dict[str, Any]:
    """Check structure and immutable source bindings, without validating semantics."""
    return _inspect(candidate, source_loader)[0]


def recover_for_receiver(candidate: Mapping[str, Any], receiver: Mapping[str, Any], *, source_loader: SourceLoader | None = None) -> dict[str, Any]:
    result, raw_sources = _inspect(candidate, source_loader)
    result["values"] = {}
    if not result["passed"]:
        return result
    item = _copy(candidate)
    task = result["task"]
    if not isinstance(receiver, Mapping) or any(receiver.get(key) != task[key] for key in ("task_id", "role", "family")):
        result.update(status="ROLE_MISMATCH", passed=False)
        result["issues"].append(_issue("TASK_ROLE_FAMILY_MISMATCH", "/receiver", "Rebind the task; prior-role sufficiency is not transported"))
        return result
    available = receiver.get("available_channels")
    if not _names(available):
        result.update(status="INVALID", passed=False)
        result["issues"].append(_issue("INVALID_RECEIVER_CHANNELS", "/receiver/available_channels", "A list of unique channel names is required"))
        return result
    sources = {row["source_id"]: row for row in item["sources"]}
    for name, channel in item["channels"].items():
        value: dict[str, Any] = {"status": "MISSING"}
        if name in available:
            if channel["kind"] == "value":
                if "value" in channel:
                    value = {"status": "NULL" if channel["value"] is None else "VALUE", "value": channel["value"], "provenance": "CANDIDATE_VALUE"}
            else:
                binding = sources[channel["source_id"]]
                pointer_present = "pointer" in channel or "pointer" in binding
                pointer = channel.get("pointer", binding.get("pointer"))
                try:
                    content = raw_sources[binding["source_id"]].decode("utf-8-sig")
                    if pointer_present or Path(binding["path"]).suffix.lower() == ".json":
                        content = json.loads(content)
                    if pointer_present:
                        content = _pointer(content, pointer)
                    value = {"status": "NULL" if content is None else "VALUE", "value": content, "provenance": "SOURCE_BOUND", "source_id": binding["source_id"]}
                except KeyError:
                    value = {"status": "MISSING", "code": "POINTER_NOT_FOUND", "source_id": binding["source_id"]}
                except (ValueError, UnicodeError, TypeError) as exc:
                    value = {"status": "ERROR", "code": "SOURCE_SELECTION_ERROR", "detail": str(exc), "source_id": binding["source_id"]}
        result["values"][name] = value
    failed = [name for name in task["required_channels"] if result["values"][name]["status"] not in {"VALUE", "NULL"}]
    for name in failed:
        result["issues"].append(_issue("REQUIRED_CHANNEL_" + result["values"][name]["status"], "/values/" + name, "Unavailable at this receiver boundary"))
    result.update(status=("RECOVERY_ERROR" if any(result["values"][name]["status"] == "ERROR" for name in failed) else "NEEDS_BINDINGS") if failed else "RECOVERED", passed=not failed)
    return result


class _ObservedReturn(dict):
    """In-process provenance guard, not a durable certificate or security seal."""
    def __init__(self, value: Mapping[str, Any], token: object):
        if token is not _OBSERVED:
            raise ValueError("Only an observed core call can create this return")
        super().__init__(_copy(value))
        self.observation_digest = candidate_digest(self)


def continue_recovery(candidate: Mapping[str, Any], receiver: Mapping[str, Any], operation: Callable[[dict[str, Any]], Mapping[str, Any]], *, source_loader: SourceLoader | None = None) -> dict[str, Any]:
    """Execute a caller-allowlisted operation over a frozen receiver recovery."""
    recovery = recover_for_receiver(candidate, receiver, source_loader=source_loader)
    result = {"status": recovery["status"], "passed": False, "executed": False, "recovery": recovery,
              "candidate_digest": recovery.get("candidate_digest"), "consequence": None,
              "authority": {"inherited": False, "current_binding": "NOT_BOUND"}}
    if recovery["passed"]:
        name = receiver.get("operation")
        grant = receiver.get("authorization", {})
        authorized = isinstance(grant, Mapping) and grant.get("source") == "CURRENT_REQUEST" and grant.get("task_id") == recovery["task"]["task_id"] and grant.get("operation") == name and isinstance(grant.get("grant_id"), str) and bool(grant["grant_id"])
        if not authorized:
            result["status"] = "NEEDS_CURRENT_AUTHORIZATION"
        elif name not in recovery["task"]["allowed_operations"] or not callable(operation):
            result["status"] = "OPERATION_NOT_ADMITTED"
        else:
            result["authority"] = {"inherited": False, "current_binding": "CALLER_BOUND_CURRENT_REQUEST", "grant_id": grant["grant_id"]}
            result["executed"] = True
            try:
                consequence = operation(_copy(recovery))
                if not isinstance(consequence, Mapping):
                    raise TypeError("An operation must return a JSON-compatible mapping")
                result.update(status="EXECUTED", passed=True, consequence=_copy(consequence))
            except Exception as exc:
                result.update(status="OPERATION_ERROR", consequence={"error_type": type(exc).__name__, "message": str(exc)})
    result["feedback_entry"] = {"kind": "OBSERVED_CONTINUATION_RETURN", "status": result["status"], "executed": result["executed"],
                                "candidate_digest": result["candidate_digest"], "receiver_role": receiver.get("role") if isinstance(receiver, Mapping) else None,
                                "operation": receiver.get("operation") if isinstance(receiver, Mapping) else None, "consequence": result["consequence"],
                                "recovery_issues": recovery["issues"], "authority_role": "HISTORICAL_EVIDENCE_NOT_A_NEW_GRANT"}
    return _ObservedReturn(result, _OBSERVED)


def build_successor(candidate: Mapping[str, Any], recovery: Mapping[str, Any], consequence: Mapping[str, Any], *, feedback: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Append a genuine observed return, including failures, without erasure."""
    digest = candidate_digest(candidate)
    if not isinstance(consequence, _ObservedReturn) or consequence.observation_digest != candidate_digest(consequence):
        raise ValueError("An unchanged observed continue_recovery return is required; serialized assertions are historical evidence")
    if consequence.get("candidate_digest") != digest or recovery.get("candidate_digest") != digest or _json(recovery) != _json(consequence["recovery"]):
        raise ValueError("Recovery, consequence and candidate must bind the same task packet")
    if not isinstance(feedback, (list, tuple)) or any(not isinstance(row, Mapping) for row in feedback):
        raise ValueError("Feedback is a sequence of records")
    successor = _copy(candidate)
    previous = successor.get("feedback", [])
    if not isinstance(previous, list):
        raise ValueError("Existing feedback must be retained as a list")
    revision = successor.get("revision", 0)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise ValueError("revision must be a nonnegative integer")
    successor.update(revision=revision + 1, parent_digest=digest, authority=PROPOSAL_AUTHORITY,
                     feedback=previous + _copy(list(feedback)) + [_copy(consequence["feedback_entry"])],
                     last_continuation=_copy(consequence), semantic_claims_verified=False)
    for field in ("authorization", "execution_authorization", "current_authorization"):
        successor.pop(field, None)
    return successor


def _bound_module(path: Path, name: str, expected_sha256: str):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Executable source binding changed: " + str(path))
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def audit_fibre(left: Any, right: Any, comparator: Callable, witnesses: Sequence[Callable]) -> dict[str, Any]:
    """Invoke the inherited equality-plus-separation convention unchanged."""
    parent = _bound_module(_FIBRE_PARENT, "_pie_recoverable_fibre_parent_v12", _FIBRE_SHA256)
    return dict(vars(parent.PIEMainOperatorV12.fiber_audit(left, right, comparator, witnesses)))


def recover_navigation_packet(packet_path: str, handles: Sequence[str | Mapping[str, Any]], *, expected_sha256: str) -> dict[str, Any]:
    """Native adapter seam for the existing byte-bound read-only resolver."""
    try:
        module = _bound_module(_NAVIGATION, "_pie_recoverable_navigation_parent_v01", _NAVIGATION_SHA256)
        resolver = module.PacketRecovery(packet_path, expected_sha256=expected_sha256)
        if not isinstance(handles, (list, tuple)) or not handles:
            raise ValueError("Select a nonempty list of handles")
        outputs = []
        for selection in handles:
            if isinstance(selection, str):
                outputs.append(resolver.recover(selection))
            elif isinstance(selection, Mapping) and isinstance(selection.get("handle"), str):
                options = {key: selection[key] for key in ("role", "pointer") if key in selection}
                outputs.append(resolver.recover(selection["handle"], **options))
            else:
                raise ValueError("A selection is a handle name or an explicit handle/role/pointer object")
        recovered_states = {"RECOVERED", "DECLARATION_SNAPSHOT", "CONVERSATION_SNAPSHOT", "SEMANTIC_REFERENCE"}
        states = {row.get("status") for row in outputs}
        if states & {"ERROR", "PARTIAL"}:
            status = "RECOVERY_ERROR"
        elif states <= recovered_states:
            status = "RECOVERED"
        elif states & {"AMBIGUOUS", "OPEN_SELECTION"}:
            status = "OPEN_SELECTION"
        elif states & {"NEEDS_CURRENT_BINDING"}:
            status = "NEEDS_BINDINGS"
        else:
            status = "RECOVERY_ERROR"
        return {"status": status, "passed": status == "RECOVERED", "outputs": outputs, "executed": False, "authority": PROPOSAL_AUTHORITY, "current_applicability": "NOT_CHECKED"}
    except (OSError, ImportError) as exc:
        return {"status": "CAPABILITY_GAP", "passed": False, "reason": str(exc), "required_source": str(_NAVIGATION), "executed": False}
    except Exception as exc:
        return {"status": "RECOVERY_ERROR", "passed": False, "reason": str(exc), "executed": False}


def _native_read(binding: Mapping[str, Any], root: Path) -> Any:
    # Reuse the existing source-current/size-bound reader and its ./ transport.
    from .research_discovery import _read
    return _read(binding, root)


def _finite_readout(state: Mapping[str, Any], readout: Mapping[str, Any]) -> dict[str, Any]:
    channels = readout.get("channels")
    if not _names(channels) or not channels or not isinstance(state, Mapping):
        raise ValueError("Bind named finite readout channels and an object state")
    values = {name: _copy(state[name]) for name in channels}
    if readout.get("kind") == "collect":
        return values
    if readout.get("kind") == "sum":
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values.values()):
            raise ValueError("The sum readout accepts numeric scalar channels")
        result = {"sum": sum(values.values())}
        _json(result)
        return result
    raise ValueError("Native readouts are collect or sum; no code or commands are admitted")


def recoverable_understanding_case(payload, *, root, runtime_python=None):
    """Source-bound native finite cases; arbitrary callbacks remain unavailable."""
    root = Path(root)
    case = _native_read(payload["case_source"], root)
    if case.get("schema") != "pie-recoverable-understanding-case-v0.1":
        raise ValueError("Unsupported recoverable-understanding case schema")
    action = case.get("action")
    if action in {"validate", "recover", "transport"}:
        candidate = _native_read(case["candidate_source"], root)
        if action == "validate":
            readout = validate_candidate(candidate)
        elif action == "recover":
            readout = recover_for_receiver(candidate, case["receiver"])
        else:
            # The immutable case may retain historical authority, but only the
            # current native caller's separate intake binding is usable here.
            receiver = _copy(case["receiver"])
            receiver.pop("authorization", None)
            if "authorization" in payload:
                receiver["authorization"] = _copy(payload["authorization"])
            spec = case["readout"]
            if receiver.get("operation") != spec.get("kind"):
                raise ValueError("Bind receiver.operation to the fixed readout kind")
            direct = _finite_readout(_native_read(case["state_source"], root), spec)
            observed = continue_recovery(candidate, receiver, lambda recovered: _finite_readout(
                {name: row["value"] for name, row in recovered["values"].items() if row["status"] in {"VALUE", "NULL"}}, spec))
            commutes = observed["consequence"] == direct if observed["status"] == "EXECUTED" else None
            readout = {"status": "TRANSPORT_MATCH" if commutes is True else "TRANSPORT_MISMATCH" if commutes is False else observed["status"],
                       "passed": commutes is True, "commutes_on_tested_face": commutes,
                       "direct_source_readout": direct, "continuation": _copy(observed),
                       "successor": build_successor(candidate, observed["recovery"], observed),
                       "scope": "DECLARED_FINITE_READOUT_NOT_UNIVERSAL_TRANSPORT"}
    elif action == "fibre":
        if any(not isinstance(case.get(key), str) or not case[key] for key in ("role", "family")):
            raise ValueError("Bind the fibre role and finite family")
        comparator_pointer = case["comparator_pointer"]
        witnesses = case.get("witness_pointers", [])
        if not isinstance(comparator_pointer, str) or not isinstance(witnesses, list) or any(not isinstance(pointer, str) for pointer in witnesses) or len(witnesses) > 64:
            raise ValueError("Bind comparator and at most 64 witness pointers, without code")
        left = _native_read(case["left_source"], root)
        right = _native_read(case["right_source"], root)
        readout = audit_fibre(left, right, lambda value: _pointer(value, comparator_pointer),
                             [lambda value, pointer=pointer: _pointer(value, pointer) for pointer in witnesses])
        readout.update(role=case["role"], family=case["family"], scope="DECLARED_FINITE_FIBRE_CONVENTION")
    else:
        raise ValueError("Case action must be validate, recover, fibre or transport")
    return {"port": "RecoverableUnderstandingResult", "recoverable_understanding_processed": True,
            "action": action, "case_source": _copy(payload["case_source"]), "readout": readout,
            "scope": "SCOPED_RETURN_NOT_SEMANTIC_TRUTH_OR_SCIENTIFIC_CERTIFICATION"}


def navigation_recover(payload, *, root, runtime_python=None):
    case = _native_read(payload["case_source"], Path(root))
    if case.get("schema") != "pie-navigation-recovery-case-v0.1":
        raise ValueError("Unsupported navigation-recovery case schema")
    binding = case["packet_source"]
    path = Path(binding["path"])
    path = path if path.is_absolute() else Path(root) / path
    result = recover_navigation_packet(str(path), case["handles"], expected_sha256=binding["sha256"])
    return {"port": "NavigationRecoveryResult", "navigation_recovery_processed": True, "readout": result,
            "case_source": _copy(payload["case_source"]), "scope": "SOURCE_RECOVERY_NOT_NATIVE_APPLICABILITY_OR_EXECUTION"}


def operation_rows(root):
    """Source-bound native declarations using the existing runtime row contract."""
    root = Path(root)
    files = ["PIE_v2.0/Fin/pie_runtime/recoverable_understanding.py", "operators/pie_main_operator_v1_15.py",
             "core/TYPED_OPERATOR_RING_v0_36_RECOVERABLE_UNDERSTANDING.txt", "operators/pie_main_operator_v1_2.py",
             "core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt", "operators/pie_main_operator_v1_14.py",
             "PIE_v2.0/Fin/pie_runtime/research_discovery.py", "PIE_v2.0/Fin/pie_runtime/runtime_contracts.py",
             "PIE_v2.0/piles/present_arms_onboarding/construction/present-arms-navigation-v0.1/scripts/navigation.py"]
    ancestry = [{"path": name, "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()} for name in files]
    fields = {"case_source": {"type": "object", "source_bound": True, "source_closure": "BOUND_OBJECT_ONLY",
                              "required": ["path", "sha256"], "properties": {"path": {"type": "string"}, "sha256": {"type": "string"}, "pointer": {"type": "string"}}}}
    grant_properties = {name: {"type": "string"} for name in ("source", "task_id", "operation", "grant_id")}
    grant = {"type": "object", "optional": True, "default": {},
             "description": "Empty means no current grant. Transport requires the complete separate current authorization; read-only cases do not.",
             "properties": grant_properties,
             "anyOf": [{"type": "object", "properties": {}, "additionalProperties": False},
                       {"type": "object", "required": list(grant_properties), "properties": grant_properties}]}
    start = {"op": "eq", "args": [{"var": "inputs"}, 1]}
    rows = []
    for identity, symbol, port, flag, description in [
        ("RecoverableUnderstanding", "recoverable_understanding_case", "RecoverableUnderstandingResult", "recoverable_understanding_processed",
         "Validate immutable task-relative candidates, recover receiver channels, invoke the inherited finite fibre convention, or compare a fixed collect/sum readout along source and receiving routes. A processed return is not semantic truth or universal transport. Transport requires a separate current caller authorization intake; historical case authority is ignored."),
        ("NavigationRecover", "navigation_recover", "NavigationRecoveryResult", "navigation_recovery_processed",
         "Run the existing byte-pinned read-only navigation resolver on explicit handles and roles; retain ambiguity, snapshots and current-applicability limits. Recovery never executes a referenced operation.")]:
        done = {"op": "eq", "args": [{"var": flag}, True]}
        intake_fields = _copy(fields)
        if identity == "RecoverableUnderstanding":
            intake_fields["authorization"] = _copy(grant)
        rows.append({"identity": identity, "aliases": [identity], "ancestry": _copy(ancestry),
                     "intake": {"schema": "pie-obligation-intake-schema-v0.1", "identity": "pie.intake." + identity.lower(),
                                "description": description, "domain": "task_relative_recoverability", "gauge": "declared_role_and_family",
                                "invariant": "Preserve required distinctions, source/claim types, observed failures and current/historical authority separation.",
                                "fields": intake_fields, "variables": {"inputs": "Int", flag: "Bool"}, "formal": [start], "goal": done},
                     "components": [{"identity": identity + ".recover", "description": description,
                                     "implementation": "PIE_v2.0/Fin/pie_runtime/recoverable_understanding.py", "symbol": symbol,
                                     "input_port": "RecoverableUnderstandingRequest", "output_port": port,
                                     "precondition": start, "transition": done, "consequence": done}],
                     "interfaces": [], "readout": {flag: {"pointer": "/actual_results/0/" + flag}}})
    return rows


__all__ = ["SCHEMA", "candidate_digest", "validate_candidate", "recover_for_receiver", "continue_recovery", "build_successor", "audit_fibre", "recover_navigation_packet", "recoverable_understanding_case", "navigation_recover", "operation_rows"]

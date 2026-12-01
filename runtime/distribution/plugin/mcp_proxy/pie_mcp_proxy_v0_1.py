#!/usr/bin/env python3
"""Thin MCP stdio proxy over the resident PIE development assistant.

The proxy implements distinct BRAIN and orchestration residents. BRAIN compiles
and executes the plugin-owned frozen Z^P projection in the modified MCP-Solver
Z3 runtime, then compares it with a mutable PIEsolver Z^S domain projection
through typed chi_d coordinates. Orchestration carries exact Serena inventory,
persists plan/ENGINE state through Xi, returns consequences, and keeps ordinary
closure separate from successor promotion. The resident PIE backend remains the
world-return and durable receipt authority.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
from pathlib import Path
import subprocess
import time
import sys
import urllib.error
import urllib.request


SERVER_NAME = "pie-host-runtime"
SERVER_VERSION = "0.7.1"
DEFAULT_PROTOCOL = "2025-06-18"

# The backend runner that serves the contract this proxy targets.
BACKEND_RUNNER = "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"

# These data-only gateways may execute through the already exposed executor.
# Lifecycle, agent, hook and arbitrary native tools retain their own boundaries.
SOURCE_GATEWAYS = frozenset({"pie_source_ingest", "pie_source_inventory", "pie_source_select", "pie_source_query"})


def _source_gateway_action(response: dict, scope: str) -> dict | None:
    intake = response.get("intake") or {}
    action = intake.get("next_action") or {}
    target = action.get("tool")
    if intake.get("status") != "NATIVE_ACTION_READY" or target not in SOURCE_GATEWAYS:
        return None
    if (intake.get("schema_id") != "pie.intake.gateway." + target
            or action.get("authority") != "NATIVE_GATEWAY_AUTHORITY_UNCHANGED"
            or not isinstance(action.get("arguments"), dict)
            or response.get("next_action") != action):
        raise ValueError("Bind the compiler's complete source-gateway action before execution")
    return {"tool": "pie_execute_contract", "arguments": {
        "question": target, "scope": scope,
        "context": {"execution_authorized": True, "intake": {
            "schema_id": intake["schema_id"], "values": action["arguments"]}}}}


def _execute_source_gateway(response: dict, action: dict, context: dict) -> dict:
    """Execute only a compiler-checked source action, retaining its actual return."""
    if context.get("execution_authorized") is not True:
        raise ValueError("Source execution requires context.execution_authorized=true")
    arguments = action["arguments"]["context"]["intake"]["values"]
    target = action["arguments"]["question"]
    roots = _backend_roots(timeout=15.0)
    started = time.time()
    returned = _call_native_capability(target, dict(arguments), roots=roots)
    raw = "\n".join(block.get("text", "") for block in returned.get("content", []) if block.get("type") == "text")
    try:
        output = json.loads(raw)
    except (ValueError, TypeError):
        output = {"error": raw}
    success_states = {"SOURCE_VIEW_BOUND", "SOURCE_INVENTORY", "SCOPED_SERENA_RETURN"}
    passed = (not returned.get("isError") and isinstance(output, dict)
              and output.get("status") in success_states)
    run_root, _, _ = roots
    record = {"schema": "pie-native-source-execution-v0.1", "tool": target,
        "arguments": arguments, "started_at_unix": started, "completed_at_unix": time.time(),
        "executor": {"path": str(Path(__file__).resolve()),
                     "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "actual_results": [output], "mcp_return": returned, "passed": passed,
        "scope": "OBSERVED_NATIVE_SOURCE_RETURN"}
    data = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    path = Path(run_root) / "native-source-returns" / (digest + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError("Immutable native execution receipt changed")
    witness = {"path": str(path), "sha256": digest}
    consequence = {"contract_identity": "native.gateway::" + target,
        "executed_step_count": 1, "scope": "OBSERVED_NATIVE_SOURCE_RETURN",
        "passed": passed, "actual_results": [output], "execution_witness": witness}
    response["native_execution"] = {"status": "EXECUTED" if passed else "RETURN_OPEN",
        "tool": target, "result": output, "execution_witness": dict(witness, pointer="/actual_results/0")}
    response["intake"] = dict(response["intake"], binding_status="NATIVE_ACTION_READY",
        status="NATIVE_ACTION_EXECUTED" if passed else "NATIVE_ACTION_RETURN_OPEN")
    response["routed_action"].update(certificate_scope="OBSERVED_NATIVE_SOURCE_RETURN",
        actual_consequence=dict(consequence, output=output))
    response["next_action"] = output.get("next_action") if isinstance(output, dict) else None
    if isinstance(output, dict) and output.get("source_retrieval"):
        response["source_retrieval"] = output["source_retrieval"]
    return consequence


# --- stdio framing (MCP: newline-delimited JSON-RPC 2.0) --------------------

def _reconfigure_streams() -> None:
    for stream, extra in ((sys.stdin, {}), (sys.stdout, {"newline": "\n"})):
        try:
            stream.reconfigure(encoding="utf-8", **extra)  # type: ignore[attr-defined]
        except Exception:
            pass


def _write(message: dict) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _send_result(message_id, result: dict) -> None:
    _write({"jsonrpc": "2.0", "id": message_id, "result": result})


def _send_error(message_id, code: int, text: str) -> None:
    _write({"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": text}})


# --- backend HTTP client ----------------------------------------------------

def _base_url() -> str:
    host = os.environ.get("PIE_ASSISTANT_HOST", "127.0.0.1")
    port = os.environ.get("PIE_ASSISTANT_PORT", "27631")
    return f"http://{host}:{port}"


def _backend_down_text(error: Exception) -> str:
    return (
        f"PIE backend not reachable at {_base_url()} ({type(error).__name__}: {error}). "
        f"Start it from the repository root with:\n"
        f"    python \"{BACKEND_RUNNER}\" start\n"
        f"or point this proxy elsewhere with PIE_ASSISTANT_HOST / PIE_ASSISTANT_PORT."
    )


def _http(method: str, path: str, payload: dict | None, timeout: float) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        _base_url() + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"backend returned {error.code}: {body}") from error


# --- projections ------------------------------------------------------------

def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]



PROTECTED_BRAIN_COORDINATES = (
    "constraint_identifiers",
    "types",
    "transaction_identity",
    "domain_id",
)
RESEARCH_DELTA_COORDINATES = (
    "model_role",
    "authority_owner",
    "closure_verdict",
    "residue_verdict",
    "witness_class",
)
TRANSACTIONS: dict[str, dict] = {}
ENGINE_STATES: dict[str, dict] = {}
PLANS: dict[str, dict] = {}
HOOK_THREADS: dict[str, dict] = {}
_XI_ROOT_CACHE: Path | None = None
ENGINE_PROJECTIONS: dict = {}


class _XiRecoveryError(ValueError):
    def __init__(self, engine_identity, reason):
        self.packet = {"verdict": "REOPEN_CURRENT", "operational_role": "construction_obligation",
                       "target": {"engine_identity": engine_identity}, "reason": reason,
                       "required_relation": "REGISTER_CURRENT_SAME_ENGINE_PROJECTION",
                       "knowledge_scope": "LOCAL_AND_EXPLICITLY_REGISTERED_PROJECTIONS_NOT_GLOBAL_XI_DELETION"}
        super().__init__(reason)
_UNIVERSAL_TRANSLATOR_CACHE = None

HOOK_THREAD_TYPES = (
    "intake_analysis",
    "pile_creation_analysis",
    "planning_contracts",
    "building",
    "testing",
    "celebration",
    "report_stop",
)

ENGINE_STAGE_ORDER = (
    "request_aperture",
    "invariants",
    "generic_engine",
    "variation",
    "field_equation",
    "dynamics",
    "expand",
    "select",
    "project",
    "close",
)


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _consequence_passed(result) -> bool:
    """Preserve the backend's pass face when orchestration wraps world output."""
    if isinstance(result, bool):
        return result
    if isinstance(result, dict):
        if result.get("success") is True or result.get("passed") is True:
            return True
        if result.get("success") is False or result.get("passed") is False:
            return False
        if "return_code" in result:
            return result.get("return_code") == 0
        token = str(
            result.get("verdict") or result.get("status") or result.get("result") or ""
        ).upper()
    else:
        token = str(result).upper()
    return token in {
        "PASS",
        "PASSED",
        "SUCCESS",
        "SUCCEEDED",
        "READY",
        "SEATED",
        "WORLD_CONFIRMED",
        "TESTS_PASSED",
    }


def _plugin_root() -> Path:
    """Installed code owns this identity; neither cwd nor data is a code root."""
    root = Path(__file__).resolve().parents[1]
    declared = os.environ.get("PLUGIN_ROOT")
    if declared and Path(declared).resolve() != root:
        raise RuntimeError(f"PLUGIN_ROOT disagrees with installed PIE code: {declared} != {root}")
    return root


def _bundled_file(relative: str) -> Path:
    root = _plugin_root()
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise RuntimeError(f"missing/escaped bundled PIE component: {relative}; rebuild/install the plugin bundle")
    return path


def _bundled_workspace() -> Path:
    root = _plugin_root() / "runtime" / "PIE_v1.0" / "PIE_v2.0"
    _bundled_file("runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/forcing_map.py")
    return root


def _runtime_python() -> Path:
    local = _plugin_root() / "runtime.local.json"
    bindings = json.loads(local.read_text(encoding="utf-8")) if local.is_file() else {}
    path = Path(os.environ.get("PIE_RUNTIME_PYTHON") or bindings.get("python") or sys.executable).resolve()
    if not path.is_file():
        raise RuntimeError(f"PIE Python dependency is unavailable: {path}; configure PIE_RUNTIME_PYTHON")
    return path


def _workflow_api():
    """Load workflow joins from bundled code, never the data/receipt root."""
    fin = str(_bundled_workspace() / "Fin")
    if fin not in sys.path:
        sys.path.insert(0, fin)
    from pie_runtime import workflow_runtime
    return workflow_runtime


def _native_capability_api():
    path = Path(__file__).with_name("pie_native_capabilities_v0_1.py")
    name = "pie_native_capabilities_" + hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def _backend_roots(*, timeout: float = 5.0) -> tuple[Path, Path, Path]:
    """Recover separate storage and admitted-source identities, never infer one from the other."""
    status = _http("GET", "/status", None, timeout=timeout)
    index_path = ((status.get("lemma_cache") or {}).get("index_path")) or (
        (status.get("derivation_atlas") or {}).get("index_path")
    )
    bindings = status.get("path_bindings") or {}
    run_raw = bindings.get("run_root")
    if not run_raw and index_path:
        run_raw = str(Path(str(index_path)).resolve().parents[1])
    if not run_raw:
        raise RuntimeError("PIE backend exposes no explicit/durable storage binding")
    run_root = Path(str(run_raw)).resolve()
    # Compatibility with a service started before this packaging repair: source
    # anchors, not the receipt directory, determine its admitted working tree.
    reference = status.get("system_reference") or {}
    core = (reference.get("core") or {}).get("path")
    operators = (reference.get("operators") or {}).get("path")
    v1_raw = bindings.get("pie_v1_root") or (str(Path(str(core)).parent.parent) if core else None)
    if not v1_raw:
        raise RuntimeError("PIE backend exposes no source binding; storage is not a source-root fallback")
    pie_v1 = Path(str(v1_raw)).resolve()
    workspace = Path(str(bindings.get("workspace_root") or pie_v1 / "PIE_v2.0")).resolve()
    if workspace.parent != pie_v1 or not workspace.is_dir():
        raise RuntimeError("inconsistent PIE v1/v2 source bindings")
    runtime_raw = bindings.get("runtime_root") or (
        str(Path(str(core)).resolve().parent.parent) if core else str(pie_v1)
    )
    runtime_v1 = Path(str(runtime_raw)).resolve()
    if core and Path(str(core)).resolve().parent != runtime_v1 / "core":
        raise RuntimeError("backend core disagrees with its source binding")
    if operators and Path(str(operators)).resolve().parent != runtime_v1 / "operators":
        raise RuntimeError("backend operators disagree with its source binding")
    return run_root, workspace, pie_v1


def _xi_root() -> Path:
    global _XI_ROOT_CACHE
    if _XI_ROOT_CACHE is None:
        override = os.environ.get("PIE_HOST_XI_ROOT")
        if override:
            _XI_ROOT_CACHE = Path(override).resolve()
        else:
            run_root, _, _ = _backend_roots()
            _XI_ROOT_CACHE = run_root / "plugin-host-runtime"
    _XI_ROOT_CACHE.mkdir(parents=True, exist_ok=True)
    return _XI_ROOT_CACHE


def _xi_snapshot() -> dict:
    return {
        "schema": "pie_plugin_xi_heads_v0_1",
        "updated_at_ns": time.time_ns(),
        "transactions": TRANSACTIONS,
        "plans": PLANS,
        "engine_states": ENGINE_STATES,
        "hook_threads": HOOK_THREADS,
        "engine_projections": ENGINE_PROJECTIONS,
    }


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _xi_checkpoint(event_type: str, *, transaction_identity: str = "", payload=None) -> None:
    """Append a compact event and atomically replace the recoverable heads."""
    root = _xi_root()
    event = {
        "schema": "pie_plugin_xi_event_v0_1",
        "time_ns": time.time_ns(),
        "event_type": event_type,
        "transaction_identity": transaction_identity,
        "payload_digest": _digest(payload),
    }
    with (root / "events.jsonl").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(_canonical(event) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    _atomic_json(root / "heads.json", _xi_snapshot())


def _xi_recover() -> None:
    """Recover compact orchestration heads without opening raw backend receipts."""
    try:
        path = _xi_root() / "heads.json"
    except Exception:
        return
    if not path.exists():
        return
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if value.get("schema") != "pie_plugin_xi_heads_v0_1":
        return
    for target, key in (
        (TRANSACTIONS, "transactions"),
        (PLANS, "plans"),
        (ENGINE_STATES, "engine_states"),
        (HOOK_THREADS, "hook_threads"),
        (ENGINE_PROJECTIONS, "engine_projections"),
    ):
        recovered = value.get(key)
        if isinstance(recovered, dict):
            target.clear()
            target.update(recovered)


def _xi_resolve_engine(engine_identity: str, projection=None) -> dict:
    """Resolve a named projection; never discover stores or merge histories."""
    binding = projection or ENGINE_PROJECTIONS.get(engine_identity)
    local = ENGINE_STATES.get(engine_identity)
    if local is not None and not projection:
        return local
    if not binding:
        raise _XiRecoveryError(engine_identity, "NO_LOCAL_OR_REGISTERED_PROJECTION")
    try:
        source = binding["source"]
        path = Path(source["path"])
        if not path.is_absolute():
            raise ValueError("projection source requires an explicit absolute location")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != source["sha256"]:
            raise ValueError("registered projection source is stale")
        heads = json.loads(data)
        if heads.get("schema") != "pie_plugin_xi_heads_v0_1":
            raise ValueError("registered source is not an Xi heads projection")
        engine = heads["engine_states"][engine_identity]
        transaction_id = engine["transaction_identity"]
        transaction = heads["transactions"][transaction_id]
        plan_id = (engine.get("planning") or {}).get("plan_identity")
        if (binding["engine_identity"] != engine_identity or engine["engine_identity"] != engine_identity or
                binding["transaction_identity"] != transaction_id or transaction["transaction_identity"] != transaction_id or
                transaction.get("engine_identity") != engine_identity):
            raise ValueError("projection engine/transaction identity mismatch")
        if _digest(engine) != binding["engine_digest"] or _digest(transaction) != binding["transaction_digest"]:
            raise ValueError("projection selected head digest mismatch")
        if (engine["fixed_system_reference"]["anchor_hashes"] != transaction["anchor_hashes"] or
                transaction["anchor_hashes"] != binding["anchor_hashes"] or
                engine["lineage"]["parent_transaction"] != transaction_id or engine["lineage"]["parent_plan"] != plan_id):
            raise ValueError("projection frozen authority or parent lineage mismatch")
        domain = _validate_engine_domain(engine["mutable_domain_reference"])
        seed = {"transaction_identity": transaction_id, "question_sha256": transaction["question_sha256"],
                "domain": domain, "plan_identity": plan_id, "stage_order": ENGINE_STAGE_ORDER}
        if engine_identity != "pie-engine::" + _digest(seed)[:24] or engine["stage_order"] != list(ENGINE_STAGE_ORDER):
            raise ValueError("projection is not the content-derived ENGINE identity")
        selected = [(ENGINE_STATES, engine_identity, engine), (TRANSACTIONS, transaction_id, transaction)]
        if plan_id:
            bundle = heads["plans"][plan_id]
            if (bundle["plan"]["plan_identity"] != plan_id or not bundle.get("consumed_by_engine") or
                    bundle["transaction"]["transaction_identity"] != transaction_id or
                    _digest(bundle) != binding["plan_digest"] or
                    transaction.get("plan_identity") != plan_id or
                    engine["planning"]["projection_digest"] != bundle["plan"]["projection_digest"] or
                    bundle.get("plan_solution", {}).get("satisfiable") is not True or
                    bundle.get("plan_solution", {}).get("values", {}).get("plan_conjugacy_holds") is not True):
                raise ValueError("projection consumed plan lineage mismatch")
            selected.append((PLANS, plan_id, bundle))
        for target, identity, value in selected:
            if identity in target and target[identity] != value:
                raise ValueError("conflicting local history for " + identity)
        for target, identity, value in selected:
            target[identity] = value
        ENGINE_PROJECTIONS[engine_identity] = json.loads(json.dumps(binding))
        _xi_checkpoint("ENGINE_PROJECTION_REGISTERED", transaction_identity=transaction_id,
                       payload={"engine_identity": engine_identity, "projection": binding,
                                "relation": "SAME_BOUND_ENGINE_RECOVERY_NO_NEW_AUTHORITY"})
        return ENGINE_STATES[engine_identity]
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise _XiRecoveryError(engine_identity, str(error)) from error


def _hook_thread_public(thread: dict | None) -> dict:
    if not thread:
        return {
            "schema": "pie_hook_thread_v0_1",
            "state": "ABSENT",
        }
    return {
        "schema": "pie_hook_thread_v0_1",
        "thread_identity": thread.get("thread_identity"),
        "session_id": thread.get("session_id"),
        "turn_id": thread.get("turn_id"),
        "state": thread.get("state"),
        "process": thread.get("process"),
        "last_verdict": thread.get("last_verdict"),
        "enabled_edges": list(thread.get("enabled_edges") or []),
        "unmet_obligations": list(thread.get("unmet_obligations") or []),
        "new_authority": list(thread.get("new_authority") or []),
        "residue": {
            "local": list((thread.get("residue") or {}).get("local") or []),
            "child": list((thread.get("residue") or {}).get("child") or []),
            "carried": list((thread.get("residue") or {}).get("carried") or []),
        },
        "next_operation": thread.get("next_operation"),
        "event_count": len(thread.get("history") or []),
        "runtime_referents": thread.get("runtime_referents") or {},
        "completion_scope": thread.get("completion_scope"),
        "construction_continuation": thread.get("construction_continuation"),
    }


def _hook_event_record(thread: dict, event: str, payload) -> None:
    history = list(thread.get("history") or [])
    history.append(
        {
            "time_ns": time.time_ns(),
            "event": event,
            "payload_digest": _digest(payload),
        }
    )
    thread["history"] = history[-32:]
    thread["updated_at_ns"] = time.time_ns()


def _new_hook_thread(arguments: dict) -> dict:
    session_id = str(arguments.get("session_id") or "").strip()
    turn_id = str(arguments.get("turn_id") or "").strip()
    prompt = str(arguments.get("prompt") or "")
    identity = "pie-hook::" + _digest(
        {"session_id": session_id, "turn_id": turn_id, "prompt": prompt}
    )[:24]
    thread = {
        "schema": "pie_hook_thread_v0_1",
        "thread_identity": identity,
        "session_id": session_id,
        "turn_id": turn_id,
        "state": "ACTIVE",
        "process": "intake_analysis",
        "request_digest": _digest(prompt),
        "request_preview": prompt[:512],
        "last_verdict": "CLOSE_CURRENT",
        "enabled_edges": ["route_with_pie"],
        "unmet_obligations": [],
        "new_authority": [],
        "residue": {"local": [], "child": [], "carried": []},
        "next_operation": (
            "Route the request through PIE: use pie_plan_update for a staged core, "
            "operator, plugin, solver, or continuity change; otherwise use pie_route_task."
        ),
        "continuation_issued": False,
        "history": [],
    }
    _hook_event_record(thread, "UserPromptSubmit", {"prompt_digest": thread["request_digest"]})
    HOOK_THREADS[session_id] = thread
    _xi_checkpoint("HOOK_THREAD_OPENED", payload=_hook_thread_public(thread))
    return thread


def _hook_response_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        content = value.get("content")
        if isinstance(content, list):
            parts = [
                str(item.get("text"))
                for item in content
                if isinstance(item, dict) and item.get("type") == "text"
            ]
            if parts:
                return "\n".join(parts)
        return _canonical(value)
    return str(value or "")


def _hook_route_face(value) -> dict:
    """Recover the typed face emitted by pie_route_task without trusting prose."""
    if isinstance(value, dict):
        structured = value.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        if isinstance(value.get("routed_action"), dict):
            return value
    try:
        decoded = json.loads(_hook_response_text(value))
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}
    return decoded if isinstance(decoded, dict) else {}


def _hook_tool_leaf(name: str) -> str:
    return str(name or "").rsplit("__", 1)[-1]


def _hook_set_edge(
    thread: dict,
    *,
    process: str,
    edge: str | None,
    next_operation: str | None,
    verdict: str = "CLOSE_CURRENT",
) -> None:
    if process not in HOOK_THREAD_TYPES:
        raise ValueError(f"unknown PIE hook-thread process: {process}")
    thread["state"] = "ACTIVE"
    thread["process"] = process
    thread["last_verdict"] = verdict
    thread["enabled_edges"] = [edge] if edge else []
    thread["unmet_obligations"] = []
    thread["new_authority"] = []
    thread["next_operation"] = next_operation
    thread["continuation_issued"] = False


def _hook_apply_explicit_return(thread: dict, packet: dict) -> None:
    verdict = str(packet.get("verdict") or "").strip()
    if verdict not in {"CLOSE_CURRENT", "REOPEN_CURRENT", "CLOSE_AND_CARRY_CHILD"}:
        raise ValueError("hook return verdict must be a PIE closure verdict")
    thread["last_verdict"] = verdict
    thread["unmet_obligations"] = list(packet.get("unmet_obligations") or [])
    thread["new_authority"] = list(packet.get("new_authority") or [])
    residue = packet.get("residue") or {}
    for face in ("local", "child", "carried"):
        (thread["residue"])[face] = list(residue.get(face) or [])
    edges = list(packet.get("authorized_edges") or [])
    thread["enabled_edges"] = edges
    thread["continuation_issued"] = False
    if verdict == "CLOSE_AND_CARRY_CHILD":
        thread["process"] = "report_stop"
        thread["state"] = "WAITING_USER"
        thread["enabled_edges"] = []
        thread["next_operation"] = "Report the closed layer and carried child; do not execute it."
    elif verdict == "REOPEN_CURRENT":
        thread["reopen"] = {"target": packet.get("target"),
                            "reason": packet.get("reason") or (thread["unmet_obligations"] or ["UNLOCATED_REOPEN_REASON"])[0]}
        retry = packet.get("mechanical_retry") or {}
        lawful_retry = (
            bool(retry.get("named_correction"))
            and bool(retry.get("same_scope"))
            and bool(retry.get("same_authority"))
            and int(retry.get("remaining_budget") or 0) > 0
            and len(edges) == 1
        )
        if not lawful_retry:
            thread["process"] = "report_stop"
            thread["state"] = "WAITING_USER"
            thread["enabled_edges"] = []
            thread["next_operation"] = "Report the reopened obstruction and request direction."


def _is_test_invocation(command: str) -> bool:
    """Classify the executed program/arguments, not mentions of test filenames."""
    try:
        words = [word.strip("\"'") for word in shlex.split(command, posix=False)]
    except ValueError:
        return False
    if words and words[0] == "&": words = words[1:]
    if not words: return False
    executable = Path(words[0]).name.lower()
    if executable in {"pytest", "pytest.exe", "py.test"}: return True
    if not re.fullmatch(r"(?:python(?:\d+(?:\.\d+)?)?|py)(?:\.exe)?", executable): return False
    if "-c" in words: return False
    if "-m" in words:
        index = words.index("-m")
        return index + 1 < len(words) and words[index+1] in {"pytest", "unittest"}
    scripts = [word for word in words[1:] if not word.startswith("-")]
    return bool(scripts and Path(scripts[0]).suffix.lower() == ".py" and Path(scripts[0]).name.startswith("test_"))


def _hook_apply_tool_result(thread: dict, arguments: dict) -> None:
    tool_name = _hook_tool_leaf(str(arguments.get("tool_name") or ""))
    tool_input = arguments.get("tool_input") or {}
    tool_response = arguments.get("tool_response")
    response_text = _hook_response_text(tool_response)
    upper = response_text.upper()
    returned_face = _hook_route_face(tool_response)
    if returned_face.get('construction_continuation'):
        thread['construction_continuation'] = returned_face['construction_continuation']
    if tool_name in {"pie_route_task", "pie_prepare_request", "pie_derive_gap"}:
        route = _hook_route_face(tool_response)
        intake = route.get("intake") or {}
        next_action = route.get("next_action")
        if intake.get("status") == "CAPABILITY_GAP":
            thread["state"] = "WAITING_USER"
            thread["enabled_edges"] = []
            thread["next_operation"] = "Report the located capability gap and its source; do not repeat intake, run its catalogue printer, or substitute another tool. " + json.dumps(intake.get("gap") or {},ensure_ascii=False)
            return
        if intake.get("status") == "NEEDS_BINDINGS":
            thread["state"] = "WAITING_USER"
            thread["enabled_edges"] = []
            thread["next_operation"] = "Fill the returned PIE intake form; do not invent context.obligation. " + json.dumps(intake.get("form") or {}, ensure_ascii=False)
            return
        if tool_name == "pie_derive_gap" and (route.get("routed_action") or {}).get("derivation"):
            thread["state"] = "WAITING_USER"
            thread["enabled_edges"] = []
            thread["next_operation"] = "Report the returned derivation receipt and the remaining binding/verification obligations. Do not execute advisory proposals or automatically repeat generation."
            return
        if isinstance(next_action, dict):
            if not next_action.get("tool"):
                thread["state"] = "WAITING_USER"
                thread["enabled_edges"] = []
                thread["next_operation"] = json.dumps(next_action,ensure_ascii=False)
                return
            _hook_set_edge(thread,process="intake_analysis" if next_action.get("tool") == "pie_derive_gap" else "building",
                edge="consume_typed_next_action", next_operation=json.dumps(next_action,ensure_ascii=False))
            return
        action = route.get("routed_action")
        action = action if isinstance(action, dict) else {}
        admitted = route.get("admitted_files")
        admitted = admitted if isinstance(admitted, list) else []
        verdict = str(action.get("verdict") or "").upper()
        primitive = str(action.get("primitive") or "the routed primitive")
        forcing = action.get("forcing_recovery") or {}
        if forcing:
            thread["runtime_referents"] = {"active_cell_identity":(route.get("current_scope") or {}).get("active_cell_identity"),
                "contract_ids":forcing.get("survivors") or [], "domain_memory_head":forcing.get("domain_memory_head"),
                "certificate_scope":forcing.get("certificate_scope"), "gap":action.get("construction_gap") and (action["construction_gap"]).get("kind")}
        if forcing and forcing.get("verdict") in {"UNRESOLVED_OR","INCONSISTENT_PREMISES","PROTECTED_CORE_CONFLICT","UNENCODED_OR_UNBOUND_DEMAND"}:
            _hook_apply_explicit_return(thread,{"verdict":"REOPEN_CURRENT","unmet_obligations":[forcing["verdict"]]})
        elif forcing and forcing.get("survivors") and primitive != "the routed primitive":
            _hook_set_edge(thread,process="building",edge="execute_checked_contract",
                next_operation="Execute the selected source-bound contract only if current execution is authorized; then return its actual readout.")
        elif forcing:
            _hook_apply_explicit_return(thread,{"verdict":"REOPEN_CURRENT","unmet_obligations":[forcing.get("verdict") or "located constructor gap"]})
        elif verdict == "ACTUATION_REFUSED" or not admitted:
            _hook_set_edge(
                thread,
                process="intake_analysis",
                edge="compile_intake",
                next_operation=(
                    "Call pie_prepare_request with the current demand and source/domain bindings. "
                    "Use its returned form or compiled action; do not infer execution semantics "
                    f"from the legacy label {primitive}, or manufacture context.obligation."
                ),
            )
        else:
            _hook_set_edge(
                thread,
                process="building",
                edge="execute_bounded_action",
                next_operation=(
                    f"Execute {primitive} only inside the admitted boundary, then return its "
                    "consequence. A route-cache hit certifies only the route, not the action."
                ),
            )
    elif tool_name == "pie_execute_contract":
        route = _hook_route_face(tool_response)
        consequence = (route.get("routed_action") or {}).get("actual_consequence")
        if consequence:
            work = (tool_input.get("context") or {}).get("engine_work") or {}
            returned = route.get("engine_work_return") or {}
            if work and returned.get("status") == "BOUND_ACTUAL_RETURN":
                cell = (route.get("current_scope") or {}).get("active_cell_identity")
                engine = ENGINE_STATES.get(str(work.get("engine_identity") or ""))
                if cell and engine and engine.get("status") == "RUNNING":
                    thread.setdefault("operation_parents", {})[cell] = {
                        "engine_identity": engine["engine_identity"],
                        "transaction_identity": engine["transaction_identity"],
                        "work_identity": work["work_identity"], "stage": work["stage"]}
            action = {"tool":"pie_return_result","arguments":{
                "active_cell_identity":(route.get("current_scope") or {}).get("active_cell_identity"),
                "files_changed":[], "result":consequence, "unexpected_residue":[]}}
            _hook_set_edge(thread,process="testing",edge="return_consequence",
                next_operation=json.dumps(action,ensure_ascii=False))
        else:
            _hook_apply_tool_result(thread,dict(arguments,tool_name="pie_route_task"))
    elif tool_name == "pie_plan_update":
        _hook_set_edge(
            thread,
            process="planning_contracts",
            edge="start_engine",
            next_operation="Call pie_engine_start with the returned plan_identity.",
        )
    elif tool_name == "pie_engine_start":
        _hook_set_edge(
            thread,
            process="planning_contracts",
            edge="advance_engine",
            next_operation="Advance the current PIE ENGINE stage exactly once.",
        )
    elif tool_name == "pie_engine_step":
        stage = str(tool_input.get("stage") or "")
        if '"STATUS": "AWAITING_RETURN"' in upper or "CALL PIE_RETURN_RESULT" in upper:
            _hook_set_edge(
                thread,
                process="testing",
                edge="return_consequence",
                next_operation="Call pie_return_result; do not execute a carried child.",
            )
        else:
            _hook_set_edge(
                thread,
                process="planning_contracts",
                edge="advance_engine",
                next_operation=f"Advance the next PIE ENGINE stage after {stage or 'the current stage'}.",
            )
    elif tool_name == "pie_return_result":
        if "CLOSE_AND_CARRY_CHILD" in upper:
            _hook_apply_explicit_return(
                thread,
                {
                    "verdict": "CLOSE_AND_CARRY_CHILD",
                    "residue": {"child": ["child recorded by PIE return"]},
                },
            )
        elif "REOPEN_CURRENT" in upper:
            _hook_apply_explicit_return(thread, {"verdict": "REOPEN_CURRENT"})
        elif "CLOSE_CURRENT" in upper:
            cell = str(tool_input.get("active_cell_identity") or "")
            parent = (thread.get("operation_parents") or {}).pop(cell, None)
            engine = ENGINE_STATES.get((parent or {}).get("engine_identity"))
            if (parent and engine and engine.get("status") == "RUNNING"
                    and not tool_input.get("transaction")
                    and engine.get("current_stage") == parent["stage"]
                    and parent["work_identity"] in (engine.get("work_returns") or {})):
                thread["completion_scope"] = {"role": "OPERATION_COMPLETE_PARENT_RUNNING", **parent}
                _hook_set_edge(thread, process="planning_contracts", edge="resume_bound_parent",
                    next_operation="The bound operation closed; its actual return is retained. "
                    "Resume the same authorized parent ENGINE " + parent["engine_identity"] +
                    " at " + parent["stage"] + "; do not treat stage advancement as execution or start exterior residue.")
            elif tool_input.get("completion_role", "CURRENT_OPERATION") != "CURRENT_REQUEST":
                thread["completion_scope"] = {"role": "OPERATION_COMPLETE_REQUEST_COMPLETION_UNASSERTED"}
                _hook_set_edge(thread, process="report_stop", edge=None,
                    next_operation="The routed operation closed. This does not establish completion "
                    "of the user request. Continue only already authorized work, or report the "
                    "bounded result; do not execute exterior residue.")
            else:
                thread["completion_scope"] = {"role": "CURRENT_CELL_CLOSED_NO_RUNNING_PARENT"}
                _hook_set_edge(
                    thread,
                    process="celebration",
                    edge="celebrate_and_report",
                    next_operation=(
                        "Report the certified completed layer, briefly celebrate it, and stop. "
                        "Do not start any surviving residue."
                    ),
                )
    elif tool_name == "apply_patch":
        _hook_set_edge(
            thread,
            process="building",
            edge="test_changed_surface",
            next_operation="Run the smallest admitted test or runtime witness for the changed surface.",
        )
    elif tool_name in {"Bash", "exec_command", "functions.exec_command"}:
        command = str(tool_input.get("command") or tool_input.get("cmd") or "")
        cell = (thread.get("runtime_referents") or {}).get("active_cell_identity")
        if cell and _is_test_invocation(command):
            _hook_set_edge(
                thread,
                process="testing",
                edge="return_consequence",
                next_operation="Return this observed test consequence through pie_return_result for " + cell + ".",
            )
    _hook_event_record(
        thread,
        "PostToolUse",
        {"tool": tool_name, "input": tool_input, "response_digest": _digest(tool_response)},
    )


def _hook_unique_edge(thread: dict) -> str | None:
    edges = list(thread.get("enabled_edges") or [])
    if (
        thread.get("state") == "ACTIVE"
        and thread.get("last_verdict") == "CLOSE_CURRENT"
        and not thread.get("unmet_obligations")
        and not thread.get("new_authority")
        and len(edges) == 1
    ):
        return str(edges[0])
    return None


def _hook_call_result(payload: dict, thread: dict | None) -> dict:
    public = _hook_thread_public(thread)
    # Codex decodes the text block as the hook contract, not structuredContent.
    # Keep orchestration metadata outside that bare, event-specific JSON.
    result = {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
        "structuredContent": payload,
        "_meta": {"pie_thread": public},
        "isError": False,
    }
    # Preserve the existing direct-call view for non-hook consumers.
    result.update(payload)
    return result


def _dispatch_hook_event(arguments: dict) -> dict:
    event = str(arguments.get("event") or "").strip()
    session_id = str(arguments.get("session_id") or "").strip()
    if not session_id:
        raise ValueError("pie_hook_dispatch requires session_id")
    if event == "UserPromptSubmit":
        thread = _new_hook_thread(arguments)
        # Invoke the compilation surface, rather than asking the LLM to create
        # predicates. Missing domain bindings are a form, not an empty route.
        prepared = _call_tool("pie_prepare_request", {"question": str(arguments.get("prompt") or " "),
            "scope":str(arguments.get("scope") or "factorio_mod_development"),
            "context":arguments.get("context") or {}})
        if not prepared.get("isError"):
            face = _hook_route_face(prepared)
            intake = face.get("intake") or {}
            thread["intake"] = intake
            if intake.get("status") == "CAPABILITY_GAP":
                _hook_apply_tool_result(thread,{"tool_name":"pie_prepare_request","tool_input":{},"tool_response":prepared})
            elif intake.get("status") == "NEEDS_BINDINGS":
                thread["state"] = "WAITING_USER"
                thread["enabled_edges"] = []
                thread["next_operation"] = "For ordinary work, fill this source-bound intake form; for a staged update use pie_plan_update. Do not write context.obligation manually. " + json.dumps(intake.get("form") or {},ensure_ascii=False)
            elif face.get("next_action"):
                thread["next_operation"] = json.dumps(face["next_action"],ensure_ascii=False)
            _xi_checkpoint("HOOK_INTAKE_COMPILED",payload=_hook_thread_public(thread))
        context = (
            f"PIE hook thread {thread['thread_identity']} opened at intake_analysis. "
            f"{thread['next_operation']}"
        )
        return _hook_call_result(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": context,
                }
            },
            thread,
        )

    thread = HOOK_THREADS.get(session_id)
    if thread is None:
        return _hook_call_result({}, None)

    if event == "PostToolUse":
        packet = arguments.get("return_packet")
        if isinstance(packet, dict):
            _hook_apply_explicit_return(thread, packet)
        else:
            _hook_apply_tool_result(thread, arguments)
        _xi_checkpoint("HOOK_THREAD_TOOL_RETURN", payload=_hook_thread_public(thread))
        context = (
            f"PIE hook thread is at {thread['process']}. "
            f"Next: {thread.get('next_operation') or 'return control to the user'}."
        )
        return _hook_call_result(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": context,
                }
            },
            thread,
        )

    if event in {"PostCompact", "SessionStart"}:
        pending = thread.get('construction_continuation')
        if pending:
            thread['next_operation'] = 'Recover pending construction without executing: ' + _canonical(pending.get('recovery'))
        _hook_event_record(thread, event, {"trigger": arguments.get("trigger")})
        _xi_checkpoint("HOOK_THREAD_RECOVERED", payload=_hook_thread_public(thread))
        return _hook_call_result(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": (
                        f"Recovered PIE hook thread {thread['thread_identity']} at "
                        f"{thread['process']}. Next: {thread.get('next_operation')}."
                    ),
                }
            },
            thread,
        )

    if event == "Stop":
        _hook_event_record(thread, event, {"stop_hook_active": arguments.get("stop_hook_active")})
        if bool(arguments.get("stop_hook_active")) and thread.get("continuation_issued"):
            if thread.get("process") == "celebration":
                thread["state"] = "TERMINAL"
                thread["process"] = "report_stop"
                thread["last_verdict"] = "CLOSE_CURRENT"
                thread["enabled_edges"] = []
                thread["next_operation"] = None
            else:
                thread["state"] = "WAITING_USER"
                thread["process"] = "report_stop"
                thread["enabled_edges"] = []
                thread["residue"]["local"].append(
                    "authorized continuation was issued but no new typed return arrived"
                )
                thread["next_operation"] = "Report the boundary and wait for user direction."
            _xi_checkpoint("HOOK_THREAD_STOPPED", payload=_hook_thread_public(thread))
            return _hook_call_result({}, thread)

        edge = _hook_unique_edge(thread)
        if edge:
            thread["continuation_issued"] = True
            _xi_checkpoint("HOOK_THREAD_CONTINUATION_AUTHORIZED", payload=_hook_thread_public(thread))
            return _hook_call_result(
                {
                    "decision": "block",
                    "reason": str(thread.get("next_operation") or edge),
                },
                thread,
            )

        if thread.get("state") == "ACTIVE":
            thread["state"] = "WAITING_USER"
            thread["process"] = "report_stop"
            thread["next_operation"] = "Report the present boundary and wait for user direction."
        _xi_checkpoint("HOOK_THREAD_STOPPED", payload=_hook_thread_public(thread))
        return _hook_call_result({}, thread)

    raise ValueError(f"unsupported PIE hook event: {event}")


def _normalize_route_inventory(context: dict, lineage: dict) -> dict:
    """Translate exact declared artifacts into the backend's PIE-v1-relative paths."""
    routed = dict(context)
    _, workspace, pie_v1_root = _backend_roots()
    workspace = workspace.resolve()
    pie_v1_root = pie_v1_root.resolve()
    raw_values: list = []
    for key in ("primary_artifact", "admitted_files", "changed_artifacts"):
        raw_values.extend(_as_list(context.get(key)))
    raw_values.extend(_as_list(lineage.get("source_artifacts")))

    implementation_root = context.get("implementation_root")
    implementation_path = None
    if implementation_root:
        candidate = Path(str(implementation_root))
        implementation_path = (
            candidate.resolve() if candidate.is_absolute() else (workspace / candidate).resolve()
        )

    recovered: list[tuple[int, str]] = []
    seen: set[str] = set()
    for raw in raw_values:
        candidate = Path(str(raw))
        candidates = [candidate.resolve()] if candidate.is_absolute() else [
            (workspace / candidate).resolve(),
            (pie_v1_root / candidate).resolve(),
        ]
        path = next((item for item in candidates if item.is_file()), None)
        if path is None:
            continue
        try:
            relative = path.relative_to(pie_v1_root).as_posix()
        except ValueError:
            continue
        if relative in seen:
            continue
        seen.add(relative)
        priority = 0 if implementation_path and path.is_relative_to(implementation_path) else 1
        recovered.append((priority, relative))

    admitted = [path for _, path in sorted(recovered, key=lambda row: row[0])[:6]]
    if admitted:
        routed["primary_artifact"] = admitted[0]
        routed["admitted_files"] = admitted
        routed["inventory_authority"] = "RECOVERED_EXACT_SOURCE_ARTIFACTS"
    return routed


def _compile_resident_projections(
    transaction: dict,
    *,
    phase: str,
    cell: dict | None = None,
) -> dict:
    """Project one transaction through every pile resident without merging owners."""
    transaction_id = str(transaction["transaction_identity"])
    anchors = _validate_anchor_hashes(transaction["anchor_hashes"])
    routed = (cell or {}).get("routed_action") or {}
    model_split = transaction.get("model_split") or {}
    z_solver = model_split.get("ZS") or {}
    common = {
        "transaction_identity": transaction_id,
        "phase": phase,
        "parent_recoverable": True,
    }
    projections = {
        "K_t": {
            **common,
            "owner": "PIE.core",
            "role": "CORE_LEGALITY",
            "parent_projection": "IDENTITY",
            "anchor_sha256": anchors["core_sha256"],
        },
        "O_t": {
            **common,
            "owner": "PIE.operators",
            "role": "OPERATOR_AUTHORITY",
            "parent_projection": "IDENTITY",
            "anchor_sha256": anchors["operators_sha256"],
        },
        "T_t": {
            **common,
            "owner": "PIE.tools",
            "role": "EXECUTABLE_SURFACE",
            "action_class": routed.get("action_class"),
            "primitive": routed.get("primitive"),
        },
        "A_t": {
            **common,
            "owner": "PIEplugin.orchestration",
            "role": "SCHEDULE_AND_TRANSACTION",
            "plan_identity": transaction.get("plan_identity"),
            "engine_identity": transaction.get("engine_identity"),
            "state": transaction.get("state"),
        },
        "B_t": {
            **common,
            "owner": "PIEplugin.BRAIN",
            "role": "MODEL_AND_CHECK",
            "ZP_projection_digest": transaction.get("plugin_projection_digest"),
            "ZS_owner": "PIEsolver.BRAIN",
            "ZS_parent": z_solver.get("solver_parent"),
            "domain_id": z_solver.get("domain_id"),
            "Align_B": bool(
                transaction.get("brain_alignment_verified")
                or transaction.get("brain_sync_verified")
            ),
        },
        "Xi_t": {
            **common,
            "owner": "PIEplugin.Xi",
            "role": "WRITE_AHEAD_RECOVERY",
            "journal_schema": "pie_plugin_xi_event_v0_1",
            "heads_schema": "pie_plugin_xi_heads_v0_1",
        },
    }
    return {
        "schema": "pie_six_resident_projection_v0_1",
        "transaction_identity": transaction_id,
        "coherent_transaction_identity": all(
            face["transaction_identity"] == transaction_id
            for face in projections.values()
        ),
        "projections": projections,
    }


def _refresh_resident_projections(
    transaction: dict,
    *,
    phase: str,
    cell: dict | None = None,
) -> None:
    # Xi may recover a pre-v0.7 head. Preserve it rather than fabricating the
    # absent anchors; the next properly begun transaction receives all seats.
    if not transaction.get("transaction_identity") or not isinstance(
        transaction.get("anchor_hashes"), dict
    ):
        transaction["resident_projection_residue"] = (
            "LEGACY_HEAD_MISSING_SIX_SEAT_ANCHORS"
        )
        return
    transaction["resident_projections"] = _compile_resident_projections(
        transaction,
        phase=phase,
        cell=cell,
    )


def _universal_translator_module():
    """Load the finished Epoch-10 translator as a BRAIN tool, not as authority."""
    global _UNIVERSAL_TRANSLATOR_CACHE
    path = _bundled_file("runtime/PIE_v1.0/PIE_v2.0/tools/run_pie_universal_translation_v0_1.py")
    source_bytes = path.read_bytes()
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    if (_UNIVERSAL_TRANSLATOR_CACHE is not None
            and getattr(_UNIVERSAL_TRANSLATOR_CACHE, "_pie_source_sha256", None) == source_sha256):
        return _UNIVERSAL_TRANSLATOR_CACHE
    spec = importlib.util.spec_from_file_location("pie_universal_translation_v0_1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load universal translator: {path}")
    module = importlib.util.module_from_spec(spec)
    exec(compile(source_bytes, str(path), "exec"), module.__dict__)
    module._pie_source_sha256 = source_sha256
    _UNIVERSAL_TRANSLATOR_CACHE = module
    return module


def _translate_packet(arguments: dict) -> dict:
    """Return a typed candidate packet; translation never grants commit authority."""
    mode = str(arguments.get("mode") or "operation")
    source_domain = arguments.get("source_domain")
    target_domain = arguments.get("target_domain")
    module = _universal_translator_module()
    registry = module.load_registry()
    if mode == "operation":
        query = str(arguments.get("query") or "").strip()
        if not query:
            raise ValueError("operation translation requires non-empty query")
        receipt = module.translate(registry, query, source_domain, target_domain)
    elif mode == "document":
        text = str(arguments.get("text") or "")
        if not text:
            raise ValueError("document translation requires non-empty text")
        receipt = module.tokenize_document(registry, text, source_domain, target_domain)
    else:
        raise ValueError("mode must be operation or document")

    packet = {
        "schema": "pie_brain_language_packet_v0_1",
        "owner": "PIEplugin.BRAIN.S_language",
        "authority": "RECORDED_NOT_GRADED_NO_COMMIT_AUTHORITY",
        "translation": receipt,
    }
    transaction_id = str(arguments.get("transaction_identity") or "")
    if transaction_id:
        record = TRANSACTIONS.get(transaction_id)
        if record is None:
            raise ValueError("unknown transaction_identity")
        record.setdefault("language_packets", []).append(
            {
                "packet_digest": _digest(packet),
                "receipt_sha256": receipt.get("receipt_sha256"),
                "verdict": receipt.get("verdict"),
            }
        )
        _refresh_resident_projections(record, phase="LANGUAGE_PACKET_RECORDED")
        _xi_checkpoint(
            "LANGUAGE_PACKET_RECORDED",
            transaction_identity=transaction_id,
            payload=packet,
        )
    packet["packet_digest"] = _digest(packet)
    return packet


def _validate_anchor_hashes(value) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ValueError("anchor_hashes must be an object")
    required = ("core_sha256", "operators_sha256", "pile_sha256")
    anchors: dict[str, str] = {}
    for key in required:
        candidate = str(value.get(key) or "").lower()
        if len(candidate) != 64 or any(character not in "0123456789abcdef" for character in candidate):
            raise ValueError(f"{key} must be a lowercase SHA-256 digest")
        anchors[key] = candidate
    return anchors


def _validate_engine_domain(value) -> dict:
    if not isinstance(value, dict):
        raise ValueError("domain must be an object")
    domain_id = str(value.get("domain_id") or "").strip()
    solver_parent = str(value.get("solver_parent") or "").strip()
    if not domain_id:
        raise ValueError("domain.domain_id must be non-empty")
    if not solver_parent:
        raise ValueError("domain.solver_parent must be non-empty")
    return {
        "domain_id": domain_id,
        "solver_parent": solver_parent,
        "memory_head": value.get("memory_head"),
        "grammar_ref": value.get("grammar_ref"),
    }


def _begin_transaction(
    *,
    scope: str,
    question: str,
    anchor_hashes: dict[str, str],
    context: dict,
    domain: dict | None = None,
) -> dict:
    seed = {
        "scope": scope,
        "question": question,
        "anchor_hashes": anchor_hashes,
        "context": context,
        "time_ns": time.time_ns(),
    }
    transaction_id = "pie-tx::" + _digest(seed)[:24]
    transaction = {
        "schema": "pie_plugin_update_transaction_v0_1",
        "transaction_identity": transaction_id,
        "state": "BEGIN",
        "scope": scope,
        "question_sha256": hashlib.sha256(question.encode("utf-8")).hexdigest(),
        "anchor_hashes": anchor_hashes,
        "brain_sync_verified": False,
        "orchestration_owner": "PIEplugin.orchestration",
        "brain_owner": "PIEplugin.BRAIN",
    }
    if domain is not None:
        transaction["model_split"] = {
            "ZP": {
                "owner": "PIEplugin.BRAIN",
                "role": "FROZEN_CERTIFIED_SYSTEM_REFERENCE",
                "update_law": "FROZEN_WITHIN_TRANSACTION",
            },
            "ZS": {
                "owner": "PIEsolver.BRAIN",
                "role": "MUTABLE_DOMAIN_RESEARCH_MODEL",
                "update_law": "RECOVERABLE_DESCENDANT_ONLY",
                **domain,
            },
            "chi": {
                "role": "TYPED_INVARIANT_COMPARISON_INTERFACE",
                "structural_equality_required": False,
            },
        }
    TRANSACTIONS[transaction_id] = dict(transaction)
    _refresh_resident_projections(TRANSACTIONS[transaction_id], phase="BEGIN_XI")
    _xi_checkpoint(
        "BEGIN_XI",
        transaction_identity=transaction_id,
        payload={"scope": scope, "anchors": anchor_hashes, "domain": domain},
    )
    return transaction


def _public_engine_state(engine: dict) -> dict:
    return json.loads(json.dumps(engine, ensure_ascii=False))


def _initialize_engine_state(
    *,
    transaction: dict,
    cell: dict,
    question: str,
    domain: dict,
    plan: dict | None = None,
) -> dict:
    """Create the typed PIE v1 ENGINE carrier without executing later stages."""
    transaction_id = str(transaction["transaction_identity"])
    plan_identity = (plan or {}).get("plan_identity")
    seed = {
        "transaction_identity": transaction_id,
        "question_sha256": transaction["question_sha256"],
        "domain": domain,
        "plan_identity": plan_identity,
        "stage_order": ENGINE_STAGE_ORDER,
    }
    engine_id = "pie-engine::" + _digest(seed)[:24]
    aperture = {
        "scope": cell.get("current_scope") or {},
        "obstruction": cell.get("active_obstruction") or {},
        "routed_action": cell.get("routed_action") or {},
        "admitted_files": cell.get("admitted_files") or [],
        "affected_interfaces": cell.get("affected_interfaces") or [],
    }
    planning = None
    plan_residue = []
    if plan is not None:
        planning = {
            "plan_identity": plan_identity,
            "projection_digest": plan.get("projection_digest"),
            "H": plan.get("H"),
            "Sigma_isotropic_digest": _digest(plan.get("Sigma_isotropic")),
            "Sigma_anisotropic_digest": _digest(plan.get("Sigma_anisotropic")),
            "J_H_digest": _digest(plan.get("J_H")),
        }
        plan_residue = list((plan.get("rho_H") or {}).get("items") or [])
    engine = {
        "schema": "pie_generic_engine_process_v0_2",
        "engine_identity": engine_id,
        "transaction_identity": transaction_id,
        "status": "RUNNING",
        "planning": planning,
        "stage_order": list(ENGINE_STAGE_ORDER),
        "current_stage": "invariants",
        "completed_stages": ["request_aperture"],
        "stage_records": {
            "request_aperture": {
                "attempts": 1,
                "decision": "ADVANCE",
                "result": aperture,
                "residue": plan_residue,
            }
        },
        "fixed_system_reference": {
            "model": "ZP",
            "mode": "FROZEN_WITHIN_TRANSACTION",
            "anchor_hashes": dict(transaction["anchor_hashes"]),
            "projection_digest": None,
        },
        "mutable_domain_reference": {
            "model": "ZS",
            "mode": "MUTABLE_RECOVERABLE_DESCENDANT",
            **domain,
        },
        "comparison_interface": {
            "name": "chi_d",
            "structural_equality_required": False,
            "alignment_law": "chi_d(ZS_t0)=H_t=chi_P(ZP_t)",
            "mutation_law": "DeltaZS_in_kernel_chi_d_requires_no_core_update",
        },
        "carried_residue": plan_residue,
        "lineage": {
            "parent_transaction": transaction_id,
            "parent_plan": plan_identity,
            "event_digests": [],
        },
        "next_operation": "supply the recovered invariant face to pie_engine_step",
    }
    ENGINE_STATES[engine_id] = engine
    transaction["engine_identity"] = engine_id
    transaction["engine_path"] = list(ENGINE_STAGE_ORDER)
    return engine


def _step_engine_state(
    *,
    engine_identity: str,
    stage: str,
    result,
    residue: list,
    decision: str,
    recovery_projection: dict | None = None,
) -> dict:
    engine = _xi_resolve_engine(engine_identity, recovery_projection)
    if engine.get("status") != "RUNNING":
        raise ValueError(f"ENGINE is not running: {engine.get('status')}")
    expected = str(engine.get("current_stage") or "")
    if stage != expected:
        raise ValueError(f"stage mismatch: expected {expected!r}, received {stage!r}")
    if decision not in {"ADVANCE", "REOPEN"}:
        raise ValueError("decision must be ADVANCE or REOPEN")
    work_identity = result.get("work_identity") if isinstance(result, dict) else None
    work_return = (engine.get("work_returns") or {}).get(work_identity) if work_identity else None
    if work_identity and (not work_return or work_return.get("stage") != stage):
        raise ValueError("stage claims an unbound or wrong-stage work return")

    _xi_checkpoint(
        "ENGINE_STEP_WRITE_AHEAD",
        transaction_identity=str(engine.get("transaction_identity") or ""),
        payload={"engine_identity": engine_identity, "stage": stage, "decision": decision},
    )

    record = (engine["stage_records"].get(stage) or {"attempts": 0})
    record = {
        "attempts": int(record.get("attempts") or 0) + 1,
        "decision": decision,
        "result": result,
        "residue": list(residue),
        "evidence_kind": ("BOUND_ACTUAL_TOOL_RETURN" if work_return
                          else "CALLER_SUPPLIED_STAGE_RESULT_NOT_DOMAIN_EXECUTION"),
    }
    engine["stage_records"][stage] = record
    event = {
        "engine_identity": engine_identity,
        "stage": stage,
        "attempt": record["attempts"],
        "decision": decision,
        "result_digest": _digest(result),
        "residue_digest": _digest(residue),
    }
    engine["lineage"]["event_digests"].append(_digest(event))
    for item in residue:
        if item not in engine["carried_residue"]:
            engine["carried_residue"].append(item)

    if decision == "REOPEN":
        engine["next_operation"] = f"resolve and resubmit {stage}"
        _xi_checkpoint(
            "ENGINE_STAGE_REOPENED",
            transaction_identity=str(engine.get("transaction_identity") or ""),
            payload=event,
        )
        return _public_engine_state(engine)

    if stage not in engine["completed_stages"]:
        engine["completed_stages"].append(stage)
    index = ENGINE_STAGE_ORDER.index(stage)
    if index + 1 < len(ENGINE_STAGE_ORDER):
        engine["current_stage"] = ENGINE_STAGE_ORDER[index + 1]
        engine["next_operation"] = (
            f"supply {engine['current_stage']} result to pie_engine_step"
        )
    else:
        engine["current_stage"] = None
        engine["status"] = "AWAITING_RETURN"
        engine["next_operation"] = "call pie_return_result; do not execute a child"
    _xi_checkpoint(
        "ENGINE_STAGE_COMMITTED",
        transaction_identity=str(engine.get("transaction_identity") or ""),
        payload=event,
    )
    return _public_engine_state(engine)


def _validate_planning_lineage(value) -> dict:
    if not isinstance(value, dict):
        raise ValueError("lineage must be an object")
    mappings = _as_list(value.get("mappings"))
    contracts = _as_list(value.get("contracts"))
    if not mappings:
        raise ValueError("lineage.mappings must contain at least one recovered map")
    if not contracts:
        raise ValueError("lineage.contracts must contain at least one recovered contract")
    return {
        "mappings": mappings,
        "contracts": contracts,
        "source_artifacts": _as_list(value.get("source_artifacts")),
    }


def _public_plan(plan: dict) -> dict:
    return {
        key: json.loads(json.dumps(value, ensure_ascii=False))
        for key, value in plan.items()
        if key != "model_source"
    }


def _compile_conjugate_plan(
    *,
    transaction: dict,
    cell: dict,
    request: str,
    lineage: dict,
    domain: dict,
) -> dict:
    """Compile request plus lineage into an executable isotropic/anisotropic plan."""
    transaction_id = str(transaction["transaction_identity"])
    anchors = _validate_anchor_hashes(transaction["anchor_hashes"])
    role_pairs = [
        {
            "coordinate": "model_role",
            "positive": "ZP_SYSTEM_REFERENCE",
            "negative": "ZS_DOMAIN_RESEARCH",
        },
        {
            "coordinate": "update_mode",
            "positive": "FROZEN_WITHIN_TRANSACTION",
            "negative": "MUTABLE_RECOVERABLE_DESCENDANT",
        },
        {
            "coordinate": "resident_authority",
            "positive": "BRAIN_MODEL_AND_CHECK",
            "negative": "ORCHESTRATION_SCHEDULE_AND_COMMIT",
        },
        {
            "coordinate": "successor_disposition",
            "positive": "PROMOTE_CERTIFIED_SUCCESSOR",
            "negative": "CARRY_TYPED_RESIDUE",
        },
    ]
    invariant = {
        "anchor_hashes": anchors,
        "engine_path": list(ENGINE_STAGE_ORDER),
        "comparison_interface": "chi_d",
        "alignment_law": "chi_d(ZS_t0)=H_t=chi_P(ZP_t)",
        "domain_id": domain["domain_id"],
        "transaction_identity": transaction_id,
    }
    sigma_isotropic = {
        "fixed_under_J_H": True,
        "invariant": invariant,
    }
    sigma_anisotropic = {
        "sign_under_J_H": -1,
        "role_pairs": role_pairs,
    }
    sigma_plus = {
        "orientation": 1,
        "required": [
            "freeze ZP within the transaction",
            "mutate only a recoverable ZS domain descendant",
            "compare ZP and ZS through chi_d",
            "keep BRAIN and orchestration authorities distinct",
            "return exactly one promotion-or-residue decision",
        ],
    }
    sigma_minus = {
        "orientation": -1,
        "forbidden": [
            "structurally equate ZP and ZS",
            "let a domain model rewrite ZP",
            "merge BRAIN with orchestration",
            "promote without world return and recoverable parent",
            "auto-execute carried residue or child",
        ],
    }
    j_h = {
        "involutive": True,
        "fixed": [
            "anchor_hashes",
            "engine_path",
            "comparison_interface",
            "domain_id",
            "transaction_identity",
        ],
        "swaps": role_pairs,
    }
    residue = list((cell.get("carried_residue") or {}).get("items") or [])
    if not cell.get("affected_interfaces"):
        residue.append("affected_interfaces_not_yet_derived")
    route_verdict = (cell.get("routed_action") or {}).get("verdict")
    if route_verdict and route_verdict != "ACTUATION_ADMITTED":
        residue.append(f"route_verdict:{route_verdict}")
    rho_h = {
        "typed": True,
        "items": list(dict.fromkeys(residue)),
        "law": "operational residue may survive exact carrier conjugacy",
    }
    plan_seed = {
        "transaction_identity": transaction_id,
        "request_sha256": hashlib.sha256(request.encode("utf-8")).hexdigest(),
        "lineage_digest": _digest(lineage),
        "invariant": invariant,
        "role_pairs": role_pairs,
    }
    plan_identity = "pie-plan::" + _digest(plan_seed)[:24]

    lines = [
        "from z3 import And, Bool, Int, Solver, String, StringVal, sat",
        "solver = Solver()",
        "plan_well_typed = Bool('plan_well_typed')",
        "invariant_preserved = Bool('invariant_preserved')",
        "rho_typed = Bool('rho_typed')",
        "solver.add(plan_well_typed)",
        "solver.add(invariant_preserved)",
        "solver.add(rho_typed)",
        "invariant_digest = String('invariant_digest')",
        f"solver.add(invariant_digest == StringVal({_digest(invariant)!r}))",
    ]
    variables = [
        "plan_well_typed",
        "invariant_preserved",
        "rho_typed",
        "invariant_digest",
    ]
    checks = ["plan_well_typed", "invariant_preserved", "rho_typed"]
    for index, pair in enumerate(role_pairs):
        iso = f"iso_{index}"
        aniso = f"aniso_{index}"
        plus = f"sigma_plus_{index}"
        minus = f"sigma_minus_{index}"
        j_plus = f"j_sigma_plus_{index}"
        jj_plus = f"jj_sigma_plus_{index}"
        lines.extend(
            [
                f"{iso} = Int('{iso}')",
                f"{aniso} = Int('{aniso}')",
                f"{plus} = Int('{plus}')",
                f"{minus} = Int('{minus}')",
                f"{j_plus} = Int('{j_plus}')",
                f"{jj_plus} = Int('{jj_plus}')",
                f"solver.add({iso} == 0)",
                f"solver.add({aniso} == 1)",
                f"solver.add({plus} == {iso} + {aniso})",
                f"solver.add({minus} == {iso} - {aniso})",
                f"solver.add({j_plus} == {minus})",
                f"solver.add({jj_plus} == {plus})",
            ]
        )
        variables.extend([iso, aniso, plus, minus, j_plus, jj_plus])
        checks.extend([f"{j_plus} == {minus}", f"{jj_plus} == {plus}"])
    lines.extend(
        [
            "plan_conjugacy_holds = Bool('plan_conjugacy_holds')",
            f"solver.add(plan_conjugacy_holds == And({', '.join(checks)}))",
        ]
    )
    variables.append("plan_conjugacy_holds")
    variable_items = ", ".join(f"{name!r}: {name}" for name in variables)
    lines.extend(
        [
            f"variables = {{{variable_items}}}",
            "if solver.check() == sat:",
            "    export_solution(solver=solver, variables=variables)",
            "else:",
            "    export_solution(satisfiable=False)",
        ]
    )
    model_source = "\n".join(lines) + "\n"
    plan = {
        "schema": "pie_conjugate_update_plan_v0_1",
        "plan_identity": plan_identity,
        "transaction_identity": transaction_id,
        "request_sha256": hashlib.sha256(request.encode("utf-8")).hexdigest(),
        "lineage": lineage,
        "lineage_digest": _digest(lineage),
        "H": invariant,
        "Sigma_isotropic": sigma_isotropic,
        "Sigma_anisotropic": sigma_anisotropic,
        "Sigma_plus": sigma_plus,
        "Sigma_minus": sigma_minus,
        "J_H": j_h,
        "rho_H": rho_h,
        "model_source": model_source,
        "model_source_sha256": hashlib.sha256(model_source.encode("utf-8")).hexdigest(),
        "satisfiable": None,
    }
    plan["projection_digest"] = _digest(plan)
    return plan


def _plan_update_result(arguments: dict) -> dict:
    request = str(arguments.get("request") or "").strip()
    if not request:
        return _error_result("pie_plan_update requires a non-empty request")
    scope = str(arguments.get("scope") or "pie_plugin_planning")
    context = arguments.get("context") or {}
    if not isinstance(context, dict):
        return _error_result("pie_plan_update context must be an object")
    try:
        anchors = _validate_anchor_hashes(arguments.get("anchor_hashes"))
        domain = _validate_engine_domain(arguments.get("domain"))
        if context.get("lineage_source"):
            _, _, field_root = _backend_roots()
            lineage = _workflow_api().lineage_from_return(context["lineage_source"], root=field_root)
            lineage = _validate_planning_lineage(lineage)
            lineage["source_binding"] = dict(context["lineage_source"])
            lineage["authority"] = "RECOVERED_SOURCE_RELATIONS_NOT_SEMANTIC_ENTAILMENT"
        else:
            supplied = arguments.get("lineage") or {}
            if isinstance(supplied, dict) and (not supplied.get("mappings") or not supplied.get("contracts")):
                return _text_result({
                    "status": "NEEDS_BINDINGS",
                    "operational_role": "construction_obligation",
                    "required_relation": "RECOVER_SOURCE_BOUND_PLANNING_LINEAGE",
                    "transaction_started": False,
                    "next_action": {"tool": "pie_prepare_request", "arguments": {
                        "question": "RecoverWorkflowLineage", "scope": scope}},
                    "required_values": ["pile_source", "operation_ids"],
                    "return_binding": "context.lineage_source selects /actual_results/0 in the successful execution_witness",
                    "authority": "source relations locate planning inputs; plan SAT does not prove their semantic adequacy",
                })
            lineage = _validate_planning_lineage(arguments.get("lineage"))
            lineage["authority"] = "CALLER_SUPPLIED_LINEAGE_NOT_SOURCE_CERTIFIED_BY_PLAN_SAT"
    except ValueError as error:
        return _error_result(str(error))

    transaction = _begin_transaction(
        scope=scope,
        question=request,
        anchor_hashes=anchors,
        context=context,
        domain=domain,
    )
    routed_context = _normalize_route_inventory(context, lineage)
    routed_context["pie_transaction"] = {
        "transaction_identity": transaction["transaction_identity"],
        "state": "PLANNING",
        "anchor_hashes": anchors,
    }
    routed_context["conjugate_planner"] = {
        "equation": "P_H(R,L)=(Sigma_iso,Sigma_aniso,Sigma_plus,Sigma_minus,H,J_H,rho_H)",
        "lineage_digest": _digest(lineage),
        "domain": domain,
    }
    payload = {
        "question": request,
        "context": routed_context,
        "scope": scope,
        "execute_tools": False,
    }
    try:
        receipt = _http("POST", "/query", payload, timeout=300.0)
    except (urllib.error.URLError, OSError) as error:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "PLAN_ROUTE_FAILED"
        return _error_result(_backend_down_text(error))
    except Exception as error:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "PLAN_ROUTE_FAILED"
        return _error_result(str(error))

    cell = _project_cell(scope, receipt)
    plan = _compile_conjugate_plan(
        transaction=transaction,
        cell=cell,
        request=request,
        lineage=lineage,
        domain=domain,
    )
    try:
        solution = _execute_plugin_projection(plan)
    except Exception as error:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "PLAN_Z3_FAILED"
        return _error_result(f"PIE conjugate plan execution failed: {error}")
    conjugacy_holds = (solution.get("values") or {}).get("plan_conjugacy_holds") is True
    if solution.get("satisfiable") is not True or not conjugacy_holds:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "PLAN_REJECTED"
        return _error_result("PIE conjugate plan did not satisfy its executable checks")

    transaction["plan_identity"] = plan["plan_identity"]
    transaction["plan_projection_digest"] = plan["projection_digest"]
    transaction["plan_conjugacy_verified"] = True
    bundle = {
        "plan": plan,
        "plan_solution": solution,
        "transaction": transaction,
        "cell": cell,
        "request": request,
        "domain": domain,
        "context": context,
        "consumed_by_engine": False,
    }
    PLANS[plan["plan_identity"]] = bundle
    record = TRANSACTIONS[transaction["transaction_identity"]]
    record.update(
        {
            "state": "PLANNED",
            "active_cell_identity": (cell.get("current_scope") or {}).get(
                "active_cell_identity"
            ),
            "plan_identity": plan["plan_identity"],
            "plan_projection_digest": plan["projection_digest"],
            "plan_solution_digest": solution["receipt_digest"],
            "plan_conjugacy_verified": True,
        }
    )
    _refresh_resident_projections(record, phase="PLANNED", cell=cell)
    _xi_checkpoint(
        "PLAN_COMPILED",
        transaction_identity=transaction["transaction_identity"],
        payload={
            "plan_identity": plan["plan_identity"],
            "projection_digest": plan["projection_digest"],
            "admitted_files": cell.get("admitted_files") or [],
        },
    )
    return _text_result(
        {
            "transaction": dict(record),
            "cell": cell,
            "planning": {
                "plan": _public_plan(plan),
                "solution": {
                    "satisfiable": solution.get("satisfiable"),
                    "plan_conjugacy_holds": conjugacy_holds,
                    "receipt_digest": solution.get("receipt_digest"),
                },
                "next_operation": "call pie_engine_start with plan_identity",
            },
        }
    )


def _start_engine_from_plan(arguments: dict) -> dict:
    plan_identity = str(arguments.get("plan_identity") or "").strip()
    bundle = PLANS.get(plan_identity)
    if bundle is None:
        return _error_result("unknown plan_identity; call pie_plan_update in this plugin session")
    if bundle.get("consumed_by_engine"):
        return _error_result("plan_identity has already started an ENGINE")
    solution = bundle["plan_solution"]
    if solution.get("satisfiable") is not True:
        return _error_result("stored plan is not satisfiable")
    if (solution.get("values") or {}).get("plan_conjugacy_holds") is not True:
        return _error_result("stored plan lacks verified conjugacy")

    transaction = bundle["transaction"]
    cell = bundle["cell"]
    plan = bundle["plan"]
    domain = bundle["domain"]
    transaction["plan_identity"] = plan_identity
    transaction["plan_projection_digest"] = plan["projection_digest"]
    transaction["plan_conjugacy_verified"] = True
    engine = _initialize_engine_state(
        transaction=transaction,
        cell=cell,
        question=bundle["request"],
        domain=domain,
        plan=plan,
    )
    plugin_projection = _compile_plugin_projection(transaction, cell)
    try:
        plugin_solution = _execute_plugin_projection(plugin_projection)
    except Exception as error:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = (
            "PLUGIN_Z3_EXECUTION_FAILED"
        )
        return _error_result(f"PIEplugin Z3 projection failed: {error}")

    engine["fixed_system_reference"]["projection_digest"] = plugin_projection[
        "projection_digest"
    ]
    engine["stage_records"]["invariants"] = {
        "attempts": 0,
        "decision": "PENDING",
        "result": {
            "anchor_hashes": transaction["anchor_hashes"],
            "plugin_projection_digest": plugin_projection["projection_digest"],
            "plan_identity": plan_identity,
            "domain_parent": domain["solver_parent"],
        },
        "residue": list(plan["rho_H"]["items"]),
    }
    bundle["consumed_by_engine"] = True
    record = TRANSACTIONS[transaction["transaction_identity"]]
    record.update(
        {
            "state": "ENGINE_RUNNING",
            "engine_identity": engine["engine_identity"],
            "engine_path": list(ENGINE_STAGE_ORDER),
            "engine_current_stage": engine["current_stage"],
            "plugin_projection_digest": plugin_projection["projection_digest"],
            "plugin_solution_digest": plugin_solution["receipt_digest"],
            "plugin_projection": plugin_projection,
            "plugin_solution": plugin_solution,
        }
    )
    _refresh_resident_projections(record, phase="ENGINE_RUNNING", cell=cell)
    _xi_checkpoint(
        "ENGINE_STARTED",
        transaction_identity=transaction["transaction_identity"],
        payload={
            "plan_identity": plan_identity,
            "engine_identity": engine["engine_identity"],
        },
    )
    return _text_result(
        {
            "transaction": dict(record),
            "cell": cell,
            "planning": {
                "plan_identity": plan_identity,
                "plan_projection_digest": plan["projection_digest"],
                "conjugacy_verified": True,
            },
            "brain": {
                "Z_plugin": plugin_projection,
                "Z_plugin_solution": plugin_solution,
                "Z_solver": {
                    "owner": "PIEsolver.BRAIN",
                    "state": "MUTABLE_DOMAIN_PARENT_DECLARED",
                    "domain": domain,
                },
                "Sync_B": False,
            },
            "engine": _public_engine_state(engine),
        }
    )


def _compile_plugin_projection(transaction: dict, cell: dict) -> dict:
    """Compile plugin-owned Z^P source for an isolated MCP-Solver process."""
    transaction_id = str(transaction["transaction_identity"])
    anchors = _validate_anchor_hashes(transaction["anchor_hashes"])
    routed = cell.get("routed_action") or {}
    obstruction = cell.get("active_obstruction") or {}
    residue = (cell.get("carried_residue") or {}).get("items") or []
    coordinates = {
        "constraint_identifiers": [
            value
            for value in (routed.get("action_class"), routed.get("primitive"))
            if value
        ],
        "types": {
            "command": "Cmd_A_to_B",
            "result": "Result_B_to_A",
            "comparison_interface": "chi_d",
        },
        "model_role": "ZP_SYSTEM_REFERENCE",
        "authority_owner": "PIEplugin.BRAIN",
        "transaction_identity": transaction_id,
        "closure_verdict": "OPEN",
        "residue_verdict": "CARRIED" if residue else "NONE",
        "witness_class": obstruction.get("selected") or "UNRESOLVED",
    }
    model_split = transaction.get("model_split") or {}
    if model_split:
        coordinates.update(
            {
                "engine_path": transaction.get("engine_path") or [],
                "system_model_mode": (model_split.get("ZP") or {}).get("update_law"),
                "domain_model_mode": (model_split.get("ZS") or {}).get("update_law"),
                "domain_id": (model_split.get("ZS") or {}).get("domain_id"),
                "structural_equality_required": False,
            }
        )
    if transaction.get("plan_identity"):
        coordinates.update(
            {
                "plan_identity": transaction.get("plan_identity"),
                "plan_projection_digest": transaction.get("plan_projection_digest"),
                "plan_conjugacy_verified": transaction.get(
                    "plan_conjugacy_verified", False
                ),
            }
        )

    lines = [
        "from z3 import Bool, Solver, String, StringVal, sat",
        "solver = Solver()",
        "plugin_projection_well_typed = Bool('plugin_projection_well_typed')",
        "solver.add(plugin_projection_well_typed)",
    ]
    variable_names = ["plugin_projection_well_typed"]
    # The transaction remains frozen; the supported core laws are predicates,
    # not metadata string-equality substitutes for forcing recovery.
    workspace = _bundled_workspace()
    pie_root = workspace.parent
    core_paths = [pie_root / "core" / name for name in (
        "TYPED_OPERATOR_RING_v0_36_RECOVERABLE_UNDERSTANDING.txt",
        "TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt",
    )]
    # Retained parent bytes keep an already-frozen transaction recoverable.
    if any(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == anchors["core_sha256"]
           for path in core_paths):
        fin_path = str(workspace / "Fin")
        if fin_path not in sys.path:
            sys.path.insert(0, fin_path)
        from pie_runtime.forcing_map import protected_projection_source
        lines.append(protected_projection_source())
        variable_names.extend(["candidate_is_meta", "candidate_route", "candidate_is_description", "candidate_has_actual_return", "candidate_enacts_change"])
        coordinates["protected_law_coverage"] = ["candidate_level_separation", "description_execution_separation", "returned_ancestry_before_enactment"]
    for key, value in anchors.items():
        symbol = f"anchor_{key.removesuffix('_sha256')}"
        variable_names.append(symbol)
        lines.append(f"{symbol} = String({symbol!r})")
        lines.append(f"solver.add({symbol} == StringVal({value!r}))")
    for key, value in coordinates.items():
        symbol = f"coord_{key}"
        variable_names.append(symbol)
        rendered = _canonical(value)
        lines.append(f"{symbol} = String({symbol!r})")
        lines.append(f"solver.add({symbol} == StringVal({rendered!r}))")
    variable_items = ", ".join(f"{name!r}: {name}" for name in variable_names)
    lines.extend(
        [
            f"variables = {{{variable_items}}}",
            "if solver.check() == sat:",
            "    export_solution(solver=solver, variables=variables)",
            "else:",
            "    export_solution(satisfiable=False)",
        ]
    )
    model_source = "\n".join(lines) + "\n"
    projection = {
        "schema": "pie_plugin_z3_projection_v0_1",
        "owner": "PIEplugin.BRAIN",
        "transaction_identity": transaction_id,
        "anchor_hashes": anchors,
        "typed_coordinates": coordinates,
        "model_source": model_source,
        "model_source_sha256": hashlib.sha256(model_source.encode("utf-8")).hexdigest(),
        "satisfiable": None,
    }
    projection["projection_digest"] = _digest(projection)
    return projection


def _plugin_solver_runtime() -> dict:
    """Recover the modified MCP-Solver runtime declared by this plugin."""
    plugin_root = _plugin_root()
    config_path = plugin_root / ".mcp.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    solver_root = plugin_root / "runtime" / "tools" / "mcp-solver-v3"
    runtime_python = _runtime_python()
    required = {
        "mcp_config": config_path,
        "solver_python": runtime_python,
        "solver_root": solver_root,
        "environment_source": solver_root / "src" / "mcp_solver" / "z3" / "environment.py",
        "model_manager_source": solver_root / "src" / "mcp_solver" / "z3" / "model_manager.py",
    }
    missing = [name for name, path in required.items() if not path.exists()]
    if missing:
        raise RuntimeError(
            "modified MCP-Solver runtime is incomplete: " + ", ".join(missing)
        )
    source_hashes = {
        name: hashlib.sha256(path.read_bytes()).hexdigest()
        for name, path in required.items()
        if name.endswith("_source")
    }
    return {
        "executable": str(runtime_python),
        "python": str(runtime_python),
        "cwd": str(solver_root),
        "src": str(solver_root / "src"),
        "source_hashes": source_hashes,
        "runtime_fingerprint": _digest(source_hashes),
    }


def _execute_plugin_projection(projection: dict) -> dict:
    """Execute Z^P in the handoff-derived MCP-Solver Z3 runtime."""
    model_source = str(projection.get("model_source") or "")
    model_source_sha256 = hashlib.sha256(model_source.encode("utf-8")).hexdigest()
    if model_source_sha256 != projection.get("model_source_sha256"):
        raise RuntimeError("plugin Z3 source digest changed before execution")
    runtime = _plugin_solver_runtime()
    runner = (
        "import json,sys\n"
        "payload=json.load(sys.stdin)\n"
        "sys.path.insert(0,payload['solver_src'])\n"
        "from mcp_solver.z3.environment import execute_z3_code\n"
        "result=execute_z3_code(payload['model_source'], "
        "timeout=float(payload.get('timeout', 30.0)))\n"
        "json.dump(result,sys.stdout,ensure_ascii=False,sort_keys=True)\n"
    )
    completed = subprocess.run(
        [runtime["python"], "-c", runner],
        input=json.dumps({"model_source": model_source, "timeout": 30.0, "solver_src": runtime["src"]}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=runtime["cwd"],
        env={**os.environ, "PYTHONPATH": runtime["src"]},
        timeout=45.0,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            "modified MCP-Solver Z3 execution failed: " + completed.stderr.strip()
        )
    try:
        executed = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError("modified MCP-Solver returned non-JSON output") from error
    solution = executed.get("solution") or {}
    if executed.get("status") != "success" or not solution:
        raise RuntimeError(
            "modified MCP-Solver did not return an executable Z3 solution: "
            + str(executed.get("error") or executed.get("status"))
        )
    receipt = {
        "schema": "pie_plugin_executable_z3_receipt_v0_1",
        "execution_engine": "mcp_solver.z3.environment.execute_z3_code",
        "runtime": "handoff-derived custom MCP-Solver v3 Z3",
        "runtime_executable": runtime["executable"],
        "runtime_fingerprint": runtime["runtime_fingerprint"],
        "runtime_source_hashes": runtime["source_hashes"],
        "model_source_sha256": model_source_sha256,
        "status": executed.get("status"),
        "satisfiable": solution.get("satisfiable"),
        "values": solution.get("values") or {},
        "execution_time": executed.get("execution_time"),
    }
    receipt["receipt_digest"] = _digest(receipt)
    receipt["model_digest"] = receipt["receipt_digest"]
    return receipt



def _decode_z3_value(value):
    if not isinstance(value, str):
        return value
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        inner = value[1:-1]
        if inner[:1] in {"[", "{", '"'}:
            try:
                return json.loads(inner)
            except (TypeError, ValueError):
                pass
        return inner
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


def _normalize_solved_projection(solution: dict) -> dict:
    values = solution.get("values") or {}
    anchors = solution.get("anchor_hashes")
    if not isinstance(anchors, dict):
        anchors = {
            "core_sha256": _decode_z3_value(values.get("anchor_core")),
            "operators_sha256": _decode_z3_value(values.get("anchor_operators")),
            "pile_sha256": _decode_z3_value(values.get("anchor_pile")),
        }
    coordinates = solution.get("typed_coordinates")
    if not isinstance(coordinates, dict):
        coordinates = {
            key.removeprefix("coord_"): _decode_z3_value(value)
            for key, value in values.items()
            if key.startswith("coord_")
        }
    return {
        "satisfiable": solution.get("satisfiable"),
        "anchor_hashes": anchors,
        "typed_coordinates": coordinates,
        "model_digest": solution.get("model_digest"),
    }

def _verify_brain_sync(
    *,
    transaction: dict,
    solver_projection: dict,
) -> dict:
    """Check fixed-point alignment and expose research delta without equating models."""
    mismatches: list[str] = []
    transaction_id = str(transaction.get("transaction_identity") or "")
    retained = TRANSACTIONS.get(transaction_id) or {}
    plugin_projection = retained.get("plugin_projection") or {}
    plugin_solution = retained.get("plugin_solution") or {}
    plugin_solved = _normalize_solved_projection(plugin_solution)
    solver_solved = _normalize_solved_projection(solver_projection)
    if not transaction_id:
        mismatches.append("transaction_identity_missing")
    if plugin_projection.get("transaction_identity") != transaction_id:
        mismatches.append("plugin_transaction_mismatch")
    if plugin_projection.get("owner") != "PIEplugin.BRAIN":
        mismatches.append("plugin_projection_owner_mismatch")
    if plugin_solution.get("execution_engine") != "mcp_solver.z3.environment.execute_z3_code":
        mismatches.append("plugin_projection_not_executed_by_z3")
    if plugin_solution.get("model_source_sha256") != plugin_projection.get(
        "model_source_sha256"
    ):
        mismatches.append("plugin_executed_source_mismatch")
    if plugin_solution.get("status") != "success":
        mismatches.append("plugin_execution_failed")
    if plugin_solved.get("satisfiable") is not True:
        mismatches.append("plugin_projection_not_sat")
    if solver_solved.get("satisfiable") is not True:
        mismatches.append("solver_projection_not_sat")

    expected_anchors = transaction.get("anchor_hashes") or {}
    if plugin_projection.get("anchor_hashes") != expected_anchors:
        mismatches.append("plugin_anchor_mismatch")
    if plugin_solved.get("anchor_hashes") != expected_anchors:
        mismatches.append("plugin_solution_anchor_mismatch")
    if solver_solved.get("anchor_hashes") != expected_anchors:
        mismatches.append("solver_anchor_mismatch")

    plugin_coordinates = plugin_projection.get("typed_coordinates") or {}
    plugin_solution_coordinates = plugin_solved.get("typed_coordinates") or {}
    solver_coordinates = solver_solved.get("typed_coordinates") or {}
    for coordinate in PROTECTED_BRAIN_COORDINATES:
        expected = plugin_coordinates.get(coordinate)
        if plugin_solution_coordinates.get(coordinate) != expected:
            mismatches.append(f"plugin_solution_coordinate_mismatch:{coordinate}")
        if solver_coordinates.get(coordinate) != expected:
            mismatches.append(f"solver_invariant_mismatch:{coordinate}")

    research_delta = {
        coordinate: {
            "ZP": plugin_solution_coordinates.get(coordinate),
            "ZS": solver_coordinates.get(coordinate),
        }
        for coordinate in RESEARCH_DELTA_COORDINATES
        if solver_coordinates.get(coordinate)
        != plugin_solution_coordinates.get(coordinate)
    }

    solver_owner = solver_coordinates.get("authority_owner")
    if solver_owner == plugin_solution_coordinates.get("authority_owner"):
        mismatches.append("brain_authority_owners_collapsed")

    verified = not mismatches
    result = {
        "schema": "pie_brain_sync_result_v0_1",
        "transaction_identity": transaction_id,
        "Align_B": verified,
        "Sync_B": verified,
        "mismatches": mismatches,
        "I_PS": research_delta,
        "plugin_projection_digest": plugin_projection.get("projection_digest"),
        "solver_projection_digest": solver_solved.get("model_digest"),
        "structural_equality_required": False,
        "decision": "ALIGNMENT_VERIFIED" if verified else "CARRY_ALIGNMENT_RESIDUE",
        "promotion_gate": (
            "AWAIT_WORLD_CERTIFICATION" if verified else "BLOCKED_BY_ALIGNMENT"
        ),
    }
    if transaction_id in TRANSACTIONS:
        TRANSACTIONS[transaction_id]["brain_sync_verified"] = verified
        TRANSACTIONS[transaction_id]["brain_alignment_verified"] = verified
        TRANSACTIONS[transaction_id]["brain_sync_result"] = result
        TRANSACTIONS[transaction_id]["state"] = (
            "BRAIN_ALIGNED" if verified else "BRAIN_ALIGNMENT_RESIDUE"
        )
        _refresh_resident_projections(
            TRANSACTIONS[transaction_id],
            phase=TRANSACTIONS[transaction_id]["state"],
        )
        _xi_checkpoint(
            "BRAIN_ALIGNMENT_CHECKED",
            transaction_identity=transaction_id,
            payload=result,
        )
    return result

def _project_status(status: dict) -> dict:
    return {
        "schema": "pie-host-status-v0.1",
        "backend_url": _base_url(),
        "state": status.get("state"),
        "installed_capability_discovery": {"tool": "pie_tools", "arguments": {"action": "list"}},
        "agent_coordination": ["pie_agent_bind", "pie_agent_dispatch", "pie_agent_status"],
        "project_coordination": ["pie_project_create", "pie_project_state", "pie_project_claim", "pie_project_products", "pie_project_contribution"],
        "workflow_entry_skills": ["pie-tools", "pie-agents", "pie-plan", "pie-paper"],
        "paper_workflow": {"tool": "pie_paper", "arguments": {}},
        "pie_core": status.get("pie_core"),
        "qwen_generation": status.get("qwen_generation"),
        "pid": status.get("pid"),
        "tool_policy": status.get("tool_policy"),
        "factorio_world_attached": status.get("factorio_world_attached"),
        "lemma_cache": status.get("lemma_cache"),
        "derivation_atlas": status.get("derivation_atlas"),
        "derivation_atlas_monitor": status.get("derivation_atlas_monitor"),
    }


def _project_cell(scope: str, receipt: dict) -> dict:
    pie_v1 = receipt.get("pie_v1") or {}
    failure = pie_v1.get("failure") or {}
    tool_route = pie_v1.get("tool_route") or {}
    boundary = receipt.get("cell_boundary") or {}
    warden = receipt.get("warden") or {}
    lemma = receipt.get("lemma_cache") or {}
    consequence = receipt.get("actual_consequence") or {}
    output = (consequence.get("actual_results") or [None])[-1]
    next_action = receipt.get("next_action")
    witness = consequence.get("execution_witness")
    if (isinstance(output, dict) and output.get("port") == "AssistedPlanDraft"
            and output.get("plan_drafted") is True and consequence.get("passed") is True
            and isinstance(witness, dict) and witness.get("path") and witness.get("sha256")):
        next_action = {"tool": "pie_prepare_request", "arguments": {
            "question": "SavePlan", "scope": scope,
            "context": {"intake": {"schema_id": "pie.intake.save_plan", "values": {
                "draft_source": dict(witness, pointer="/actual_results/" + str(len(consequence["actual_results"])-1))}}}}}
    if len(json.dumps(output, ensure_ascii=False).encode("utf-8")) > 16384:
        output = {"source": consequence.get("execution_witness"),
                  "pointer": "/actual_results/" + str(len(consequence["actual_results"])-1),
                  "status": "SOURCE_BOUND_OUTPUT_EXCEEDS_INLINE_APERTURE"}

    admitted_files = list(boundary.get("admitted_files") or ())[:6]
    affected_interfaces = list(boundary.get("affected_interfaces") or ())[:12]

    carried_residue: list = []
    for item in _as_list(warden.get("residue")) + _as_list(tool_route.get("carried_residue")):
        if item and item not in carried_residue:
            carried_residue.append(item)

    lemma_verdict = lemma.get("verdict")
    stopping = (
        "perform one routed action inside the admitted file boundary; return the consequence; "
        "do not execute any surviving residue or child without a new user authorization"
    )

    return {
        "current_scope": {
            "label": boundary.get("scope") or scope,
            "authority": boundary.get("scope_authority") or "CALLER_DECLARED_HOST_SCOPE",
            "active_cell_identity": boundary.get("active_cell_identity") or receipt.get("cell_id"),
        },
        "active_obstruction": {
            "selected": failure.get("primary_obstruction"),
            "selection_authority": "PIE_ROUTE_PRIMARY_NOT_ONLY_LIVE_OBSTRUCTION",
        },
        "routed_action": {
            "action_class": failure.get("next_action_class"),
            "routed_surface": tool_route.get("routed_surface"),
            "primitive": tool_route.get("primitive"),
            "verdict": tool_route.get("verdict"),
            "certificate_scope": (receipt.get("authority") or {}).get("certificate_scope"),
            "forcing_recovery": receipt.get("forcing_recovery"),
            "contract_location": receipt.get("contract_location"),
            "composition": receipt.get("composition"),
            "lemma_cache": {key:value for key,value in lemma.items() if key in {
                "verdict", "qwen_faces_generated", "execution_certified", "certificate_scope"}},
            "construction_gap": receipt.get("construction_gap"),
            "construction_check": ({
                "construction_state": receipt["construction_check"].get("construction_state"),
                "ratio_closure": (receipt["construction_check"].get("ratio_compile") or {}).get("closure"),
                "verdict": receipt["construction_check"].get("verdict"),
            } if receipt.get("construction_check") else None),
            "construction_return": ({key:value for key,value in receipt["construction_return"].items()
                                     if key in {"closure","witness","carried_residue"}}
                                    if receipt.get("construction_return") else None),
            "actual_consequence": (({key:value for key,value in consequence.items()
                                    if key in {"contract_identity","passed","scope","observed_values","readout_verdict","execution_witness","executed_step_count","produced_artifacts","construction_source"}}
                                    | {"output": output}) if consequence else None),
            "derivation": receipt.get("derivation"),
        },
        "intake": receipt.get("intake"),
        "construction_continuation": receipt.get("construction_continuation"),
        "next_action": next_action,
        "admitted_files": admitted_files,
        "declared_output_files": list(boundary.get("declared_output_files") or ()),
        "effect_residue": list(boundary.get("effect_residue") or ()),
        "work_cone": boundary.get("work_cone"),
        "affected_interfaces": affected_interfaces,
        "stopping_condition": {
            "text": stopping,
            "authority": boundary.get("budget_authority") or "CODEX_HOST_POLICY_NOT_PIE_INVARIANT",
            "enforced": False,
        },
        "carried_residue": {
            "items": carried_residue,
            "closure_law": "RESIDUE_MAY_SURVIVE_A_VALID_CLOSED_WITH_RESIDUE_RESULT",
            "warden_verdict": warden.get("verdict"),
            "lemma_cache_verdict": lemma_verdict,
        },
    }


# --- tools ------------------------------------------------------------------

TOOLS = [
    {
        "name": "pie_hook_dispatch",
        "description": (
            "Advance or stop one durable PIE orchestration thread from a Codex lifecycle "
            "event. This tool owns scheduling only: it does not replace BRAIN, certify a "
            "world result, promote ZP, or auto-execute carried child residue."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "event": {
                    "type": "string",
                    "enum": ["UserPromptSubmit", "PostToolUse", "PostCompact", "SessionStart", "Stop"],
                },
                "session_id": {"type": "string"},
                "turn_id": {"type": "string"},
                "prompt": {"type": "string"},
                "tool_name": {"type": "string"},
                "tool_input": {},
                "tool_response": {},
                "last_assistant_message": {},
                "stop_hook_active": {"type": "boolean"},
                "trigger": {"type": "string"},
                "return_packet": {
                    "type": "object",
                    "description": (
                        "Optional explicit typed thread return: verdict, obligations, residue, "
                        "authorized edges, new authority, and bounded mechanical retry."
                    ),
                },
            },
            "required": ["event", "session_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pie_hook_status",
        "description": "Read one compact durable PIE hook-thread head without opening raw receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}},
            "required": ["session_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pie_status",
        "description": (
            "Check the resident PIE development-assistant backend. Returns a compact "
            "readiness status (state, core, qwen generation, atlas/lemma-cache status). "
            "Call this first if pie_route_task fails, to see whether the backend is running."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "pie_route_task",
        "description": (
            "Route ONE development task through PIE before inspecting the repository. "
            "Returns a bounded cell: scope, active obstruction, routed action, at most six "
            "admitted files, directly affected interfaces, one stopping condition, and carried "
            "residue. Act only within the admitted files, take one action, and stop at the "
            "stopping condition. Do not broad-search the repository. This performs no world "
            "action. Ordinary input is compiled from context.intake; incomplete bindings "
            "return a concrete form. A validated construction miss can run the existing "
            "advisory Qwen derivation. Do not manually invent context.obligation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The development task or question (<= 16 KB).",
                },
                "context": {
                    "type": "object",
                    "description": (
                        "Optional bounded context, e.g. primary_artifact, changed_artifacts, "
                        "affected_interfaces (<= 32 KB). context.intake selects a returned "
                        "schema_id or current schema_ref and supplies values, not predicates."
                    ),
                },
                "scope": {
                    "type": "string",
                    "description": "Cell scope label (default: factorio_mod_development).",
                },
            },
            "required": ["question"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pie_return_result",
        "description": (
            "Return the consequence of the one routed action. The only output is "
            "CLOSE_CURRENT, REOPEN_CURRENT, or CLOSE_AND_CARRY_CHILD. A child is recorded "
            "but never executed. Cell closure defaults to CURRENT_OPERATION, not completion "
            "of the user request; select CURRENT_REQUEST only for that completed scope."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "active_cell_identity": {"type": "string"},
                "files_changed": {"type": "array", "items": {"type": "string"}},
                "result": {},
                "unexpected_residue": {"type": "array"},
                "transaction": {"type": "object"},
                "completion_role": {"type": "string", "enum": ["CURRENT_OPERATION", "CURRENT_REQUEST"],
                    "default": "CURRENT_OPERATION", "description": "Operational floor of this return; does not grant new authority."},
                "promotion_requested": {
                    "type": "boolean",
                    "description": (
                        "False by default. Ordinary closure never implies promotion."
                    ),
                },
                "explicit_update_decision": {
                    "type": "string",
                    "enum": ["NONE", "PROMOTE_SUCCESSOR", "CARRY_RESIDUE"],
                },
            },
            "required": ["active_cell_identity", "files_changed", "result", "unexpected_residue"],
            "additionalProperties": False,
        },
    },
]



TOOLS.extend(
    [
        {
            "name":"pie_prepare_request",
            "description":"Recover an explicitly requested source-backed tool, pile constructor, ENGINE or update gateway and its complete input form. Select a declared realization when necessary, fill values, and follow next_action. No source grep, caller-authored obligation, catalogue-as-execution or guessed labels. Missing bindings return targeted fields.",
            "inputSchema":{"type":"object", "properties":{
                "question":{"type":"string"},"scope":{"type":"string"},
                "context":{"type":"object","properties":{"intake":{"type":"object","properties":{
                    "schema_id":{"type":"string"},
                    "schema_ref":{"type":"object","properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}},"required":["path","sha256"]},
                    "values":{"type":"object"},"unencoded_residue":{"type":"array","items":{"type":"string"}}
                }}}}},"required":["question"],"additionalProperties":False}},
        {
            "name":"pie_derive_gap",
            "description":"THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools. Continue a validated typed miss through the existing atlas, Qwen pair and warden once. Returns source-bound advisory proposals/residue, never executes a proposed tool or promotes a core update.",
            "inputSchema":{"type":"object","properties":{"question":{"type":"string"},"scope":{"type":"string"},"context":{"type":"object"}},"required":["question","context"],"additionalProperties":False}},
        {
            "name": "pie_translate_packet",
            "description": (
                "Translate one admitted operation or tokenize one document through the "
                "finished universal-translation constituent. The result is a typed BRAIN "
                "candidate packet with no grading, promotion, dispatch, or commit authority."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "enum": ["operation", "document"]},
                    "query": {"type": "string"},
                    "text": {"type": "string"},
                    "source_domain": {"type": "string"},
                    "target_domain": {"type": "string"},
                    "transaction_identity": {"type": "string"},
                },
                "required": ["mode"],
                "additionalProperties": False,
            },
        },
        {
            "name": "pie_begin_update",
            "description": (
                "Begin one write-ahead PIE update transaction, route it through PIEHost, "
                "and compile the independent plugin-owned Z^P model. The returned bootstrap "
                "packet names the exact Serena inventory and PIEsolver operations required next."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "scope": {"type": "string"},
                    "context": {"type": "object"},
                    "anchor_hashes": {
                        "type": "object",
                        "properties": {
                            "core_sha256": {"type": "string"},
                            "operators_sha256": {"type": "string"},
                            "pile_sha256": {"type": "string"},
                        },
                        "required": ["core_sha256", "operators_sha256", "pile_sha256"],
                        "additionalProperties": False,
                    },
                },
                "required": ["question", "anchor_hashes"],
                "additionalProperties": False,
            },
        },
        {
            "name": "pie_brain_sync",
            "description": (
                "Verify the distinct plugin-owned Z^P and PIEsolver-owned Z^S projections "
                "through the pile-defined chi_PS coordinates and frozen anchors. Z^P is read "
                "only from the plugin's retained executable Z3 receipt, never caller JSON. "
                "This checks BRAIN state; it does not schedule, mutate, promote, or commit."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "transaction": {"type": "object"},
                    "solver_projection": {"type": "object"},
                },
                "required": [
                    "transaction",
                    "solver_projection",
                ],
                "additionalProperties": False,
            },
        },
        {
            "name": "pie_plan_update",
            "description": (
                "Compile an update request and recovered lineage/contracts into a stored, "
                "executable conjugate plan. The plugin derives Sigma_isotropic, "
                "Sigma_anisotropic, Sigma_plus, Sigma_minus, H, J_H, and typed rho_H, then "
                "checks the involution and invariant face in Z3. ENGINE cannot start without "
                "the returned plan_identity."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "request": {"type": "string"},
                    "scope": {"type": "string"},
                    "context": {"type": "object"},
                    "anchor_hashes": {
                        "type": "object",
                        "properties": {
                            "core_sha256": {"type": "string"},
                            "operators_sha256": {"type": "string"},
                            "pile_sha256": {"type": "string"},
                        },
                        "required": ["core_sha256", "operators_sha256", "pile_sha256"],
                        "additionalProperties": False,
                    },
                    "domain": {
                        "type": "object",
                        "properties": {
                            "domain_id": {"type": "string"},
                            "solver_parent": {"type": "string"},
                            "memory_head": {},
                            "grammar_ref": {},
                        },
                        "required": ["domain_id", "solver_parent"],
                        "additionalProperties": False,
                    },
                    "lineage": {
                        "type": "object",
                        "properties": {
                            "mappings": {"type": "array"},
                            "contracts": {"type": "array"},
                            "source_artifacts": {"type": "array"},
                        },
                        "required": ["mappings", "contracts"],
                        "additionalProperties": False,
                    },
                },
                "required": ["request", "anchor_hashes", "domain", "lineage"],
                "additionalProperties": False,
            },
        },
        {
            "name": "pie_engine_start",
            "description": (
                "Consume one solver-verified conjugate plan and start its recoverable PIE v1 "
                "ENGINE process. The plan fixes request_aperture, H, authority anisotropy, and "
                "typed residue before execution. A plan may start ENGINE only once."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "plan_identity": {"type": "string"},
                },
                "required": ["plan_identity"],
                "additionalProperties": False,
            },
        },
        {
            "name": "pie_engine_step",
            "description": (
                "Return exactly one stage result to a running PIE ENGINE. The stage must match "
                "the current stage. ADVANCE moves one edge; REOPEN retains the same stage. "
                "Residue is carried and never auto-executed. After close, use pie_return_result."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "engine_identity": {"type": "string"},
                    "stage": {"type": "string", "enum": list(ENGINE_STAGE_ORDER)},
                    "recovery_projection": {"type": "object", "description": "Optional explicit Xi heads projection registration: source path/sha256, engine_identity, transaction_identity, engine_digest, transaction_digest, anchor_hashes and plan_digest when planned. Recovers only this bound lineage; never discovers stores or merges conflicting histories."},
                    "result": {},
                    "residue": {"type": "array"},
                    "decision": {"type": "string", "enum": ["ADVANCE", "REOPEN"]},
                },
                "required": [
                    "engine_identity",
                    "stage",
                    "result",
                    "residue",
                    "decision",
                ],
                "additionalProperties": False,
            },
        },
    ]
)

def _text_result(payload: dict, *, is_error: bool = False) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
        "isError": is_error,
    }


def _error_result(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": True}


def _begin_update_result(arguments: dict, *, domain: dict | None = None) -> dict:
    question = str(arguments.get("question") or "").strip()
    if not question:
        return _error_result("update start requires a non-empty 'question'.")
    scope = str(arguments.get("scope") or "pie_plugin_development")
    context = arguments.get("context") or {}
    if not isinstance(context, dict):
        return _error_result("update context must be an object.")
    try:
        anchors = _validate_anchor_hashes(arguments.get("anchor_hashes"))
    except ValueError as error:
        return _error_result(str(error))
    transaction = _begin_transaction(
        scope=scope,
        question=question,
        anchor_hashes=anchors,
        context=context,
        domain=domain,
    )
    routed_context = dict(context)
    routed_context["pie_transaction"] = {
        "transaction_identity": transaction["transaction_identity"],
        "state": "BEGIN",
        "anchor_hashes": anchors,
    }
    if domain is not None:
        routed_context["pie_engine"] = {
            "stage_order": list(ENGINE_STAGE_ORDER),
            "model_split": transaction["model_split"],
        }
    payload = {
        "question": question,
        "context": routed_context,
        "scope": scope,
        "execute_tools": False,
    }
    try:
        receipt = _http("POST", "/query", payload, timeout=300.0)
    except (urllib.error.URLError, OSError) as error:
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "ROUTE_FAILED"
        return _error_result(_backend_down_text(error))
    except Exception as error:  # noqa: BLE001
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = "ROUTE_FAILED"
        return _error_result(str(error))

    cell = _project_cell(scope, receipt)
    engine = None
    if domain is not None:
        engine = _initialize_engine_state(
            transaction=transaction,
            cell=cell,
            question=question,
            domain=domain,
        )
    plugin_projection = _compile_plugin_projection(transaction, cell)
    try:
        plugin_solution = _execute_plugin_projection(plugin_projection)
    except Exception as error:  # noqa: BLE001
        TRANSACTIONS[transaction["transaction_identity"]]["state"] = (
            "PLUGIN_Z3_EXECUTION_FAILED"
        )
        return _error_result(f"PIEplugin Z3 projection failed: {error}")
    if engine is not None:
        assert domain is not None
        engine["fixed_system_reference"]["projection_digest"] = plugin_projection[
            "projection_digest"
        ]
        engine["stage_records"]["invariants"] = {
            "attempts": 0,
            "decision": "PENDING",
            "result": {
                "anchor_hashes": anchors,
                "plugin_projection_digest": plugin_projection["projection_digest"],
                "domain_parent": domain["solver_parent"],
            },
            "residue": [],
        }
    record = TRANSACTIONS[transaction["transaction_identity"]]
    record.update(
        {
            "state": "ENGINE_RUNNING" if engine is not None else "ROUTED",
            "active_cell_identity": (cell.get("current_scope") or {}).get(
                "active_cell_identity"
            ),
            "plugin_projection_digest": plugin_projection["projection_digest"],
            "plugin_solution_digest": plugin_solution["receipt_digest"],
            "plugin_projection": plugin_projection,
            "plugin_solution": plugin_solution,
        }
    )
    if engine is not None:
        record["engine_identity"] = engine["engine_identity"]
        record["engine_path"] = list(ENGINE_STAGE_ORDER)
        record["engine_current_stage"] = engine["current_stage"]
    response = {
        "transaction": dict(record),
        "cell": cell,
        "brain": {
            "Z_plugin": plugin_projection,
            "Z_plugin_solution": plugin_solution,
            "Z_solver": {
                "owner": "PIEsolver.BRAIN",
                "state": "MUTABLE_DOMAIN_PARENT_DECLARED" if domain else "AWAITING_CURRENT_AUTHORITY_REBASE",
                "domain": domain,
            },
            "Sync_B": False,
        },
        "bootstrap": {
            "serena": {
                "server": "serena",
                "operation": "exact_file_and_symbol_inventory",
                "admitted_files": cell.get("admitted_files") or [],
                "must_return": [
                    "exact_paths",
                    "symbol_identities",
                    "dependency_edges",
                    "content_hashes",
                ],
            },
            "pie_plugin_solver": {
                "runtime": "custom MCP-Solver v3 Z3",
                "model_owner": "PIEplugin.BRAIN",
                "operation": "inspect_retained_executable_Z_plugin",
                "model_source_sha256": plugin_projection["model_source_sha256"],
                "execution_receipt_digest": plugin_solution["receipt_digest"],
                "note": (
                    "Z_plugin was already executed by the handoff-derived modified "
                    "MCP-Solver runtime; do not replace it with caller-authored JSON."
                ),
            },
            "pie_solver": {
                "server": "pie_solver",
                "model_owner": "PIEsolver.BRAIN",
                "operation": (
                    "mutate_domain_descendant_and_compare_through_chi_d"
                    if domain
                    else "rebase_and_solve_Z_solver_against_same_anchors"
                ),
                "must_return": [
                    "satisfiable",
                    "anchor_hashes",
                    "typed_coordinates",
                    "model_digest",
                ],
            },
        },
    }
    if engine is not None:
        response["engine"] = _public_engine_state(engine)
    return _text_result(response)


TOOLS.append({
    "name":"pie_execute_contract",
    "description":"Execute one currently checked source-bound contract or recovered modular composition, transporting each actual output to the next input. Use the returned next_action and filled intake values, not a manual context.obligation. Requires context.execution_authorized=true; returns actual readout and execution witness.",
    "inputSchema":{"type":"object","properties":{"question":{"type":"string"},"scope":{"type":"string"},"context":{"type":"object"}},"required":["question","scope","context"],"additionalProperties":False}
})

TOOLS.extend(_native_capability_api().TOOLS)


def _call_native_capability(name: str, arguments: dict, *, roots=None) -> dict:
    """Use one receiver binding for both source execution and its saved return."""
    try:
        discovery_only = name in {"pie_tools", "pie_paper"} or (name == "pie_project_contribution" and arguments.get("action") == "describe")
        if roots is None and not discovery_only:
            roots = _backend_roots()
        native_arguments = dict(arguments)
        if (name.startswith("pie_project_") or name.startswith("pie_source_")) and roots is not None:
            native_arguments["_bound_field"] = str(roots[2])
        output = _native_capability_api().handle(name, native_arguments, plugin=_plugin_root(),
            state=roots[0] if roots else None, call=_call_tool)
        return output if isinstance(output, dict) and "content" in output else _text_result(output)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return _error_result(f"PIE native capability: {error}")


def _call_tool(name: str, arguments: dict) -> dict:
    if name in {tool["name"] for tool in _native_capability_api().TOOLS}:
        return _call_native_capability(name, arguments)
    if name == "pie_hook_dispatch":
        try:
            return _dispatch_hook_event(arguments)
        except (TypeError, ValueError) as error:
            return _error_result(f"PIE hook dispatch failed: {error}")

    if name == "pie_hook_status":
        session_id = str(arguments.get("session_id") or "").strip()
        if not session_id:
            return _error_result("pie_hook_status requires session_id")
        return _text_result(_hook_thread_public(HOOK_THREADS.get(session_id)))

    if name == "pie_status":
        try:
            status = _http("GET", "/status", None, timeout=5.0)
        except (urllib.error.URLError, OSError) as error:
            return _error_result(_backend_down_text(error))
        except Exception as error:  # noqa: BLE001 - surface backend text to Codex
            return _error_result(str(error))
        return _text_result(_project_status(status))

    if name == "pie_begin_update":
        return _begin_update_result(arguments)

    if name == "pie_translate_packet":
        try:
            return _text_result(_translate_packet(arguments))
        except Exception as error:  # noqa: BLE001
            return _error_result(f"PIE universal translation failed: {error}")

    if name == "pie_plan_update":
        return _plan_update_result(arguments)

    if name == "pie_engine_start":
        return _start_engine_from_plan(arguments)

    if name == "pie_engine_step":
        try:
            engine = _step_engine_state(
                engine_identity=str(arguments.get("engine_identity") or ""),
                stage=str(arguments.get("stage") or ""),
                result=arguments.get("result"),
                residue=list(arguments.get("residue") or []),
                decision=str(arguments.get("decision") or ""),
                recovery_projection=arguments.get("recovery_projection"),
            )
        except _XiRecoveryError as error:
            return _text_result(error.packet)
        except (TypeError, ValueError) as error:
            return _error_result(f"PIE ENGINE step failed: {error}")
        transaction_id = str(engine.get("transaction_identity") or "")
        if transaction_id in TRANSACTIONS:
            TRANSACTIONS[transaction_id]["engine_current_stage"] = engine.get(
                "current_stage"
            )
            TRANSACTIONS[transaction_id]["state"] = (
                "ENGINE_AWAITING_RETURN"
                if engine.get("status") == "AWAITING_RETURN"
                else "ENGINE_RUNNING"
            )
            _refresh_resident_projections(
                TRANSACTIONS[transaction_id],
                phase=TRANSACTIONS[transaction_id]["state"],
            )
            _xi_checkpoint(
                "ENGINE_TRANSACTION_HEAD_UPDATED",
                transaction_identity=transaction_id,
                payload={
                    "engine_identity": engine.get("engine_identity"),
                    "current_stage": engine.get("current_stage"),
                    "status": engine.get("status"),
                },
            )
        return _text_result(engine)

    if name == "pie_brain_sync":
        try:
            result = _verify_brain_sync(
                transaction=arguments.get("transaction") or {},
                solver_projection=arguments.get("solver_projection") or {},
            )
        except Exception as error:  # noqa: BLE001
            return _error_result(f"PIE BRAIN sync failed: {error}")
        return _text_result(result)

    if name in {"pie_route_task", "pie_execute_contract", "pie_prepare_request", "pie_derive_gap"}:
        question = arguments.get("question")
        if not question or not str(question).strip():
            return _error_result("pie_route_task requires a non-empty 'question'.")
        scope = str(arguments.get("scope") or "factorio_mod_development")
        work = (arguments.get("context") or {}).get("engine_work") if name == "pie_execute_contract" else None
        work_engine = None
        if work:
            work_engine = ENGINE_STATES.get(str(work.get("engine_identity") or ""))
            if (work_engine is None or work_engine.get("status") != "RUNNING"
                    or work.get("stage") != work_engine.get("current_stage")
                    or not work.get("work_identity") or not work.get("operation")):
                return _error_result("ENGINE work binding requires a running engine, its current stage, work_identity and operation; no action executed")
        payload = {
            "question": str(question),
            "context": dict(arguments.get("context") or {}, compile_intake=True,
                            prepare_only=name == "pie_prepare_request",
                            **({"derive_on_miss":True} if name == "pie_derive_gap" else {})),
            "scope": scope,
            "execute_tools": name == "pie_execute_contract",
        }
        try:
            receipt = _http("POST", "/query", payload, timeout=300.0)
        except (urllib.error.URLError, OSError) as error:
            return _error_result(_backend_down_text(error))
        except Exception as error:  # noqa: BLE001 - surface backend text to Codex
            return _error_result(str(error))
        response = receipt if name == "pie_prepare_request" else _project_cell(scope, receipt)
        # Bind the recovered cone before the LLM builds its retrieval call.
        # Never keep a global last-cone/project selection shared by chats.
        cone = response.get("work_cone") or (response.get("cell_boundary") or {}).get("work_cone")
        if cone:
            try:
                run_root, _, field_root = _backend_roots()
                response["source_retrieval"] = _native_capability_api().retrieval_api().bind(
                    cone, state=run_root, root=field_root)
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                response["source_retrieval"] = {"status": "NEEDS_BINDINGS",
                    "required_relation": "RECOVER_REQUEST_CONE_TRANSPORT", "reason": str(error)}
        intake = response.get("intake") or {}
        try:
            source_action = _source_gateway_action(response, scope)
            if source_action:
                if name == "pie_execute_contract":
                    receipt["actual_consequence"] = _execute_source_gateway(
                        response, source_action, arguments.get("context") or {})
                else:
                    # Cached browser catalogues already contain this executor.
                    # Preparation remains preparation; no native call occurs here.
                    response["next_action"] = source_action
        except (OSError, ValueError, KeyError, TypeError) as error:
            return _error_result(f"PIE source gateway execution: {error}")
        if intake.get("status") == "NEEDS_BINDINGS":
            form = intake.get("form") or {}
            response["construction_elaboration"] = {
                "operational_role": "construction_command_with_located_diagnosis",
                "diagnosis": intake.get("required_relation") or "Bind the returned domain/form inputs",
                "target": intake.get("schema_id") or form.get("schema_source"),
                "required_inputs": form.get("required", []),
                "input_contract": form.get("fields") or form.get("schemas"),
                "next_action": response.get("next_action"),
                "tool_discovery": {"tool": "pie_tools", "arguments": {"action": "list", "query": ""}},
                "instruction": "Construct the named missing binding using these actual endpoints/form. This is not a failed execution. Do not infer predicates or missing mechanisms from a label.",
            }
        if work:
            try:
                run_root, _, field_root = _backend_roots()
                returned = _workflow_api().bind_work_return(work_engine, work,
                    receipt.get("actual_consequence") or {}, root=field_root, witness_root=run_root)
                _xi_checkpoint("ENGINE_WORK_RETURN_BOUND",
                    transaction_identity=work_engine["transaction_identity"], payload=returned)
                response["engine_work_return"] = dict(returned, status="BOUND_ACTUAL_RETURN", stage_advanced=False)
            except (OSError, ValueError, KeyError, TypeError) as error:
                response["engine_work_return"] = {"status":"NEEDS_WORK_RETURN_BINDING",
                    "operational_role":"construction_obligation", "reason":str(error),
                    "actual_return_preserved":bool(receipt.get("actual_consequence")), "stage_advanced":False}
        return _text_result(response, is_error=(response.get("native_execution") or {}).get("status") == "RETURN_OPEN")

    if name == "pie_return_result":
        completion_role = arguments.get("completion_role", "CURRENT_OPERATION")
        if completion_role not in {"CURRENT_OPERATION", "CURRENT_REQUEST"}:
            return _error_result("invalid return completion_role; no return dispatched")
        transaction = arguments.get("transaction") or {}
        transaction_id = str(transaction.get("transaction_identity") or "")
        unexpected_residue = list(arguments.get("unexpected_residue") or [])
        promotion_requested = bool(arguments.get("promotion_requested", False))
        explicit_update_decision = str(
            arguments.get("explicit_update_decision") or "NONE"
        )
        promotion = {
            "requested": promotion_requested,
            "explicit_update_decision": explicit_update_decision,
            "eligible": False,
            "state": "NOT_REQUESTED",
        }
        if transaction_id:
            record = TRANSACTIONS.get(transaction_id, transaction)
            engine_identity = str(record.get("engine_identity") or "")
            engine = ENGINE_STATES.get(engine_identity) if engine_identity else None
            if engine is not None and engine.get("status") != "AWAITING_RETURN":
                residue = (
                    "ENGINE has not reached close; return records this boundary but cannot "
                    "promote a successor"
                )
                if residue not in unexpected_residue:
                    unexpected_residue.append(residue)
            if promotion_requested:
                alignment = bool(
                    record.get("brain_alignment_verified")
                    or record.get("brain_sync_verified")
                )
                promotion.update(
                    {
                        "eligible": alignment
                        and engine is not None
                        and engine.get("status") == "AWAITING_RETURN"
                        and explicit_update_decision == "PROMOTE_SUCCESSOR",
                        "state": (
                            "AWAIT_WORLD_RETURN"
                            if alignment
                            else "BLOCKED_BY_ALIGNMENT"
                        ),
                    }
                )
                if not alignment:
                    residue = (
                        "successor promotion was requested but Align_B is unverified; "
                        "ordinary closure remains available"
                    )
                    if residue not in unexpected_residue:
                        unexpected_residue.append(residue)
            result_value = {
                "passed": _consequence_passed(arguments.get("result")),
                "world_result": arguments.get("result"),
                "pie_transaction": record,
                "pie_engine": _public_engine_state(engine) if engine is not None else None,
                "promotion": promotion,
            }
        else:
            result_value = arguments.get("result")
        payload = {
            "active_cell_identity": str(arguments.get("active_cell_identity") or ""),
            "files_changed": arguments.get("files_changed") or [],
            "result": result_value,
            "unexpected_residue": unexpected_residue,
        }
        if transaction_id in TRANSACTIONS:
            TRANSACTIONS[transaction_id]["state"] = "RETURN_DISPATCHED"
            TRANSACTIONS[transaction_id]["promotion"] = promotion
            _xi_checkpoint(
                "WORLD_RETURN_WRITE_AHEAD",
                transaction_identity=transaction_id,
                payload={
                    "active_cell_identity": payload["active_cell_identity"],
                    "files_changed": payload["files_changed"],
                    "promotion": promotion,
                },
            )
        try:
            returned = _http("POST", "/return", payload, timeout=60.0)
        except (urllib.error.URLError, OSError) as error:
            return _error_result(_backend_down_text(error))
        except Exception as error:  # noqa: BLE001
            return _error_result(str(error))
        outcome = str(returned.get("outcome") or "")
        if outcome not in {"CLOSE_CURRENT", "REOPEN_CURRENT", "CLOSE_AND_CARRY_CHILD"}:
            return _error_result(f"invalid PIE return outcome: {outcome}")
        if transaction_id in TRANSACTIONS:
            TRANSACTIONS[transaction_id]["state"] = "RETURNED"
            TRANSACTIONS[transaction_id]["return_outcome"] = outcome
            engine_identity = str(TRANSACTIONS[transaction_id].get("engine_identity") or "")
            if engine_identity in ENGINE_STATES:
                ENGINE_STATES[engine_identity]["status"] = "RETURNED"
                ENGINE_STATES[engine_identity]["return_outcome"] = outcome
            if promotion_requested:
                TRANSACTIONS[transaction_id]["promotion"]["state"] = (
                    "ELIGIBLE_NOT_EXECUTED"
                    if promotion.get("eligible")
                    and outcome in {"CLOSE_CURRENT", "CLOSE_AND_CARRY_CHILD"}
                    else promotion.get("state")
                )
            _refresh_resident_projections(
                TRANSACTIONS[transaction_id],
                phase="RETURN_COMMITTED_XI",
            )
            _xi_checkpoint(
                "RETURN_COMMITTED_XI",
                transaction_identity=transaction_id,
                payload={"outcome": outcome, "promotion": promotion},
            )
        structured = {"outcome": outcome, "completion_role": completion_role}
        content = [{"type": "text", "text": outcome}]
        if outcome == "REOPEN_CURRENT":
            run_root, _, _ = _backend_roots()
            cell = payload["active_cell_identity"]
            path = run_root / "returns" / (cell.replace(":", "_") + ".json")
            record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
            reasons = []
            if record.get("files_outside_boundary"):
                reasons.append({"relation": "BIND_EFFECTS_TO_AUTHORIZED_BOUNDARY", "files": record["files_outside_boundary"]})
            if record.get("effect_residue"):
                reasons.append({"relation": "RESOLVE_DECLARED_PRODUCER_EFFECT", "residue": record["effect_residue"]})
            if record and not _consequence_passed(record.get("consequence")):
                reasons.append({"relation": "RETURN_ACTUAL_CONSEQUENCE", "detail": "The supplied consequence did not satisfy its passed readout"})
            check = record.get("forcing_return_check") or {}
            if check and not record.get("contract_certificate_sha256"):
                reasons.append({"relation": "BIND_CURRENT_MATCHING_EXECUTION_WITNESS", "readout": check.get("verdict")})
            transition = {"event": "CURRENT_CELL_REOPENED", "target": cell,
                "current_state": record.get("outcome", outcome), "reasons": reasons,
                "reason_status": "LOCATED" if reasons else "UNLOCATED_REOPEN_REASON",
                "automatic_retry_authorized": False,
                "meaning": "This cell was reopened and is current. This reports a transition; it is not permission to rerun an operation or restart an app."}
            structured["state_transition"] = transition
            content.append({"type": "text", "text": json.dumps(transition)})
        return {"content": content, "structuredContent": structured, "isError": False}

    return _error_result(f"unknown tool: {name}")


# --- dispatch ---------------------------------------------------------------

def _handle(message: dict) -> None:
    message_id = message.get("id")
    method = message.get("method")
    if method is None:
        return  # a response or malformed frame; nothing to do
    try:
        if method == "initialize":
            params = message.get("params") or {}
            _send_result(message_id, {
                "protocolVersion": params.get("protocolVersion") or DEFAULT_PROTOCOL,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": "For PIE paper or manuscript work, call pie_paper to load the source-bound pie-paper skill and its existing authoring workflow. Skill discovery does not execute authoring or compilation.",
            })
        elif method in ("notifications/initialized", "initialized"):
            return  # notification, no reply
        elif method == "tools/list":
            _send_result(message_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = message.get("params") or {}
            result = _call_tool(str(params.get("name") or ""), params.get("arguments") or {})
            _send_result(message_id, result)
        elif method == "ping":
            _send_result(message_id, {})
        elif message_id is not None:
            _send_error(message_id, -32601, f"Method not found: {method}")
    except Exception as error:  # noqa: BLE001 - never crash the loop
        if message_id is not None:
            _send_error(message_id, -32603, f"internal proxy error: {error}")


def main() -> int:
    _reconfigure_streams()
    _xi_recover()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            continue  # cannot form a JSON-RPC reply without a parsed id
        if isinstance(message, list):
            for item in message:
                if isinstance(item, dict):
                    _handle(item)
        elif isinstance(message, dict):
            _handle(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

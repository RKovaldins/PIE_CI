"""Request-bound retrieval over the existing shared Serena; never an LSP owner.

The trusted route publishes its existing work cone before returning to the LLM.
Queries select that immutable identity, not a caller path or a global last cone.
Indexing and filesystem-poll scoping are deliberately NOT implemented here.
"""
from __future__ import annotations

import asyncio
import hashlib
from datetime import timedelta
import json
from pathlib import Path
import re

ENDPOINT = "http://127.0.0.1:9121/mcp"
PROJECT = "PIE_v1.0"
OPEN_GAPS = ["LSP_INITIAL_INDEX_NOT_CONE_SCOPED", "LSP_FRESHNESS_POLL_NOT_CONE_SCOPED"]
TEXT_ONLY = {'.md', '.rst', '.txt', '.html', '.htm', '.tex', '.csv', '.json', '.yaml', '.yml'}


def excluded_targets(cone, mode):
    """Keep inventory/prose out of LSP queries; PDF/Word use their existing packs."""
    if mode == 'text':
        return []
    return [{'relative_path': row['serena_call']['arguments']['relative_path'],
             'reason': 'TARGET_IS_TEXT_OR_INVENTORY', 'available_modes': ['text']}
            for row in cone['serena']['targets']
            if row.get('role') == 'CAPTURE_INVENTORY' or
               Path(row['serena_call']['arguments']['relative_path']).suffix.lower() in TEXT_ONLY]


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def obligation(relation, **details):
    return dict(status="NEEDS_BINDINGS", operational_role="construction_obligation",
                required_relation=relation, **details)


def checked_capture(cone, state, root):
    """A capture cone is read-only source admission, never a routed edit cell."""
    if cone.get('binding_origin') != 'REMOTE_SOURCE_CAPTURE' or cone.get('cell_identity') is not None:
        raise ValueError('BIND_READ_ONLY_SOURCE_CAPTURE')
    ref = cone.get('source_capture') or {}
    identity = ref.get('sha256', '')
    if not re.fullmatch('[0-9a-f]{64}', identity):
        raise ValueError('BIND_CAPTURE_IDENTITY')
    expected = (Path(state) / 'remote-sources/captures' / (identity+'.json')).resolve()
    if Path(ref.get('path', '')).resolve() != expected or digest(expected) != identity:
        raise ValueError('IMMUTABLE_CAPTURE_CHANGED')
    source = json.loads(expected.read_bytes())
    if source.get('schema') != 'pie-remote-capture-v0.1':
        raise ValueError('BIND_SOURCE_CAPTURE_MANIFEST')
    view = cone.get('source_view') or {}
    path = Path(view.get('path', '')).resolve()
    parent = (Path(root) / 'PIE_v2.0/sources/remote' / identity).resolve()
    if not path.is_relative_to(parent) or path.name != 'VIEW.json' or digest(path) != view.get('sha256'):
        raise ValueError('IMMUTABLE_VIEW_CHANGED')
    document = json.loads(path.read_bytes())
    if document.get('source_identity') != identity:
        raise ValueError('CAPTURE_VIEW_SOURCE_MISMATCH')
    expected_rows = {str((path.parent / row['path']).resolve()): row['sha256'] for row in document['files']}
    actual_rows = {str((Path(root) / row['serena_call']['arguments']['relative_path']).resolve()): row['source']['sha256']
                   for row in cone.get('serena', {}).get('targets', [])}
    if expected_rows != actual_rows:
        raise ValueError('CAPTURE_VIEW_TARGET_MISMATCH')


def checked_targets(cone, root):
    """Validate the whole cone before any call; do not silently drop stale rows."""
    serena = cone.get("serena") or {}
    if serena.get("endpoint") != ENDPOINT or serena.get("project") != PROJECT:
        raise ValueError("BIND_EXISTING_SHARED_SERENA")
    rows = serena.get("targets") or []
    if not rows or len(rows) > 16:
        raise ValueError("BIND_BOUNDED_WORK_CONE_TARGETS")
    targets = {}
    for row in rows:
        source = row.get("source") or {}
        raw = ((row.get("serena_call") or {}).get("arguments") or {}).get("relative_path")
        if row.get("mapping") != "IDENTICAL_BYTES" or not isinstance(raw, str):
            raise ValueError("BIND_SERENA_PROJECT_COUNTERPART")
        relative = Path(raw)
        target = (root / relative).resolve()
        if relative.is_absolute() or ".." in relative.parts or not target.is_relative_to(root) or not target.is_file():
            raise ValueError("BIND_EXACT_PROJECT_SOURCE")
        if digest(target) != source.get("sha256") or digest(source["path"]) != source["sha256"]:
            raise ValueError("RECOVER_CURRENT_SOURCE")
        targets[target.relative_to(root).as_posix()] = source
    return targets


def publish(cone, *, state, root):
    record = {"schema": "pie-serena-bound-cone-v0.1", "root": str(root), "cone": cone}
    data = encoded(record)
    identity = hashlib.sha256(data).hexdigest()
    path = Path(state) / "serena-cones" / (identity + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError("IMMUTABLE_CONE_BINDING_CHANGED")
    return {"status": "CONE_BOUND", "cone_identity": identity,
            "next_action": {"tool": "pie_source_query", "arguments": {"cone_identity": identity}},
            "query_inputs": {"mode": ["text", "symbol", "overview"], "query": "literal text or symbol name"},
            "scope": "READ_ONLY_RETRIEVAL_NOT_EDIT_OR_EXECUTION_AUTHORITY",
            "open_gaps": OPEN_GAPS}


def bind(cone, *, state, root):
    """Only called by the route projection, never from the public query form."""
    root = Path(root).resolve()
    if not cone.get("cell_identity") or cone.get("schema") != "pie-work-cone-v0.1":
        return obligation("BIND_ROUTED_WORK_CONE")
    try:
        checked_targets(cone, root)
    except (ValueError, OSError, KeyError) as exc:
        return obligation(str(exc), residue=cone.get("residue", []))
    return publish(cone, state=state, root=root)


def bind_capture(cone, *, state, root):
    root = Path(root).resolve()
    try:
        checked_capture(cone, state, root)
        checked_targets(cone, root)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return obligation(str(exc), dispatched=False)
    return publish(cone, state=state, root=root)


def compile_calls(arguments, *, state, root):
    if set(arguments) - {"cone_identity", "query", "mode"}:
        raise ValueError("CALLER_PATH_OR_TOOL_OVERRIDE_NOT_ADMITTED")
    identity = arguments.get("cone_identity", "")
    if not isinstance(identity, str) or not re.fullmatch("[0-9a-f]{64}", identity):
        raise ValueError("BIND_RETURNED_CONE_IDENTITY")
    path = Path(state) / "serena-cones" / (identity + ".json")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != identity:
        raise ValueError("IMMUTABLE_CONE_BINDING_CHANGED")
    record = json.loads(data)
    root = Path(root).resolve()
    if record.get("root") != str(root):
        raise ValueError("BIND_CONE_TO_CURRENT_FIELD")
    if record['cone'].get('binding_origin') == 'REMOTE_SOURCE_CAPTURE':
        checked_capture(record['cone'], state, root)
    targets = checked_targets(record["cone"], root)
    mode, query = arguments.get("mode", "text"), arguments.get("query", "")
    if mode not in {"text", "symbol", "overview"} or not isinstance(query, str) or len(query) > 256:
        raise ValueError("BIND_BOUNDED_QUERY_MODE")
    if mode != "overview" and not query.strip():
        raise ValueError("SUPPLY_QUERY_WITHIN_BOUND_CONE")
    calls = []
    excluded = {row['relative_path'] for row in excluded_targets(record['cone'], mode)}
    for relative in targets:
        if relative in excluded:
            continue
        params = {"relative_path": relative, "max_answer_chars": 1200}
        if mode == "text":
            params.update(substring_pattern=re.escape(query), multiline=False)
            tool = "search_for_pattern"
        elif mode == "symbol":
            params.update(name_path_pattern=query, substring_matching=True, include_body=False)
            tool = "find_symbol"
        else:
            tool = "get_symbols_overview"
        calls.append({"tool": tool, "arguments": params})
    if not calls:
        raise ValueError('BIND_SOURCE_SUPPORTING_REQUESTED_QUERY_MODE')
    return record, calls


async def shared_query(calls):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    # One connection/session for the batch; no subprocess or project activation.
    async with streamablehttp_client(ENDPOINT) as streams:
        async with ClientSession(streams[0], streams[1], read_timeout_seconds=timedelta(seconds=90)) as session:
            await session.initialize()
            config = await session.call_tool("get_current_config", {})
            text = "\n".join(getattr(block, "text", "") for block in config.content)
            if f"Active project: {PROJECT}\n" not in text or "Language server status: ready" not in text:
                raise ValueError("RECOVER_SHARED_SERENA_PROJECT_READINESS")
            results = []
            for call in calls:
                result = await session.call_tool(call["tool"], call["arguments"])
                results.append(result.model_dump(mode="json", exclude_none=True))
            return results


def query(arguments, *, state, root, transport=None):
    try:
        record, calls = compile_calls(arguments, state=state, root=root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return obligation(str(exc), dispatched=False)
    try:
        results = (transport or (lambda rows: asyncio.run(shared_query(rows))))(calls)
        # Results from a concurrently changed source are not presented as current.
        checked_targets(record["cone"], Path(root).resolve())
        if record['cone'].get('binding_origin') == 'REMOTE_SOURCE_CAPTURE':
            checked_capture(record['cone'], state, root)
    except Exception as exc:
        return obligation("RECOVER_SCOPED_SERENA_RETURN", reason=str(exc), dispatched=True)
    failed = len(results) != len(calls) or any(row.get("isError") for row in results)
    return {"status": "SERENA_RETURN_OPEN" if failed else "SCOPED_SERENA_RETURN",
            "cone_identity": arguments["cone_identity"], "cell_identity": record["cone"]["cell_identity"],
            "binding_origin": record['cone'].get('binding_origin', 'ROUTED_WORK_CONE'),
            "source_capture": record['cone'].get('source_capture'),
            "calls": calls, "results": results,
            "excluded_targets": excluded_targets(record['cone'], arguments.get('mode', 'text')),
            "expansion": obligation("BIND_INCIDENT_SOURCES_AND_REROUTE_CONE",
                diagnosis="If these targets do not answer the query, recover incident source bindings and reroute; never widen to the repository root.",
                automatic_expansion=False),
            "certificate_scope": "SCOPED_RETRIEVAL_NOT_SEMANTIC_OR_EXECUTION_CERTIFICATION",
            "open_gaps": OPEN_GAPS}

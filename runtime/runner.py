"""Noninteractive adapter to an existing, configured PIE MCP runtime.

No controller, model, event authorization, publishing credentials or agent
dispatch is implemented here. Only a trusted job may authorize execution.
"""
import argparse
import asyncio
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

SCHEMA = "pie-ci-runtime-return-v0.1"
FORBIDDEN_ENV = {"GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN",
                 "ACTIONS_ID_TOKEN_REQUEST_TOKEN", "OPENAI_API_KEY"}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)

def save_new(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")

def config(plugin):
    plugin = plugin.resolve(strict=True)
    manifest = plugin / "BUNDLE_MANIFEST.json"
    local = plugin / "runtime.local.json"
    gateway = plugin / ".mcp.json"
    proxy = plugin / "mcp_proxy/pie_mcp_proxy_v0_1.py"
    for p in (manifest, local, gateway, proxy):
        if not p.is_file():
            raise ValueError(f"Missing configured payload file: {p}")
    server = read(gateway)["mcpServers"]["pie-host-runtime"]
    env = server.get("env", {})
    if Path(env["PLUGIN_ROOT"]).resolve() != plugin:
        raise ValueError("Configure the payload at its current extraction location")
    field = Path(read(local)["repository_root"]).resolve(strict=True)
    if env.get("PIE_REPOSITORY_ROOT") and Path(env["PIE_REPOSITORY_ROOT"]).resolve() != field:
        raise ValueError("MCP and runtime receiver roots differ")
    # Older valid installations keep the receiver in runtime.local.json.
    # Bind that same root explicitly for this child; never change the service.
    server = dict(server, env=dict(env, PIE_REPOSITORY_ROOT=str(field)))
    return plugin, server, field, {
        "bundle_manifest_sha256": sha(manifest),
        "bundle_content_set_sha256": read(manifest)["content_set_sha256"],
        "proxy_sha256": sha(proxy),
        "python": sys.version,
        "receiver": str(field),
        "plugin": str(plugin),
    }

def preflight(plugin):
    if sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise ValueError("Use the configured CPython 3.12 x64 runtime")
    import mcp
    return config(plugin)[3]

def decode(result):
    if result.isError:
        raise RuntimeError("\n".join(c.text for c in result.content if c.type == "text"))
    if result.structuredContent:
        return result.structuredContent
    return json.loads("\n".join(c.text for c in result.content if c.type == "text"))

def validate_request(value):
    if not isinstance(value, dict) or set(value) != {"question", "scope", "context"}:
        raise ValueError("Expected the exact pie_execute_contract question/scope/context envelope")
    if not all(isinstance(value[k], str) and value[k].strip() for k in ("question", "scope")):
        raise ValueError("Question and scope must be nonempty strings")
    c = value["context"]
    if not isinstance(c, dict) or not isinstance(c.get("intake"), dict):
        raise ValueError("A source-declared intake is required")
    if c.get("execution_authorized") is not True:
        raise ValueError("No current execution authorization")
    return value

def result_state(reply):
    if not isinstance(reply, dict):
        return "UNRECOGNIZED_RETURN"
    actual = reply.get("routed_action", {}).get("actual_consequence") or {}
    if (actual.get("execution_witness")
        and isinstance(actual.get("executed_step_count"), int)
        and actual["executed_step_count"] > 0):
        return "ACTUAL_RETURN" if actual.get("passed") is True else "ACTUAL_FAILURE"
    native = reply.get("native_execution") or {}
    if native.get("execution_witness") and "result" in native:
        return "ACTUAL_NATIVE_RETURN"
    if reply.get("status") == "NATIVE_ACTION_EXECUTED" and native.get("execution_witness"):
        return "ACTUAL_NATIVE_RETURN"
    return "NO_EXECUTION_WITNESS"

async def dispatch(args, request):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    plugin, server, field, binding = config(args.plugin)
    # Use the configured host binding, not sender paths or event-supplied env.
    env = {k: v for k, v in os.environ.items()
           if k not in FORBIDDEN_ENV
           and not k.startswith(("PIE_", "PLUGIN_", "CODEX_", "OPENAI_"))}
    env.update(server.get("env", {}))
    if FORBIDDEN_ENV.intersection(env):
        raise ValueError("Publishing/API credentials must not enter the runtime process")
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    params = StdioServerParameters(command=server["command"], args=server["args"],
                                   env=env, cwd=str(plugin))
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer,
                                 read_timeout_seconds=timedelta(seconds=args.timeout)) as session:
            await session.initialize()
            status = decode(await session.call_tool("pie_status", {}))
            if status.get("state") != "READY":
                return {"state": "BACKEND_NOT_READY", "binding": binding, "status": status}
            if args.mode == "discover":
                reply = decode(await session.call_tool("pie_tools", {"action": "describe", "identity": args.identity}))
                return {"state": "DISCOVERY_ONLY", "binding": binding, "status": status, "reply": reply}
            reply = decode(await session.call_tool("pie_execute_contract", request))
            return {"state": result_state(reply), "binding": binding, "status": status,
                    "request": request, "reply": reply}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plugin", required=True, type=Path)
    p.add_argument("--receipt", required=True, type=Path)
    p.add_argument("--timeout", type=int, default=180)
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("preflight")
    d = sub.add_parser("discover")
    d.add_argument("--identity", required=True)
    x = sub.add_parser("execute")
    x.add_argument("--request", required=True, type=Path)
    x.add_argument("--authorize", action="store_true",
                   help="Explicit trusted-job grant; never derive from untrusted event text")
    args = p.parse_args(argv)
    if args.timeout <= 0 or args.receipt.exists():
        p.error("Positive timeout and a new receipt path are required")
    record = {"schema": SCHEMA, "mode": args.mode}
    try:
        if args.mode == "preflight":
            record.update(state="PREFLIGHT_ONLY", binding=preflight(args.plugin))
        else:
            request = None
            if args.mode == "execute":
                if not args.authorize:
                    raise ValueError("Trusted caller must explicitly grant --authorize")
                record["input_sha256"] = sha(args.request)
                request = validate_request(read(args.request))
            record.update(asyncio.run(dispatch(args, request)))
    except Exception as e:
        record.update(state="ERROR", error=str(e), traceback=traceback.format_exc())
    save_new(args.receipt, record)
    print(json.dumps({"state": record["state"], "receipt": str(args.receipt.resolve())}))
    return 0 if record["state"] in {"PREFLIGHT_ONLY", "DISCOVERY_ONLY", "ACTUAL_RETURN",
                                    "ACTUAL_NATIVE_RETURN"} else 1

if __name__ == "__main__":
    raise SystemExit(main())

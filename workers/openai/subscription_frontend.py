"THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.\n\nUse the existing ChatGPT-authenticated Codex client with PIE's configuration.\n\nThe model client reads a generated TOML configuration. This MCP frontend reuses\nthe existing Controller; it never calls the Agents API or loads an API key.\n"
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tomllib
import uuid

from mcp import types
from mcp.server.lowlevel import Server, NotificationOptions
from mcp.server.stdio import stdio_server

from pie_agent import Controller, DEFAULT_PLUGIN, HERE, native_client, read, reference, save, state_lock

def installed_codex() -> Path:
    """Prefer the current desktop-bundled CLI without changing global installs."""
    desktop = Path(os.environ.get("LOCALAPPDATA", "")) / "OpenAI/Codex/bin"
    candidates = list(desktop.glob("*/codex.exe")) if desktop.is_dir() else []
    if candidates:
        return max(candidates, key=lambda path: path.stat().st_mtime)
    fallback = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
    if fallback.is_file():
        return fallback
    raise FileNotFoundError("No installed Codex client found; install or locate the supported Codex CLI")


async def serve(state: Path):
    boot = uuid.uuid4().hex
    with state_lock(state.with_name(state.name + ".mcp_runner")):
        async with native_client() as call:
            controller = Controller(state, call)
            server = Server("pie_contract", version="0.1.0", instructions="Tools and argument contracts come from the current source-bound PIE state. Missing bindings prescribe construction. Tool availability is not a model-supplied status.")

            @server.list_tools()
            async def list_tools():
                controller.state = read(state)
                return [types.Tool(name=t["name"], description=t["description"], inputSchema=t["parameters"],
                                   annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
                        for t in controller.tools()]

            @server.call_tool(validate_input=False)
            async def call_tool(name, arguments):
                request_id = str(server.request_context.request_id)
                result = await controller.dispatch(name, arguments or {}, turn_id="mcp_" + boot, call_id=request_id)
                # Clients that support MCP list-change notifications see the new
                # schema immediately. The runner can also reconnect between passes.
                await server.request_context.session.send_tool_list_changed()
                return types.CallToolResult(content=[types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False))],
                                            structuredContent=result, isError=not result["ok"])

            async with stdio_server() as (reader, writer):
                await server.run(reader, writer, server.create_initialization_options(
                    notification_options=NotificationOptions(tools_changed=True)))


async def export(directory: Path, model: str, *, chat: bool = False):
    codex = installed_codex()
    version = subprocess.run([str(codex), "--version"], text=True, capture_output=True, check=True, timeout=15).stdout.strip()
    directory.mkdir(parents=True, exist_ok=True)
    async with native_client() as call:
        controller = await Controller.create(directory / "controller_state.json", call, ["ReadoutTransport"], model=model)
    controller.export(directory)
    save(directory / "output.schema.json", controller.agent()["text"]["format"]["schema"])
    instructions = "You are the model front end of a bounded PIE construction. The pie_contract MCP owns binding and execution. Use its currently advertised functions for the requested operation. If the operation is already selected, fill its actual bindings instead of reselecting it. Execution receipts and completion come from the controller. Do not replace tool work with an invented calculation. If the next function is unavailable after a configuration change, report the current phase; the runner can reconnect."
    if chat:
        instructions += " You are in a direct conversation. Answer the newest user message using the supplied recorded conversation. Ordinary discussion does not require an operation. Only start tool work when it serves the user's actual request; never execute an example merely to fill a turn."
    config = [
        'forced_login_method = "chatgpt"',
        'model = ' + json.dumps(model),
        'model_reasoning_effort = "medium"',
        'approval_policy = "never"',
        'sandbox_mode = "read-only"',
        'web_search = "disabled"',
        'developer_instructions = ' + json.dumps(instructions),
        '', '[features]', 'shell_tool = false', 'apps = false', 'plugins = false', 'multi_agent = false',
        '', '[skills]', 'include_instructions = false',
        '', '[skills.bundled]', 'enabled = false',
        '', '[mcp_servers.pie_contract]',
        'command = ' + json.dumps(sys.executable.replace('\\', '/')),
        'args = ' + json.dumps([Path(__file__).resolve().as_posix(), 'serve', '--state', (directory / 'controller_state.json').resolve().as_posix()]),
        'startup_timeout_sec = 30', 'tool_timeout_sec = 180',
        'enabled_tools = ["pie_choose_operation", "pie_fill_bindings", "pie_execute_bound", "pie_return_consequence"]',
    ]
    (directory / "config.toml").write_text("\n".join(config) + "\n", encoding="utf-8")
    manifest = {"schema": "pie-subscription-frontend-v0.1", "model": model,
                "authentication": "CHATGPT_ONLY", "requires_api_key": False,
                "model_client": str(codex), "model_client_version": version,
                "model_client_source": reference(codex), "mcp_frontend": reference(Path(__file__)),
                "controller_source": reference(HERE / "pie_agent.py"),
                "config_source": reference(directory / "config.toml"),
                "sources": ["https://learn.chatgpt.com/docs/auth", "https://learn.chatgpt.com/docs/config-file/config-reference"],
                "note": "Uses included Codex access and its applicable plan limits. This does not change Agents API billing or product permissions."}
    save(directory / "FRONTEND.json", manifest)
    return manifest


def overrides(config: dict, prefix=()):
    for key, value in config.items():
        path = (*prefix, key)
        if isinstance(value, dict):
            yield from overrides(value, path)
        else:
            yield ".".join(path) + "=" + json.dumps(value, ensure_ascii=False)


def run(directory: Path, prompt_path: Path, max_passes: int, *, chat_turn: bool = False):
    frontend = read(directory / "FRONTEND.json")
    codex = Path(frontend["model_client"])
    if reference(codex) != frontend["model_client_source"]:
        raise ValueError("The model client changed; re-export the configuration deliberately")
    config = tomllib.loads((directory / "config.toml").read_text(encoding="utf-8"))
    if config.get("forced_login_method") != "chatgpt":
        raise ValueError("This frontend requires the subscription sign-in; no API fallback is permitted")
    env = os.environ.copy()
    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "CONTROL_PLANE_API_KEY", "OPENAI_ADMIN_KEY", "OPENAI_EXECUTOR_API_KEY", "CODEX_THREAD_ID", "CODEX_TURN_ID"):
        env.pop(name, None)
    auth = subprocess.run([str(codex), "-c", 'forced_login_method="chatgpt"', "login", "status"],
                          env=env, text=True, capture_output=True, timeout=20)
    auth_text = auth.stdout + auth.stderr
    if auth.returncode or "Logged in using ChatGPT" not in auth_text:
        raise ValueError("A ChatGPT subscription sign-in is required. Use codex login; this runner will not use an API key.")
    save(directory / "AUTH_STATUS.json", {"command": "codex -c forced_login_method=chatgpt login status",
                                         "result": auth_text.strip(), "api_key_environment_removed": True})
    demand = prompt_path.read_text(encoding="utf-8")
    progress_path = directory / "RUN_PROGRESS.json"
    with state_lock(directory / "subscription_model_runner.json"):
        records = read(progress_path).get("passes", []) if progress_path.exists() else []
        next_index = 1 + max((record["pass"] for record in records), default=0)
        for index in range(next_index, next_index + max_passes):
            state = read(directory / "controller_state.json")
            if state["phase"] == "DONE" and not (chat_turn and index == next_index):
                break
            if state["phase"] in ("SUSPENDED", "EXECUTING", "RETURN_BLOCKED") and not (chat_turn and index == next_index):
                break
            packet = {"original_demand": demand, "current_phase": state["phase"], "selected_operation": state.get("operation"),
                      "retained_bindings": state.get("values", {}),
                      "actual_consequence": state.get("consequence"),
                      "instruction": "Perform the available next PIE work. Continue through the returned configuration when possible. Do not claim success without the actual execution and return. No external search, file edits, delegation or extra operations are required."}
            if chat_turn:
                packet["instruction"] = "Answer the newest user message in the recorded conversation. Discussion can finish without tools. If the user requests admitted PIE work, continue that work through its actual consequence/return; otherwise do not select or repeat an operation. Earlier conversation is context, not a fresh execution instruction."
            packet_path = directory / f"context_{index:02}.json"
            save(packet_path, packet)
            command = [str(codex), "exec", "--ignore-user-config", "--strict-config", "--skip-git-repo-check",
                       "--ephemeral", "-C", str(directory), "--json", "--color", "never",
                       "--output-schema", str(directory / "output.schema.json"),
                       "--output-last-message", str(directory / f"answer_{index:02}.json")]
            for setting in overrides(config):
                command.extend(["-c", setting])
            command.append("-")
            start = time.time()
            with (directory / f"events_{index:02}.jsonl").open("wb") as out, (directory / f"stderr_{index:02}.log").open("wb") as err:
                process = subprocess.run(command, input=json.dumps(packet).encode("utf-8"), env=env, stdout=out, stderr=err, timeout=300,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            after = read(directory / "controller_state.json")
            row = {"pass": index, "exit_code": process.returncode, "phase_before": state["phase"], "phase_after": after["phase"],
                   "seconds": round(time.time() - start, 3), "input_source": reference(packet_path),
                   "events_source": reference(directory / f"events_{index:02}.jsonl"),
                   "stderr_source": reference(directory / f"stderr_{index:02}.log")}
            records.append(row)
            save(directory / "RUN_PROGRESS.json", {"passes": records, "phase": after["phase"]})
            print(json.dumps(row), flush=True)
            if process.returncode or after["phase"] == state["phase"]:
                break
        state = read(directory / "controller_state.json")
        result = {"schema": "pie-subscription-model-run-v0.1", "status": "PASS" if state["phase"] == "DONE" else "OPEN",
                  "authentication": "CHATGPT_SUBSCRIPTION", "api_key_used": False, "agents_api_used": False,
                  "passes": records, "phase": state["phase"], "actual_consequence": state.get("consequence"),
                  "native_closure": state.get("native_closure"), "state_source": reference(directory / "controller_state.json")}
        save(directory / "SUBSCRIPTION_RESULT.json", result)
        print(json.dumps({"status": result["status"], "phase": result["phase"], "result": reference(directory / "SUBSCRIPTION_RESULT.json")}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    serving = sub.add_parser("serve"); serving.add_argument("--state", type=Path, required=True)
    exporting = sub.add_parser("export"); exporting.add_argument("--output", type=Path, required=True); exporting.add_argument("--model", default="gpt-6.2-astra"); exporting.add_argument("--chat", action="store_true")
    running = sub.add_parser("run"); running.add_argument("--directory", type=Path, required=True); running.add_argument("--prompt", type=Path, default=HERE / "ready/TEST_PROMPT.txt"); running.add_argument("--max-passes", type=int, default=6); running.add_argument("--chat-turn", action="store_true")
    args = parser.parse_args()
    if args.command == "serve":
        asyncio.run(serve(args.state))
    elif args.command == "export":
        print(json.dumps(asyncio.run(export(args.output, args.model, chat=args.chat)), indent=2))
    else:
        run(args.directory, args.prompt, args.max_passes, chat_turn=args.chat_turn)


if __name__ == "__main__":
    main()

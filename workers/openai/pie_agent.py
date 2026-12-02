"THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.\n\nProject native PIE contracts into Agents tools; execute through the existing MCP.\n\nNo API model session is created by export or demo. The attach command services\nan explicitly supplied Agents session. Model-generated text has no write port\nto the controller's phase, bound values or execution receipts.\n"
from __future__ import annotations

import argparse
import asyncio
from contextlib import asynccontextmanager, contextmanager
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

import httpx
from jsonschema import Draft202012Validator
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
DEFAULT_PLUGIN = Path(os.environ["PIE_PLUGIN_ROOT"]) if os.environ.get("PIE_PLUGIN_ROOT") else Path(__file__).resolve().parents[2] / "runtime/distribution/plugin"
API_ROOT = "https://api.openai.com/v1"


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def reference(path: Path) -> dict:
    return {"path": path.resolve().as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


class ProjectionError(ValueError):
    pass


def check_source(ref: dict) -> None:
    if reference(Path(ref["path"]))["sha256"] != ref["sha256"]:
        raise ProjectionError("SOURCE_CHANGED: re-export this native declaration before continuing")


def decode(result: Any) -> dict:
    if isinstance(result, dict):
        value = result
    else:
        value = result.model_dump(mode="json", exclude_none=True)
    if value.get("structuredContent"):
        parsed = value["structuredContent"]
    else:
        texts = [c.get("text", "") for c in value.get("content", []) if c.get("type") == "text"]
        text = "\n".join(texts)
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = {"outcome": text} if text.startswith("CLOSE_") else {"message": text}
    if not isinstance(parsed, dict):
        parsed = {"value": parsed}
    if value.get("isError"):
        parsed = {"mcp_error": True, "detail": parsed}
    return parsed


@asynccontextmanager
async def native_client(plugin: Path = DEFAULT_PLUGIN):
    config = read(plugin / ".mcp.json")["mcpServers"]["pie-host-runtime"]
    env = os.environ.copy()
    env.update({k: str(v) for k, v in config.get("env", {}).items()})
    for name in ("OPENAI_API_KEY", "OPENAI_ADMIN_KEY", "CONTROL_PLANE_API_KEY", "CODEX_API_KEY",
                 "OPENAI_EXECUTOR_API_KEY", "CODEX_THREAD_ID", "CODEX_TURN_ID"):
        env.pop(name, None)
    cwd = Path(config.get("cwd", "."))
    if not cwd.is_absolute():
        cwd = plugin / cwd
    params = StdioServerParameters(command=config["command"], args=["-u", *config.get("args", [])],
                                   env=env, cwd=str(cwd))
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=180)) as session:
            await session.initialize()

            async def call(name: str, arguments: dict) -> dict:
                return decode(await session.call_tool(name, arguments))

            yield call


def json_schema(field: Any, path: str, residue: list) -> dict:
    """Project the native field language; retain non-JSON-Schema obligations."""
    if isinstance(field, str):
        if field == "path":
            return {"type": "string"}
        raise ProjectionError(f"Unsupported native field spelling at {path}: {field}")
    if not isinstance(field, dict):
        raise ProjectionError(f"Not a native schema object at {path}")
    result = {}
    aliases = {"min_items": "minItems", "max_items": "maxItems", "min_length": "minLength", "max_length": "maxLength"}
    simple = {"type", "enum", "const", "description", "minimum", "maximum", "pattern", "format", "minItems", "maxItems", "minLength", "maxLength"}
    for key, value in field.items():
        target = aliases.get(key, key)
        if key == "properties":
            result[key] = {k: json_schema(v, path + "/properties/" + k, residue) for k, v in value.items()}
        elif key in ("items", "additionalProperties"):
            result[key] = value if isinstance(value, bool) else json_schema(value, path + "/" + key, residue)
        elif key in ("anyOf", "oneOf", "allOf"):
            result[key] = [json_schema(v, path + f"/{key}/{i}", residue) for i, v in enumerate(value)]
        elif key == "required":
            result[key] = value
        elif target in simple:
            result[target] = value
        elif key not in ("optional", "default"):
            residue.append({"native_path": path + "/" + key, "value": value, "enforced_by": "NATIVE_PIE_INTAKE_OR_EXECUTOR"})
    # Additional-property policy is derived only where native source declares it.
    # Controller envelope objects below have their own explicit closed schema.
    Draft202012Validator.check_schema(result)
    return result


def object_schema(properties: dict, required: list | None = None) -> dict:
    return {"type": "object", "properties": properties,
            "required": list(properties) if required is None else required, "additionalProperties": False}


@contextmanager
def state_lock(path: Path):
    lock_path = path.with_suffix(path.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            if not handle.read(1):
                handle.write(b"0"); handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise ProjectionError("CONTROLLER_BUSY: another process owns this state") from error
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


class Controller:
    def __init__(self, state_file: Path, call):
        self.path, self.call = state_file, call
        self.state = read(state_file)
        self.mutex = asyncio.Lock()

    @classmethod
    async def create(cls, path: Path, call, operations: list[str], *, model: str = "gpt-6.2-astra"):
        if path.exists():
            raise ProjectionError("State already exists; resume it or choose a new state path")
        catalog = {}
        for identity in dict.fromkeys(operations):
            declaration = await call("pie_tools", {"action": "describe", "identity": identity})
            if declaration.get("status") != "DECLARED_TOOL_CONTRACT":
                raise ProjectionError(f"No declared executable contract for {identity}: {declaration}")
            op = declaration["operation"]
            if not op.get("intake", {}).get("fields"):
                raise ProjectionError(f"No projectable intake fields for {identity}")
            check_source(declaration["registry_source"])
            catalog[identity] = declaration
        save(path, {"schema": "pie-agents-controller-state-v0.1", "phase": "SELECT", "revision": 0,
                    "catalog": catalog, "operation": None, "values": {}, "calls": {}, "model": model,
                    "scope": "agents_contract_projection_" + digest(str(path.resolve()))[:16],
                    "session_id": None, "session_base_tools": None, "session_sync": "UNATTACHED"})
        return cls(path, call)

    def persist(self):
        save(self.path, self.state)

    def advance(self, phase: str):
        self.state["phase"] = phase
        self.state["revision"] += 1

    @property
    def epoch(self):
        return digest({k: self.state.get(k) for k in ("phase", "revision", "operation", "values", "scope")})[:24]

    def tools(self) -> list[dict]:
        epoch = {"type": "string", "enum": [self.epoch]}
        phase = self.state["phase"]
        tools = []

        def add(name, description, properties):
            tools.append({"type": "function", "name": name, "description": description,
                          "parameters": object_schema({"configuration_epoch": epoch, **properties})})

        if phase in ("SELECT", "BIND", "READY", "DONE"):
            add("pie_choose_operation", "Select an allowed native PIE operation and recover its actual binding form. This does not execute it.",
                {"operation": {"type": "string", "enum": list(self.state["catalog"])}})
        if phase == "BIND":
            declaration = self.state["catalog"][self.state["operation"]]
            fields = declaration["operation"]["intake"]["fields"]
            residue = []
            properties = {k: json_schema(v, "/intake/fields/" + k, residue) for k, v in fields.items()}
            required = [k for k, v in fields.items() if not v.get("optional", False)]
            add("pie_fill_bindings", "Supply the actual native intake values. PIE checks them; missing or invalid values preserve the construction obligation.",
                {"values": object_schema(properties, required)})
        elif phase == "READY":
            add("pie_execute_bound", "Execute the native operation using only the controller's currently accepted bindings. The executor supplies the actual result.", {})
        elif phase in ("AWAITING_RETURN", "RETURN_BLOCKED"):
            add("pie_return_consequence", "Return the actual stored PIE consequence to its owned cell. No result or cell identity can be supplied by the model.", {})
        return tools

    def manifest(self) -> dict:
        operations = {}
        for identity, declaration in self.state["catalog"].items():
            residue = []
            for key, field in declaration["operation"]["intake"]["fields"].items():
                json_schema(field, "/intake/fields/" + key, residue)
            operations[identity] = {"registry_source": declaration["registry_source"],
                                    "intake_identity": declaration["operation"]["intake"]["identity"],
                                    "fields": declaration["operation"]["intake"]["fields"],
                                    "formal": declaration["operation"]["intake"].get("formal"),
                                    "goal": declaration["operation"]["intake"].get("goal"),
                                    "ancestry": declaration["operation"].get("ancestry", []),
                                    "runtime_owned_constraints": residue}
        return {"schema": "pie-agent-configuration-projection-v0.1", "phase": self.state["phase"],
                "configuration_epoch": self.epoch, "operations": operations,
                "controller_policy_source": reference(HERE / "PILE.json"),
                "compiler_source": reference(Path(__file__)),
                "phase_owner": "LOCAL_CONTROLLER_FROM_NATIVE_INTAKE_AND_ACTUAL_RETURN",
                "model_cannot_supply": ["phase", "accepted_bindings", "execution_witness", "native_cell_identity"],
                "projection_limit": "JSON Schema projects field structure; native semantic/source/formal predicates remain executable in PIE."}

    def agent(self) -> dict:
        return {"name": "PIE contract projection", "model": self.state["model"],
                "instructions": "Work through the currently available PIE functions. Select the operation, bind its actual inputs, execute when available, and return its actual consequence. Missing bindings are construction obligations. Never invent sources or execution evidence. Explain real results concisely; a proposed explanation is not a backend receipt.",
                "tools": self.tools(), "multi_agent": {"enabled": False},
                "reasoning": {"effort": "medium", "summary": "concise"},
                "text": {"format": {"type": "json_schema", "schema": object_schema({
                    "message": {"type": "string"},
                    "evidence_refs": {"type": "array", "items": {"type": "string"}}
                })}, "verbosity": "medium"}}

    def export(self, directory: Path):
        save(directory / "agent.json", self.agent())
        save(directory / "projection_manifest.json", self.manifest())

    async def dispatch(self, name: str, arguments: dict, *, turn_id: str, call_id: str) -> dict:
        async with self.mutex:
            with state_lock(self.path):
                self.state = read(self.path)
                key = digest([self.state.get("session_id"), turn_id, call_id])
                request_digest = digest([name, arguments])
                prior = self.state["calls"].get(key)
                if prior:
                    if prior["request_digest"] != request_digest:
                        return {"ok": False, "code": "CALL_ID_CONFLICT"}
                    if prior["status"] == "completed":
                        return prior["output"]
                    return {"ok": False, "code": "UNCERTAIN_PRIOR_CALL", "instruction": "Recover the recorded native consequence before retrying execution."}
                try:
                    for item in self.state["catalog"].values():
                        check_source(item["registry_source"])
                    tool = next((x for x in self.tools() if x["name"] == name), None)
                    if tool is None:
                        raise ProjectionError("TOOL_NOT_AVAILABLE: " + name)
                    errors = list(Draft202012Validator(tool["parameters"]).iter_errors(arguments))
                    if errors:
                        raise ProjectionError("ARGUMENT_CONSTRAINT: " + "; ".join(e.message for e in errors[:3]))
                except (ProjectionError, OSError) as error:
                    return {"ok": False, "code": str(error).split(":")[0], "error": str(error), "phase": self.state["phase"]}
                self.state["calls"][key] = {"status": "started", "request_digest": request_digest}
                self.persist()
                try:
                    result = await self._perform(name, arguments)
                except Exception as error:
                    self.advance("SUSPENDED")
                    self.state["last_error"] = {"type": type(error).__name__, "message": str(error)[:2000]}
                    self.persist()
                    return {"ok": False, "code": "CALL_OUTCOME_UNCERTAIN", "error": self.state["last_error"],
                            "instruction": "Inspect the native records. This controller will not repeat an uncertain call automatically."}
                output = {"ok": True, "phase": self.state["phase"], "configuration_epoch": self.epoch, "result": result}
                self.state["calls"][key] = {"status": "completed", "request_digest": request_digest, "output": output}
                self.persist()
                return output

    async def _perform(self, name, arguments):
        if name == "pie_choose_operation":
            identity = arguments["operation"]
            self.state["operation"], self.state["values"] = identity, {}
            reply = await self.call("pie_tools", {"action": "prepare", "identity": identity, "scope": self.state["scope"]})
            if reply.get("mcp_error"):
                raise ProjectionError("NATIVE_PREPARATION_ERROR: " + json.dumps(reply))
            self.state["native_prepare"] = reply
            self.advance("BIND")
            return reply
        declaration = self.state["catalog"][self.state["operation"]]
        intake = {"schema_id": declaration["operation"]["intake"]["identity"]}
        if name == "pie_fill_bindings":
            values = arguments["values"]
            reply = await self.call("pie_prepare_request", {"question": self.state["operation"], "scope": self.state["scope"],
                                                           "context": {"intake": {**intake, "values": values}}})
            if reply.get("mcp_error"):
                raise ProjectionError("NATIVE_BINDING_ERROR: " + json.dumps(reply))
            self.state["native_prepare"] = reply
            if reply.get("intake", {}).get("status") == "COMPILED":
                self.state["values"] = values
                self.advance("READY")
            else:
                self.advance("BIND")
            return reply
        if name == "pie_execute_bound":
            self.advance("EXECUTING"); self.persist()
            reply = await self.call("pie_execute_contract", {"question": self.state["operation"], "scope": self.state["scope"],
                       "context": {"execution_authorized": True, "intake": {**intake, "values": self.state["values"]}}})
            if reply.get("mcp_error"):
                raise ProjectionError("NATIVE_EXECUTION_ERROR: " + json.dumps(reply))
            consequence = reply.get("routed_action", {}).get("actual_consequence")
            if not consequence:
                self.state["native_prepare"] = reply
                self.advance("BIND")
                return reply
            witness = consequence.get("execution_witness")
            if not witness:
                raise ProjectionError("Actual consequence has no source-bound witness")
            check_source(witness)
            cell = reply.get("current_scope", {}).get("active_cell_identity")
            if not cell:
                raise ProjectionError("Actual consequence has no owned cell identity")
            self.state["native_execution"] = reply
            self.state["consequence"], self.state["owned_cell"] = consequence, cell
            self.advance("AWAITING_RETURN")
            return consequence
        if name == "pie_return_consequence":
            reply = await self.call("pie_return_result", {"active_cell_identity": self.state["owned_cell"], "files_changed": [],
                                   "result": self.state["consequence"], "unexpected_residue": []})
            if reply.get("mcp_error"):
                self.state["native_closure"] = reply
                self.advance("RETURN_BLOCKED")
                return reply
            outcome = reply.get("outcome", "")
            self.state["native_closure"] = reply
            self.advance("DONE" if outcome in ("CLOSE_CURRENT", "CLOSE_AND_CARRY_CHILD") else "RETURN_BLOCKED")
            return reply
        raise ProjectionError("Unknown controller function")


class AgentsAPI:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def request(self, method, path, body=None):
        headers = {"Idempotency-Key": "pie-" + digest([path, body])} if method == "POST" and path.endswith("/events") else None
        reply = await self.client.request(method, path, json=body, headers=headers)
        reply.raise_for_status()
        return reply.json() if reply.content else {"accepted": True, "http_status": reply.status_code}

    async def service_once(self, controller: Controller, session_id: str) -> dict:
        if not session_id or "/" in session_id or "?" in session_id:
            raise ProjectionError("Use the actual Agents session ID")
        session = await self.request("GET", f"agents/sessions/{session_id}")
        if controller.state.get("session_id") not in (None, session_id):
            raise ProjectionError("Controller state belongs to another session")
        if controller.state["session_base_tools"] is None:
            controller.state["session_base_tools"] = session.get("agent", {}).get("tools", [])
        controller.state["session_id"] = session_id
        controller.state["session_sync"] = "PENDING"
        controller.persist()
        # Replace the list, rather than retaining other tools as a bypass.
        await self.request("POST", f"agents/sessions/{session_id}", {"agent": {"tools": controller.tools()}})
        controller.state["session_sync"] = "SYNCED"; controller.persist()
        actions = session.get("required_actions") or []
        handled = []
        for action in actions:
            if action.get("type") != "function_call":
                continue
            arguments = action.get("arguments", {})
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except ValueError:
                    arguments = {}
            result = await controller.dispatch(action["name"], arguments, turn_id=action["turn_id"], call_id=action["call_id"])
            # New contracts arrive before the tool result lets the harness continue.
            await self.request("POST", f"agents/sessions/{session_id}", {"agent": {"tools": controller.tools()}})
            event = {"type": "agent.session.input.tool_result", "turn_id": action["turn_id"], "call_id": action["call_id"],
                     "success": result["ok"]}
            if result["ok"]:
                event["output"] = json.dumps(result, ensure_ascii=False)
            else:
                event["error"] = json.dumps(result, ensure_ascii=False)
            await self.request("POST", f"agents/sessions/{session_id}/events", {"events": [event]})
            handled.append({"call_id": action["call_id"], "ok": result["ok"], "phase": controller.state["phase"]})
        return {"session_id": session_id, "phase": controller.state["phase"], "handled": handled}


async def demonstrate(call, output: Path, model: str):
    output.mkdir(parents=True, exist_ok=True)
    state_path = output / "demo_state.json"
    if state_path.exists():
        raise ProjectionError("Use a new demo output directory to preserve prior evidence")
    controller = await Controller.create(state_path, call, ["ReadoutTransport"], model=model)
    sequence = []

    async def act(name, values, identifier):
        args = {"configuration_epoch": controller.epoch, **values}
        result = await controller.dispatch(name, args, turn_id="local_demonstration", call_id=identifier)
        sequence.append({"name": name, "arguments": args, "reply": result, "available_after": [x["name"] for x in controller.tools()]})
        return result, args

    controller.export(output / "01_select")
    await act("pie_choose_operation", {"operation": "ReadoutTransport"}, "select")
    assert controller.state["phase"] == "BIND"
    controller.export(output / "02_bind")
    blocked, _ = await act("pie_execute_bound", {}, "premature_execution")
    assert not blocked["ok"] and blocked["code"] == "TOOL_NOT_AVAILABLE"
    missing, _ = await act("pie_fill_bindings", {"values": {}}, "empty_bindings")
    assert not missing["ok"] and missing["code"] == "ARGUMENT_CONSTRAINT"
    case = {"schema": "pie-readout-transport-case-v0.1",
            "scope": {"domain": "agent_configuration_demonstration", "basis": "two_declared_coordinates", "units": "dimensionless"},
            "sources": [reference(HERE / "PILE.json")], "input_axes": ["x", "y"],
            "stages": [{"id": "sum_and_contrast", "input_axes": ["x", "y"], "output_axes": ["visible_sum", "retained_contrast"], "matrix": [[1, 1], [1, -1]]}],
            "visible_rows": [0], "residue_rows": [1],
            "states": [{"id": "balanced", "values": [1, -1]}, {"id": "zero", "values": [0, 0]}]}
    save(output / "case.json", case)
    bad_source = {**reference(output / "case.json"), "sha256": "0" * 64}
    rejected, _ = await act("pie_fill_bindings", {"values": {"case_source": bad_source}}, "false_source_hash")
    assert rejected["ok"] and controller.state["phase"] == "BIND"
    assert rejected["result"]["intake"]["status"] == "NEEDS_BINDINGS"
    assert not any(x["name"] == "pie_execute_bound" for x in controller.tools())
    accepted, _ = await act("pie_fill_bindings", {"values": {"case_source": reference(output / "case.json")}}, "bind")
    if controller.state["phase"] != "READY":
        save(output / "failure.json", {"sequence": sequence, "state": controller.state})
        raise ProjectionError("Native binding did not compile; inspect failure.json")
    controller.export(output / "03_execute")
    result, execute_args = await act("pie_execute_bound", {}, "execute")
    if controller.state["phase"] != "AWAITING_RETURN":
        save(output / "failure.json", {"sequence": sequence, "state": controller.state})
        raise ProjectionError("No actual native consequence; inspect failure.json")
    controller.export(output / "04_return")
    await act("pie_return_consequence", {}, "return")
    assert controller.state["phase"] == "DONE", controller.state.get("native_closure")
    before = reference(state_path)
    resumed = Controller(state_path, call)
    replay = await resumed.dispatch("pie_execute_bound", execute_args, turn_id="local_demonstration", call_id="execute")
    assert replay == result and before == reference(state_path)
    record = {"schema": "pie-agents-projection-demonstration-v0.1", "status": "PASS", "sequence": sequence,
              "restart_reused_actual_result_without_execution": True, "native_consequence": controller.state["consequence"],
              "native_closure": controller.state["native_closure"], "state_source": reference(state_path),
              "paid_model_calls": 0, "scope": "Native PIE execution through generated function contracts; no hosted-agent performance measurement."}
    save(output / "demonstration.json", record)
    return {"status": "PASS", "record": reference(output / "demonstration.json"),
            "execution_witness": controller.state["consequence"]["execution_witness"]}


async def run(args):
    async with native_client(args.plugin) as call:
        if args.command == "demo":
            print(json.dumps(await demonstrate(call, args.output, args.model), indent=2)); return
        if args.command == "export":
            controller = await Controller.create(args.output / "controller_state.json", call, args.operation or ["ReadoutTransport"], model=args.model)
            controller.export(args.output)
            print(json.dumps({"agent": reference(args.output / "agent.json"), "manifest": reference(args.output / "projection_manifest.json"), "state": str(controller.path)})); return
        controller = Controller(args.state, call)
        key = os.environ.get(args.api_key_env)
        if not key:
            raise ProjectionError(f"Set {args.api_key_env} in this process; do not put credentials in the agent JSON")
        # Separate runner lease prevents two watchers racing the same session.
        with state_lock(args.state.with_name(args.state.name + ".runner")):
            async with httpx.AsyncClient(base_url=API_ROOT + "/", headers={"Authorization": "Bearer " + key, "OpenAI-Beta": "agents=v1"}, timeout=60) as http:
                api = AgentsAPI(http)
                while True:
                    result = await api.service_once(controller, args.session_id)
                    print(json.dumps(result), flush=True)
                    controller.export(args.state.parent)
                    if args.once:
                        break
                    await asyncio.sleep(args.interval)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, default=DEFAULT_PLUGIN)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("export", "demo"):
        item = sub.add_parser(name)
        item.add_argument("--output", type=Path, required=True)
        item.add_argument("--model", default="gpt-6.2-astra")
        if name == "export":
            item.add_argument("--operation", action="append")
    attach = sub.add_parser("attach")
    attach.add_argument("--session-id", required=True)
    attach.add_argument("--state", type=Path, required=True)
    attach.add_argument("--api-key-env", default="OPENAI_API_KEY")
    attach.add_argument("--interval", type=float, default=2)
    attach.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print("Controller stopped; state and completed call results retained.")


if __name__ == "__main__":
    main()

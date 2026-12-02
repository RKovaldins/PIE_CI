"""Focused controller/protocol controls. Mock HTTP is not a live-agent trial."""
import asyncio
import copy
import json
from pathlib import Path
import tempfile
import unittest

import httpx

from pie_agent import AgentsAPI, Controller, HERE, digest, read, reference, save


class ProtocolControls(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.calls = []
        self.declaration = read(HERE / "NATIVE_DECLARATION.json")
        self.form = read(HERE / "NATIVE_FORM.json")
        # A local fixture owns this protocol test; no original host path is
        # needed and no real native or model turn is dispatched.
        self.declaration["registry_source"] = reference(HERE / "NATIVE_FORM.json")

        async def native(name, arguments):
            self.calls.append((name, arguments))
            if name == "pie_tools" and arguments["action"] == "describe":
                return copy.deepcopy(self.declaration)
            if name == "pie_tools" and arguments["action"] == "prepare":
                return copy.deepcopy(self.form)
            raise AssertionError("This protocol control must not execute native work")

        self.native = native
        self.controller = await Controller.create(self.directory / "state.json", native, ["ReadoutTransport"])

    async def asyncTearDown(self):
        self.temp.cleanup()

    async def test_pending_call_result_follows_tool_refresh_and_accepts_empty_202(self):
        action = {"type": "function_call", "turn_id": "turn_test", "call_id": "call_test", "name": "pie_choose_operation",
                  "arguments": {"configuration_epoch": self.controller.epoch, "operation": "ReadoutTransport"}}
        requests = []

        async def handler(request):
            body = json.loads(request.content) if request.content else None
            requests.append((request.method, request.url.path, body, request.headers.get("Idempotency-Key")))
            if request.method == "GET":
                return httpx.Response(200, json={"id": "session_test", "agent": {"tools": []}, "required_actions": [action]})
            if request.url.path.endswith("/events"):
                return httpx.Response(202)
            return httpx.Response(200, json={"id": "session_test"})

        async with httpx.AsyncClient(base_url="https://local-test.invalid/v1/", transport=httpx.MockTransport(handler)) as client:
            api = AgentsAPI(client)
            first = await api.service_once(self.controller, "session_test")
            native_count = len(self.calls)
            await api.service_once(Controller(self.controller.path, self.native), "session_test")
        self.assertEqual(first["phase"], "BIND")
        self.assertEqual(len(self.calls), native_count, "retry must reuse the native result")
        posts = [x for x in requests if x[0] == "POST"]
        self.assertEqual(posts[1][1], "/v1/agents/sessions/session_test")
        self.assertEqual({x["name"] for x in posts[1][2]["agent"]["tools"]}, {"pie_choose_operation", "pie_fill_bindings"})
        event = posts[2][2]["events"][0]
        self.assertEqual((event["turn_id"], event["call_id"]), ("turn_test", "call_test"))
        self.assertTrue(event["success"])
        self.assertEqual(posts[2][3], posts[5][3], "same accepted result gets the same idempotency key")

    async def test_unavailable_execution_does_not_reach_native(self):
        before = len(self.calls)
        reply = await self.controller.dispatch("pie_execute_bound", {"configuration_epoch": self.controller.epoch}, turn_id="t", call_id="c")
        self.assertEqual(reply["code"], "TOOL_NOT_AVAILABLE")
        self.assertEqual(len(self.calls), before)

    async def test_stale_configuration_does_not_reach_native(self):
        reply = await self.controller.dispatch("pie_choose_operation", {"configuration_epoch": "stale", "operation": "ReadoutTransport"}, turn_id="t", call_id="c")
        self.assertEqual(reply["code"], "ARGUMENT_CONSTRAINT")
        self.assertEqual(len(self.calls), 1)

    async def test_changed_declaration_invalidates_configuration(self):
        copied = self.directory / "registry.json"
        copied.write_text("original", encoding="utf-8")
        self.controller.state["catalog"]["ReadoutTransport"]["registry_source"] = reference(copied)
        self.controller.persist()
        copied.write_text("changed", encoding="utf-8")
        reply = await self.controller.dispatch("pie_choose_operation", {"configuration_epoch": self.controller.epoch, "operation": "ReadoutTransport"}, turn_id="t", call_id="c")
        self.assertEqual(reply["code"], "SOURCE_CHANGED")
        self.assertEqual(len(self.calls), 1)

    async def test_uncertain_call_survives_restart_without_reexecution(self):
        arguments = {"configuration_epoch": self.controller.epoch}
        key = digest([None, "turn_test", "call_test"])
        self.controller.state["calls"][key] = {"status": "started", "request_digest": digest(["pie_execute_bound", arguments])}
        self.controller.state["phase"] = "EXECUTING"
        self.controller.persist()
        resumed = Controller(self.controller.path, self.native)
        reply = await resumed.dispatch("pie_execute_bound", arguments, turn_id="turn_test", call_id="call_test")
        self.assertEqual(reply["code"], "UNCERTAIN_PRIOR_CALL")
        self.assertEqual(len(self.calls), 1)

    async def test_call_identity_cannot_change_its_arguments(self):
        args = {"configuration_epoch": self.controller.epoch, "operation": "ReadoutTransport"}
        await self.controller.dispatch("pie_choose_operation", args, turn_id="t", call_id="same")
        reply = await self.controller.dispatch("pie_choose_operation", {**args, "operation": "other"}, turn_id="t", call_id="same")
        self.assertEqual(reply["code"], "CALL_ID_CONFLICT")
        self.assertEqual(len(self.calls), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

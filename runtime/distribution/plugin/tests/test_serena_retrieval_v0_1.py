"""Cone-to-call tests; synthetic fixtures never start another server."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN.parent))
from pie_runtime.workflow_runtime import project_work_cone

spec = importlib.util.spec_from_file_location("retrieval", PLUGIN / "mcp_proxy/pie_serena_retrieval_v0_1.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="PIE scoped retrieval ")
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.root, self.state = self.home / "field", self.home / "host-state"
        self.root.mkdir()
        self.file = self.root / "generator.py"
        self.file.write_text("def generate_family():\n    return []\n", encoding="utf-8")
        self.cone = project_work_cone({"active_cell_identity": "cell-A", "scope": "fixture",
            "admitted_files": [str(self.file)]}, root=self.root)

    def bind(self, cone=None):
        return api.bind(cone or self.cone, state=self.state, root=self.root)

    def args(self, **extra):
        return dict(cone_identity=self.bind()["cone_identity"], query="generate", **extra)

    def test_runtime_constructs_literal_query_paths(self):
        args = self.args()
        args["query"] = "generate.*"
        record, calls = api.compile_calls(args, state=self.state, root=self.root)
        self.assertEqual(record["cone"]["cell_identity"], "cell-A")
        self.assertEqual(calls, [{"tool": "search_for_pattern", "arguments": {
            "relative_path": "generator.py", "max_answer_chars": 1200,
            "substring_pattern": "generate\\.\\*", "multiline": False}}])

    def test_independent_requests_have_no_latest_cone(self):
        a = self.args()
        other = self.root / "other.py"
        other.write_text("def other(): pass\n")
        bcone = project_work_cone({"active_cell_identity": "cell-B", "admitted_files": [str(other)]}, root=self.root)
        b = self.bind(bcone)
        self.assertNotEqual(a["cone_identity"], b["cone_identity"])
        for args, expected in [(a, "generator.py"), ({"cone_identity": b["cone_identity"], "query": "other"}, "other.py")]:
            _, calls = api.compile_calls(args, state=self.state, root=self.root)
            self.assertEqual(calls[0]["arguments"]["relative_path"], expected)

    def test_inventory_is_validated_but_not_sent_to_symbol_server(self):
        index = self.root / 'PIE_SOURCE_INDEX.md'
        index.write_text('# Source inventory\n')
        cone = project_work_cone({'active_cell_identity': 'mixed',
            'admitted_files': [str(self.file), str(index)]}, root=self.root)
        bound = self.bind(cone)
        args = dict(cone_identity=bound['cone_identity'], mode='symbol', query='generate')
        seen = Mock(return_value=[{'content': []}])
        result = api.query(args, state=self.state, root=self.root, transport=seen)
        self.assertEqual([r['arguments']['relative_path'] for r in seen.call_args.args[0]], ['generator.py'])
        self.assertEqual(result['excluded_targets'][0]['relative_path'], 'PIE_SOURCE_INDEX.md')
        index.write_text('# stale inventory\n')
        seen.reset_mock()
        self.assertFalse(api.query(args, state=self.state, root=self.root, transport=seen)['dispatched'])
        seen.assert_not_called()

    def test_idempotent_binding_and_fresh_module_recovery(self):
        self.assertEqual(self.bind(), self.bind())
        fresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fresh)
        _, calls = fresh.compile_calls(self.args(mode="symbol"), state=self.state, root=self.root)
        self.assertEqual(calls[0]["tool"], "find_symbol")
        self.assertFalse(calls[0]["arguments"]["include_body"])

    def test_stale_source_refused_before_dispatch(self):
        args = self.args()
        self.file.write_text("# changed\n")
        transport = Mock()
        result = api.query(args, state=self.state, root=self.root, transport=transport)
        self.assertEqual(result["required_relation"], "RECOVER_CURRENT_SOURCE")
        self.assertFalse(result["dispatched"])
        transport.assert_not_called()

    def test_changed_source_during_read_is_not_current_result(self):
        def transport(calls):
            self.file.write_text("# changed during call\n")
            return [{"content": [{"type": "text", "text": "old result"}]}]
        result = api.query(self.args(), state=self.state, root=self.root, transport=transport)
        self.assertEqual(result["status"], "NEEDS_BINDINGS")
        self.assertNotIn("results", result)

    def test_no_caller_path_tool_or_endpoint_override(self):
        for key, value in [("relative_path", "."), ("tool", "activate_project"), ("endpoint", "http://elsewhere")]:
            transport = Mock()
            result = api.query(dict(self.args(), **{key: value}), state=self.state, root=self.root, transport=transport)
            self.assertEqual(result["required_relation"], "CALLER_PATH_OR_TOOL_OVERRIDE_NOT_ADMITTED")
            transport.assert_not_called()

    def test_entire_batch_prevalidated_before_any_call(self):
        other = self.root / "other.py"
        other.write_text("# good")
        cone = project_work_cone({"active_cell_identity": "C", "admitted_files": [str(self.file), str(other)]}, root=self.root)
        bound = self.bind(cone)
        other.unlink()
        transport = Mock()
        result = api.query({"cone_identity": bound["cone_identity"], "query": "x"}, state=self.state, root=self.root, transport=transport)
        self.assertFalse(result["dispatched"])
        transport.assert_not_called()

    def test_field_drift_and_cone_tampering_refused(self):
        args = self.args()
        result = api.query(args, state=self.state, root=self.home, transport=Mock())
        self.assertEqual(result["required_relation"], "BIND_CONE_TO_CURRENT_FIELD")
        path = self.state / "serena-cones" / (args["cone_identity"] + ".json")
        path.write_text("{}")
        self.assertEqual(api.query(args, state=self.state, root=self.root)["required_relation"], "IMMUTABLE_CONE_BINDING_CHANGED")

    def test_escape_empty_or_unmapped_targets_not_bound(self):
        for mutate in [lambda c: c["serena"].update(targets=[]),
                       lambda c: c["serena"]["targets"][0].update(mapping="NEEDS_SOURCE_TRANSPORT"),
                       lambda c: c["serena"]["targets"][0]["serena_call"]["arguments"].update(relative_path="../outside.py")]:
            cone = copy.deepcopy(self.cone)
            mutate(cone)
            self.assertEqual(self.bind(cone)["status"], "NEEDS_BINDINGS")

    def test_underlying_tool_error_not_success(self):
        result = api.query(self.args(), state=self.state, root=self.root, transport=lambda c: [{"isError": True}])
        self.assertEqual(result["status"], "SERENA_RETURN_OPEN")

    def test_no_match_does_not_widen_and_indexing_gaps_explicit(self):
        transport = Mock(return_value=[{"content": [{"type": "text", "text": "{}"}]}])
        result = api.query(self.args(), state=self.state, root=self.root, transport=transport)
        self.assertFalse(result["expansion"]["automatic_expansion"])
        self.assertEqual(result["open_gaps"], api.OPEN_GAPS)
        self.assertEqual(len(transport.call_args.args[0]), 1)

    def test_limits_and_unknown_handle(self):
        for args in [dict(cone_identity="../outside"), dict(self.args(), mode="execute"),
                     dict(self.args(), query=""), dict(self.args(), query="x" * 257)]:
            self.assertEqual(api.query(args, state=self.state, root=self.root, transport=Mock())["status"], "NEEDS_BINDINGS")

    def test_native_route_binds_before_return_and_tool_is_exposed(self):
        proxy_spec = importlib.util.spec_from_file_location("cone_proxy", PLUGIN / "mcp_proxy/pie_mcp_proxy_v0_1.py")
        proxy = importlib.util.module_from_spec(proxy_spec)
        proxy_spec.loader.exec_module(proxy)
        with patch.object(proxy, "_http", return_value={"cell_boundary": {"work_cone": self.cone}}), \
             patch.object(proxy, "_backend_roots", return_value=(self.state, self.root / "PIE_v2.0", self.root)):
            result = proxy._call_tool("pie_route_task", {"question": "fixture route", "scope": "fixture"})
        returned = json.loads(result["content"][0]["text"])
        self.assertEqual(returned["source_retrieval"]["status"], "CONE_BOUND")
        self.assertEqual(returned["source_retrieval"]["next_action"]["tool"], "pie_source_query")
        tool = next(t for t in proxy.TOOLS if t["name"] == "pie_source_query")
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertNotIn("relative_path", tool["inputSchema"]["properties"])
        with patch.object(proxy, "_backend_roots", return_value=(self.state, self.root / "PIE_v2.0", self.root)), \
             patch("asyncio.run", return_value=[{"content": [{"type": "text", "text": "{}"}]}]) as runner:
            result = proxy._call_tool("pie_source_query", dict(cone_identity=returned["source_retrieval"]["cone_identity"], query="generate"))
            # Close the coroutine supplied to the mock, so no un-awaited work leaks.
            runner.call_args.args[0].close()
        self.assertEqual(json.loads(result["content"][0]["text"])["status"], "SCOPED_SERENA_RETURN")


if __name__ == "__main__":
    unittest.main()

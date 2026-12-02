"""The compiled packet fits the original bound without losing its declaration."""
import copy
import json
from pathlib import Path
import unittest

import test_modular_operations_v0_1 as fixtures
from pie_runtime.development_assistant import MAX_CONTEXT_BYTES, _canonical, _validate_request
from pie_runtime.modular_operations import bound_operation_declaration
from pie_runtime.obligation_intake import compile_intake
from pie_runtime.runtime_contracts import runtime_contract_packets
ROOT = fixtures.ROOT


class CompiledContext(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ModularTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        _, self.compiled = compile_intake("Use Abstract_Y", self.fixture.context, "fresh",
            root=ROOT, storage=self.fixture.work / "inputs")

    def test_wire_bound_and_lossless_declaration(self):
        self.assertEqual(MAX_CONTEXT_BYTES, 32768)
        self.assertLessEqual(len(_canonical(self.compiled).encode()), MAX_CONTEXT_BYTES)
        row = bound_operation_declaration(self.compiled, root=ROOT)
        self.assertEqual(row["identity"], "Abstract_Y")
        self.assertEqual(len(row["components"]), 3)
        self.assertEqual(len(runtime_contract_packets(self.compiled,root=ROOT)), 3)
        self.assertEqual(len(self.compiled["construction"]["interfaces"]), 2)
        _validate_request("Use Abstract_Y", self.compiled)

    def test_missing_glue_remains_unexecutable(self):
        self.compiled["construction"]["interfaces"] = []
        result = self.fixture.query(self.fixture.assistant(),
            context=dict(self.compiled, derive_on_miss=False), execute_tools=False)
        self.assertEqual(result["forcing_recovery"]["survivors"], [])

    def test_stale_reference_is_rejected(self):
        context = copy.deepcopy(self.compiled)
        context["operation_declaration_source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "stale retained"):
            bound_operation_declaration(context, root=ROOT)

    def test_legacy_inline_transport_is_unchanged(self):
        row = bound_operation_declaration(self.compiled, root=ROOT)
        self.assertEqual(bound_operation_declaration({"operation_declaration": row}, root=ROOT), row)

    def test_rebound_bytes_cannot_change_the_original_rule(self):
        context = copy.deepcopy(self.compiled)
        binding = context["operation_declaration_source"]
        path = Path(binding["path"])
        record = json.loads(path.read_text(encoding="utf-8"))
        record["declaration"]["host_scope_transport"] = "forged rule"
        path.write_text(json.dumps(record), encoding="utf-8")
        import hashlib
        binding["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "differs from its original"):
            bound_operation_declaration(context, root=ROOT)

    def test_oversized_raw_input_still_rejected(self):
        with self.assertRaisesRegex(ValueError, "32768"):
            _validate_request("Use Abstract_Y", {"unbound": "x" * 32768})

    def test_stale_contract_packet_is_rejected(self):
        context = copy.deepcopy(self.compiled)
        context["runtime_contracts_source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "stale retained runtime contracts"):
            runtime_contract_packets(context,root=ROOT)

    def test_explicit_inline_override_remains_effective(self):
        self.assertEqual(runtime_contract_packets(dict(self.compiled,runtime_contracts=[]),root=ROOT),[])


if __name__ == "__main__":
    unittest.main()

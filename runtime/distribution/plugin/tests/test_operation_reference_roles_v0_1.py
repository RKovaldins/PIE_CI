"""Named-form discovery must survive without promoting mentions to actions."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pie_runtime import modular_operations as operations


class ReferenceRoleTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"identity": identity, "aliases": aliases, "intake": {"identity": "schema." + identity},
                      "ancestry": [], "declaration_source": {"fixture": identity}}
                     for identity, aliases in [("Abstract_Y", ["abstraction"]),
                                               ("pie_engine_start", ["ENGINE", "start ENGINE"]),
                                               ("ConstructPile", ["pile building"]),
                                               ("ColosseumTrial", []), ("Sort_2", [])]]

    def recover(self, question, context=None):
        with patch.object(operations, "declarations", return_value=self.rows):
            return operations.recover_operation(question, context or {})

    def test_explicit_form_requests_remain_recoverable(self):
        for question, identity in [("Use the abstraction tool", "Abstract_Y"),
                                   ("start ENGINE", "pie_engine_start"),
                                   ("pile building", "ConstructPile"),
                                   ("ColosseumTrial", "ColosseumTrial"), ("Sort_2", "Sort_2")]:
            with self.subTest(question=question):
                matches, trace = self.recover(question)
                self.assertEqual([row["identity"] for row in matches], [identity])
                self.assertEqual(trace["candidates"][0]["evidence"]["role"], "FORM_SELECTION_NOT_EXECUTION")

    def test_history_question_prohibition_and_serialized_reference_do_not_select(self):
        for question in ["What is abstraction?", "Explain how start ENGINE worked.",
                         "Write a handoff describing the completed ColosseumTrial. Do not rerun it.",
                         "Do not run ColosseumTrial.", 'The JSON reference is {"primitive":"ColosseumTrial"}.']:
            with self.subTest(question=question):
                matches, trace = self.recover(question)
                self.assertEqual(matches, [])
                self.assertTrue(trace["referents"])
                self.assertTrue(all(row["role"] == "REFERENCE_NOT_EXECUTION" for row in trace["referents"]))

    def test_explicit_schema_still_selects_its_own_form(self):
        matches, _ = self.recover("bound request", {"intake": {"schema_id": "schema.ConstructPile"}})
        self.assertEqual([row["identity"] for row in matches], ["ConstructPile"])


if __name__ == "__main__":
    unittest.main()

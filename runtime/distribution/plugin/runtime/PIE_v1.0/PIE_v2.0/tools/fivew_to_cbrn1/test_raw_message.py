"""Regression for the actual requested input, not an augmented form."""
from pathlib import Path
import contextlib
import io
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convert import InputError, convert, main, parse_input, render

MESSAGE = """XXX
35VLD3676436487
251200ZDEC24
1 ruptured rail car, liquid pool. UN1265
1st responders and hazmat working on site.
standing by.
"""


class RawMessageTests(unittest.TestCase):
    def test_user_message_itself_is_the_entire_input(self):
        result = convert(parse_input(MESSAGE))
        self.assertEqual(result["source_input"]["raw_message"], MESSAGE)
        self.assertEqual(result["lines"]["B"]["fields"], ["35VLD3676436487", "-"])
        self.assertEqual(result["lines"]["F"]["fields"], ["35VLD3676436487", "AA"])
        self.assertEqual(result["lines"]["D"]["fields"], ["251200ZDEC24", "-"])
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "RLD", "1", "TNK", "1"])
        self.assertEqual(result["lines"]["I"]["fields"], ["SURF", "-", "-", "-", "1265"])
        self.assertEqual(result["lines"]["MR"]["fields"], ["RUP", "-"])
        self.assertEqual(result["layout"], "C/B")
        self.assertNotIn("why", result["source_input"])
        self.assertNotIn("5W.why: not recorded", result["review_items"])
        self.assertIn("tank containment", result["interpretation_notes"])
        self.assertIn("hazmat working on site", render(result))
        self.assertIn("standing by", render(result))

    def test_shipped_example_is_exact_user_message(self):
        self.assertEqual(Path(__file__).with_name("example_5w.txt").read_text(encoding="utf-8"), MESSAGE)

    def test_cli_accepts_actual_raw_file_not_an_intermediate_form(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "5w.txt"
            output = Path(directory) / "result.json"
            source.write_text(MESSAGE, encoding="utf-8")
            self.assertEqual(main([str(source), "--format", "json", "-o", str(output)]), 0)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["source_input"]["raw_message"], MESSAGE)
            self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "RLD", "1", "TNK", "1"])

    def test_cli_accepts_paste_via_stdin(self):
        from unittest.mock import patch
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(MESSAGE)), contextlib.redirect_stdout(output):
            self.assertEqual(main(["-"]), 0)
        self.assertIn("G/OBS/RLD/1/TNK/1//", output.getvalue())

    def test_first_responders_is_not_a_container_count(self):
        result = convert(parse_input(MESSAGE.replace("1 ruptured", "2 ruptured")))
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "RLD", "2", "TNK", "2"])

    def test_written_number_and_case_variation(self):
        result = convert(parse_input(MESSAGE.replace("1 ruptured rail car", "One ruptured RAILCAR")))
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "RLD", "1", "TNK", "1"])

    def test_un_number_spacing(self):
        for spelling in ("UN 1265", "UN-1265", "un1265"):
            with self.subTest(spelling=spelling):
                result = convert(parse_input(MESSAGE.replace("UN1265", spelling)))
                self.assertEqual(result["lines"]["I"]["fields"][-1], "1265")

    def test_no_rad_keeps_cb_explicit_rad_switches_ir(self):
        result = convert(parse_input(MESSAGE.replace("liquid pool.", "liquid pool. Radiological incident.")))
        self.assertEqual(result["layout"], "RAD")
        self.assertIn("IR", result["lines"])
        self.assertNotIn("I", result["lines"])
        self.assertIn("UN1265", render(result))

    def test_negated_radiation_not_positive(self):
        for phrase in ("No radiation detected.", "Radiation not detected.", "Radiation is absent."):
            with self.subTest(phrase=phrase):
                result = convert(parse_input(MESSAGE.replace("UN1265", "UN1265. " + phrase)))
                self.assertEqual(result["layout"], "C/B")

    def test_qualified_statement_is_not_promoted_to_observed(self):
        result = convert(parse_input(MESSAGE.replace("1 ruptured", "Suspected 1 ruptured")))
        self.assertEqual(result["lines"]["G"]["fields"][0], "SUS")

    def test_negated_pool_does_not_create_tank_rule(self):
        result = convert(parse_input(MESSAGE.replace("liquid pool", "no liquid pool")))
        self.assertEqual(result["lines"]["G"]["fields"][3], "-")
        self.assertEqual(result["lines"]["MR"]["fields"][0], "-")

    def test_capacity_does_not_become_count_or_spill_quantity(self):
        modified = MESSAGE.replace("1 ruptured rail car, liquid pool. UN1265",
                                   "1 truck; 2 damaged 200-L drums. Continuous leak. UN1265")
        result = convert(parse_input(modified))
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "TPT", "1", "DRM", "2"])
        self.assertEqual(result["lines"]["MR"]["fields"], ["LEAK", "CONT"])
        self.assertNotIn("quantity", result["source_input"])

    def test_multiple_un_numbers_not_arbitrarily_selected(self):
        result = convert(parse_input(MESSAGE.replace("UN1265", "UN1265 and UN1234")))
        self.assertEqual(result["lines"]["I"]["fields"][-1], "-")
        self.assertIn("Multiple UN numbers", result["interpretation_notes"])

    def test_rupture_and_pool_do_not_invent_bearing_or_clock_duration(self):
        result = convert(parse_input(MESSAGE))
        self.assertEqual(result["lines"]["B"]["fields"][1], "-")
        self.assertEqual(result["lines"]["D"]["fields"][1], "-")
        self.assertEqual(result["lines"]["MR"]["fields"][1], "-")

    def test_incomplete_raw_message_is_an_error_not_an_extra_questionnaire(self):
        with self.assertRaises(InputError):
            parse_input("XXX\n35VLD3676436487\n")


if __name__ == "__main__":
    unittest.main()

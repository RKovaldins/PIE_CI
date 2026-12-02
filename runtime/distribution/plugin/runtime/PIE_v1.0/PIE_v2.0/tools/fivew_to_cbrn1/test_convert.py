"""Synthetic cases only; tests validate conversion, not real-world hazard claims."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convert import InputError, convert, main, parse_input, render


def observation(**changes):
    values = {
        "who": "Synthetic training observer",
        "what": "Synthetic observation of an unidentified liquid release.",
        "when": "2026-10-23T15:30:00+03:00",
        "where": "Training bay 4", "why": "unknown",
        "observer": "Training point 1", "bearing": "235DGG",
        "basis": "observed", "delivery": "TPT", "delivery_count": "1",
        "container": "DRM", "container_count": "2", "event": "LEAK",
    }
    values.update(changes)
    return values


class ConversionTests(unittest.TestCase):
    def test_unspecified_rad_defaults_to_cb_not_chemical_fact(self):
        result = convert(observation())
        self.assertEqual(result["layout"], "C/B")
        self.assertEqual(result["report_type"], "NKN")
        self.assertIn("I", result["lines"])
        self.assertNotIn("IR", result["lines"])
        self.assertEqual(result["status"], "DRAFT_REVIEW_REQUIRED")

    def test_explicit_chem_and_bio_headings(self):
        for hazard in ("CHEM", "BIO"):
            with self.subTest(hazard=hazard):
                self.assertEqual(convert(observation(hazard=hazard))["report_type"], hazard)

    def test_radiation_yes_selects_ir(self):
        result = convert(observation(radiation="yes", radiation_fields="RWM/MXR/-/PD/-"))
        self.assertEqual(result["layout"], "RAD")
        self.assertEqual(result["lines"]["IR"]["fields"], ["RWM", "MXR", "-", "PD", "-"])
        self.assertNotIn("I", result["lines"])

    def test_hazard_rad_and_json_boolean_select_ir(self):
        for marker in ({"hazard": "RAD"}, {"radiation": True}):
            with self.subTest(marker=marker):
                self.assertEqual(convert(observation(**marker))["report_type"], "RAD")

    def test_unknown_or_negative_radiation_uses_cb(self):
        for marker in ("unknown", "no", False, "-"):
            with self.subTest(marker=marker):
                self.assertEqual(convert(observation(radiation=marker))["layout"], "C/B")

    def test_radiation_only_in_narrative_is_not_promoted(self):
        result = convert(observation(what="Synthetic radiation alarm description, unclassified."))
        self.assertEqual(result["layout"], "C/B")
        self.assertTrue(any("What mentions radiation" in x for x in result["review_items"]))

    def test_conflicting_markers_refused(self):
        for changes in ({"hazard": "CHEM", "radiation": "yes"},
                        {"hazard": "BIO", "radiation": "yes"},
                        {"hazard": "RAD", "radiation": "no"}):
            with self.subTest(changes=changes), self.assertRaises(InputError):
                convert(observation(**changes))

    def test_ir_cannot_be_silently_discarded(self):
        with self.assertRaisesRegex(InputError, "without a RAD selection"):
            convert(observation(radiation_fields="RWM/MXR/-/PD/-"))

    def test_chemical_fields_in_rad_refused(self):
        with self.assertRaisesRegex(InputError, "RAD uses IR"):
            convert(observation(hazard="RAD", agent="NERV"))

    def test_bad_radiation_flag_refused(self):
        with self.assertRaises(InputError):
            convert(observation(radiation="maybe"))

    def test_nuclear_and_mixed_profiles_not_silently_cb(self):
        for hazard in ("NUC", "C/R", "MIR"):
            with self.subTest(hazard=hazard), self.assertRaises(InputError):
                convert(observation(hazard=hazard))

    def test_iso_time_converted_to_utc(self):
        result = convert(observation())
        self.assertEqual(result["lines"]["D"]["fields"], ["231230ZOCT2026", "-"])

    def test_iso_time_crosses_day_and_year(self):
        result = convert(observation(when="2027-01-01T00:30:00+02:00"))
        self.assertEqual(result["lines"]["D"]["fields"][0], "312230ZDEC2026")

    def test_explicit_military_zone_preserved(self):
        result = convert(observation(when="231530COCT2026"))
        self.assertEqual(result["lines"]["D"]["fields"][0], "231530COCT2026")

    def test_invalid_and_unzoned_times_are_unresolved(self):
        for time in ("2026-10-23T15:30:00", "323030ZOCT2026", "2026-02-30T15:30Z", "today"):
            with self.subTest(time=time):
                result = convert(observation(when=time))
                self.assertEqual(result["lines"]["D"]["fields"][0], "-")
                self.assertEqual(result["source_input"]["when"], time)
                self.assertTrue(any("when:" in x for x in result["review_items"]))

    def test_seconds_loss_disclosed_and_source_retained(self):
        value = "2026-10-23T12:30:45Z"
        result = convert(observation(when=value))
        self.assertEqual(result["lines"]["D"]["fields"][0], "231230ZOCT2026")
        self.assertEqual(result["source_input"]["when"], value)
        self.assertTrue(any("minute precision" in x for x in result["review_items"]))

    def test_incident_and_observer_are_separate(self):
        result = convert(observation())
        self.assertEqual(result["lines"]["B"]["fields"][0], "Training point 1")
        self.assertEqual(result["lines"]["F"]["fields"][0], "Training bay 4")
        self.assertEqual(result["lines"]["F"]["fields"][1], "-")

    def test_missing_observer_not_filled_from_incident(self):
        result = convert(observation(observer="unknown"))
        self.assertEqual(result["lines"]["B"]["fields"][0], "-")
        self.assertEqual(result["lines"]["F"]["fields"][0], "Training bay 4")

    def test_missing_incident_location_not_filled_from_observer(self):
        result = convert(observation(where="unknown"))
        self.assertNotIn("F", result["lines"])

    def test_bearing_needs_units_and_reference(self):
        for bearing in ("235", "361DGT", "6401MLG", "NORTH"):
            with self.subTest(bearing=bearing), self.assertRaises(InputError):
                convert(observation(bearing=bearing))
        self.assertEqual(convert(observation(bearing="2500 MLG"))["lines"]["B"]["fields"][1], "2500MLG")

    def test_event_container_and_counts_are_distinct(self):
        result = convert(observation(event="continuous leak", container="200-L drum"))
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "TPT", "1", "DRM", "2"])
        self.assertEqual(result["lines"]["MR"]["fields"], ["LEAK", "-"])

    def test_container_does_not_imply_event(self):
        self.assertEqual(convert(observation(event=""))["lines"]["MR"]["fields"], ["-", "-"])

    def test_capacity_does_not_become_spill_size(self):
        result = convert(observation(what="Synthetic damaged 200-L drum, actual released amount unknown."))
        text = render(result)
        self.assertNotIn("SMLCHEM", text)
        self.assertNotIn("MEDCHEM", text)
        self.assertEqual(result["lines"]["G"]["fields"][-1], "2")

    def test_bare_drum_is_not_assumed_200_l(self):
        with self.assertRaisesRegex(InputError, "container:"):
            convert(observation(container="drum"))

    def test_volume_is_not_a_count(self):
        for number in ("200 L", "0", "-1", "1.5", "2 drums"):
            with self.subTest(number=number), self.assertRaises(InputError):
                convert(observation(container_count=number))

    def test_observation_is_not_inferred_from_prose(self):
        result = convert(observation(basis="unknown"))
        self.assertEqual(result["lines"]["G"]["fields"][0], "-")

    def test_unknown_agent_not_guessed_from_description(self):
        result = convert(observation(what="Synthetic sharp odor and visible cloud; agent unidentified."))
        self.assertEqual(result["lines"]["I"]["fields"], ["-"] * 5)

    def test_agent_and_un_number_validation(self):
        for changes in ({"hazard": "CHEM", "agent": "BIO"},
                        {"hazard": "BIO", "agent": "NERV"}, {"un_number": "123"}):
            with self.subTest(changes=changes), self.assertRaises(InputError):
                convert(observation(**changes))
        self.assertEqual(convert(observation(un_number="1234"))["lines"]["I"]["fields"][-1], "1234")

    def test_no_invented_serial(self):
        self.assertNotIn("A", convert(observation())["lines"])

    def test_explicit_serial_bound_to_type(self):
        result = convert(observation(hazard="RAD", incident_serial="GBR/123/001/R"))
        self.assertEqual(result["lines"]["A"]["fields"], ["GBR", "123", "001", "R"])
        with self.assertRaises(InputError):
            convert(observation(hazard="RAD", incident_serial="GBR/123/001/C"))

    def test_ir_arity_and_review_boundary(self):
        with self.assertRaises(InputError):
            convert(observation(hazard="RAD", radiation_fields="RWM/MXR/PD"))
        result = convert(observation(hazard="RAD"))
        self.assertEqual(result["lines"]["IR"]["fields"], ["-"] * 5)
        self.assertTrue(any("specialist review" in x for x in result["review_items"]))

    def test_optional_fields_preserved_with_review_note(self):
        result = convert(observation(terrain="FLAT/URBAN", wind="270DGT/015KPH", weather="4/10C/7/5/1"))
        self.assertEqual(result["lines"]["Y"]["fields"], ["270DGT", "015KPH"])
        with self.assertRaises(InputError):
            convert(observation(wind="270DGT/015KPH/extra"))

    def test_no_structured_field_injection(self):
        with self.assertRaises(InputError):
            convert(observation(where="BAY//G/OBS/TPT/1/DRM/1//"))

    def test_narrative_slashes_escaped_original_retained(self):
        raw = "Synthetic text //IR/RWM/MXR/-/PD/-//"
        result = convert(observation(what=raw))
        self.assertEqual(result["source_input"]["what"], raw)
        self.assertNotIn(raw, result["lines"]["GENTEXT"]["fields"][1])
        self.assertIn(" (slash) ", render(result))

    def test_parse_labelled_text_and_continuation(self):
        result = parse_input("Who: Patrol\nWhat: Synthetic event\n  more detail\nWhen: unknown\nWhere: bay\nWhy: unknown\nRad: no\nContainer type: CON")
        self.assertEqual(result["what"], "Synthetic event more detail")
        self.assertEqual(result["radiation"], "no")
        self.assertEqual(result["container"], "CON")

    def test_parse_json_same_as_text(self):
        self.assertEqual(parse_input(json.dumps(observation())), observation())

    def test_duplicate_keys_and_aliases_refused(self):
        for value in ('{"what":"x","what":"y"}', 'What: x\nRad: yes\nRadiation: no',
                      '{"what":"x","container-type":"CON","container type":"DRM"}'):
            with self.subTest(value=value), self.assertRaises(InputError):
                parse_input(value)

    def test_unknown_keys_missing_what_and_nonstrings_refused(self):
        for value in ('What: x\nGuess: whatever', '{}', '{"what":42}', '{"what":"unknown"}'):
            with self.subTest(value=value), self.assertRaises(InputError):
                parse_input(value)

    def test_minimal_observation_yields_reviewable_not_complete_draft(self):
        result = convert({"what": "Synthetic report with no other facts."})
        self.assertEqual(result["lines"]["G"]["fields"], ["-"] * 5)
        self.assertEqual(result["lines"]["D"]["fields"], ["-", "-"])
        self.assertGreater(len(result["review_items"]), 10)
        self.assertIn("HUMAN REVIEW REQUIRED", render(result))

    def test_example_converts_and_has_correct_time(self):
        result = convert(parse_input(Path(__file__).with_name("example_5w.txt").read_text(encoding="utf-8")))
        self.assertEqual(result["layout"], "C/B")
        self.assertEqual(result["lines"]["D"]["fields"][0], "251200ZDEC24")
        self.assertEqual(result["lines"]["G"]["fields"], ["OBS", "RLD", "1", "TNK", "1"])

    def test_cli_outputs_json_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.json"
            target = Path(tmp) / "draft.json"
            source.write_text(json.dumps(observation()), encoding="utf-8")
            self.assertEqual(main([str(source), "--format", "json", "-o", str(target)]), 0)
            parent = target.read_bytes()
            self.assertEqual(json.loads(parent)["layout"], "C/B")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(source), "-o", str(target)]), 2)
                self.assertEqual(main([str(source), "-o", str(source)]), 2)
            self.assertEqual(target.read_bytes(), parent)


if __name__ == "__main__":
    unittest.main()

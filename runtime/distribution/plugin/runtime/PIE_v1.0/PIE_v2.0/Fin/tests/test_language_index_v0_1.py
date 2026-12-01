"""Discriminating controls for the imported corpus and live translator interface."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import unicodedata

V2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V2 / "tools"))
import pie_language_index_v0_1 as language
import run_pie_universal_translation_v0_1 as translation


class LanguageIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = language.load_index()
        cls.registry = translation.load_registry()

    def test_unicode_and_distinct_words(self):
        for word in ("mācīties", "kāposti", "cēlum", "Σ"):
            self.assertEqual(translation.normalize(word), translation.normalize(unicodedata.normalize("NFD", word)))
        self.assertNotEqual(translation.normalize("mācīties"), translation.normalize("mcties"))
        self.assertEqual(translation.normalize("mācīties"), "mācīties")

    def test_surface_spans_survive_decomposition(self):
        text = unicodedata.normalize("NFD", "mācīties") + " — Discere"
        tokens = translation.surface_tokens(text)
        self.assertEqual(tokens[0]["surface"], text[:tokens[0]["end"]])
        self.assertEqual(tokens[0]["normalized"], "mācīties")
        self.assertEqual(tokens[-1]["normalized"], "discere")

    def test_source_counts_not_dictionary_claim(self):
        self.assertEqual(self.index["counts"]["languages"], {"en": 951, "la": 885})
        self.assertEqual(len(self.index["operators"]), 72)
        self.assertEqual(len(self.index["mirrors"]), 72)
        self.assertIn("NOT_UNIVERSAL_DICTIONARY", self.index["authority"])

    def test_same_word_has_several_senses(self):
        result = language.lookup(self.index, "bound", "English")
        ids = {s["id"] for s in result["senses"]}
        self.assertTrue({"en.bound.source_identity", "en.bound.magnitude"} <= ids)
        self.assertEqual(result["verdict"], "LEXICAL_OR")

    def test_latin_mirror_is_not_translation_equality(self):
        result = language.lookup(self.index, "distinction", "English", "Latin")
        self.assertTrue(result["senses"])
        self.assertTrue(result["related_language_candidates"])
        for row in result["related_language_candidates"]:
            self.assertEqual(row["relation"], "RELATED_OPERATION")
            self.assertFalse(row["translation_equality_established"])
            self.assertTrue(all(self.index["senses"][sid]["language"] == "la" for sid in row["sense_ids"]))

    def test_lossless_source_recovery(self):
        for sense in ("EN.distinction.distinguish.01", "LA.distinctio.distinguish.01", "en.abstract.target_indexed"):
            result = language.recover_record(language.DEFAULT_INDEX, sense)
            self.assertTrue(result["source_verified"])
            self.assertTrue(result["record"])

    def test_changed_corpus_is_not_silent(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "index"
            shutil.copytree(language.DEFAULT_INDEX.parent / "language_sources", target / "language_sources")
            shutil.copyfile(language.DEFAULT_INDEX, target / "LANGUAGE_INDEX_v0_1.json")
            path = target / "language_sources/valodas_kaposti/english_ledger.jsonl"
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "STALE_SOURCE"):
                language.load_index(target / "LANGUAGE_INDEX_v0_1.json")

    def test_lattice_retains_polysemy_and_offsets(self):
        text = "Bound, not bound. distinctio!"
        result = language.document_lattice(self.index, text)
        for match in result["matches"]:
            self.assertEqual(match["surface"], text[match["start"]:match["end"]])
        self.assertTrue(any(m["verdict"] == "LEXICAL_OR" for m in result["matches"]))

    def test_gateway_candidate_does_not_become_admitted_operation(self):
        result = translation.translate(self.registry, "distinctio", "Latin", "English")
        self.assertEqual(result["verdict"], "UNRESOLVED_SOURCE")
        self.assertTrue(result["lexical_candidates"]["senses"])
        self.assertNotIn("exact_targets", result)

    def test_negation_and_quotation_are_not_execution(self):
        text = 'Do not run the comparison. Explain "Discere".'
        result = translation.tokenize_document(self.registry, text, "natural_language", "PIE")
        self.assertFalse(result["arbitrary_document_invariant_forced"])
        self.assertIn("NOT_SENTENCE_ENTAILMENT_OR_EXECUTION", result["language_lattice"]["authority"])
        self.assertIn("not", [t["normalized"] for t in result["atomic_tokens"]])

    def test_existing_typed_or_preserved(self):
        result = translation.translate(self.registry, "*")
        self.assertEqual(result["verdict"], "SOURCE_OR")
        self.assertGreater(len(result["candidates"]), 1)

    def test_proxy_cache_reloads_changed_bytes_even_at_same_file_timestamp(self):
        path = V2 / "Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py"
        spec = importlib.util.spec_from_file_location("_language_proxy_cache_test", path)
        proxy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(proxy)
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "translator.py"
            source.write_text("VALUE = 'first'\n", encoding="utf-8")
            with mock.patch.object(proxy, "_bundled_file", return_value=source):
                first = proxy._universal_translator_module()
                self.assertIs(first, proxy._universal_translator_module())
                stamp = source.stat().st_mtime_ns
                source.write_text("VALUE = 'later'\n", encoding="utf-8")
                import os
                os.utime(source, ns=(stamp, stamp))
                later = proxy._universal_translator_module()
                self.assertIsNot(first, later)
                self.assertEqual(later.VALUE, "later")


if __name__ == "__main__":
    unittest.main()

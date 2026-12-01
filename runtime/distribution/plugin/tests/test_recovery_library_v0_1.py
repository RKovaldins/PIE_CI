"""Recovery knowledge lifecycle and authority separation; no model generation."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
V2 = Path(__file__).resolve().parents[3] if PLUGIN.name == "codex_plugin_pie_host_v0_1" else PLUGIN/"runtime/PIE_v1.0/PIE_v2.0"
sys.path.insert(0, str(V2/"Fin"))
from pie_runtime.recovery_library import RecoveryLibrary, recover_library
from pie_runtime.lemma_cache import HexDecLemmaCache


class RecoveryLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="PIE recovery library ")
        self.root = Path(self.temp.name)
        self.parent = self.root/"parent.json"
        self.parent.write_text('{"record":"historical"}', encoding="utf-8")
        self.manifest = self.root/"library.json"
        self.template = {"schema":"pie-recovery-library-v0.1", "parents":[{"path":"parent.json","sha256":hashlib.sha256(self.parent.read_bytes()).hexdigest()}],
            "entries":[{"id":"adapter/generic","kind":"adapter_contract","relation":"ADAPTATION_CONTRACT","scope":"typed interfaces","operational_role":"DERIVED_CONSTRUCTION_CONSTRAINTS_NOT_EXECUTABLE","operation_ids":[],"construction_requirements":["preserve interfaces","return loss/residue"]}]}
        self.manifest.write_text(json.dumps(self.template), encoding="utf-8")
        self.library = RecoveryLibrary(self.root/"cache", source_root=self.root, manifest=self.manifest)

    def tearDown(self):
        self.temp.cleanup()

    def test_cold_warm_and_restart(self):
        first = self.library.lookup(details=True)
        self.assertEqual(first["cache"], {"hits":0,"writes":1})
        second = RecoveryLibrary(self.root/"cache",source_root=self.root,manifest=self.manifest).lookup(details=True)
        self.assertEqual(second["cache"], {"hits":1,"writes":0})
        self.assertEqual(first["entries"], second["entries"])
        self.assertIs(second["execution_authorized"], False)

    def test_source_change_locates_binding_demand(self):
        first = self.library.lookup()
        record = Path(first["entries"][0]["recovery_certificate"]["path"])
        self.parent.write_text('{"record":"changed"}', encoding="utf-8")
        second = self.library.lookup()
        self.assertEqual(second["verdict"], "NEEDS_BINDINGS")
        self.assertEqual(second["residue"][0]["required_relation"], "RECOVER_OR_RECOMPILE_LIBRARY_BINDINGS")
        self.assertTrue(record.exists())

    def test_hex_tamper_is_not_a_cache_hit(self):
        first = self.library.lookup()
        decoded = Path(first["entries"][0]["recovery_certificate"]["path"])
        decoded.with_name(decoded.name.replace(".dec.json", ".hex")).write_text("00",encoding="ascii")
        self.assertEqual(self.library.lookup()["cache"], {"hits":0,"writes":1})

    def test_unknown_identity_is_not_new_capability(self):
        result = self.library.lookup(entry_ids=["invented"])
        self.assertEqual(result["verdict"], "NEEDS_BINDINGS")
        self.assertEqual(result["entries"], [])

    def test_route_and_contract_namespaces_unchanged(self):
        cache = HexDecLemmaCache(self.root/"lemma-cache")
        cache.recovery_library = self.library
        before = cache.status()
        cache.recover_knowledge(details=True)
        after = cache.status()
        self.assertEqual((before["entries"],before["contract_entries"]), (after["entries"],after["contract_entries"]))
        self.assertEqual(cache.contract_ids(scope="test"), [])

    def test_packaged_derived_contract_is_scoped(self):
        library = RecoveryLibrary(self.root/"real-cache",source_root=V2.parent)
        result = library.lookup(kind="adapter_contract",details=True)
        self.assertEqual(result["verdict"], "RECOVERED_KNOWLEDGE")
        contract = result["entries"][0]
        self.assertEqual(len(contract["facets"]),9)
        self.assertIn("not a necessity",contract["integration_corrections"]["C2"])
        self.assertEqual(contract["operation_ids"],[])
        self.assertIn("path/R_generic_adapter_gap", [ref["entry_id"] for ref in contract["related_knowledge"]])

    def test_native_packet_lookup_preserves_no_execution_authority(self):
        with patch.dict(os.environ,{"PLUGIN_DATA":str(self.root/"client")}):
            result = recover_library({"kind":"adapter_contract","details":True},root=V2.parent)
        self.assertEqual(result["port"],"RecoveryKnowledge")
        self.assertTrue(result["recovered"])
        self.assertFalse(result["execution_authorized"])

    def test_existing_gap_path_receives_advisory_contract(self):
        from pie_runtime.development_assistant import PIEDevelopmentAssistant
        assistant = PIEDevelopmentAssistant.__new__(PIEDevelopmentAssistant)
        assistant.run_root = self.root/"backend"
        assistant.lemma_cache = SimpleNamespace(recover_knowledge=lambda **kw: self.library.lookup(**kw))
        assistant.derivation_atlas = SimpleNamespace(refresh_changed=lambda paths: None)
        assistant._continuation_payload = lambda *args: {}
        seen = []
        assistant.cpu = SimpleNamespace(run=lambda cell: (seen.append(cell.payload) or {"faces":[],"residue":[]}))
        request = {"parents":[{"path":str(self.parent),"sha256":hashlib.sha256(self.parent.read_bytes()).hexdigest()}]}
        result = assistant._derive_located_gap("adapter gap",request,{"missing_relation":"typed interface"})
        self.assertFalse(seen[0]["recovery_knowledge"]["execution_authorized"])
        self.assertEqual(result["generated_evidence_rank_delta"],0)
        self.assertEqual(result["proposal_count"],0)


if __name__ == "__main__":
    unittest.main()

"""Real packet/receipt/Hessian tests without launching Qwens or a cold backend."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
V2 = Path(__file__).resolve().parents[3] if PLUGIN.name == "codex_plugin_pie_host_v0_1" else PLUGIN / "runtime/PIE_v1.0/PIE_v2.0"
sys.path.insert(0, str(V2 / "Fin"))
from pie_runtime.verification_path import (verification_bind, verification_admit, verification_trial,
    verification_compare, certification_dependency_boundary, LOADED_RUNTIME_BINDING)
from pie_runtime.modular_operations import input_sources


def binding(path, source_id=None):
    row = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return dict(row, source_id=source_id) if source_id else row


class VerificationPathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="PIE verification path ")
        self.folder = Path(self.temp.name)
        self.env = patch.dict(os.environ, {"PLUGIN_DATA": str(self.folder)})
        self.env.start()
        source = self.folder / "actual.json"
        source.write_text('{"works":true}', encoding="utf-8")
        params = self.folder / "action.json"
        params.write_text(json.dumps({"sectors": {"pair": ["a", "b"]}, "step": 0.01}), encoding="utf-8")
        self.payload = {"authority": {
            "specification": {"pile_id": "two_resident_trial", "residents": [
                {"id": i, "aptitudo": "actual works " + i, "obligations": ["works"]} for i in ("a", "b")],
                "hyperedges": [{"id": "together", "members": ["a", "b"]}]},
            "specification_sources": [binding(source, "authority")],
            "theory_zoo_bindings": [{"source_face": i, "target_resident": i} for i in ("a", "b")],
            "executable_laws": [{"id": "law_"+i, "resident_id": i, "obligation": "works",
                "pointer": "/exact_state/"+i+"/claims/0/data/works", "operator": "eq", "expected": True} for i in ("a", "b")]},
            "contestant": {"identity": "actual", "source_bindings": [binding(source, "actual")],
                "translation": {"mode": "operation", "query": "ColosseumTrial"},
                "faces": [{"id": "claim_"+i, "source_id": "actual", "source_face": i, "data": {"works": True}} for i in ("a", "b")]},
            "parameters_source": binding(params)}

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def execute(self, payload=None):
        value = copy.deepcopy(payload or self.payload)
        for executor in (verification_bind, verification_admit, verification_trial, verification_compare):
            value = executor(value, root=V2.parent)
        return value

    def test_real_four_component_path(self):
        result = self.execute()
        self.assertTrue(result["verification_complete"])
        self.assertEqual(result["hessian"]["verdict"], "MATCHED_SOURCE_BOUND_HESSIANS")
        self.assertEqual(len(result["result_hyperedges"]), 2)
        self.assertEqual(result["update_demands"], [])
        self.assertEqual(result["certificate"]["predicate_verdict"], "SCOPED_EXECUTABLE_PREDICATES_PASSED")
        self.assertEqual(result["certificate"]["verdict"], "SCOPED_CERTIFICATION_OPEN")
        self.assertEqual(result["dependency_boundary"]["status"], "DEPENDENCY_CLOSURE_OPEN")
        self.assertIn("NOT_INFERRED", result["certificate"]["semantic_adequacy"])
        self.assertEqual(binding(Path(result["trial_source"]["path"])), result["trial_source"])
        self.assertEqual(Path(result["hessian"]["implementation"]["path"]).resolve(), (V2.parent/"tools/run_cross_lane_hessian_upgrade_v0_1.py").resolve())

    def test_failed_law_returns_located_demand(self):
        self.payload["contestant"]["faces"][1]["data"]["works"] = False
        result = self.execute()
        self.assertEqual(result["certificate"]["verdict"], "SCOPED_CERTIFICATION_OPEN")
        demand = result["update_demands"][0]
        self.assertEqual(demand["resident_id"], "b")
        self.assertEqual(demand["operational_role"], "construction_obligation")
        self.assertEqual(demand["incident_authority_hyperedges"][0]["id"], "together")
        self.assertEqual(demand["semantic_hyperedge"]["failed_laws"], ["law_b"])

    def test_parent_response_and_changed_action(self):
        previous = self.execute()
        path = self.folder / "previous.json"
        path.write_text(json.dumps(previous), encoding="utf-8")
        self.payload["parent_verification"] = {"source": binding(path), "pointer": ""}
        result = self.execute()
        self.assertEqual(result["reverification"]["frobenius_change"], 0)
        params = self.folder / "other-action.json"
        params.write_text(json.dumps({"sectors": {"pair": ["a", "b"]}, "step": 0.02}), encoding="utf-8")
        self.payload["parameters_source"] = binding(params)
        result = self.execute()
        self.assertEqual(result["reverification"]["verdict"], "NEEDS_AUTHORITY_OR_ACTION_TRANSPORT")
        self.assertEqual(result["certificate"]["verdict"], "SCOPED_CERTIFICATION_OPEN")

    def test_partial_packet_and_stale_parameters(self):
        bad = copy.deepcopy(self.payload)
        del bad["contestant"]
        with self.assertRaisesRegex(ValueError, "both authority"):
            verification_bind(bad, root=V2.parent)
        self.payload["parameters_source"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "parameters_source"):
            verification_bind(self.payload, root=V2.parent)

    def test_scope_does_not_erase_exterior_demands(self):
        self.payload["claim_scope"] = ["a"]
        # The false exterior face must describe actual bound false data, not
        # contradict the true source used by the in-scope face.
        exterior = self.folder / "exterior.json"
        exterior.write_text('{"works":false}', encoding="utf-8")
        self.payload["contestant"]["source_bindings"].append(binding(exterior, "exterior"))
        self.payload["contestant"]["faces"][1]["source_id"] = "exterior"
        self.payload["contestant"]["faces"][1]["data"]["works"] = False
        result = self.execute()
        self.assertEqual(result["certificate"]["predicate_verdict"], "SCOPED_EXECUTABLE_PREDICATES_PASSED")
        self.assertEqual(result["certificate"]["verdict"], "SCOPED_CERTIFICATION_OPEN")
        self.assertEqual(result["certificate"]["excluded_residents"], ["b"])
        self.assertEqual(result["update_demands"][0]["resident_id"], "b")

    def test_archival_parent_is_bound_data_not_current_executable_cone(self):
        path = self.folder / "historical.json"
        path.write_text(json.dumps({"old_source": {"path": str(self.folder / "gone.py"), "sha256": "0"*64}}), encoding="utf-8")
        values = {"parent": {"source": binding(path), "pointer": ""}}
        found = input_sources(values, {"parent": {"source_bound": True, "source_closure": "BOUND_OBJECT_ONLY"}}, V2.parent)
        self.assertEqual(len(found), 1)
        with self.assertRaisesRegex(ValueError, "stale input"):
            input_sources(values, {"parent": {"source_bound": True}}, V2.parent)

    def test_tested_copy_cannot_close_an_installed_target(self):
        manifest = self.folder / 'BUNDLE_MANIFEST.json'
        manifest.write_text(json.dumps({'schema':'pie-plugin-executable-bundle-v0.1',
            'content_set_sha256':'other-bundle','files':[]}), encoding='utf-8')
        result = certification_dependency_boundary({'claim_target':{'kind':'installed_plugin','source':binding(manifest)}}, root=V2.parent)
        self.assertEqual(result['status'], 'DEPENDENCY_CLOSURE_OPEN')
        self.assertIn('DEPLOY_RELOAD_AND_OBSERVE_EXACT_TARGET', [s['required_relation'] for s in result['open_seats']])

    def test_update_completion_flag_is_not_a_return(self):
        path = self.folder / 'claimed_update.json'
        path.write_text(json.dumps({'installed':True,'reloaded':True,'passed':True}), encoding='utf-8')
        settings = {'claim_target':{'kind':'artifact','source':self.payload['contestant']['source_bindings'][0]},
                    'certification_dependencies':{'updates':[{'source':binding(path)}]}}
        result = certification_dependency_boundary(settings, root=V2.parent)
        self.assertIn('RETURN_UPDATE_THEN_REVERIFY_SAME_TARGET', [s['required_relation'] for s in result['open_seats']])

    def test_artifact_dependency_closure_is_not_a_mandatory_installation(self):
        def record(name, value):
            path = self.folder / name
            path.write_text(json.dumps(value), encoding='utf-8')
            return {'source':binding(path)}
        target = binding(self.folder / 'actual.json')
        settings = {'claim_target':{'kind':'artifact','source':target}, 'certification_dependencies':{
            'pile':record('pile.json', self.payload['authority']['specification']),
            'plan':record('plan.json', {'plan':{'schema':'pie_conjugate_update_plan_v0_1','satisfiable':None,
                'plan_identity':'fixture-plan','H':{},'J_H':{},'Sigma_isotropic':{},'Sigma_anisotropic':{},'lineage':{},
                'model_source_sha256':'fixture-model'},'plan_solution':{'satisfiable':True,
                'values':{'plan_conjugacy_holds':True},'model_source_sha256':'fixture-model'},'fixture':True}),
            'build':record('build.json', {'passed':True,'actual_results':[{}],'executed_step_count':1,
                'contract_identity':'synthetic-fixture','fixture':True}),
            'updates':[record('update.json', {'passed':True,'contract_identity':'synthetic-fixture',
                'executed_step_count':1,'produced_artifacts':[target],'fixture':True})]}}
        result = certification_dependency_boundary(settings, root=V2.parent)
        self.assertEqual(result['status'], 'DEPENDENCIES_BOUND')
        self.assertFalse(result['automatic_execution_authorized'])
        settings['certification_dependencies']['updates'][0]['source']['sha256'] = '0'*64
        result = certification_dependency_boundary(settings, root=V2.parent)
        self.assertEqual(result['status'], 'DEPENDENCY_CLOSURE_OPEN')

    def test_installed_update_requires_same_post_reload_runtime(self):
        manifest = self.folder / 'BUNDLE_MANIFEST.json'
        manifest.write_text(json.dumps({'schema':'pie-plugin-executable-bundle-v0.1','files':[],
            'content_set_sha256':'fixture-bundle'}), encoding='utf-8')
        target = binding(manifest)
        probe = self.folder / 'post_reload.json'
        probe.write_text(json.dumps({'port':'VerificationResult','verification_complete':True,
            'observed_runtime':dict(LOADED_RUNTIME_BINDING, pid=-1),
            'claim_target':{'kind':'installed_plugin','source':target}}), encoding='utf-8')
        receipt = self.folder / 'deployment.json'
        receipt.write_text(json.dumps({'schema':'pie-installed-update-receipt-v0.1','target':target,
            'post_reload_verification':{'source':binding(probe)}}), encoding='utf-8')
        result = certification_dependency_boundary({'claim_target':{'kind':'installed_plugin','source':target},
            'certification_dependencies':{'updates':[{'source':binding(receipt)}]}}, root=V2.parent)
        self.assertIn('RETURN_UPDATE_THEN_REVERIFY_SAME_TARGET',[s['required_relation'] for s in result['open_seats']])


if __name__ == "__main__":
    unittest.main()

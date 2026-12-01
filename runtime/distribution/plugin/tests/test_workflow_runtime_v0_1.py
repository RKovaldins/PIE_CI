"""Real workflow joins over labelled fixtures; no model/world authority inferred."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
V2 = Path(os.environ.get("PIE_WORKFLOW_TEST_V2_ROOT") or (
    PLUGIN.parents[1] if PLUGIN.name == "codex_plugin_pie_host_v0_1"
    else PLUGIN / "runtime/PIE_v1.0/PIE_v2.0")).resolve()
sys.path.insert(0, str(V2 / "Fin"))
from pie_runtime.workflow_runtime import (recover_workflow_lineage, lineage_from_return,
    bind_work_return, materialize_generated_proposals, construction_context, project_work_cone,
    propose_construction, _checked_construction_coordinate, check_evidence_manifest)
from pie_runtime.runtime_contracts import content_digest
from pie_runtime.modular_operations import bind_generated_proposals, execute_step


def ref(path):
    return {"path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def fixture_identity(payload, *, root, runtime_python=None):
    return {"port": "Fixture", "value": payload}


def fixture_service(payload, *, root, runtime_python=None, runtime_services=None):
    return {"port":"Fixture", "service_value":runtime_services["fixture_service"]}


def fixture_materialize(payload, *, root, runtime_python=None):
    """Labelled deterministic fixture: actual file production, not Qwen output."""
    output = Path(payload["output"])
    output.write_text('{"fixture_built":true}\n', encoding="utf-8")
    return {"port":"Fixture", "ok":True, "produced_artifacts":[ref(output)]}


class WorkflowRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="PIE workflow join ")
        self.folder = Path(self.temp.name)
        self.pile = self.write("pile.json", {"residents": [{"id":"a"},{"id":"b"}],
            "hyperedges":[{"id":"joint","members":["a","b"],"joint_obligations":["retain both"]}]})

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, value):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
        return ref(path)

    def lineage(self):
        return recover_workflow_lineage({"pile_source":self.pile,"operation_ids":["ConstructPile"]},root=V2.parent)

    def proposal(self):
        source = ref(Path(__file__))
        part = {"schema":"pie-runtime-contract-v0.1","identity":"fixture.part","description":"explicit fixture",
            "scope":"fixture","gauge":"fixture","invariant":"fixture","variables":{"ok":"Bool"},
            "parents":[source],"dependencies":[source],"precondition":True,"transition":True,"consequence":True,
            "trace":{"construction":["fixture, not generated"],"premises":[]},"mechanism":{"steps":[{
            "identity":"fixture.step","implementation":source,"symbol":"fixture_identity","input_port":"Fixture",
            "output_port":"Fixture","precondition":True,"transition":True,"consequence":True}],"interfaces":[]}}
        bound = self.write("part.json", part)
        template = self.write("template.json", {"schema":"pie-construction-proposal-v0.1","part_sources":[bound],
            "construction":{"identity":"fixture.construction","parts":[part["identity"]],"interfaces":[],"witnesses":[]}})
        face = {"proposal":{"kind":"OBSERVE","continuation":{"source_ref":"CURRENT_ARTIFACT","target_path":template["path"]}}}
        return template, face, bound

    def work(self):
        engine = {"engine_identity":"fixture.engine","status":"RUNNING","current_stage":"project"}
        observed = {"passed":True,"actual_results":[{"port":"ConstructedPile"}],"contract_identity":"ConstructPile::fixture",
                    "request_digest":"fixture-request","observed_values":{"pile_constructed":True}}
        witness = self.write("forcing-returns/"+content_digest(observed)+".json",observed)
        return engine, {"stage":"project","operation":"ConstructPile","work_identity":"fixture.work"}, dict(observed,execution_witness=witness)

    def test_lineage_recovers_actual_source_relations(self):
        result = self.lineage()
        self.assertTrue(result["lineage_recovered"])
        relation = json.loads(result["lineage"]["mappings"][0])
        self.assertEqual(relation["relation"]["members"],["a","b"])
        self.assertEqual(relation["source"]["pointer"],"/hyperedges/0")
        actual = self.write("actual_lineage.json",result)
        self.assertEqual(lineage_from_return(actual,root=V2.parent), result["lineage"])

    def test_invented_lineage_is_not_a_recovered_return(self):
        wrong = self.write("invented.json",{"mappings":["PILE demands PLAN"],"contracts":["contract"]})
        with self.assertRaisesRegex(ValueError,"actual WorkflowLineage"):
            lineage_from_return(wrong,root=V2.parent)

    def test_changed_lineage_source_rejected(self):
        result = self.lineage()
        actual = self.write("lineage.json",result)
        self.write("pile.json", {"changed":True})
        with self.assertRaisesRegex(ValueError,"absent/stale"):
            lineage_from_return(actual,root=V2.parent)

    def test_unknown_operation_not_invented(self):
        with self.assertRaisesRegex(ValueError,"not uniquely declared"):
            recover_workflow_lineage({"pile_source":self.pile,"operation_ids":["not-a-tool"]},root=V2.parent)

    def test_decoded_reference_materializes_and_existing_binder_consumes(self):
        template, face, _ = self.proposal()
        faces, residue = materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(residue)
        bindings, errors = bind_generated_proposals(faces,root=V2.parent)
        self.assertFalse(errors)
        self.assertEqual(bindings[0]["construction"]["parts"],["fixture.part"])
        again, _ = materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        self.assertEqual(again,faces)

    def test_ancestry_does_not_become_construction(self):
        face = {"proposal":{"continuation":{"target_path":self.pile["path"]}}}
        outputs,residue = materialize_generated_proposals([face],admitted_sources=[self.pile],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(outputs)
        self.assertIn("not a typed construction",residue[0])

    def test_unadmitted_or_stale_source_not_materialized(self):
        template,face,_ = self.proposal()
        outputs,residue = materialize_generated_proposals([face],admitted_sources=[],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(outputs)
        self.assertIn("ADMISSION",residue[0])
        self.write("template.json",{"changed":True})
        outputs,residue = materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(outputs)

    def test_stale_part_cannot_gain_witness(self):
        template,face,_ = self.proposal()
        self.write("part.json",{"changed":True})
        outputs,residue = materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(outputs)
        self.assertIn("absent/stale",residue[0])

    def test_actual_work_binding_does_not_advance_carrier(self):
        engine,binding,consequence = self.work()
        result = bind_work_return(engine,binding,consequence,root=V2.parent,witness_root=self.folder)
        self.assertTrue(result["passed"])
        self.assertEqual(engine["current_stage"],"project")
        self.assertEqual(result["result_source"]["pointer"],"/actual_results")
        self.assertEqual(result["result_source"]["source"],consequence["execution_witness"])
        self.assertEqual(result,bind_work_return(engine,binding,consequence,root=V2.parent,witness_root=self.folder))

    def test_prose_wrong_stage_or_wrong_consequence_cannot_bind(self):
        engine,binding,consequence = self.work()
        for bad_binding,bad_consequence in [(binding,{"passed":True}),
            (dict(binding,stage="close"),consequence),
            (dict(binding,operation="Verify"),consequence),
            (binding,dict(consequence,request_digest="another request"))]:
            with self.assertRaises((ValueError,KeyError)):
                bind_work_return(engine,bad_binding,bad_consequence,root=V2.parent,witness_root=self.folder)
            self.assertNotIn("work_returns",engine)

    def test_only_declared_service_ports_reach_executor(self):
        source = ref(Path(__file__))
        declared = {"implementation":source["path"],"symbol":"fixture_service","input_port":"Fixture",
                    "output_port":"Fixture","precondition":True,"transition":True,"consequence":True,
                    "service_ports":["fixture_service"]}
        declaration = self.write("capability.json",declared)
        step = dict(declared,implementation=source,capability_source=dict(declaration,pointer=""))
        with self.assertRaisesRegex(ValueError,"service unavailable"):
            execute_step(step,{},root=PLUGIN)
        returned = execute_step(step,{},root=PLUGIN,services={"fixture_service":"bound","unrequested":"not exposed"})
        self.assertEqual(returned["service_value"],"bound")
        with self.assertRaisesRegex(ValueError,"differs"):
            execute_step(dict(step,service_ports=["unrequested"]),{},root=PLUGIN,services={"unrequested":"forged"})

    def test_cone_supplies_exact_serena_call_without_extending_edit_authority(self):
        path = self.folder / "source.py"
        path.write_text("def build():\n    return True\n", encoding="utf-8")
        boundary = {"scope":"fixture", "active_cell_identity":"fixture.cell", "admitted_files":[]}
        packet = {"mechanism":{"steps":[{"implementation":ref(path),"symbol":"build"}]}}
        cone = project_work_cone(boundary, root=self.folder, contracts=[packet])
        target = cone["serena"]["targets"][0]
        self.assertEqual(target["serena_call"], {"tool":"find_symbol",
            "arguments":{"relative_path":"source.py","name_path_pattern":"build","include_body":False}})
        self.assertEqual(cone["executor"]["admitted_files"], [])
        self.assertEqual(target["role"], "EXECUTABLE_DEPENDENCY_NOT_EDIT_AUTHORITY")
        self.assertEqual(boundary["admitted_files"], [])

    def test_cone_maps_installed_counterpart_only_at_identical_bytes(self):
        runtime, repo = self.folder/"runtime", self.folder/"repo"
        runtime.mkdir(); repo.mkdir()
        loaded = runtime/"source.py"; counterpart = repo/"source.py"
        loaded.write_text("def build(): pass\n", encoding="utf-8")
        counterpart.write_bytes(loaded.read_bytes())
        packet = {"mechanism":{"steps":[{"implementation":ref(loaded),"symbol":"build"}]}}
        cone = project_work_cone({},root=repo,runtime_root=runtime,contracts=[packet])
        self.assertEqual(cone["serena"]["targets"][0]["mapping"], "IDENTICAL_BYTES")
        counterpart.write_text("def build(): return 'different'\n", encoding="utf-8")
        cone = project_work_cone({},root=repo,runtime_root=runtime,contracts=[packet])
        self.assertNotIn("serena_call",cone["serena"]["targets"][0])
        self.assertEqual(cone["residue"][0]["relation"], "BIND_SERENA_PROJECT_COUNTERPART")

    def test_stale_cone_source_is_not_silently_rehashed(self):
        path = self.folder/"source.py"; path.write_text("old",encoding="utf-8")
        packet = {"mechanism":{"steps":[{"implementation":ref(path),"symbol":"build"}]}}
        path.write_text("new",encoding="utf-8")
        cone=project_work_cone({},root=self.folder,contracts=[packet])
        self.assertEqual(cone["serena"]["targets"],[])
        self.assertEqual(cone["residue"][0]["relation"],"RECOVER_CURRENT_SOURCE")

    def test_source_binding_replaces_no_authority_or_input(self):
        template, face, _ = self.proposal()
        emitted,_ = materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        source = emitted[0]["proposal"]["construction_source"]
        context = {"construction_source":source,"execution_authorized":False,
                   "intake":{"schema_id":"fixture.target","values":{"sample":7}}}
        bound=construction_context(context,root=V2.parent)
        self.assertFalse(bound["execution_authorized"])
        self.assertEqual(bound["intake"],context["intake"])
        self.assertEqual(bound["construction"]["identity"],"fixture.construction")
        self.assertNotIn("construction",context)
        Path(source["path"]).write_text("{}",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"NEEDS_CONSTRUCTION_BINDING"):
            construction_context(context,root=V2.parent)

    def test_intake_does_not_replace_selected_mechanism_with_default(self):
        from pie_runtime.development_assistant import PIEDevelopmentAssistant
        template,_,_=self.proposal()
        assistant=PIEDevelopmentAssistant.__new__(PIEDevelopmentAssistant)
        assistant.run_root=self.folder
        assistant.router=SimpleNamespace(derive=lambda *args: {"translation":{},"request_aperture":{}})
        compiled={"construction_source":template,"construction":{"identity":"wrong.default"},
            "runtime_contracts":[],"obligation":{"alternative_ids":["wrong.default"]}}
        with patch("pie_runtime.development_assistant.compile_intake",return_value=({"status":"COMPILED"},compiled)), \
                patch.object(assistant,"_forcing_receipt",return_value={}) as execute:
            assistant.query("fixture",context={"compile_intake":True,"construction_source":template},
                            scope="fixture",execute_tools=False)
        submitted=execute.call_args.kwargs["context"]
        self.assertEqual(submitted["construction"]["identity"],"fixture.construction")
        self.assertEqual(submitted["obligation"]["alternative_ids"],["fixture.construction"])
        self.assertEqual(submitted["obligation"]["coverage"]["source"],template)

    def test_construction_source_cannot_overwrite_conflicting_component(self):
        template,_,part_ref = self.proposal()
        part=json.loads(Path(part_ref["path"]).read_text(encoding="utf-8"))
        part["description"]="different contract under same identity"
        with self.assertRaisesRegex(ValueError,"conflicts"):
            construction_context({"construction_source":template,"runtime_contracts":[part]},root=V2.parent)

    def test_malformed_component_produces_located_residue_not_attribute_error(self):
        template,_,part_ref=self.proposal()
        part=json.loads(Path(part_ref["path"]).read_text(encoding="utf-8")); part["mechanism"]="not an object"
        changed=self.write("malformed.json",part)
        value=json.loads(Path(template["path"]).read_text(encoding="utf-8")); value["part_sources"]=[changed]
        source=self.write("malformed_proposal.json",value)
        bindings,residue=bind_generated_proposals([{"proposal":{"construction_source":source}}],root=V2.parent)
        self.assertFalse(bindings)
        self.assertTrue(residue)

    def test_actual_output_refs_are_retained_and_drift_refuses_work_binding(self):
        engine,binding,consequence=self.work()
        output=self.write("built.json",{"built":True})
        observed={key:value for key,value in consequence.items() if key!="execution_witness"}
        observed["produced_artifacts"]=[output]
        witness=self.write("forcing-returns/"+content_digest(observed)+".json",observed)
        actual=dict(observed,execution_witness=witness)
        record=bind_work_return(engine,binding,actual,root=V2.parent,witness_root=self.folder)
        self.assertEqual(record["produced_artifacts"],[output])
        self.write("built.json",{"built":"changed"})
        with self.assertRaisesRegex(ValueError,"artifact is absent/stale"):
            bind_work_return(engine,dict(binding,work_identity="fresh"),actual,root=V2.parent,witness_root=self.folder)
        self.assertNotIn("fresh",engine["work_returns"])

    def test_same_materialized_construction_executes_returns_and_recovers_fresh(self):
        from pie_runtime.forcing_map import construct_composition, configured_solver_python
        from pie_runtime.development_assistant import PIEDevelopmentAssistant
        template,face,part_ref=self.proposal()
        part=json.loads(Path(part_ref["path"]).read_text(encoding="utf-8"))
        achieved={"op":"eq","args":[{"var":"ok"},True]}
        step=part["mechanism"]["steps"][0]
        step.update(symbol="fixture_materialize", transition=achieved, consequence=achieved)
        capability={key:value for key,value in step.items() if key!="identity"}
        capability["implementation"]=str(Path(__file__).resolve())
        declaration=self.write("fixture_capability.json",capability)
        step.update(capability_source=dict(declaration,pointer=""),invocation={"protocol":"pie-packet-call-v0.1"})
        part.update(transition=achieved,consequence=achieved,dependencies=[ref(Path(__file__)),declaration])
        new_part=self.write("executable_part.json",part)
        value=json.loads(Path(template["path"]).read_text(encoding="utf-8"))
        value["part_sources"]=[new_part]
        value["construction"].update(identity="FixtureBuild::generated",readout={"ok":{"pointer":"/actual_results/0/ok"}})
        template=self.write("executable_template.json",value)
        face["proposal"]["continuation"]["target_path"]=template["path"]
        faces,residue=materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/"out")
        self.assertFalse(residue)
        source=faces[0]["proposal"]["construction_source"]
        context=construction_context({"construction_source":source,"execution_authorized":True},root=V2.parent)
        request={"scope":"fixture","gauge":"fixture","invariant":"fixture","variables":{"ok":"Bool"},
                 "goal":achieved,"coverage":{"complete":True,"boundary":"only labelled fixture","source":template}}
        packet,checked=construct_composition(request,context["construction"],context["runtime_contracts"],
            root=V2.parent,runtime_python=configured_solver_python(V2))
        self.assertIsNotNone(packet,checked)
        assistant=PIEDevelopmentAssistant.__new__(PIEDevelopmentAssistant)
        assistant.run_root=self.folder; assistant.cpu=None
        assistant.derivation_atlas=SimpleNamespace(_manifest_records={})
        actual=assistant._execute_contract_in_atlas_transaction(packet,dict(context,obligation=request,
            operation_values={"output":str(self.folder/"actual_product.json")}))
        self.assertTrue(actual["passed"],actual)
        self.assertEqual(actual["contract_identity"],"FixtureBuild::generated")
        self.assertEqual(actual["construction_source"],source)
        self.assertEqual(len(actual["produced_artifacts"]),1)
        engine={"engine_identity":"fixture.engine","status":"RUNNING","current_stage":"project"}
        binding={"stage":"project","operation":"FixtureBuild","work_identity":"same.construction"}
        record=bind_work_return(engine,binding,actual,root=V2.parent,witness_root=self.folder)
        recovery=self.write("recovery.json",{"binding":binding,"actual":actual})
        script="""import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from pie_runtime.workflow_runtime import bind_work_return
p=json.loads(Path(sys.argv[2]).read_text())
e={'engine_identity':'fixture.engine','status':'RUNNING','current_stage':'project'}
r=bind_work_return(e,p['binding'],p['actual'],root=Path(sys.argv[3]),witness_root=Path(sys.argv[4]))
assert e['current_stage']=='project'
print(json.dumps(r))
"""
        run=subprocess.run([sys.executable,"-c",script,str(V2/"Fin"),recovery["path"],str(V2.parent),str(self.folder)],
                           capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(json.loads(run.stdout),record)


class QualifiedRuntimeJoinTests(unittest.TestCase):
    """Actual pipeline over labelled resident fixtures, not live Qwen evidence."""

    setUp = WorkflowRuntimeTests.setUp
    tearDown = WorkflowRuntimeTests.tearDown
    write = WorkflowRuntimeTests.write
    proposal = WorkflowRuntimeTests.proposal

    def propose_fixture(self, template, face):
        from dataclasses import make_dataclass
        synthetic = make_dataclass("SyntheticFace", [("guard_role", str), ("proposal", dict)])
        resident = SimpleNamespace(run=lambda cell: {
            "faces": [synthetic("Q_dom", face["proposal"])], "residue": []})
        return propose_construction({"construction_sources": [template]}, root=V2.parent,
            runtime_services={"resident_qwen": resident, "run_root": str(self.folder/"service")})

    def test_checked_proposal_without_identity_and_renamed_source(self):
        template, face, _ = self.proposal()
        value = json.loads(Path(template["path"]).read_text())
        value["construction"].pop("identity")
        template = self.write("template.json", value)
        first = self.propose_fixture(template, face)
        self.assertEqual(len(first["execution_candidates"]), 1, first["residue"])
        candidate = first["execution_candidates"][0]
        self.assertTrue(candidate["construction_identity"].startswith("pie-construction::"))
        self.assertIsNone(candidate["declared_identity"])
        self.assertFalse(first["execution_authorized"])
        self.assertEqual(candidate["role"], "CHECKED_PROPOSAL_NOT_EXECUTED")
        renamed = self.write("same-body-new-name.json", value)
        face["proposal"]["continuation"]["target_path"] = renamed["path"]
        second = self.propose_fixture(renamed, face)
        self.assertEqual(candidate["construction_identity"],
                         second["execution_candidates"][0]["construction_identity"])

    def test_actual_proposer_keeps_stale_and_wrong_order_proposals_out(self):
        template, face, part = self.proposal()
        value = json.loads(Path(template["path"]).read_text())
        value["construction"]["parts"] = ["not.the.bound.part"]
        template = self.write("template.json", value)
        self.assertEqual(self.propose_fixture(template, face)["execution_candidates"], [])
        value["construction"]["parts"] = ["fixture.part"]
        template = self.write("template.json", value)
        Path(part["path"]).write_text('{"changed":true}')
        self.assertEqual(self.propose_fixture(template, face)["execution_candidates"], [])

    def test_no_identity_candidate_reaches_actual_constructor_and_executor(self):
        from pie_runtime.forcing_map import construct_composition, configured_solver_python
        from pie_runtime.development_assistant import PIEDevelopmentAssistant
        template, face, part_ref = self.proposal()
        part = json.loads(Path(part_ref["path"]).read_text())
        achieved = {"op": "eq", "args": [{"var": "ok"}, True]}
        step = part["mechanism"]["steps"][0]
        step.update(symbol="fixture_materialize", transition=achieved, consequence=achieved)
        declaration = {key: value for key, value in step.items() if key != "identity"}
        declaration["implementation"] = str(Path(__file__).resolve())
        declared = self.write("materialize-capability.json", declaration)
        step.update(capability_source=dict(declared, pointer=""), invocation={"protocol": "pie-packet-call-v0.1"})
        part.update(transition=achieved, consequence=achieved, dependencies=[ref(Path(__file__)), declared])
        bound_part = self.write("materialize-part.json", part)
        value = json.loads(Path(template["path"]).read_text())
        value["part_sources"] = [bound_part]
        value["construction"].pop("identity")
        value["construction"]["readout"] = {"ok": {"pointer": "/actual_results/0/ok"}}
        template = self.write("materialize-template.json", value)
        face["proposal"]["continuation"]["target_path"] = template["path"]
        proposed = self.propose_fixture(template, face)
        candidate = proposed["execution_candidates"][0]
        context = construction_context(dict(candidate["context"], execution_authorized=True), root=V2.parent)
        self.assertEqual(context["construction"]["identity"], candidate["construction_identity"])
        request = {"scope": "fixture", "gauge": "fixture", "invariant": "fixture", "variables": {"ok": "Bool"},
                   "goal": achieved, "coverage": {"complete": True, "boundary": "labelled fixture only", "source": template}}
        packet, checked = construct_composition(request, context["construction"], context["runtime_contracts"],
            root=V2.parent, runtime_python=configured_solver_python(V2))
        self.assertIsNotNone(packet, checked)
        assistant = PIEDevelopmentAssistant.__new__(PIEDevelopmentAssistant)
        assistant.run_root = self.folder
        assistant.cpu = None
        assistant.derivation_atlas = SimpleNamespace(_manifest_records={})
        actual = assistant._execute_contract_in_atlas_transaction(packet, dict(context, obligation=request,
            operation_values={"output": str(self.folder/"actual-built.json")}))
        self.assertTrue(actual["passed"], actual)
        self.assertEqual(actual["contract_identity"], candidate["construction_identity"])
        self.assertEqual(len(actual["produced_artifacts"]), 1)

    def test_coordinate_retains_order_glue_and_part_content_not_alias(self):
        binding = {"construction": {"parts": ["a", "b"], "interfaces": [{"x": 1}],
                                     "identity": "alias", "witnesses": ["source A"]},
                   "runtime_contracts": [{"identity": "a"}, {"identity": "b"}]}
        original = _checked_construction_coordinate(binding)
        alias = copy.deepcopy(binding)
        alias["construction"].update(identity="another label", witnesses=["source B"])
        self.assertEqual(original, _checked_construction_coordinate(alias))
        for mutate in (
            lambda b: b["construction"]["interfaces"].append({"x": 2}),
            lambda b: b["runtime_contracts"].reverse(),
            lambda b: b["runtime_contracts"][0].update(transition="different")):
            changed = copy.deepcopy(binding)
            mutate(changed)
            self.assertNotEqual(original, _checked_construction_coordinate(changed))

    def evidence(self):
        product = self.write("result.json", {"synthetic": True})
        dependency = self.write("live.json", {"version": 1})
        parent = self.write("parent-seal.json", {"historical": True})
        manifest = {"schema": "pie-lane-exchange-v0.1", "artifacts": [product],
                    "dependencies": [dependency], "parents": [parent]}
        return self.write("MANIFEST.json", manifest), product, dependency, parent

    def test_evidence_check_without_engine_or_invented_ancestry(self):
        manifest, _, _, _ = self.evidence()
        result = check_evidence_manifest({"manifest_source": manifest}, root=self.folder)
        self.assertTrue(result["evidence_checked"])
        self.assertEqual(result["verdict"], "BYTE_BINDINGS_CURRENT")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["historical_cell_acknowledged"])
        self.assertFalse(result["claim_completed"])
        self.assertEqual(result["parent_scope"], "IMMEDIATE_PARENT_MANIFEST_BYTES_NOT_TRANSITIVE_CLOSURE")

    def test_evidence_product_corruption_is_not_live_dependency_review(self):
        manifest, product, dependency, _ = self.evidence()
        Path(dependency["path"]).write_text('{"version":2}')
        reviewed = check_evidence_manifest({"manifest_source": manifest}, root=self.folder)
        self.assertEqual(reviewed["verdict"], "REVIEW_REQUIRED")
        self.assertTrue(reviewed["receipt_integrity"])
        self.assertFalse(reviewed["live_references_current"])
        Path(product["path"]).write_text('{"tampered":true}')
        corrupted = check_evidence_manifest({"manifest_source": manifest}, root=self.folder)
        self.assertEqual(corrupted["verdict"], "RECEIPT_INTEGRITY_OPEN")
        self.assertTrue(any(r["status"] == "WRONG_HASH" for r in corrupted["checked_bindings"]))
        self.assertTrue(corrupted["evidence_checked"])  # checker ran, evidence did not pass

    def test_evidence_missing_parent_and_stale_manifest_are_not_acknowledged(self):
        manifest, _, _, parent = self.evidence()
        Path(parent["path"]).unlink()
        result = check_evidence_manifest({"manifest_source": manifest}, root=self.folder)
        self.assertFalse(result["receipt_integrity"])
        self.assertTrue(any(r["status"] == "MISSING_RECEIPT" for r in result["checked_bindings"]))
        Path(manifest["path"]).write_text('{}')
        with self.assertRaisesRegex(ValueError, "absent/stale"):
            check_evidence_manifest({"manifest_source": manifest}, root=self.folder)

    def test_evidence_rejects_empty_unknown_and_malformed_binding_grammar(self):
        for value in ({"schema": "not-an-exchange"},
                      {"schema": "pie-lane-exchange-v0.1", "artifacts": []},
                      {"schema": "pie-lane-exchange-v0.1", "artifacts": [{"path": "relative", "sha256": "f"*64}]}):
            with self.assertRaises(ValueError):
                check_evidence_manifest({"manifest_source": self.write("bad-manifest.json", value)}, root=self.folder)

    def test_actual_declared_evidence_component_executes_and_recovers_fresh(self):
        registry = V2/"Fin/spec/tool_operations_v0_1.json"
        data = json.loads(registry.read_text(encoding="utf-8"))
        index, declaration = next((i, row) for i, row in enumerate(data["operations"])
                                  if row["identity"] == "CheckEvidenceManifest")
        self.assertEqual(declaration["intake"]["identity"], "pie.intake.evidence_manifest")
        step = copy.deepcopy(declaration["components"][0])
        step["implementation"] = ref(V2.parent/step["implementation"])
        step["capability_source"] = dict(ref(registry), pointer=f"/operations/{index}/components/0")
        manifest, _, _, _ = self.evidence()
        result = execute_step(step, {"manifest_source": manifest}, root=self.folder)
        self.assertEqual(result["port"], "EvidenceManifestReadout")
        self.assertTrue(result["receipt_integrity"])
        request = self.write("recheck.json", {"manifest_source": manifest})
        script = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from pie_runtime.workflow_runtime import check_evidence_manifest
print(json.dumps(check_evidence_manifest(json.loads(Path(sys.argv[2]).read_text()),root=Path(sys.argv[3]))))
"""
        run = subprocess.run([sys.executable, "-B", "-c", script, str(V2/"Fin"), request["path"], str(self.folder)],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), result)

    def test_evidence_form_compiles_forces_executes_and_binds_actual_work(self):
        from pie_runtime.obligation_intake import compile_intake
        from pie_runtime.forcing_map import construct_composition, configured_solver_python
        from pie_runtime.development_assistant import PIEDevelopmentAssistant
        manifest, _, _, _ = self.evidence()
        face, context = compile_intake("CheckEvidenceManifest", {"intake": {
            "schema_id": "pie.intake.evidence_manifest", "values": {"manifest_source": manifest}}},
            "fixture_evidence", root=V2.parent, storage=self.folder/"intake")
        self.assertEqual(face["status"], "COMPILED", face)
        packet, checked = construct_composition(context["obligation"], context["construction"],
            context["runtime_contracts"], root=V2.parent, runtime_python=configured_solver_python(V2))
        self.assertIsNotNone(packet, checked)
        assistant = PIEDevelopmentAssistant.__new__(PIEDevelopmentAssistant)
        assistant.run_root = self.folder
        assistant.cpu = None
        assistant.derivation_atlas = SimpleNamespace(_manifest_records={})
        actual = assistant._execute_contract_in_atlas_transaction(packet, dict(context, execution_authorized=True))
        self.assertTrue(actual["passed"], actual)
        self.assertTrue(actual["observed_values"]["evidence_checked"])
        self.assertFalse(actual["actual_results"][0]["historical_cell_acknowledged"])
        engine = {"engine_identity": "fixture.evidence.engine", "status": "RUNNING", "current_stage": "project"}
        binding = {"stage": "project", "operation": "CheckEvidenceManifest", "work_identity": "checked.evidence"}
        returned = bind_work_return(engine, binding, actual, root=V2.parent, witness_root=self.folder)
        self.assertEqual(engine["current_stage"], "project")
        self.assertEqual(returned["execution_witness"], actual["execution_witness"])


if __name__ == "__main__":
    unittest.main()

import copy
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pie_runtime.modular_operations import declarations, recover_operation, execute_step
from pie_runtime.obligation_intake import compile_intake, source
from pie_runtime.operation_adapters import call_target
from pie_runtime.development_assistant import PIEDevelopmentAssistant, PIEV1QuestionRouter
from pie_runtime.lemma_cache import HexDecLemmaCache

ROOT=Path(__file__).resolve().parents[3]


class OperationCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/"PIE_v2.0/runs"); self.addCleanup(self.temp.cleanup)
        self.work=Path(self.temp.name)

    def compile(self, question, values=None, schema_id=None):
        intake={"values":values or {}}
        if schema_id: intake["schema_id"]=schema_id
        return compile_intake(question,{"intake":intake},"fresh_tool_client",root=ROOT,storage=self.work/"intake")

    def assistant(self):
        a=object.__new__(PIEDevelopmentAssistant); a.run_root=self.work/"backend"; a.run_root.mkdir()
        a.lemma_cache=HexDecLemmaCache(self.work/"cache")
        a.router=PIEV1QuestionRouter()
        a.cpu=SimpleNamespace(run=Mock(side_effect=AssertionError("declared tool must not be guessed by Qwen")))
        a.derivation_atlas=SimpleNamespace(_lock=threading.RLock(),_manifest_records={},
            contract_candidates=Mock(return_value={"packets":[],"neighborhood":{"seed_paths":[],"artifacts":[]}}))
        return a

    def test_every_inventory_source_has_explicit_coverage(self):
        catalogue=json.loads((ROOT/"PIE_v2.0/Fin/spec/tool_operations_v0_1.json").read_text(encoding="utf-8"))
        self.assertGreater(len(catalogue["operations"]),100)
        self.assertGreater(len(catalogue["coverage"]),50)
        self.assertTrue(all(row.get("status") for row in catalogue["coverage"]))
        self.assertEqual(len({row["identity"] for row in catalogue["operations"]}),len(catalogue["operations"]))

    def test_all_main_surface_names_recover_declarations_not_print_catalogues(self):
        for name in ("Sort_2","UnoReverso","CoreUpdate","Scrub","LawBreak","HessianIntegrate"):
            with self.subTest(name=name):
                rows,_=recover_operation(name,{},field_root=ROOT)
                self.assertTrue(rows,name)
                self.assertTrue(all(row.get("components") or row.get("realizations") for row in rows))

    def test_operator_form_exposes_nested_missing_arguments(self):
        face,c=self.compile("operator::xor",{})
        # Use an actually present current operator instead of assuming a name.
        row=next(row for row in declarations({},field_root=ROOT) if row["identity"]=="operator::branch_signature")
        face,c=self.compile(row["identity"],{"arguments":{}})
        self.assertIsNone(c)
        self.assertIn("context.intake.values.arguments.hessian_eigenvalues",face["form"]["required"])
        self.assertEqual(face["form"]["fields"]["arguments"]["properties"]["hessian_eigenvalues"]["type"],"array")

    def test_operator_executes_actual_current_method_via_same_contract_path(self):
        a=self.assistant(); context={"intake":{"values":{"arguments":{"hessian_eigenvalues":[2.0,-1.0,0.0]}}},"execution_authorized":True}
        r=a.query("operator::branch_signature",context=context,scope="fresh_tool_client",execute_tools=True)
        result=r["actual_consequence"]
        self.assertTrue(result["passed"],r)
        self.assertEqual(result["actual_results"][0]["output"],[1,1,1])
        self.assertEqual(result["actual_results"][0]["certificate_scope"],"SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL")
        a.return_result(active_cell_identity=r["cell_id"],files_changed=[],consequence=result)
        warm=a.query("operator::branch_signature",context=context,scope="fresh_tool_client",execute_tools=False)
        self.assertEqual(warm["lemma_cache"]["verdict"],"FORCING_CACHE_HIT")

    def test_native_engine_form_and_next_action_preserve_exact_gateway(self):
        face,c=self.compile("start ENGINE")
        self.assertIsNone(c); self.assertEqual(face["schema_id"],"pie.intake.gateway.pie_engine_start")
        self.assertEqual(face["form"]["required"],["context.intake.values.plan_identity"])
        face,c=self.compile("start ENGINE",{"plan_identity":"pie-plan::existing"})
        self.assertEqual(face["status"],"NATIVE_ACTION_READY")
        self.assertEqual(c["gateway_action"]["tool"],"pie_engine_start")
        self.assertEqual(c["gateway_action"]["arguments"],{"plan_identity":"pie-plan::existing"})
        self.assertNotIn("obligation",c)

    def test_engine_step_specific_alias_beats_engine_alias(self):
        rows,_=recover_operation("ENGINE step",{},field_root=ROOT)
        self.assertEqual([row["identity"] for row in rows],["pie_engine_step"])

    def test_update_form_exposes_full_anchor_and_domain_schema(self):
        face,c=self.compile("update path")
        self.assertIsNone(c)
        schema=face["form"]["input_schema"]
        self.assertIn("anchor_hashes",schema["required"])
        self.assertIn("domain",schema["required"])
        self.assertIn("solver_parent",schema["properties"]["domain"]["required"])

    def test_native_binding_never_auto_promotes_or_executes(self):
        a=self.assistant()
        r=a.query("start ENGINE",context={"compile_intake":True,"intake":{"values":{"plan_identity":"pie-plan::bound"}}},scope="fresh",execute_tools=True)
        self.assertEqual(r["next_action"]["tool"],"pie_engine_start")
        self.assertNotIn("actual_consequence",r)
        a.cpu.run.assert_not_called()

    def test_surface_choice_recovers_realizations_with_their_input_contracts(self):
        face,c=self.compile("UnoReverso")
        self.assertIsNone(c)
        self.assertTrue(face["form"]["realizations"])
        self.assertTrue(all(row["arguments"].get("type")=="object" for row in face["form"]["realizations"]))
        selected=face["form"]["realizations"][0]
        face,c=self.compile("UnoReverso",{"realization":selected["identity"],"arguments":{}})
        self.assertEqual(face["schema_id"],"pie.intake."+selected["identity"])

    def test_nested_wrong_type_is_rejected_without_inference(self):
        face,c=self.compile("operator::branch_signature",{"arguments":{"hessian_eigenvalues":"not an array"}})
        self.assertIsNone(c); self.assertIn("invalid field",face["form"]["error"])

    def test_cli_contract_preserves_actual_source_options(self):
        row=next(row for row in declarations({},field_root=ROOT) if row["identity"]=="tools.run_ratio_construendi_v0_1::CLI")
        option=row["intake"]["fields"]["arguments"]["properties"]["argv"]
        self.assertTrue(option["source_argument_declarations"])
        result=call_target(dict(row["components"][0]["target"]),{"argv":["--help"]},ROOT)
        self.assertEqual(result["exit_code"],0)
        self.assertIn("usage",result["output"]["stdout"].lower())

    def test_forwarding_sort_entries_retain_implementation_and_parent_ancestry(self):
        rows=declarations({},field_root=ROOT)
        for name,owner in (("tools.run_pie_repository_sort_v0_4::CLI","tools/provenance/pie_repository_sort_lineage_v0_1/run_pie_repository_sort_v0_4.py"),
                           ("tools.run_pie_self_sort_v0_5::CLI","orchestrator/run_pie_self_sort_v0_5.py")):
            with self.subTest(name=name):
                row=next(r for r in rows if r["identity"]==name)
                self.assertIn(owner,[Path(r["path"]).relative_to(ROOT).as_posix() for r in row["ancestry"]])
                fields=row["intake"]["fields"]["arguments"]
                if name == "tools.run_pie_self_sort_v0_5::CLI":
                    self.assertIn("run_original_workflow",fields["properties"])
                    self.assertTrue(row['components'][0]['target']['requires_explicit_defaults'])
                    with self.assertRaisesRegex(ValueError,"no argument parser"):
                        call_target(row["components"][0]["target"],{"argv":[]},ROOT)
                    with self.assertRaisesRegex(ValueError,"no argument parser"):
                        call_target(row["components"][0]["target"],{"argv":["--help"]},ROOT)
                else:
                    self.assertTrue(fields["properties"]["argv"]["source_argument_declarations"])
                    result=call_target(row["components"][0]["target"],{"argv":["--help"]},ROOT)
                    self.assertEqual(result["exit_code"],0)

    def test_structured_operator_form_exposes_actual_dataclass_fields(self):
        face,c=self.compile("operator::epoch_close")
        partition=face["form"]["fields"]["arguments"]["properties"]["partition"]
        self.assertEqual(set(partition["properties"]),{"internal_open","external_pressure","next_seed"})
        a=self.assistant()
        arguments={"partition":{"internal_open":[],"external_pressure":["outside"],"next_seed":[]},
            "new_distinction_next":0,"delta_core":0,"delta_route":0,"faithful_transport_ok":True}
        r=a.query("operator::epoch_close",context={"execution_authorized":True,"intake":{"values":{"arguments":arguments}}},scope="fresh_tool_client",execute_tools=True)
        result=r["actual_consequence"]
        self.assertTrue(result["passed"],r)
        self.assertTrue(result["actual_results"][0]["output"]["epoch_close"])
        self.assertEqual(result["actual_results"][0]["output"]["partition"]["external_pressure"],["outside"])

    def test_declaration_without_mechanism_returns_located_gap_not_printer(self):
        face,c=self.compile("Close_one")
        self.assertIsNone(c)
        self.assertEqual(face["status"],"CAPABILITY_GAP")
        self.assertEqual(face["gap"]["identity"],"Close_one")
        self.assertTrue(face["gap"]["ancestry"])
        result=self.assistant().query("Close_one",context={"compile_intake":True},scope="fresh",execute_tools=False)
        self.assertIsNone(result["next_action"])

    def test_declared_arguments_do_not_execute_incidental_source_reference(self):
        from pie_runtime.operation_adapters import decode
        import typing
        binding={"path":"missing.py","sha256":"x","symbol":"not_called"}
        self.assertEqual(decode(binding,typing.Any,ROOT),binding)

    def test_pile_construction_is_real_existing_factory_not_hook_label(self):
        path=self.work/"source.json"; path.write_text('{"count":1}',encoding="utf-8")
        resident=lambda identity:{"id":identity,"relation":"count","scope":"fixture","independence_family":identity,
            "aptitudo":["source"],"valentia":["count"],"obligations":["retain_count"],"source_ids":["source"]}
        constituent={"id":"C_source","label":"fixture","reference":str(path),"source_contribution":"count",
            "pie_inference":[],"user_cross_connection":[],"attribution_boundary":"source only",
            "maps_to_residents":["K_one","K_two"],"maps_to_hyperedges":["E_joint"],"provenance_class":"TEST_SOURCE",
            "intake_status":"RECORDED_NOT_COMPILED_DIRECTLY"}
        spec={"pile_id":"fixture","unknown":"common count","historical_parent_epoch":"existing grammar",
            "construction_triad":{"actor":"source","actionable_surface":"field","action":"intersection"},
            "residents":[resident("K_one"),resident("K_two")],"hyperedges":[{"id":"E_joint","members":["K_one","K_two"],"joint_obligations":["retain_count"]}],
            "constituents":[constituent]}
        context={"intake":{"values":{"specification":spec,"sources":[dict(source(path),source_id="source")]}},"execution_authorized":True}
        a=self.assistant(); r=a.query("pile building",context=context,scope="fresh_pile",execute_tools=True)
        result=r["actual_consequence"]
        self.assertTrue(result["passed"],r)
        product=result["actual_results"][0]
        self.assertEqual(product["pile"]["pile_id"],"fixture")
        self.assertEqual(product["factory_receipt"]["closure"],"CONSTRAINT_PILE_COMPILED_CANDIDATE_FIBER_OPEN")
        self.assertEqual(product["certificate_scope"],"CONSTRUCTED_SOURCE_BOUND_PILE_NOT_REALIZATION_OR_PROMOTION")


if __name__ == "__main__": unittest.main()

"""Portable adversarial controls for the non-LLM CI construction boundary."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'integration')]
import controller
import self_construct as construction
import worker
from pressure import signature,operation_plan
from repository_evaluator import validate,cases,contract


class ConstructorControls(unittest.TestCase):
    def test_continuation_is_consequential(self):
        self.assertNotEqual(signature({}),signature({'construction_and_trial_requests':[{'path':'next'}]}))

    def test_verification_is_consequential(self):
        self.assertNotEqual(signature({}),signature({'verification_requests':[{'path':'check'}]}))

    def test_journal_location_is_incidental(self):
        self.assertEqual(signature({'journal_root':'one'}),signature({'journal_root':'two'}))

    def test_budget_changes_executed_work(self):
        self.assertNotEqual(signature({'max_candidates':1}),signature({'max_candidates':2}))

    def test_runtime_changes_execution_authority(self):
        self.assertNotEqual(signature({'controller_config':'one'}),signature({'controller_config':'two'}))

    def test_generation_request_changes_work(self):
        self.assertNotEqual(signature({'generation_request':'one'}),signature({'generation_request':'two'}))

    def test_pressure_source_is_retained(self):
        self.assertNotEqual(signature({}),signature({'pressure_sources':[{'path':'evidence'}]}))

    def test_timeout_changes_admitted_execution(self):
        self.assertNotEqual(signature({'seconds_per_candidate':1}),signature({'seconds_per_candidate':2}))

    def test_invalid_budget_rejected(self):
        for value in [-1,9,True,'2']:
            with self.assertRaises(ValueError):operation_plan({'max_candidates':value})

    def test_empty_generation_preserves_followup(self):
        self.assertEqual(len(operation_plan({'max_candidates':0,'construction_and_trial_requests':['next']})['operations']),1)

    def fixture(self):return {'fields':['a','noise'],'values':{'a':[0,1],'noise':[0,1]}}

    def test_lost_distinction_produces_counterexample(self):
        result=validate(self.fixture(),types.SimpleNamespace(signature=lambda r:str(r['a'])),
                        types.SimpleNamespace(project=lambda r:'constant'))
        self.assertFalse(result['passed']);self.assertFalse(result['counterexample']['equivalent'])

    def test_false_distinction_produces_counterexample(self):
        result=validate(self.fixture(),types.SimpleNamespace(signature=lambda r:str(r['a'])),
                        types.SimpleNamespace(project=lambda r:json.dumps(r,sort_keys=True)))
        self.assertFalse(result['passed']);self.assertTrue(result['counterexample']['equivalent'])

    def test_exact_finite_partition_passes(self):
        result=validate(self.fixture(),types.SimpleNamespace(signature=lambda r:str(r['a'])),
                        types.SimpleNamespace(project=lambda r:str(r['a'])))
        self.assertTrue(result['passed']);self.assertEqual(result['scope']['operation_classes'],2)

    def test_validation_carrier_is_bounded(self):
        with self.assertRaises(ValueError):cases({'fields':['a','b','c','d'],
            'values':{key:list(range(16)) for key in ['a','b','c','d']}})

    def test_source_change_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source.json';construction.save(source,{'version':1});binding=construction.ref(source)
            construction.save(source,{'version':2})
            with self.assertRaises(ValueError):construction.bound(binding)

    def test_stale_pressure_blocks_before_construction(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source.json';construction.save(source,{});binding=construction.ref(source)
            construction.save(source,{'changed':True})
            with patch.object(construction,'ensure_program',side_effect=AssertionError('constructed too early')):
                with self.assertRaises(ValueError):construction._tick({'pressure_sources':[binding]},'manual')

    def test_llm_disabled_never_calls_native_model(self):
        with patch.object(worker,'native_call',side_effect=AssertionError('model called')):
            with self.assertRaises(ValueError):worker.tick({'LLM':False},'manual')

    def test_trigger_requires_admission(self):
        with self.assertRaises(ValueError):construction.tick({'worker':'CodingController','LLM':False,
            'enabled_triggers':['manual']},'unbound')

    def test_event_entry_uses_actual_constructor(self):
        request={'schema':'pie-ci-self-construction-request-v0.1'}
        with patch.object(controller,'construction_call',return_value={'sentinel':True}) as called:
            self.assertEqual(controller.coding_call({},request,Path('work'),30),{'sentinel':True})
            called.assert_called_once()

    def test_constructor_entry_rejects_model_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'policy.json';construction.save(source,{'worker':'model','LLM':True})
            with self.assertRaisesRegex(ValueError,'NON_LLM_CONSTRUCTOR_POLICY_REQUIRED'):
                controller.construction_call({}, {'policy_source':construction.ref(source)},Path(tmp)/'work',30)


if __name__=='__main__':unittest.main(verbosity=2)

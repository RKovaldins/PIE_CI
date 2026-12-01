"""Finite language alternatives, withholding and exact typed expansion."""
import copy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from factorio_factory.construction_reference import SCHEMA,reference_language,expand_reference
from factorio_factory.qwen_guard import FiniteResponseConstraint,QwenGuardEmitter


class CharTokenizer:
    eos_token_id=0
    def encode(self,s,**_):return [ord(c) for c in s]
    def decode(self,ids,**_):return ''.join(chr(i) for i in ids)


class Ids(list):
    def __getitem__(self,key):
        result=super().__getitem__(key)
        return Ids(result) if isinstance(key,slice) else result
    def tolist(self):return list(self)


class ReferenceTests(unittest.TestCase):
    def cell(self,n=2):
        targets=['construction-source-'+str(i)+'.json' for i in range(n)]
        return SimpleNamespace(kind='PIE_DERIVATION_CONTINUATION',cell_id='test.cell',pressure_id='test.pressure',gauge='g_W',evidence=(),model_dimension=2,world_discriminable_keys=(),
            payload={'construction_reference_language':SCHEMA,'admitted_construction_sources':[{'path':t,'sha256':'a'*64} for t in targets],
                'structural_context':{'witnessed_edges':[{'relation':'EXPLICIT_REFERENCE','source_ref':'CURRENT_ARTIFACT','target_path':t} for t in targets]}})

    def test_ordinary_cell_keeps_general_decoder(self):
        c=self.cell();c.payload.pop('construction_reference_language')
        self.assertIsNone(reference_language(c,'Q_sys'))

    def test_each_source_and_withholding_remain_available(self):
        c=self.cell(3);language=reference_language(c,'Q_dom')
        self.assertEqual(language['choices'],[{'source':0},{'source':1},{'source':2},{'withhold':True}])
        for i in range(3):
            face=expand_reference({'source':i},c,'Q_dom',language)
            self.assertEqual(face['proposal']['continuation']['target_path'],'construction-source-'+str(i)+'.json')
            self.assertEqual(face['predicted_world'],{})

    def test_system_has_constraint_and_withhold_choices(self):
        c=self.cell();language=reference_language(c,'Q_sys')
        self.assertEqual(language['choices'],[{'constraint':'preserve'},{'withhold':True}])
        self.assertEqual(expand_reference({'constraint':'preserve'},c,'Q_sys',language)['proposal']['kind'],'SYSTEM_CONSTRAINT')

    def test_withhold_never_produces_a_target(self):
        c=self.cell()
        for role in ['Q_sys','Q_dom']:
            face=expand_reference({'withhold':True},c,role,reference_language(c,role))
            self.assertNotIn('continuation',face['proposal'])
            self.assertTrue(face['residue'])

    def test_undeclared_choice_refused(self):
        c=self.cell();lang=reference_language(c,'Q_dom')
        for value in [{'source':2},{'source':False},{'source':0.0},{'target_path':'elsewhere'}]:
            with self.assertRaises(ValueError):expand_reference(value,c,'Q_dom',lang)

    def test_unwitnessed_or_world_cell_refused(self):
        c=self.cell();c.payload['structural_context']['witnessed_edges']=[]
        with self.assertRaises(ValueError):reference_language(c,'Q_sys')
        c=self.cell();c.world_discriminable_keys=('world',)
        with self.assertRaises(ValueError):reference_language(c,'Q_sys')

    def test_trie_preserves_every_response_and_eos(self):
        c=self.cell(3);lang=reference_language(c,'Q_dom');tok=CharTokenizer()
        trie=FiniteResponseConstraint(tok,lang['responses'],prompt_tokens=2)
        for response in lang['responses']:
            prefix=Ids([1,2])
            for token in tok.encode(response):
                self.assertIn(token,trie(0,prefix));prefix.append(token)
            self.assertIn(0,trie(0,prefix))
        with self.assertRaises(ValueError):trie(0,Ids([1,2,999]))

    def fixture_emission(self,cell,role,reply,constrained):
        # Generator stub tests integration only; live model evidence is separate.
        import torch
        class Batch(dict):
            def to(self,device):return self
        class Tokenizer(CharTokenizer):
            def apply_chat_template(self,messages,**kwargs):
                return Batch(input_ids=torch.tensor([[1,2]]))
        class Model:
            config=SimpleNamespace(max_position_embeddings=8192)
            def parameters(self):yield torch.tensor([0.0])
            def generate(self,**kwargs):
                self_checked='prefix_allowed_tokens_fn' in kwargs
                if self_checked!=constrained:raise AssertionError('wrong decoder mode')
                prefix=[1,2]
                for t in Tokenizer().encode(reply):
                    if constrained:
                        if t not in kwargs['prefix_allowed_tokens_fn'](0,torch.tensor(prefix)):
                            raise AssertionError('response escaped finite language')
                    prefix.append(t)
                return SimpleNamespace(sequences=torch.tensor([prefix]),scores=[])
        emitter=object.__new__(QwenGuardEmitter)
        emitter.identity=SimpleNamespace(role=role,checkpoint_sha256='weights',training_manifest_sha256='training')
        emitter.tokenizer=Tokenizer();emitter.model=Model();emitter.typed_action_ports=False
        emitter.max_input_tokens=8192;emitter.max_new_tokens=768;emitter.max_generation_seconds=30
        emitter.temperature=0;emitter.top_p=0.95;emitter.last_generation_attempts=[]
        return emitter._emit_face(cell)

    def test_emitter_keeps_raw_choice_separate_from_expanded_face(self):
        for role,reply in [('Q_sys','{"constraint":"preserve"}'),('Q_dom','{"source":1}')]:
            face=self.fixture_emission(self.cell(),role,reply,True)
            p=face['decode_provenance']
            self.assertEqual(p['raw_compact_decode'],reply)
            self.assertFalse(p['typed_expansion']['raw_decode_is_full_face'])
            self.assertEqual(p['response_language'],'FINITE_ADMITTED_REFERENCE_OR_WITHHOLD')
            self.assertTrue(p['generated_token_ids'])

    def test_full_face_generation_remains_unconstrained_outside_marker(self):
        import json
        c=self.cell();c.payload.pop('construction_reference_language')
        face={'guard_role':'Q_dom','cell_id':c.cell_id,'gauge':'g_W','hypothesis':[0,1],
            'proposal':{'kind':'YIELD'},'predicted_world':{},'internal_face':{},'emitted_face':{}}
        observed=self.fixture_emission(c,'Q_dom',json.dumps(face),False)
        self.assertEqual(observed['decode_provenance']['response_language'],'UNCONSTRAINED_TYPED_FACE')


if __name__=='__main__':unittest.main()

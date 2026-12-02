"""Resume an actual source-bound prose composition; never regenerate its content."""
from __future__ import annotations
import json
from pathlib import Path
from common import ROOT,digest,source,save,load
from manuscript_adapter import validate_preservation,_native
from write_sublime import score

def resume(previous,out,purpose,*,tokens=1024,protected_spans=()):
 previous=Path(previous).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
 text=(previous/'SOURCE_SNAPSHOT.tex').read_bytes().decode('utf-8-sig')
 composition=load(previous/'PROSE_COMPOSITION.json')
 if composition['source_sha256']!=digest(text):raise ValueError('source composition parent changed')
 pieces=[];cursor=0;products=[]
 for row in composition['actual_prose_returns']:
  a,b=row['decoded_source_span'];ref=row['proposal']
  if a<cursor or b<a or source(ref['path'])['sha256']!=ref['sha256']:raise ValueError('prose product/source interval changed')
  p=load(ref['path']);pieces.append(text[cursor:a])
  if row.get('disposition')=='KEEP_ORIGINAL_WITH_MODEL_WITHHOLDING':
   if p['status']!='WITHHELD':raise ValueError('withholding witness changed')
   value=text[a:b]
  else:
   value=p['candidate']['channels']['synthesis']['value']
   transport=row.get('format_transport') or {}
   if transport.get('kind')=='SINGLE_CONTENT_FIELD':
    if digest(value)!=transport['raw_sha256']:raise ValueError('raw content transport changed')
    value=json.loads(value)[transport['field']]
   value=value.strip()
  pieces.append(value);cursor=b;products.append(ref)
 pieces.append(text[cursor:]);actual=''.join(pieces)
 preservation=validate_preservation(text,actual,protected_spans);save(out/'PRESERVATION.json',preservation)
 if not preservation['passed']:raise ValueError('retained composition does not preserve formal carrier')
 candidate=out/'polished.tex';candidate.write_bytes(actual.encode('utf-8'))
 save(out/'RECOVERY.json',{'parent_composition':source(previous/'PROSE_COMPOSITION.json'),'actual_prose_products':products,'candidate':source(candidate),'new_generations':0})
 assessment=score(actual,purpose,out/'assessment',reference=text,tokens=tokens)
 if assessment['status']=='REJECTED':raise ValueError('retained composition failed source preservation')
 prepared=load(previous/'PREPARE_RETURN.json');native=_native(ROOT)
 compiled=native.compile_manuscript({'input_source':prepared['input_source'],'draft_source':source(candidate)},root=ROOT,runtime_services={'run_root':str(out/'native')})
 save(out/'COMPILE_RETURN.json',compiled)
 result={'schema':'recovered-prose-polish-return-v0.1','status':compiled.get('status'),'prepared_input':prepared['input_source'],
  'parent_composition':source(previous/'PROSE_COMPOSITION.json'),'candidate':source(candidate),'assessment':source(out/'assessment/SCORE.json'),
  'native_compile':compiled,'new_prose_generations':0,'changed_prose_fragments':sum(bool(r.get('changed')) for r in composition['actual_prose_returns']),
  'withheld_fragments':sum(r.get('disposition')=='KEEP_ORIGINAL_WITH_MODEL_WITHHOLDING' for r in composition['actual_prose_returns']),
  'scope':'ACTUAL_RETAINED_MODEL_PROSE_PLUS_HOST_PRESERVED_FORMAL_CARRIER; SEMANTIC_BINDINGS_AND_HUMAN_EFFECT_RETAINED'}
 save(out/'RESULT.json',result);return result

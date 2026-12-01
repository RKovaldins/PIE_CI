"""PIE-owned source preparation and local manuscript realization.

The authoring adapter preserves a research/proof packet. It is not a proof
checker and never seats a theorem because a document or PDF was produced.
"""
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .calibration import _read
from .construction_preparation import _write
from .runtime_contracts import file_digest, resolve_path, source_current

DATA=Path(__file__).resolve().parents[1]/'spec/manuscript'
SCOPE='MANUSCRIPT_REALIZATION_NOT_THEOREM_SEATING_OR_CLAIM_SUPPORT_CERTIFICATION'
CASE_FORM={'schema':'pie-manuscript-case-v0.1','required':['target','law_sources','claims','residue'],
    'target':'The actual writing/research question and intended audience.',
    'law_sources':'1-8 current path/sha256 references to the governing construction and authoring contracts.',
    'claims':'1-64 records: id, kind, statement, assumptions, boundary, evidence. Kinds: observation, formal_result, hypothesis, design_commitment.',
    'evidence':'Each record: {source:{path,sha256,pointer?},role}. Roles are retained declarations; current bytes do not establish support.',
    'proof_ledger':'Optional per claim: source-bound proof descendants and reported closure source. Preserved, never certified by this authoring adapter.',
    'residue':'Explicit unresolved relations. Outcome-changing proof residue remains open; it does not prohibit writing a labelled research draft.',
    'assets':'Optional up to 16 {name,source}; basename-only names, no collisions with generated files.',
    'authoring':'PrepareManuscript returns an immutable input_source. The coordinating LLM writes actual TeX, then CompileManuscript takes input_source and draft_source.'}

def _file(binding,root):
    if not isinstance(binding,dict) or binding.get('pointer') or not source_current(binding,root):
        raise ValueError('BIND_CURRENT_WHOLE_FILE')
    path=resolve_path(binding['path'],root)
    if not path.is_file() or path.stat().st_size>2_000_000:raise ValueError('BIND_BOUNDED_SOURCE_FILE')
    return path

def _evidence(binding,root):
    if isinstance(binding,dict) and binding.get('pointer'):return _read(binding,root)
    return _file(binding,root)

def _case(payload,root):
    source=payload['case_source'];case=_read(source,root)
    if not isinstance(case,dict) or case.get('schema')!='pie-manuscript-case-v0.1':raise ValueError('BIND_MANUSCRIPT_CASE')
    return case,source

def _claims(case,root):
    laws=case['law_sources'];claims=case['claims']
    if not isinstance(case['target'],str) or not case['target'].strip():raise ValueError('BIND_WRITING_TARGET')
    if not isinstance(laws,list) or not 1<=len(laws)<=8:raise ValueError('BIND_GOVERNING_SOURCES')
    for source in laws:_file(source,root)
    if not isinstance(claims,list) or not 1<=len(claims)<=64:raise ValueError('BIND_CLAIM_FAMILY')
    seen=set()
    for c in claims:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}',c['id']) or c['id'] in seen:raise ValueError('BIND_DISTINCT_CLAIM_IDS')
        seen.add(c['id'])
        if c['kind'] not in {'observation','formal_result','hypothesis','design_commitment'}:raise ValueError('BIND_CLAIM_ROLE')
        if not isinstance(c['statement'],str) or not c['statement'].strip() or not isinstance(c['boundary'],str) or not c['boundary'].strip():raise ValueError('BIND_STATEMENT_AND_BOUNDARY')
        if not isinstance(c['assumptions'],list) or not isinstance(c['evidence'],list):raise ValueError('BIND_ASSUMPTIONS_AND_EVIDENCE')
        if c['kind'] in {'observation','formal_result'} and not c['evidence']:raise ValueError('BIND_CLAIM_EVIDENCE')
        for evidence in c['evidence']:
            if not isinstance(evidence.get('role'),str) or not evidence['role']:raise ValueError('BIND_EVIDENCE_ROLE')
            _evidence(evidence['source'],root)
        proof=c.get('proof_ledger')
        if proof is not None:
            if not isinstance(proof,dict) or not isinstance(proof.get('sources'),list):raise ValueError('BIND_PROOF_LEDGER_SOURCES')
            for source in proof['sources']:_evidence(source,root)
            if proof.get('reported_closure_source'):_evidence(proof['reported_closure_source'],root)
    if not isinstance(case['residue'],list):raise ValueError('BIND_TYPED_RESIDUE')
    assets=case.get('assets',[])
    if not isinstance(assets,list) or len(assets)>16:raise ValueError('BIND_BOUNDED_ASSETS')
    names=set()
    for asset in assets:
        name=asset['name']
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',name) or name in names or name.startswith('paper.') or name in {'INPUTS.json','BUILD.json'}:raise ValueError('BIND_DISTINCT_ASSET_BASENAMES')
        names.add(name);_file(asset['source'],root)
    return copy.deepcopy(case)

def prepare_manuscript(payload,*,root,runtime_python=None,runtime_services=None):
    try:
        case,source=_case(payload,root)
        case=_claims(case,root)
        service=(runtime_services or {}).get('run_root')
        if service is None:raise ValueError('BIND_RUNTIME_RUN_ROOT')
        folder=Path(service).resolve()/'manuscript-inputs';folder.mkdir(parents=True,exist_ok=True)
        packet={'schema':'pie-manuscript-inputs-v0.1','case_source':source,'case':case,
            'claim_ids':[c['id'] for c in case['claims']],
            'proof_closure':'NOT_ASSESSED_BY_AUTHORING_ADAPTER',
            'evidence_check':'CURRENT_BYTES_AND_LOCATORS_NOT_SEMANTIC_CLAIM_SUPPORT',
            'authoring_requirements':['Preserve assumptions, proof ancestry, boundaries and residue in text and/or linked ledger.',
                'Distinguish observations, formal claims, hypotheses and design commitments.',
                'Read actual evidence selectors for numerical results; do not attribute PIE experiments to OpenResearch.',
                'Write a real TeX draft. PDF compilation and theorem compilation/seating are different operations.'],
            'scope':SCOPE}
        bound=_write(folder,packet)
        return {'port':'ManuscriptInputs','manuscript_prepared':True,'status':'MANUSCRIPT_INPUTS_PREPARED',
            'input_source':bound,'claim_ids':packet['claim_ids'],'proof_closure':packet['proof_closure'],
            'residue':case['residue'],'produced_artifacts':[bound],'scope':SCOPE}
    except (ValueError,KeyError,TypeError,OSError) as exc:
        return {'port':'ManuscriptInputs','manuscript_prepared':False,'status':'NEEDS_BINDINGS',
            'required_relation':str(exc),'case_form':CASE_FORM,'produced_artifacts':[],'scope':SCOPE}

def compile_manuscript(payload,*,root,runtime_python=None,runtime_services=None):
    folder=None
    try:
        source=payload['input_source'];inputs=_read(source,root)
        if inputs.get('schema')!='pie-manuscript-inputs-v0.1':raise ValueError('BIND_PREPARED_MANUSCRIPT_INPUTS')
        # Re-read the original case as well as every evidence/contract/asset binding.
        original,_=_case({'case_source':inputs['case_source']},root)
        case=_claims(original,root)
        if case!=inputs['case']:raise ValueError('BIND_UNCHANGED_PREPARED_CASE')
        draft=_file(payload['draft_source'],root)
        if draft.suffix.lower()!='.tex':raise ValueError('BIND_TEX_DRAFT')
        text=draft.read_text(encoding='utf-8')
        if '\\documentclass' not in text or '\\begin{document}' not in text:raise ValueError('BIND_STANDALONE_TEX_DOCUMENT')
        compiler=shutil.which('pdflatex')
        if compiler is None:raise ValueError('BIND_LOCAL_PDFLATEX_EXECUTOR')
        service=(runtime_services or {}).get('run_root')
        if service is None:raise ValueError('BIND_RUNTIME_RUN_ROOT')
        parent=Path(service).resolve()/'manuscripts';parent.mkdir(parents=True,exist_ok=True)
        folder=Path(tempfile.mkdtemp(prefix='paper-',dir=parent))
        shutil.copy2(draft,folder/'paper.tex')
        (folder/'INPUTS.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
        for asset in case.get('assets',[]):shutil.copy2(_file(asset['source'],root),folder/asset['name'])
        env={**os.environ,'MIKTEX_ENABLE_INSTALLER':'0','MIKTEX_AUTOINSTALL':'0'}
        version=subprocess.run([compiler,'--version'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=15)
        argv=[compiler,*(['--disable-installer'] if 'MiKTeX' in version.stdout else []),'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','paper.tex']
        runs=[]
        for index in range(2):
            result=subprocess.run(argv,cwd=folder,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
            (folder/('compile-'+str(index+1)+'.log')).write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
            runs.append({'returncode':result.returncode})
            if result.returncode:break
        pdf=folder/'paper.pdf'
        passed=len(runs)==2 and all(r['returncode']==0 for r in runs) and pdf.is_file() and pdf.read_bytes().startswith(b'%PDF-')
        record={'schema':'pie-manuscript-build-v0.1','input_source':source,'draft_source':payload['draft_source'],
            'pdf_compiled':passed,'compiler':{'path':compiler,'version':version.stdout,'argv':argv,'runs':runs},
            'proof_closure':'NOT_ASSESSED_BY_AUTHORING_ADAPTER','scope':SCOPE}
        (folder/'BUILD.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        artifacts=[{'path':str(p),'sha256':file_digest(p)} for p in sorted(folder.iterdir()) if p.is_file()]
        return {'port':'ManuscriptBuild','pdf_compiled':passed,'status':'PDF_COMPILED' if passed else 'TEX_BUILD_FAILED',
            'pdf_source':next((r for r in artifacts if Path(r['path']).name=='paper.pdf'),None),
            'build_source':next(r for r in artifacts if Path(r['path']).name=='BUILD.json'),
            'produced_artifacts':artifacts,'proof_closure':record['proof_closure'],'scope':SCOPE}
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
        return {'port':'ManuscriptBuild','pdf_compiled':False,'status':'NEEDS_BINDINGS','required_relation':str(exc),
            'produced_artifacts':[] if folder is None else [{'path':str(p),'sha256':file_digest(p)} for p in sorted(folder.iterdir()) if p.is_file()],
            'scope':SCOPE}

def manuscript_examples(payload,*,root,runtime_python=None):
    p=DATA/'example.json'
    return {'port':'ManuscriptExamples','examples_recovered':True,'case_form':CASE_FORM,
        'case_source':{'path':str(p),'sha256':file_digest(p)},'guide':'PIE_v2.0/architecture/MANUSCRIPT_PATH_v0_1.md','scope':SCOPE}

def operation_rows(root):
    root=Path(root);op=lambda name,*args:{'op':name,'args':list(args)};var=lambda name:{'var':name}
    paths=[root/'PIE_v2.0/Fin/pie_runtime/manuscript.py',root/'PIE_v2.0/architecture/MANUSCRIPT_PATH_v0_1.md']
    if DATA.is_dir():paths += [p for p in sorted(DATA.rglob('*')) if p.is_file()]
    ancestry=[{'path':p.relative_to(root).as_posix(),'sha256':file_digest(p)} for p in paths if p.is_file()]
    rows=[]
    ref={'type':'object','source_bound':True,'source_closure':'BOUND_OBJECT_ONLY','required':['path','sha256'],
        'properties':{'path':{'type':'string'},'sha256':{'type':'string'},'pointer':{'type':'string'}}}
    for name,symbol,flag in [('ManuscriptExamples','manuscript_examples','examples_recovered'),('PrepareManuscript','prepare_manuscript','manuscript_prepared'),('CompileManuscript','compile_manuscript','pdf_compiled')]:
        start=op('eq',var('inputs'),1);done=op('eq',var(flag),True)
        fields={} if name=='ManuscriptExamples' else {'case_source':copy.deepcopy(ref)} if name=='PrepareManuscript' else {k:copy.deepcopy(ref) for k in ['input_source','draft_source']}
        description={'ManuscriptExamples':'Recover the PIE-owned manuscript example and full case grammar.',
            'PrepareManuscript':'Preserve source-bound claims, roles, assumptions, evidence selectors, proof ancestry, boundaries and residue in an immutable authoring input. Not a proof checker.',
            'CompileManuscript':'Compile an actual authored TeX against the current prepared source packet with local pdflatex; retain PDF, TeX, build receipt and logs. PDF compilation is not theorem seating.'}[name]
        rows.append({'identity':name,'aliases':[name],'ancestry':ancestry,
            'intake':{'schema':'pie-obligation-intake-schema-v0.1','identity':'pie.intake.'+name.lower(),
                'description':description,'domain':'pie_owned_manuscript_realization','gauge':'declared_claim_roles_and_boundaries',
                'invariant':'Preserve source/proof/research distinctions through document realization; no theorem promotion from formatting.',
                'fields':fields,'case_form':CASE_FORM,'variables':{'inputs':'Int',flag:'Bool'},'formal':[start],'goal':done},
            'components':[{'identity':name+'.execute','description':description,'implementation':'PIE_v2.0/Fin/pie_runtime/manuscript.py',
                'symbol':symbol,'input_port':'ManuscriptRequest','output_port':{'ManuscriptExamples':'ManuscriptExamples','PrepareManuscript':'ManuscriptInputs','CompileManuscript':'ManuscriptBuild'}[name],
                **({'service_ports':['run_root']} if name!='ManuscriptExamples' else {}),
                'precondition':start,'transition':done,'consequence':done}],
            'interfaces':[],'readout':{flag:{'pointer':'/actual_results/0/'+flag}}})
    return rows

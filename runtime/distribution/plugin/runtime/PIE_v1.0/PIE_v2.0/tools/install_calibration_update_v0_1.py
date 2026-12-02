"""Apply the bounded calibration update with byte verification and rollback.

Does not change receiver configuration, model assets, core/operators, chat state,
Serena, host registration or running processes. Services reload separately through
their existing owned SessionStart mechanism. --dry-run mutates no install path.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

V2 = Path(__file__).resolve().parents[1]


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()


def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    mapping={}
    for relative in ['Fin/pie_runtime/calibration.py','Fin/pie_runtime/operation_catalogue.py',
        'Fin/tests/test_calibration_v0_1.py','architecture/CALIBRATION_AND_PREMISE_RECOVERY_v0_1.md']:
        mapping['runtime/PIE_v1.0/PIE_v2.0/'+relative]=V2/relative
    canonical_doc=V2.parent/'docs/architecture/NULL_APERTURE_OPERATOR_v0_1.md'
    mapping['runtime/PIE_v1.0/docs/architecture/NULL_APERTURE_OPERATOR_v0_1.md']=canonical_doc
    for name in ('index.json','music_observation.json','music_case.json','premise_axioms.json',
                 'premise_request.json','premise_candidate.json','premise_case.json','premise_fixture.py',
                 'CONVERSATION.json','DISCOVERY_RECORD.md'):
        mapping['runtime/PIE_v1.0/PIE_v2.0/Fin/spec/calibration/'+name]=V2/'Fin/spec/calibration'/name
    for name in ('.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json','tools/build_plugin_bundle_v0_1.py',
                 'tools/build_transfer_package_v0_1.py'):
        mapping[name]=plugin/name
    for skill in ('pie-tools','pie-plan','pie-calibrate'):
        mapping['skills/'+skill+'/SKILL.md']=plugin/'skills'/skill/'SKILL.md'
    return mapping


def install(bundle, receipts, skill_roots, *, dry_run=False, opencode_root=None,
            replacement_sources=None, replacement_metadata=None, skill_names=('pie-tools','pie-plan','pie-calibrate'),
            update_name='calibration', capability=None):
    bundle=bundle.resolve();manifest_path=bundle/'BUNDLE_MANIFEST.json'
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    if hashlib.sha256(canonical(manifest['files'])).hexdigest()!=manifest['content_set_sha256']:
        raise ValueError('Parent content-set manifest is incoherent')
    rows={r['path']:r for r in manifest['files']}
    sources=replacements() if replacement_sources is None else dict(replacement_sources)
    metadata={} if replacement_metadata is None else {key:dict(value) for key,value in replacement_metadata.items()}
    if set(metadata)-set(sources):raise ValueError('Replacement metadata has no corresponding source')
    registry='runtime/PIE_v1.0/PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
    if not update_name.replace('_','').isalnum():raise ValueError('Invalid update identity')
    controls={name:sha(bundle/name) for name in ('.mcp.json','runtime.local.json','hooks/hooks.json')}
    for relative,source in sources.items():
        if not source.is_file(): raise ValueError('Source missing: '+str(source))
        if relative in metadata:
            retained=metadata[relative]
            if retained.get('path')!=relative or retained.get('sha256')!=sha(source):
                raise ValueError('Replacement metadata does not bind exact staged bytes: '+relative)
        target=(bundle/relative).resolve()
        if not target.is_relative_to(bundle): raise ValueError('Target escapes exact bundle')
        if relative in rows:
            if not target.is_file() or sha(target)!=rows[relative]['sha256']:
                raise ValueError('Unrecorded target drift: '+relative)
        elif target.exists(): raise ValueError('Unrecorded target already exists: '+relative)
    if sha(bundle/registry)!=rows[registry]['sha256']: raise ValueError('Registry drift')
    local=json.loads((bundle/'runtime.local.json').read_text(encoding='utf-8'))
    opencode_patch=None;opencode_controls={}
    if opencode_root is not None:
        opencode_root=opencode_root.resolve()
        index=opencode_root/'index.ts'
        original=index.read_bytes()
        lines=original.splitlines(keepends=True)
        matches=[i for i,line in enumerate(lines) if line.startswith(b'const SKILL_NAMES = [')]
        if len(matches)!=1:raise ValueError('Expected one explicit OpenCode skill list')
        i=matches[0]
        if b'"pie-calibrate"' not in lines[i]:
            if b'"pie-agents"]' not in lines[i]:raise ValueError('Unexpected OpenCode skill-list shape')
            lines[i]=lines[i].replace(b'"pie-agents"]',b'"pie-agents", "pie-calibrate"]')
        opencode_patch=(index,original,b''.join(lines))
        for name in ('opencode.binding.json','package.json'):
            opencode_controls[name]=sha(opencode_root/name)
    if dry_run:
        return {'dry_run':True,'bundle':str(bundle),'parent_content_set_sha256':manifest['content_set_sha256'],
            'members':len(sources)+1,'external_skill_roots':[str(p) for p in skill_roots],'receiver_controls':controls,
            'replacement_metadata_members':len(metadata),
            'replacement_metadata_sha256':hashlib.sha256(canonical(metadata)).hexdigest(),
            'opencode_skill_registration':str(opencode_patch[0]) if opencode_patch else None}
    receipts=receipts.resolve()/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    before=receipts/'before';before.mkdir(parents=True,exist_ok=False)
    originals={};written=[]
    def backup(target,key):
        originals[str(target)]=target.read_bytes() if target.is_file() else None
        if target.is_file():
            path=before/key;path.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,path)
    for relative in [*sources,registry,'BUNDLE_MANIFEST.json']:backup(bundle/relative,Path('bundle')/relative)
    for i,skill_root in enumerate(skill_roots):
        for skill in skill_names:
            backup(skill_root/skill/'SKILL.md',Path('skill-root-'+str(i))/skill/'SKILL.md')
    if opencode_patch:backup(opencode_patch[0],Path('opencode/index.ts'))
    try:
        if opencode_patch:opencode_patch[0].write_bytes(opencode_patch[2])
        for relative,source in sources.items():
            target=bundle/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);written.append(target)
        runtime=bundle/'runtime/PIE_v1.0'
        env={**os.environ,'PYTHONPATH':str(runtime/'PIE_v2.0/Fin'),'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1'}
        run=subprocess.run([local['python'],'-B','-W','ignore::SyntaxWarning','-m','pie_runtime.operation_catalogue',
            '--root',str(runtime),'--proxy',str(runtime/'PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py'),
            '--output',str(bundle/registry)],cwd=bundle,env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
        if run.returncode:raise RuntimeError('Deployed registry compile failed: '+run.stderr[-2500:])
        for i,skill_root in enumerate(skill_roots):
            for skill in skill_names:
                target=skill_root/skill/'SKILL.md';target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(V2/'Fin/codex_plugin_pie_host_v0_1/skills'/skill/'SKILL.md',target);written.append(target)
        changes=[]
        for relative in [*sources,registry]:
            target=bundle/relative;old=rows.get(relative,{}).get('sha256')
            source=sources.get(relative)
            row=dict(rows.get(relative,{}),path=relative,sha256=sha(target),
                role=update_name+'-runtime-closure',update_parent_sha256=old,
                source=str(source) if source else None,source_sha256=sha(source) if source else None,
                packaging_transform='deployed-signature-compilation' if relative==registry else None)
            if relative in metadata:
                row.update(metadata[relative])
                row.update(path=relative,sha256=sha(target),update_parent_sha256=old)
            if update_name=='calibration':row['calibration_parent_sha256']=old
            rows[relative]=row;changes.append({'path':relative,'before':old,'after':row['sha256']})
        parent=manifest['content_set_sha256'];manifest['files']=sorted(rows.values(),key=lambda r:r['path'])
        manifest['content_set_sha256']=hashlib.sha256(canonical(manifest['files'])).hexdigest()
        manifest[update_name+'_update']={'parent_content_set_sha256':parent,'receipt':str(receipts/'INSTALL_RECEIPT.json')}
        native=manifest.setdefault('native_capabilities',{})
        native[update_name]=capability if capability is not None else {'operations':['CalibrationExamples','CalibrateReadout'],
            'guide':'runtime/PIE_v1.0/PIE_v2.0/architecture/CALIBRATION_AND_PREMISE_RECOVERY_v0_1.md',
            'cases':'runtime/PIE_v1.0/PIE_v2.0/Fin/spec/calibration/index.json'}
        native['skills']=list(dict.fromkeys([*native.get('skills',[]),*skill_names]))
        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        for name,value in controls.items():
            if sha(bundle/name)!=value: raise ValueError('Receiver control changed: '+name)
        for name,value in opencode_controls.items():
            if sha(opencode_root/name)!=value:raise ValueError('OpenCode binding changed: '+name)
        for row in changes:
            if sha(bundle/row['path'])!=row['after']: raise ValueError('Installed member mismatch')
        receipt={'schema':'pie-'+update_name+'-install-v0.1','bundle':str(bundle),'parent_content_set_sha256':parent,
            'content_set_sha256':manifest['content_set_sha256'],'changes':changes,'receiver_controls_unchanged':controls,
            'external_skill_roots':[str(p) for p in skill_roots],'services_reloaded':False,'core_promoted':False,
            'backup':str(before),'registry_compilation':json.loads(run.stdout)}
        receipt['replacement_metadata_members']=len(metadata)
        receipt['replacement_metadata_sha256']=hashlib.sha256(canonical(metadata)).hexdigest()
        if opencode_patch:
            receipt['opencode_registration']={'path':str(opencode_patch[0]),
                'before':hashlib.sha256(opencode_patch[1]).hexdigest(),'after':sha(opencode_patch[0]),
                'binding_controls_unchanged':opencode_controls}
        (receipts/'INSTALL_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        return {'receipt':str(receipts/'INSTALL_RECEIPT.json'),'content_set_sha256':receipt['content_set_sha256'],
            'members':len(changes),'services_reloaded':False}
    except BaseException:
        for raw,data in originals.items():
            target=Path(raw)
            if data is None:
                if target.is_file():target.unlink()
            else:
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle-root',type=Path,required=True)
    parser.add_argument('--receipt-root',type=Path,required=True)
    parser.add_argument('--skill-root',type=Path,action='append',default=[])
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--opencode-root',type=Path)
    args=parser.parse_args()
    print(json.dumps(install(args.bundle_root,args.receipt_root,args.skill_root,dry_run=args.dry_run,
        opencode_root=args.opencode_root),indent=2))


if __name__=='__main__':main()

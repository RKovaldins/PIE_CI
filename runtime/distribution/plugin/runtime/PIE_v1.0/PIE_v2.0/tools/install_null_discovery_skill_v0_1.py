"""Install the exercised null skill and closed references with rollback copies."""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

V2=Path(__file__).resolve().parents[1]
PLUGIN=V2/'Fin/codex_plugin_pie_host_v0_1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def replacements():
    items=[p.relative_to(PLUGIN).as_posix() for p in sorted((PLUGIN/'skills/pie-null').rglob('*')) if p.is_file()]
    items += ['skills/pie-tools/SKILL.md','.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json']
    return {prefix+r:PLUGIN/r for r in items for prefix in ['', 'runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-root',type=Path,required=True);p.add_argument('--receipt-root',type=Path,required=True)
    p.add_argument('--skill-root',type=Path,action='append',default=[]);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('_existing_rollback_installer',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    # The existing installer handles entrypoints; this wrapper adds their closed
    # reference folders, retaining original bytes and restoring them on failure.
    refs=[f for f in sorted((PLUGIN/'skills/pie-null/references').iterdir()) if f.is_file()]
    original={};backup=None
    if not a.dry_run:
        backup=a.receipt_root.resolve()/('references-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        backup.mkdir(parents=True,exist_ok=False)
    try:
        for i,root in enumerate(a.skill_root):
            for source in refs:
                target=root/'pie-null/references'/source.name
                if a.dry_run:continue
                previous=target.read_bytes() if target.is_file() else None
                original[target]=previous
                if previous is not None:
                    old=backup/str(i)/source.name;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(previous)
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
                if sha(target)!=sha(source):raise ValueError('Reference copy mismatch')
        result=module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
            replacement_sources=replacements(),skill_names=('pie-null','pie-tools'),update_name='null_discovery_skill',
            capability={'skill':'pie-null','operations':['ReadoutTransport','CalibrateReadout','NullAperture'],
                'cases':'skills/pie-null/references','scope':'Use aperture nullity to construct a supported next research route; no new runtime kernel.'})
    except BaseException:
        for target,previous in original.items():
            if previous is None:target.unlink(missing_ok=True)
            else:target.write_bytes(previous)
        raise
    if backup:
        (backup/'REFERENCE_RECEIPT.json').write_text(json.dumps({'files':[{'path':str(t),'sha256':sha(t),'existed_before':b is not None} for t,b in original.items()]},indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()

"""Deploy PIE-owned manuscript realization through the existing rollback loader."""
import argparse
import importlib.util
import json
from pathlib import Path

V2=Path(__file__).resolve().parents[1]
def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    files=['Fin/pie_runtime/manuscript.py','Fin/pie_runtime/operation_catalogue.py','Fin/tests/test_manuscript_v0_1.py','architecture/MANUSCRIPT_PATH_v0_1.md']
    files += [p.relative_to(V2).as_posix() for p in sorted((V2/'Fin/spec/manuscript').rglob('*')) if p.is_file()]
    mapping={'runtime/PIE_v1.0/PIE_v2.0/'+name:V2/name for name in files}
    for name in ['.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json','skills/pie-paper/SKILL.md','skills/pie-tools/SKILL.md']:
        for prefix in ['', 'runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/']:mapping[prefix+name]=plugin/name
    return mapping

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-root',type=Path,required=True);p.add_argument('--receipt-root',type=Path,required=True)
    p.add_argument('--skill-root',type=Path,action='append',default=[]);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('_existing_rollback_loader',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
        replacement_sources=replacements(),skill_names=('pie-paper','pie-tools'),update_name='manuscript_path',
        capability={'operations':['ManuscriptExamples','PrepareManuscript','CompileManuscript'],'skill':'pie-paper',
            'scope':'PIE-owned source preparation, actual LLM authoring and local document compilation; not theorem seating.',
            'cases':'runtime/PIE_v1.0/PIE_v2.0/Fin/spec/manuscript','vendor_commit':'f6b1ff31b25e3252143f31911c34ce4135000a8e'})
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()

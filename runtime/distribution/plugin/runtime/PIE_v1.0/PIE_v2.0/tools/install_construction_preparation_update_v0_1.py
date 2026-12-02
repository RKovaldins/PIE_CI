"""Install the native template compiler using the existing rollback installer."""
import argparse
import importlib.util
import json
from pathlib import Path

V2=Path(__file__).resolve().parents[1]


def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    files=['Fin/pie_runtime/construction_preparation.py','Fin/pie_runtime/operation_catalogue.py',
           'Fin/pie_runtime/workflow_runtime.py',
           'Fin/tests/test_construction_preparation_v0_1.py','architecture/CONSTRUCTION_PREPARATION_v0_1.md']
    mapping={'runtime/PIE_v1.0/PIE_v2.0/'+r:V2/r for r in files}
    for r in ['.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json',
              'skills/pie-tools/SKILL.md','skills/pie-build/SKILL.md']:
        mapping[r]=plugin/r
        mapping['runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/'+r]=plugin/r
    return mapping


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-root',type=Path,required=True)
    p.add_argument('--receipt-root',type=Path,required=True)
    p.add_argument('--skill-root',type=Path,action='append',default=[])
    p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('_pie_rollback_installer',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
        replacement_sources=replacements(),skill_names=('pie-tools','pie-build'),
        update_name='construction_preparation',capability={
            'operations':['PrepareConstruction','ProposeConstruction'],
            'guide':'runtime/PIE_v1.0/PIE_v2.0/architecture/CONSTRUCTION_PREPARATION_v0_1.md',
            'scope':'Native intake -> typed template -> resident decoded selection -> checked construction -> authorized actual execution.'})
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()

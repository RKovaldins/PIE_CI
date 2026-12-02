"""Install source-bound producer selection using the existing rollback loader."""
import argparse
import importlib.util
import json
from pathlib import Path

V2=Path(__file__).resolve().parents[1]


def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    files=['Fin/pie_runtime/response_selection.py','Fin/pie_runtime/operation_catalogue.py',
        'Fin/tests/test_response_selection_v0_1.py','architecture/RESPONSE_SELECTION_v0_1.md']
    files += [p.relative_to(V2).as_posix() for p in sorted((V2/'Fin/spec/response_selection').glob('*.json'))]
    mapping={'runtime/PIE_v1.0/PIE_v2.0/'+r:V2/r for r in files}
    for r in ['.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json','skills/pie-tools/SKILL.md','skills/pie-build/SKILL.md']:
        mapping[r]=plugin/r;mapping['runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/'+r]=plugin/r
    return mapping


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-root',type=Path,required=True);p.add_argument('--receipt-root',type=Path,required=True)
    p.add_argument('--skill-root',type=Path,action='append',default=[]);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('_pie_rollback_installer',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    print(json.dumps(module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
        replacement_sources=replacements(),skill_names=('pie-tools','pie-build'),update_name='response_selection',
        capability={'operations':['ResponseSelectionExamples','RecoverResponseProducer','RecoverResponseGeometry'],
            'guide':'runtime/PIE_v1.0/PIE_v2.0/architecture/RESPONSE_SELECTION_v0_1.md',
            'scope':'Source polynomial roots, existing discovery operators, actual response comparison and retained survivor-family construction.'}),indent=2))


if __name__=='__main__':main()

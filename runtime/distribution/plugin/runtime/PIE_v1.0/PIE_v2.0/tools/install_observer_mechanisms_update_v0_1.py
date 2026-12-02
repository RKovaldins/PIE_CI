"""Install observer modules with the existing byte-verified rollback loader."""
from pathlib import Path
import argparse
import importlib.util
import json

V2=Path(__file__).resolve().parents[1]


def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    files=['Fin/pie_runtime/readout_transport.py','Fin/pie_runtime/response_geometry.py',
           'Fin/pie_runtime/operation_catalogue.py','Fin/tests/test_observer_mechanisms_v0_1.py',
           'architecture/OBSERVER_MECHANISMS_v0_1.md']
    files += [p.relative_to(V2).as_posix() for p in sorted((V2/'Fin/spec/observer_mechanisms').glob('*.json'))]
    mapping={'runtime/PIE_v1.0/PIE_v2.0/'+r:V2/r for r in files}
    for r in ['.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json',
              'skills/pie-tools/SKILL.md','skills/pie-build/SKILL.md','skills/pie-calibrate/SKILL.md']:
        mapping[r]=plugin/r
        mapping['runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/'+r]=plugin/r
    return mapping


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle-root',type=Path,required=True)
    parser.add_argument('--receipt-root',type=Path,required=True)
    parser.add_argument('--skill-root',type=Path,action='append',default=[])
    parser.add_argument('--dry-run',action='store_true')
    a=parser.parse_args()
    spec=importlib.util.spec_from_file_location('_pie_rollback_installer',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
        replacement_sources=replacements(),skill_names=('pie-tools','pie-build','pie-calibrate'),
        update_name='observer_mechanisms',capability={
          'operations':['ObserverMechanismExamples','ReadoutTransport','ResponseGeometry'],
          'guide':'runtime/PIE_v1.0/PIE_v2.0/architecture/OBSERVER_MECHANISMS_v0_1.md',
          'examples':'runtime/PIE_v1.0/PIE_v2.0/Fin/spec/observer_mechanisms',
          'python_packages':['sympy'],
          'scope':'Exact source-bound finite observer construction; no automatic physical certification.'})
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()

"""Install the research-discovery closure using the existing rollback installer."""
from pathlib import Path
import argparse
import importlib.util
import json

V2=Path(__file__).resolve().parents[1]


def replacements():
    plugin=V2/'Fin/codex_plugin_pie_host_v0_1'
    files=['Fin/pie_runtime/research_discovery.py','Fin/pie_runtime/operation_catalogue.py',
        'Fin/tests/test_research_discovery_v0_1.py','architecture/RESEARCH_DISCOVERY_v0_1.md']
    files += [p.relative_to(V2).as_posix() for p in sorted((V2/'Fin/spec/research_discovery').iterdir()) if p.is_file()]
    mapping={'runtime/PIE_v1.0/PIE_v2.0/'+r:V2/r for r in files}
    for r in ['.codex-plugin/plugin.json','assets/PIE_CAPABILITIES_v0_1.json','skills/pie-tools/SKILL.md']:
        mapping[r]=plugin/r
    # The ancestry compiler also addresses these exact source counterparts.
    # Keep them byte-identical to the host-facing package metadata.
    for r in ['.codex-plugin/plugin.json','skills/pie-tools/SKILL.md']:
        mapping['runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/'+r]=plugin/r
    return mapping


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-root',type=Path,required=True)
    p.add_argument('--receipt-root',type=Path,required=True)
    p.add_argument('--skill-root',type=Path,action='append',default=[])
    p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('_pie_existing_installer',V2/'tools/install_calibration_update_v0_1.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.install(a.bundle_root,a.receipt_root,a.skill_root,dry_run=a.dry_run,
        replacement_sources=replacements(),skill_names=('pie-tools',),update_name='research_discovery',
        capability={'operations':['ResearchDiscoveryExamples','ResearchDiscovery'],
            'guide':'runtime/PIE_v1.0/PIE_v2.0/architecture/RESEARCH_DISCOVERY_v0_1.md',
            'case':'runtime/PIE_v1.0/PIE_v2.0/Fin/spec/research_discovery/k_phys_case.json',
            'scope':'source-bound research candidate, not physical certification'})
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()

"""Bind actual construction and controls to the original full PIE source gate.

The host fixes the claim family and probe. This adapter does not replace Verify,
Colosseum, matched Hessians or source admission with a local pass label.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'integration')]
from runtime.source_admission import canonical, file_ref, snapshot, git
from runtime.coupled_review import run_review, closure_ready
from integration.promote import authorize


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def bound_read(source):
    if file_ref(source['path'])['sha256'] != source['sha256']:
        raise ValueError('STALE_DEVELOPMENT_EVIDENCE')
    return read(source['path'])


def write(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical(value)
    if path.exists() and path.read_bytes() != data:
        raise ValueError('IMMUTABLE_CERTIFICATION_INPUT_CHANGED: ' + str(path))
    if not path.exists(): path.write_bytes(data)
    return file_ref(path)


def native(config, request, directory):
    from controller import native_call, bound
    directory = Path(directory)
    if (directory / 'COMPLETE.json').exists():
        value = read(directory / 'COMPLETE.json')
        bound(value['actual_consequence']['execution_witness'])
        if read(directory / 'native-request.json') != request:
            raise ValueError('NATIVE_REQUEST_CHANGED')
        return value['actual_consequence']['execution_witness']
    if directory.exists():
        raise ValueError('NATIVE_EFFECT_UNCERTAIN_RECOVER_ORIGINAL_RECEIPT')
    result = native_call(config, request, directory, 180)
    write(directory / 'COMPLETE.json', result)
    return result['actual_consequence']['execution_witness']


def certify(policy, job, state, directory):
    repo = Path(policy['checkout']).resolve(strict=True)
    out = Path(directory); out.mkdir(parents=True, exist_ok=True)
    artifact = dict(write(out / 'ARTIFACT.json', snapshot(repo, state['base'], state['candidate'])), source_id='candidate')
    existed = bool(git(repo, 'ls-tree', state['base'], '--', job['target']))
    parent = out / ('parent.py' if existed else 'parent-absence.json')
    parent_bytes = (git(repo, 'show', state['base'] + ':' + job['target'], binary=True) if existed
                    else canonical({'source_absent_at': state['base'], 'path': job['target']}))
    if parent.exists() and parent.read_bytes() != parent_bytes: raise ValueError('PARENT_CHANGED')
    if not parent.exists(): parent.write_bytes(parent_bytes)
    review_policy = read(policy['review_template'])
    case = copy.deepcopy(review_policy)
    case.update(iteration_id=state['candidate'], candidate_artifact=artifact)
    fixture = read(policy['candidate_fixture'])
    # This constructor's output is checked against an independently evaluated
    # operation contract. Other constructors must bind their own host probes.
    if job['constructor'] == 'repository_projection_program_v0_1':
        construction = bound_read(state['construction'])
        fixture['contract'] = construction['contract']
        data = bound_read(construction['contract'])
        fixture['expected'] = dict.fromkeys(['partition_recovery'] +
            ['distinction_' + str(i) for i in range(len(data['probe_pairs']))], True)
    fixture_ref = write(out / 'FIXTURE.json', fixture)
    case['seats']['candidate'] = {'before': file_ref(parent),
        'after': file_ref(repo / job['target']), 'probe': file_ref(policy['candidate_probe']), 'fixture': fixture_ref}
    case_ref = write(out / 'CASE.json', case)
    review_path = out / 'COUPLED_REVIEW.json'
    if not review_path.exists():
        write(review_path, run_review(case_ref, python=sys.executable, timeout_seconds=180))
    review = read(review_path)
    if not closure_ready(review): raise ValueError('COUPLED_REVIEW_OPEN')
    # Run every configured software control on this exact candidate tree.
    controls = {}
    for name, argv in policy['checks'].items():
        path = out / ('CHECK-' + name + '.json')
        if not path.exists():
            result = subprocess.run(argv, cwd=repo, capture_output=True, timeout=300)
            write(path, {'returncode': result.returncode, 'stdout': result.stdout.decode(errors='replace'),
                         'stderr': result.stderr.decode(errors='replace'), 'argv': argv})
        controls[name] = read(path)['returncode'] == 0
    measured = {'candidate': {r['id']: r['after_holds'] for r in review['seats']['candidate']['observations']},
        'software': controls, 'coupled': closure_ready(review)}
    measurement = dict(write(out / 'MEASUREMENTS.json', measured), source_id='measurement')
    authority = copy.deepcopy(read(policy['authority_template']))
    # Fixed authority families are expanded into the actual observed controls.
    residents = {r['id']: r for r in authority['specification']['residents']}
    laws = []
    for resident, entries in [('recovery', measured['candidate']), ('software', controls), ('coupled', {'closed': measured['coupled']})]:
        for key in entries:
            pointer = '/coupled' if resident == 'coupled' else '/' + ('candidate' if resident == 'recovery' else 'software') + '/' + key
            laws.append({'id': resident + '_' + key, 'resident_id': resident,
                'obligation': residents[resident]['obligations'][0],
                'pointer': '/exact_state/' + resident + '/claims/0/data' + pointer,
                'operator': 'eq', 'expected': True, 'predicate_scope': 'ACTUAL_FINITE_SOFTWARE_CONTROL'})
    authority['executable_laws'] = laws
    authority['specification_sources'] = [dict(write(out / 'PILE.json', authority['specification']), source_id='spec')]
    authority['theory_zoo_bindings'] = [{'source_id': 'measurement', 'source_face': key, 'target_resident': key} for key in residents]
    authority_ref = write(out / 'AUTHORITY.json', authority)
    scope = list(residents)
    params = write(out / 'PARAMETERS.json', {'schema': 'pie_matched_hessian_parameters_v0_1', 'step': 0.05,
        'sectors': {'self_development': scope}, 'biases': {}})
    plan = write(out / 'PLAN.json', {'schema': 'pie-assisted-plan-v0.1',
        'steps': ['CodingController construction', 'Coupled comparison', 'Full native Verify and Colosseum',
                  'Exact source admission', 'Fast-forward publication', 'Successor execution'],
        'sources': [state['construction'], artifact],
        'construction': state['construction'], 'source': file_ref(repo / 'generators/self_develop.py')})
    construction = bound_read(state['construction'])
    if job['constructor'] == 'repository_projection_program_v0_1':
        # Transport the actual retained OpenCode returns into the verifier's
        # existing execution-receipt interface. No proposed operation is counted.
        journal = Path(construction['journal']['path']).parent
        logs = list(journal.glob('*_api.jsonl'))
        if len(logs) != 1: raise ValueError('BUILD_EXECUTOR_LOG_NEEDS_BINDINGS')
        actual = [json.loads(row) for row in logs[0].read_text(encoding='utf-8').splitlines()]
        actual = [row for row in actual if row.get('event') == 'api_return']
        if not actual or construction.get('status') != 'CONSTRUCTED' or not construction['trial']['passed']:
            raise ValueError('ACTUAL_CONSTRUCTOR_BUILD_REQUIRED')
        build = write(out / 'BUILD.json', {'contract_identity': 'CodingController::repository_projection_program_v0_1',
            'passed': True, 'actual_results': actual, 'executed_step_count': len(actual),
            'construction': state['construction'], 'executor_trace': file_ref(logs[0]),
            'scope': 'Actual retained constructor/OpenCode returns, transported into the existing execution receipt format.'})
    else:
        build = state['construction']
    values = {'authority': authority, 'claim_scope': scope, 'parameters_source': params,
        'claim_target': {'kind': 'artifact', 'source': artifact},
        'contestant': {'identity': 'CodingController_self_development', 'source_bindings': [measurement, dict(artifact, source_id='candidate')],
            'translation': {'mode': 'operation', 'query': 'Verify'},
            'faces': [{'id': key, 'source_id': 'measurement', 'source_face': key, 'data_pointer': '',
                       'statement': residents[key]['obligations'][0]} for key in scope]},
        'certification_dependencies': {'pile': {'source': authority['specification_sources'][0]},
            'plan': {'source': plan}, 'build': {'source': build}, 'updates': []}}
    scope_prefix = 'PIE_CI_self_development_' + state['candidate'] + '_'
    request = {'question': 'Verify', 'scope': scope_prefix + hashlib.sha256(canonical(values)).hexdigest()[:16],
        'context': {'execution_authorized': True, 'intake': {'schema_id': 'pie.intake.verify', 'values': values}}}
    config = read(policy['native_config'])
    first = native(config, request, out / 'native-open')
    # Actual coupled update and prior native execution close the update seat.
    update = write(out / 'UPDATE.json', {'schema': 'pie-self-development-update-v0.1',
        'target': artifact, 'coupled_review': file_ref(review_path), 'post_build_verification': {'source': first, 'pointer': '/actual_results/3'}})
    values['certification_dependencies']['updates'] = [{'source': first, 'pointer': '/actual_results/3'}]
    # Each immutable prepared target owns a distinct native trial scope.
    request['scope'] = scope_prefix + hashlib.sha256(canonical(values)).hexdigest()[:16]
    witness = native(config, request, out / 'native-closed')
    admission_policy = {'schema': 'pie-source-admission-policy-v0.1', 'repository': policy['repository'],
        'authority': authority_ref, 'required_claim_scope': scope, 'evidence_roots': policy['evidence_roots'],
        'verifier_sha256': policy['verifier_sha256'], 'coupled_case': case_ref,
        'source_coverage': [{'pattern': path, 'claims': scope} for path in policy['source_paths']]}
    admission = {'schema': 'pie-source-admission-v0.1', 'repository': policy['repository'],
        'base_revision': state['base'], 'candidate_revision': state['candidate'], 'artifact': artifact,
        'verification': witness, 'core_update': file_ref(review_path)}
    write(out / 'HOST_POLICY.json', admission_policy); write(out / 'ADMISSION.json', admission)
    grant_folder = out / 'grant'
    if not grant_folder.exists(): authorize(admission, admission_policy, repo, grant_folder)
    else:
        # Revalidate every gate even on a restart.
        from runtime.source_admission import admit
        admit(admission, admission_policy, repo=repo)
    return {'artifact': artifact, 'verification': witness, 'review': file_ref(review_path),
            'grant': file_ref(grant_folder / 'GRANT.json'), 'claim_scope': scope}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--policy', type=Path, required=True)
    parser.add_argument('--job', type=Path, required=True); parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True); args = parser.parse_args()
    print(json.dumps(certify(read(args.policy), read(args.job), read(args.state), args.out)))

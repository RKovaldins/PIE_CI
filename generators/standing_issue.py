"""A standing GitHub issue is typed PIE pressure, not a prompt to a model.

The host binds sources and capabilities. The issue binds the open construction
problem. Actual returns create the next requirements; a finished case does not
close the undertaking. No issue content is evaluated as Python or a shell command.
"""
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'generators')]
from runtime.source_admission import canonical, file_ref
from self_construct import save
from self_develop import owner
import observation_history

MARKER = re.compile(r'<!-- pie-standing-pressure: (\{[^\n]+\}) -->')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def source_bytes(source, roots):
    path = Path(source['path']).resolve(strict=True)
    if not any(path.is_relative_to(Path(root).resolve(strict=True)) for root in roots):
        raise ValueError('PRESSURE_SOURCE_OUTSIDE_HOST_ROOTS')
    if any(part in {'.git', '.aws', '.credentials'} for part in path.parts):
        raise ValueError('PRIVATE_CONTROL_SOURCE_REFUSED')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != source['sha256']:
        raise ValueError('STALE_PRESSURE_SOURCE')
    return data


def bound(source, roots):
    value = json.loads(source_bytes(source, roots).decode('utf-8-sig'))
    for token in source.get('pointer', '').split('/')[1:]:
        key = token.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def packet_from_body(body, checkout):
    matches = MARKER.findall(body)
    if len(matches) != 1:
        raise ValueError('ONE_TYPED_PRESSURE_REFERENCE_REQUIRED')
    ref = json.loads(matches[0])
    if set(ref) != {'path', 'sha256'}:
        raise ValueError('BOUND_PRESSURE_ARTIFACT_REQUIRED')
    root = Path(checkout).resolve(strict=True)
    target = (root / ref['path']).resolve(strict=True)
    if Path(ref['path']).is_absolute() or not target.is_relative_to(root):
        raise ValueError('PRESSURE_ARTIFACT_OUTSIDE_REPOSITORY')
    packet = bound(dict(ref, path=str(target)), [root])
    if packet.get('schema') != 'pie-standing-pressure-v0.1' or packet.get('standing') is not True:
        raise ValueError('STANDING_PRESSURE_PACKET_REQUIRED')
    if set(packet) != {'schema', 'standing', 'id', 'origin', 'native_intake', 'evidence_alias'}:
        raise ValueError('UNDECLARED_PRESSURE_CONTROL_FIELD')
    native = packet['native_intake']
    if (native.get('operation') != 'ConstructPile' or native.get('schema_id') != 'pie.intake.construct_pile'
            or native.get('specification', {}).get('unknown') is None):
        raise ValueError('OPEN_NATIVE_CONSTRUCTION_PROBLEM_REQUIRED')
    return packet, file_ref(target)


def issue_body(policy):
    source = policy['issue']
    if source['kind'] == 'preview':
        path = Path(source['path']).resolve(strict=True)
        if not path.is_relative_to(Path(policy['checkout']).resolve(strict=True)):
            raise ValueError('PREVIEW_OUTSIDE_REPOSITORY')
        return path.read_text(encoding='utf-8'), {'kind': 'local_preview', **file_ref(path)}
    if source['kind'] != 'github' or source['repository'] != policy['repository']:
        raise ValueError('AUTHORITATIVE_ISSUE_REQUIRED')
    if type(source['number']) is not int or source['number'] <= 0:
        raise ValueError('ISSUE_NUMBER_REQUIRED')
    # Read-only and fixed API resource; body text never supplies argv.
    command = ['gh', 'api', 'repos/' + policy['repository'] + '/issues/' + str(source['number'])]
    result = subprocess.run(command, capture_output=True, timeout=30)
    if result.returncode: raise ValueError('GITHUB_ISSUE_READ_FAILED')
    issue = json.loads(result.stdout)
    if issue['user']['login'] not in policy['issue_authors']:
        raise ValueError('ISSUE_AUTHOR_OUTSIDE_HOST_AUTHORITY')
    return issue['body'], {'kind': 'github', 'number': issue['number'], 'url': issue['html_url'],
                          'state': issue['state'], 'updated_at': issue['updated_at'],
                          'body_sha256': hashlib.sha256(issue['body'].encode()).hexdigest()}


def native_run(policy, operation, values, directory):
    if operation not in policy['allowed_operations']:
        raise ValueError('NATIVE_PRESSURE_OPERATION_NOT_ADMITTED')
    root = Path(policy['source_root']).resolve(strict=True)
    sys.path.insert(0, str(root / 'PIE_v2.0/Fin'))
    from pie_runtime import pie_worker
    # The journal owns pressure state; CodingController owns execution inside
    # its existing admitted workspace. These are distinct host bindings.
    operation_sources = policy.get('operation_sources', {}).get(operation, [])
    identity = digest({'journal_operation': str(directory), 'operation': operation, 'values': values,
                       'operation_sources': operation_sources})
    directory = Path(policy['execution_root']).resolve() / identity
    directory.mkdir(parents=True, exist_ok=True)
    values = copy.deepcopy(values)
    if operation == 'ConstructPile':
        values['specification']['primitive_family_request']['output_directory'] = str(directory / 'structural_family')
    request = {'schema': 'pie-worker-request-v0.1', 'execution_authorized': True, 'LLM': False,
        'grant_id': policy['grant_id'], 'operation': operation, 'allowed_operations': policy['allowed_operations'],
        'runtime': policy['runtime'], 'scope': 'standing_pressure_' + directory.name,
        'context': {'operation_sources': operation_sources},
        'values': values, 'max_depth': 2, 'max_operations': 100, 'observer_seconds': 480}
    request_path = directory / 'REQUEST.json'
    request_ref = pie_worker.put(request_path, request)
    existed = (directory / 'RESULT.json').exists()
    result = pie_worker.run_request(request_ref, directory)
    if result.get('passed') is not True:
        # A located requirement is input for continued construction, not a
        # fabricated successful execution or a reason to erase the undertaking.
        path = directory / 'OPEN_RETURN.json'
        if not path.exists(): save(path, result)
        obstruction = directory / 'INTAKE_OBSTRUCTION.json'
        return {'operation':operation, 'output':{'port':'NativeExecutionRequirement', 'status':'NEEDS_BINDINGS',
            'required_relation':str(result.get('fault',result.get('status'))),
            'intake':read(obstruction) if obstruction.exists() else None},
            'worker_result':file_ref(path),'native_passed':False,'actual_new_operations':None,'model_tokens':0}
    actual = result['solution']['native_return']['consequence']['actual_results'][-1]
    return {'operation': operation, 'output': actual, 'worker_result': file_ref(directory / 'RESULT.json'),
            'actual_new_operations': 0 if existed else result['operations'], 'model_tokens': result['model_tokens']}


def pile_values(packet, policy, work):
    native = packet['native_intake']
    specification = copy.deepcopy(native['specification'])
    # Output destinations and runtime ownership come exclusively from the host.
    specification['primitive_family_request']['output_directory'] = str(work / 'structural_family')
    if specification.get('historical_parent_epoch') is not None:
        raise ValueError('NO_FABRICATED_HISTORICAL_PARENT')
    if 'structural_family_source' in specification:
        raise ValueError('HOST_BUILDS_CURRENT_STRUCTURAL_CONTEXT')
    origin = work / 'ORIGIN.json'; save(origin, packet['origin'])
    sources = [dict(file_ref(origin), source_id='origin')]
    for alias in native['source_aliases']:
        source = policy['sources'][alias]
        # A host alias is a data source, not a user-selected executable.
        path = Path(source['path']).resolve(strict=True)
        sources.append(dict(file_ref(path), source_id=alias))
    return {'specification': specification, 'sources': sources}


def dependencies(case, roots):
    missing, sources = [], []
    for role, refs in [('model_source', [case.get('model_source')]),
                       ('observation_sources', case.get('observation_sources', []))]:
        if role == 'observation_sources' and not isinstance(refs, list):
            missing.append({'relation': 'BIND_OBSERVATION_SOURCE_INVENTORY', 'state': 'OPEN'}); continue
        for source in refs:
            if not isinstance(source, dict) or not source.get('path') or not source.get('sha256'):
                missing.append({'relation': 'BIND_' + role.upper(), 'state': 'OPEN'}); continue
            try:
                bound(source, roots); sources.append(source)
            except (OSError, ValueError, KeyError) as error:
                missing.append({'relation': 'BIND_CURRENT_' + role.upper(), 'state': 'OPEN', 'detail': str(error)})
    return missing, sources


def projection_output(actual):
    value = actual['output']
    if value.get('invocation_returned') is True:
        value = value['output']
    if value.get('port') == 'NativeExecutionRequirement' and value.get('status') == 'NEEDS_BINDINGS':
        return value
    if value.get('port') != 'ProjectionRecoveryResult' or not value.get('status'):
        raise ValueError('ACTUAL_PROJECTION_DOMAIN_RETURN_REQUIRED')
    return value


def native_case(case, policy):
    """Use the existing PIE request envelope for other admitted mechanisms."""
    if case.get('schema') == 'pie-projection-recovery-case-v0.1':
        missing, sources = dependencies(case, policy['evidence_roots'])
        return 'operator::projection_recovery', None, missing, sources, True
    context = case.get('context', {})
    intake = context.get('intake', {})
    operation = case.get('question')
    if operation not in policy['allowed_operations'] or not intake.get('schema_id') or not isinstance(intake.get('values'), dict):
        raise ValueError('ADMITTED_NATIVE_INTAKE_REQUIRED')
    if set(context) - {'intake', 'execution_authorized'}:
        raise ValueError('HOST_OWNS_NATIVE_CAPABILITY_CONTEXT')
    missing, sources = [], []
    def visit(value):
        if isinstance(value, dict):
            if 'path' in value and 'sha256' in value:
                try:
                    # Code, PDFs and other whole-file sources bind by bytes.
                    # A JSON selector additionally requires a valid JSON view.
                    if value.get('pointer'): bound(value, policy['evidence_roots'])
                    else: source_bytes(value, policy['evidence_roots'])
                    sources.append(value)
                except (ValueError, KeyError, OSError) as error:
                    missing.append({'relation':'BIND_CURRENT_NATIVE_INPUT_SOURCE','state':'OPEN','detail':str(error)})
            else:
                for child in value.values(): visit(child)
        elif isinstance(value, list):
            for child in value: visit(child)
    visit(intake['values'])
    return operation, intake['values'], missing, sources, False


def tick(policy, executor=None):
    if policy.get('worker') != 'CodingController' or policy.get('LLM') is not False:
        raise ValueError('NON_LLM_STANDING_WORKER_REQUIRED')
    journal = Path(policy['journal_root']).resolve(); journal.mkdir(parents=True, exist_ok=True)
    with owner(journal / 'standing-pressure.owner'):
        result = step(policy, executor or native_run)
        save(journal / 'MONITOR.json', result)
        return result


def step(policy, execute):
    body, issue = issue_body(policy)
    if issue.get('state', 'open') != 'open':
        return {'schema':'pie-standing-pressure-return-v0.1','status':'WITHHELD','issue':issue,
                'root':{'state':'WITHHELD','reason':'ISSUE_CLOSED'},'actual_new_operations':0,'model_tokens':0}
    packet, packet_ref = packet_from_body(body, policy['checkout'])
    journal = Path(policy['journal_root']).resolve()
    work = journal / packet_ref['sha256']; work.mkdir(parents=True, exist_ok=True)
    snapshot = work / 'PRESSURE.json'
    if not snapshot.exists(): snapshot.write_bytes(canonical(packet))
    body_snapshot = work / ('ISSUE-' + hashlib.sha256(body.encode()).hexdigest() + '.md')
    if not body_snapshot.exists(): body_snapshot.write_text(body, encoding='utf-8')
    state_path = work / 'STATE.json'
    state = read(state_path) if state_path.exists() else {'packet': packet_ref, 'pile': None, 'cases': {}, 'returns': []}
    root = {'id': packet['id'], 'state': 'OPEN', 'unknown': packet['native_intake']['specification']['unknown']}
    base = {'schema': 'pie-standing-pressure-return-v0.1', 'root': root, 'issue': issue,
            'packet': packet_ref, 'packet_snapshot':file_ref(snapshot), 'issue_snapshot':file_ref(body_snapshot),
            'worker': 'CodingController', 'model_tokens': 0}
    if state['pile'] is None:
        values = pile_values(packet, policy, work)
        actual = execute(policy, 'ConstructPile', values, work / 'pile')
        if actual['output'].get('pile_constructed') is not True:
            raise ValueError('OPEN_UNKNOWN_INTAKE_NOT_CONSTRUCTED')
        save(work / 'PILE_RETURN.json', actual); state['pile'] = file_ref(work / 'PILE_RETURN.json')
        state['returns'].append(state['pile']); save(state_path, state)
        return dict(base, status='PROGRESSED', action='ConstructPile', actual=actual,
                    next_requirement={'relation': 'BIND_AVAILABLE_PROJECTIONS', 'alias': packet['evidence_alias'], 'state': 'OPEN'})
    catalog_path = Path(policy['sources'][packet['evidence_alias']]['path']).resolve(strict=True)
    catalog = read(catalog_path)
    base['catalog_source'] = file_ref(catalog_path)
    catalog_snapshot = work / ('CATALOG-' + file_ref(catalog_path)['sha256'] + '.json')
    if not catalog_snapshot.exists(): catalog_snapshot.write_bytes(catalog_path.read_bytes())
    base['catalog_snapshot'] = file_ref(catalog_snapshot)
    if catalog.get('schema') != 'pie-projection-catalog-v0.1' or not isinstance(catalog.get('cases'), list):
        raise ValueError('TYPED_PROJECTION_CATALOG_REQUIRED')
    if len(catalog['cases']) > 128: raise ValueError('BOUNDED_PROJECTION_CATALOG_REQUIRED')
    pending = []
    inquiries = [item['inquiry_id'] for item in catalog['cases']]
    if len(set(inquiries)) != len(inquiries): raise ValueError('UNIQUE_INQUIRY_OWNERSHIP_REQUIRED')
    ids = set(inquiries)
    for item in catalog['cases']:
        inquiry = item['inquiry_id']
        try:
            case = bound(item['case_source'], policy['evidence_roots'])
            operation, values, missing, sources, projection = native_case(case, policy)
        except (OSError, ValueError, KeyError) as error:
            pending.append({'inquiry_id': inquiry, 'relation': 'BIND_PROJECTION_CASE', 'state': 'OPEN', 'detail': str(error)}); continue
        if missing:
            pending.extend(dict(need, inquiry_id=inquiry) for need in missing); continue
        previous = state['cases'].get(inquiry)
        continuity = None
        if projection:
            try:
                continuity = observation_history.accumulate(case, inquiry, previous, work,
                                                            policy['evidence_roots'], bound)
            except (OSError, ValueError, KeyError) as error:
                pending.append({'inquiry_id': inquiry, 'relation': 'BIND_RETAINED_OBSERVATIONS',
                                'state': 'OPEN', 'detail': str(error)}); continue
        mechanism = [file_ref(path) for path in [__file__, observation_history.__file__,
                                                *policy.get('mechanism_paths', [])]]
        identity_data = {'case': item['case_source'], 'dependencies': sources,
                         'mechanism': mechanism, 'runtime': policy.get('runtime'),
                         'operation_sources': policy.get('operation_sources', {}).get(operation, [])}
        if continuity: identity_data['continuity'] = continuity
        identity = digest(identity_data)
        if previous and previous['identity'] == identity and previous.get('interpretation') == 2:
            pending.extend(previous['requirements']); continue
        if projection:
            values = {'arguments': {'payload': {'case_source': continuity['case_source']}, 'source_root': policy['source_root']}}
        actual = execute(policy, operation, values, work / ('case-' + identity))
        # Invocation succeeded and domain recovery succeeded are different readouts.
        output = projection_output(actual) if projection else actual['output']
        if not projection and output.get('invocation_returned') is True:
            output = output['output']
        requirements = list(continuity['requirements']) if continuity else []
        if output.get('status') == 'NEEDS_BINDINGS':
            requirements.append({'relation': output.get('required_relation', 'BIND_RECOVERY_INPUT'), 'state': 'OPEN'})
        elif output.get('probes'):
            requirements.append({'relation': 'OBSERVE_SEPARATING_PROBE', 'state': 'OPEN',
                                 'probes': output['probes'], 'owner': inquiry})
        elif output.get('status') == 'INCONSISTENT_FIBRE':
            requirements.append({'relation': 'INVESTIGATE_CONFLICTING_SOURCES', 'state': 'OPEN', 'owner': inquiry})
        construction = output.get('construction')
        produced = None
        construction_admitted = (isinstance(construction, dict) and isinstance(construction.get('source'), str)
                                 and output.get('admitted') is True and not requirements
                                 and (not projection or output.get('status') == 'PROJECTION_CLASS_CONSTRUCTED'))
        if isinstance(construction, dict) and isinstance(construction.get('source'), str) and construction_admitted:
            program = work / ('RECOVERED-' + identity + '.py')
            data = construction['source'].encode()
            compile(data, str(program), 'exec')
            if program.exists() and program.read_bytes() != data: raise ValueError('CONSTRUCTION_BYTES_CHANGED')
            if not program.exists(): program.write_bytes(data)
            produced = file_ref(program)
        result_path = work / ('RETURN-' + identity + '-' + digest(actual) + '.json'); save(result_path, actual)
        record = {'identity': identity, 'input': item, 'return': file_ref(result_path), 'requirements': requirements,
                  'domain_status': output.get('status'), 'produced_artifact': produced, 'interpretation': 2,
                  'observation_history': continuity['history_source'] if continuity else None,
                  'effective_case': continuity['case_source'] if continuity else item['case_source'],
                  'continuation_admitted': construction_admitted,
                  'previous_return': previous['return'] if previous else None}
        state['cases'][inquiry] = record; state['returns'].append(record['return']); save(state_path, state)
        return dict(base, status='PROGRESSED', action=operation, inquiry_id=inquiry,
                    domain_status=output.get('status'), actual=actual, requirements=requirements,
                    continuity=continuity, continuation_admitted=construction_admitted,
                    supporting_requirements=pending, produced_artifact=produced, parent_return=record['previous_return'])
    for inquiry, previous in state['cases'].items():
        if inquiry not in ids:
            pending.extend(previous['requirements'])
            pending.append({'inquiry_id': inquiry, 'relation': 'RESUME_RETAINED_INQUIRY', 'state': 'OPEN',
                            'previous_return': previous['return']})
    save(state_path, state)
    return dict(base, status='WAITING_FOR_EVIDENCE', requirements=pending,
                completed_case_count=len(state['cases']), actual_new_operations=0,
                next_requirement={'relation': 'ENCOUNTER_FURTHER_PROJECTION_OR_INTERACTION', 'state': 'OPEN'})

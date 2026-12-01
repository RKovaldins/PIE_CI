"""Human-assisted plan documents, not autonomous planning or build authority.

The coordinating LLM fills the packet. This module validates reference closure,
preserves attribution, renders one reviewable document and reloads its context.
Byte validity does not certify meaning, scientific truth, or human consent.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

SCHEMA = 'pie-assisted-plan-v0.1'
KINDS = {'user_intent', 'interpretation', 'source_claim', 'execution_evidence', 'assumption'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')


def local_path(root, relative):
    """One portable declared-root coordinate; resolve links before containment."""
    if not isinstance(relative, str) or not relative or '\\' in relative:
        raise ValueError('use a nonempty root-relative POSIX path')
    portable = PurePosixPath(relative)
    if portable.is_absolute() or PureWindowsPath(relative).drive or '..' in portable.parts:
        raise ValueError('absolute/traversal path is not portable')
    path = (Path(root).resolve() / relative).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError('path escapes declared root')
    return path


def pointer(value, selected):
    if selected == '':
        return value
    if not isinstance(selected, str) or not selected.startswith('/'):
        raise ValueError('JSON pointer must start with /')
    for raw in selected[1:].split('/'):
        if any(raw[i:i+2] not in ('~0', '~1') for i, ch in enumerate(raw) if ch == '~'):
            raise ValueError('invalid JSON pointer escape')
        key = raw.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not key.isdigit() or str(int(key)) != key:
                raise ValueError('invalid array pointer')
            value = value[int(key)]
        else:
            value = value[key]
    return value


def check_source(root, binding):
    path = local_path(root, binding['path'])
    data = path.read_bytes()
    if digest(data) != binding['sha256']:
        raise ValueError('stale source: ' + binding['path'])
    if 'pointer' in binding or 'resident_id' in binding:
        obj = pointer(json.loads(data), binding.get('pointer', ''))
        if 'resident_id' in binding:
            if not isinstance(obj, dict) or binding['resident_id'] not in {
                    row['id'] for row in obj.get('residents', [])}:
                raise ValueError('unresolved resident anchor: ' + binding['resident_id'])
    return data


def rows_by_id(rows):
    result = {}
    for row in rows:
        identity = row['id']
        if not isinstance(identity, str) or not identity or identity in result:
            raise ValueError('missing/duplicate identity')
        result[identity] = row
    return result


def recover_planning_inputs(payload, *, root, runtime_python=None):
    """Reuse native lineage recovery; don't interpret arbitrary prose here.

    The coordinator supplies attributed interpretation and candidate operation
    selection. Actual resident obligations and declared ordered interfaces shape
    the draft. This records candidate correspondences, never their entailment.
    """
    from .workflow_runtime import recover_workflow_lineage
    request = copy.deepcopy(payload)
    if any(key in request for key in ('steps', 'constraints', 'derivation')):
        raise ValueError('source-derived authoring does not accept handwritten steps/constraints')
    pile_ref = request['pile_source']
    pile = pointer(json.loads(check_source(root, pile_ref)), pile_ref.get('pointer', ''))
    for key in ('title', 'intent', 'summary'):
        if not isinstance(request.get(key), str) or not request[key].strip():
            raise ValueError('missing ' + key)
    quotes = rows_by_id(request.get('user_inputs', []))
    if not quotes or any(not row.get('text') for row in quotes.values()):
        raise ValueError('retain nonempty attributed user input')
    if any(not identity.startswith('U_') for identity in quotes):
        raise ValueError('source-derived user input IDs must start with U_')
    lineage = recover_workflow_lineage(request, root=root, runtime_python=runtime_python)
    return {'port': 'PlanningInputs', 'planning_inputs_recovered': True,
            'request': request, 'pile': pile, 'recovery': lineage}


def _planning_comparison(inputs, contracts, root):
    """Bind an already encoded pile face to the actual recovered compositions.

    No predicates are inferred from quotes, coverage labels or document prose.
    The existing forcing checker owns applicability/equal-force discrimination.
    """
    from . import forcing_map
    binding = inputs['pile'].get('planning_comparison')
    common = {'comparison_order': 0, 'execution_authorized': False,
              'execution_certified': False,
              'semantic_scope': 'SOURCE_ENCODED_FACE_NOT_PROSE_ENTAILMENT',
              'plan_coordinate_J_H': 'OPEN_NOT_CARRIER_ROLE_INVOLUTION'}
    if binding is None:
        return dict(common, status='NEEDS_BINDINGS', operational_role='construction_obligation',
                    required_relation='BIND_PILE_PLAN_TYPED_COMMON_FACE',
                    endpoints={'authority': copy.deepcopy(inputs['request']['pile_source']),
                               'operation_ids': [c['identity'] for c in contracts],
                               'checker': 'forcing_map.recover',
                               'constructor': 'ProposeConstruction'},
                    work_item={'identity': 'planning-face::' + digest(json.dumps(inputs['request'], sort_keys=True).encode())[:24],
                               'operation': 'AuthorPlan', 'state': 'PENDING_SOURCE_ENCODED_FACE',
                               'input_relation': 'pile.planning_comparison',
                               'return_binding': 'context.engine_work -> bind_work_return',
                               'generation_is_execution': False},
                    continuation={'tool': 'pie_prepare_request', 'arguments': {
                        'question': 'AuthorPlan', 'scope': 'planning_face_reentry',
                        'context': {'intake': {'schema_id': 'pie.intake.assisted_plan',
                                              'values': copy.deepcopy(inputs['request'])}}},
                        'requires': 'Bind a current source-encoded planning_comparison face to the pile; update pile_source to that successor. No predicates inferred from prose.'},
                    residue=['pile has no source-bound planning_comparison face'],
                    form={'pile_field': 'planning_comparison',
                          'binding': {'required': ['path', 'sha256'], 'optional': ['pointer']},
                          'source_schema': 'pie-plan-comparison-face-v0.1',
                          'required': ['request', 'candidate_bindings', 'resident_ids OR hyperedge_ids'],
                          'candidate_binding': {'operation_id': list(c['identity'] for c in contracts),
                                                'source': {'required': ['path', 'sha256'], 'optional': ['pointer']}},
                          'request_role': 'existing source-encoded forcing request; do not invent predicates from prose'})
    face = pointer(json.loads(check_source(root, binding)), binding.get('pointer', ''))
    if not isinstance(face, dict) or face.get('schema') != 'pie-plan-comparison-face-v0.1':
        raise ValueError('unsupported planning comparison face')
    residents = {r['id'] for r in inputs['pile']['residents']}
    edges = {e['id'] for e in inputs['pile'].get('hyperedges', [])}
    if (not (face.get('resident_ids') or face.get('hyperedge_ids'))
            or not set(face.get('resident_ids', [])) <= residents
            or not set(face.get('hyperedge_ids', [])) <= edges):
        raise ValueError('comparison face must locate existing pile residents/hyperedges')
    declared = {c['identity']: c for c in contracts}
    candidates, sources, assignments = [], [copy.deepcopy(binding)], []
    bindings = face.get('candidate_bindings')
    if not isinstance(bindings, list) or not 1 <= len(bindings) <= 64:
        raise ValueError('comparison face needs 1-64 source-bound candidates')
    for row in bindings:
        operation = row['operation_id']
        if operation not in declared:
            raise ValueError('comparison candidate is not a selected operation')
        source = row['source']
        candidate = pointer(json.loads(check_source(root, source)), source.get('pointer', ''))
        contract = declared[operation]
        steps = candidate.get('mechanism', {}).get('steps', [])
        components = contract['components']
        if not steps or len(steps) != len(components):
            raise ValueError('comparison candidate differs from recovered composition')
        for step, component, implementation in zip(steps, components, contract['implementations']):
            if any(step.get(k) != component.get(k) for k in
                   ('symbol', 'input_port', 'output_port', 'precondition', 'transition', 'consequence')):
                raise ValueError('comparison candidate differs from recovered composition')
            actual = step.get('implementation', {})
            if (actual.get('sha256') != implementation.get('sha256')
                    or (Path(root) / actual.get('path', '')).resolve()
                    != (Path(root) / implementation['path']).resolve()):
                raise ValueError('comparison candidate implementation is not the recovered source')
        interfaces = candidate['mechanism'].get('interfaces', [])
        if len(interfaces) != len(contract['interfaces']):
            raise ValueError('comparison candidate interface shape changed')
        for actual, expected in zip(interfaces, contract['interfaces']):
            if (any(actual.get(k) != expected.get(k) for k in ('input_port', 'output_port'))
                    or actual.get('relation') != expected.get('compatibility', expected.get('relation'))):
                raise ValueError('comparison candidate interface differs from recovered declaration')
        candidates.append(candidate)
        sources.append(copy.deepcopy(source))
        assignments.append({'operation_id': operation, 'candidate_identity': candidate['identity']})
    identities = [c['identity'] for c in candidates]
    if len(set(identities)) != len(identities):
        raise ValueError('duplicate planning comparison candidate identity')
    request = face.get('request')
    if not isinstance(request, dict):
        raise ValueError('comparison face needs an encoded forcing request')
    if 'alternative_ids' in request and set(request['alternative_ids']) != set(identities):
        raise ValueError('comparison alternative fiber differs from bound candidate set')
    # Keep the checker's exact debt, OR classes, source witnesses and SMT readout.
    checked = forcing_map.recover(request, candidates, source_root=Path(root))
    unmatched = sorted(set(declared) - {a['operation_id'] for a in assignments})
    return dict(common, status='COMPARED', verdict=checked['verdict'],
                resident_ids=face.get('resident_ids', []), hyperedge_ids=face.get('hyperedge_ids', []),
                operation_bindings=assignments, uncompared_operations=unmatched,
                delta=copy.deepcopy(checked.get('excluded', [])),
                residue=[*checked.get('residue', []), *['uncompared_operation::' + x for x in unmatched]],
                forcing=checked, source_bindings=sources,
                checker={'symbol': 'forcing_map.recover',
                         'sha256': digest(Path(forcing_map.__file__).read_bytes())},
                interpretation_authority='PILE_RECORDED_FACE_ASSOCIATION_NOT_SEMANTIC_PROOF')


def _derive_packet(inputs, root):
    request, pile, recovery = inputs['request'], inputs['pile'], inputs['recovery']
    sources = [{'id': 'S_pile', **request['pile_source']}]
    constraints, resident_constraints, edge_constraints = [], {}, {}
    for index, resident in enumerate(pile['residents']):
        ids = []
        source_id = 'S_R_' + str(index)
        sources.append({'id': source_id, **request['pile_source'],
                        'pointer': request['pile_source'].get('pointer', '') + '/residents/' + str(index)})
        for position, obligation in enumerate(resident.get('obligations') or [resident.get('relation') or resident['id']]):
            identity = 'C_R_' + str(index) + '_' + str(position)
            constraints.append({'id': identity, 'kind': 'source_claim', 'text': str(obligation), 'basis': [source_id]})
            ids.append(identity)
        resident_constraints[resident['id']] = ids
    for index, edge in enumerate(pile.get('hyperedges') or []):
        ids = []
        for position, obligation in enumerate(edge['joint_obligations']):
            identity = 'C_E_' + str(index) + '_' + str(position)
            constraints.append({'id': identity, 'kind': 'source_claim', 'text': str(obligation), 'basis': ['S_pile']})
            ids.append(identity)
        edge_constraints[edge['id']] = ids
    for index, quote in enumerate(request['user_inputs']):
        constraints.append({'id': 'C_U_' + str(index), 'kind': 'user_intent',
                            'text': quote['text'], 'basis': [quote['id']]})
    contracts = [json.loads(row) for row in recovery['lineage']['contracts']]
    coverage = {row['identity']: set() for row in contracts}
    for link in request.get('coverage') or []:
        operation = link['operation_id']
        if operation not in coverage:
            raise ValueError('coverage refers to an unselected operation')
        for identity in link.get('resident_ids') or []:
            if identity not in resident_constraints:
                raise ValueError('coverage refers to an unknown resident')
            coverage[operation].update(resident_constraints[identity])
        for identity in link.get('hyperedge_ids') or []:
            if identity not in edge_constraints:
                raise ValueError('coverage refers to an unknown hyperedge')
            coverage[operation].update(edge_constraints[identity])
    steps, candidates = [], []
    for index, contract in enumerate(contracts):
        group = []
        implementations = contract['implementations']
        components, interfaces = contract['components'], contract['interfaces']
        if len(interfaces) != len(components) - 1 or len(implementations) != len(components):
            raise ValueError('recovered composition shape changed')
        for position, component in enumerate(components):
            if position:
                edge = interfaces[position - 1]
                if edge['output_port'] != components[position - 1]['output_port'] or edge['input_port'] != component['input_port']:
                    raise ValueError('recovered composition interface changed')
            identity = 'P_' + str(index) + '_' + str(position)
            steps.append({'id': identity, 'title': component['description'],
                'constraints': sorted(coverage[contract['identity']]),
                'inputs': [component['input_port']],
                'executor': {'operation_id': contract['identity'], 'symbol': component['symbol'],
                             'source': implementations[position]},
                'output': component['output_port'],
                'check': {'declared_precondition': component['precondition'],
                          'declared_transition': component['transition'],
                          'declared_consequence': component['consequence']},
                'stop': 'Draft only. No candidate executor has been run or authorized by this document.',
                'depends_on': group[-1:] if group else [], 'candidate_operation_id': contract['identity']})
            group.append(identity)
        candidates.append({'operation_id': contract['identity'], 'step_ids': group,
                           'interfaces': copy.deepcopy(interfaces),
                           'state': 'DECLARATION_RECOVERED_APPLICABILITY_OPEN'})
    comparison = _planning_comparison(inputs, contracts, root)
    for index, source in enumerate(comparison.get('source_bindings', [])):
        sources.append({'id': 'S_compare_' + str(index), **source})
    packet = {'schema': SCHEMA, 'title': request['title'], 'intent': request['intent'],
        'summary': request['summary'], 'user_inputs': request['user_inputs'], 'sources': sources,
        'constraints': constraints, 'steps': steps, 'decisions': copy.deepcopy(request.get('decisions') or []),
        'open_questions': [*(request.get('open_questions') or []),
            'Candidate selection and coverage are coordinator interpretations, not semantic entailment.',
            'Different operation candidates are not an approved cross-operation sequence.',
            'Current applicability, missing runtime arguments and semantic adequacy remain open.'],
        'candidate_fiber': candidates, 'comparison': comparison,
        'derivation': {'schema': 'pie-assisted-source-derivation-v0.1', 'request': request,
                       'recovery': recovery, 'scope': 'RECORDED_COMPOSITION_AND_DECLARED_COVERAGE_NOT_ENTAILMENT'}}
    return packet


def derive_planning_draft(payload, *, root, runtime_python=None):
    """Second typed component: produce a draft, not enact its candidate work."""
    if payload.get('port') != 'PlanningInputs' or payload.get('planning_inputs_recovered') is not True:
        raise ValueError('draft needs the actual recovered PlanningInputs port')
    current = recover_planning_inputs(payload['request'], root=root, runtime_python=runtime_python)
    if current != payload:
        raise ValueError('planning inputs changed between recovery and drafting')
    packet = _derive_packet(current, root)
    check = validate(packet, root)
    return {'port': 'AssistedPlanDraft', 'plan_drafted': True, 'packet': packet,
            'check': check, 'execution_authorized': False,
            'certificate_scope': 'SOURCE_SHAPED_REVIEWABLE_DRAFT_NOT_APPLICABILITY_OR_BUILD_CERTIFICATION'}


def validate(packet, root):
    """Check declared bindings/coverage, never claim semantic completeness."""
    if packet.get('schema') != SCHEMA:
        raise ValueError('unsupported assisted-plan schema')
    if packet.get('derivation'):
        derivation = packet['derivation']
        if derivation.get('schema') != 'pie-assisted-source-derivation-v0.1':
            raise ValueError('unsupported source-derived plan')
        current = recover_planning_inputs(derivation['request'], root=root)
        if current['recovery'] != derivation['recovery']:
            raise ValueError('recovered planning sources changed')
        if _derive_packet(current, root) != packet:
            raise ValueError('derived draft differs from its source composition')
    for field in ('title', 'intent', 'summary'):
        if not isinstance(packet.get(field), str) or not packet[field].strip():
            raise ValueError('missing ' + field)
    sources = rows_by_id(packet.get('sources', []))
    quotes = rows_by_id(packet.get('user_inputs', []))
    if not quotes or any(not q.get('text') for q in quotes.values()):
        raise ValueError('retain nonempty attributed user input')
    if set(sources) & set(quotes):
        raise ValueError('ambiguous source/user identity')
    for source in sources.values():
        check_source(root, source)
    if packet.get('parent'):
        check_source(root, packet['parent'])
    constraints = rows_by_id(packet.get('constraints', []))
    if not constraints:
        raise ValueError('declare constraints or open interpretation')
    basis_ids = set(sources) | set(quotes)
    for item in constraints.values():
        if item.get('kind') not in KINDS or not item.get('text'):
            raise ValueError('constraint needs text and attributed kind')
        basis = item.get('basis', [])
        if not basis or not set(basis) <= basis_ids:
            raise ValueError('unbound constraint basis')
        if item['kind'] == 'user_intent' and not set(basis) & set(quotes):
            raise ValueError('user intent needs an actual recorded user input')
        if item['kind'] in {'source_claim', 'execution_evidence'} and not set(basis) & set(sources):
            raise ValueError('source/evidence claim requires a bound source')
    steps = rows_by_id(packet.get('steps', []))
    covered = set()
    completed = set()
    for step in steps.values():
        required = step.get('constraints', [])
        if (not required and not packet.get('derivation')) or not set(required) <= set(constraints):
            raise ValueError('step does not bind declared constraints')
        if not set(step.get('depends_on', [])) <= completed:
            raise ValueError('step order has an unresolved dependency or cycle')
        for field in ('title', 'inputs', 'executor', 'output', 'check', 'stop'):
            if not step.get(field):
                raise ValueError('step missing interface field: ' + field)
        covered.update(required)
        completed.add(step['id'])
    decisions = rows_by_id(packet.get('decisions', []))
    open_decisions = []
    for decision in decisions.values():
        options = decision.get('options', [])
        if not decision.get('question') or len(options) < 2 or len(set(options)) != len(options):
            raise ValueError('decision needs a question and distinct alternatives')
        selected = decision.get('selected')
        if selected is None:
            open_decisions.append(decision['id'])
        elif selected not in options or decision.get('selection_basis') not in quotes:
            raise ValueError('chosen goal needs an attributed user decision')
    return {'scope': 'REFERENCE_CLOSURE_AND_DECLARED_COVERAGE_NOT_SEMANTIC_PROOF',
            'uncovered_constraints': sorted(set(constraints) - covered),
            'open_decisions': open_decisions, 'source_count': len(sources),
            'execution_authorized': False, 'human_acceptance': 'NOT_RECORDED'}


def render(packet, check):
    lines = ['# ' + packet['title'], '', packet['intent'], '', '## In plain language', '',
             packet['summary'], '', 'Status: draft interpretation; not execution authority.', '',
             '## What the human actually supplied', '']
    for row in packet['user_inputs']:
        lines.extend([f"- [{row['id']}] {row['text']}", ''])
    lines.extend(['## Constraints and interpretation', ''])
    for row in packet['constraints']:
        lines.extend([f"- [{row['id']}; {row['kind']}; basis: {', '.join(row['basis'])}] {row['text']}", ''])
    lines.extend(['## Proposed work and observable returns', ''])
    if packet.get('candidate_fiber'):
        lines.extend(['Each operation below is a separate candidate composition, not an approved combined sequence.',
                      'Coverage is recorded interpretation; missing coverage remains open.', ''])
    for row in packet.get('steps', []):
        lines.extend([f"### {row['id']}: {row['title']}", '',
            *([f"Candidate: {row['candidate_operation_id']}", ''] if row.get('candidate_operation_id') else []),
            f"Constraints: {', '.join(row['constraints'])}. Inputs: {row['inputs']}", '',
            f"Executor: {row['executor']}. Output: {row['output']}", '',
            f"Check: {row['check']}. Stop: {row['stop']}", ''])
    if packet.get('comparison'):
        comparison = packet['comparison']
        lines.extend(['## Comparison against the encoded demand face', '',
            'Status: ' + comparison['status'] + '. ' + comparison.get('verdict', comparison.get('required_relation', '')), '',
            'Scope: source-encoded face only; no prose entailment or execution authority.', '',
            'Survivors: ' + ', '.join(comparison.get('forcing', {}).get('survivors', [])), '',
            'Located exclusions: ' + json.dumps(comparison.get('delta', []), ensure_ascii=False), '',
            'Carried residue: ' + json.dumps(comparison.get('residue', []), ensure_ascii=False), ''])
    lines.extend(['## Choices that remain yours', ''])
    for row in packet.get('decisions', []):
        lines.extend([f"- [{row['id']}] {row['question']} Options: {' / '.join(row['options'])}. "
                      f"Selected: {row.get('selected') or 'OPEN'}", ''])
    lines.extend(['## Sources and exact anchors', ''])
    for row in packet.get('sources', []):
        anchor = row.get('pointer', '') + (' resident=' + row['resident_id'] if 'resident_id' in row else '')
        lines.extend([f"- [{row['id']}; {row.get('role', 'reference')}] `{row['path']}` "
                      f"SHA-256 `{row['sha256']}` {anchor}", ''])
    lines.extend(['## Still open', '', *('- ' + str(row) for row in packet.get('open_questions', [])), '',
        'Uncovered constraints: ' + ', '.join(check['uncovered_constraints']), '',
        'Reference validity is not source entailment; planned checks are not run results.', ''])
    return '\n'.join(lines)


def save_plan(packet, *, root, output):
    packet = copy.deepcopy(packet)
    check = validate(packet, root)
    destination = local_path(root, output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.mkdir(exist_ok=False)
    products = {'context.json': encode(packet), 'PLAN.md': render(packet, check).encode('utf-8')}
    for name, data in products.items():
        with (destination / name).open('xb') as handle:
            handle.write(data)
    receipt = {'schema': 'pie-assisted-plan-receipt-v0.1', 'root_identity': 'DECLARED_WORKSPACE',
        'products': [{'path': name, 'sha256': digest(data)} for name, data in products.items()],
        'check': check, 'summary_sha256': digest(packet['summary'].encode()),
        'execution_authorized': False, 'semantic_adequacy': 'HUMAN_AND_DOMAIN_REVIEW_OPEN'}
    (destination / 'RECEIPT.json').write_bytes(encode(receipt))
    return {'output': output, 'receipt_sha256': digest(encode(receipt)), **check}


def materialize_authored_plan(payload, *, root, runtime_python=None):
    """Carry one bound draft into this runtime's existing immutable save/reload.

    Source binding and draft validation are checked, not a claim that a port
    label proves an authoring executor ran. The caller carries its actual native
    authoring witness separately; saving grants no build or acceptance authority.
    """
    from .workflow_runtime import _bound_object
    source = payload['draft_source']
    draft = _bound_object(source, root)
    if (not isinstance(draft, dict) or draft.get('port') != 'AssistedPlanDraft'
            or draft.get('plan_drafted') is not True or not isinstance(draft.get('packet'), dict)):
        raise ValueError('SavePlan requires the actual AssistedPlanDraft output, not an arbitrary packet or label')
    saved = save_plan(draft['packet'], root=root, output=payload['output'])
    recovered = load_context(root=root, document=payload['output'])
    if recovered['status'] != 'CONTEXT_READY':
        raise ValueError('Saved plan requires source/composition review; retain the saved immutable artifacts')
    folder = local_path(root, payload['output'])
    products = [{'path': payload['output'] + '/' + name, 'sha256': digest((folder / name).read_bytes())}
                for name in ('context.json', 'PLAN.md', 'RECEIPT.json')]
    return {'port': 'SavedAssistedPlan', 'plan_saved': True, 'output': payload['output'],
            'draft_source': source, 'receipt': saved,
            'products': products, 'produced_artifacts': products,
            'context_recovered': True, 'execution_authorized': False,
            'human_acceptance': recovered['human_acceptance'],
            'certificate_scope': 'SOURCE_VALIDATED_IMMUTABLE_PLAN_MATERIALIZATION_NOT_AUTHORING_EXECUTION_OR_ACCEPTANCE_PROOF'}


def load_context(*, root, document, review_source=None):
    folder = local_path(root, document)
    receipt = json.loads((folder / 'RECEIPT.json').read_bytes())
    expected = {'context.json', 'PLAN.md'}
    if {row['path'] for row in receipt['products']} != expected or len(receipt['products']) != 2:
        raise ValueError('unexpected document product set')
    for row in receipt['products']:
        check_source(folder, row)
    packet = json.loads((folder / 'context.json').read_bytes())
    drift = []
    for binding in packet.get('sources', []) + ([packet['parent']] if packet.get('parent') else []):
        try:
            check_source(root, binding)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            drift.append({'source': binding, 'relation': 'REVIEW_CHANGED_BINDING', 'detail': str(error)})
    if packet.get('derivation') and not drift:
        try:
            validate(packet, root)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            drift.append({'relation': 'REVIEW_CHANGED_COMPOSITION', 'detail': str(error)})
    if not drift:
        validate(packet, root)
    acceptance = 'NOT_RECORDED'
    if review_source:
        review = json.loads(check_source(root, review_source))
        if review.get('schema') != 'pie-assisted-plan-review-v0.1' or review.get('document') != document:
            raise ValueError('review belongs to another document')
        if review.get('mode') not in {'summary', 'full_document'}:
            raise ValueError('invalid reviewed surface')
        presented = packet['summary'].encode() if review['mode'] == 'summary' else (folder / 'PLAN.md').read_bytes()
        if review['context_sha256'] != digest((folder / 'context.json').read_bytes()) or review['presented_sha256'] != digest(presented):
            raise ValueError('review does not bind this context/presentation')
        check_source(root, review['statement_source'])
        acceptance = 'REVIEW_REQUIRED' if drift else 'REPORTED_HUMAN_ACCEPTANCE'
    return {'status': 'REVIEW_REQUIRED' if drift else 'CONTEXT_READY', 'packet': packet,
            'drift': drift, 'execution_authorized': False, 'human_acceptance': acceptance}


def record_review(*, root, document, mode, statement_source, output):
    loaded = load_context(root=root, document=document)
    if loaded['drift']:
        raise ValueError('review cannot accept stale source bindings')
    if mode not in {'summary', 'full_document'}:
        raise ValueError('review mode must name what the user was presented')
    statement = check_source(root, statement_source)
    if not statement.strip():
        raise ValueError('review needs a recorded statement, not silence')
    folder = local_path(root, document)
    packet_bytes = (folder / 'context.json').read_bytes()
    presented = loaded['packet']['summary'].encode() if mode == 'summary' else (folder / 'PLAN.md').read_bytes()
    review = {'schema': 'pie-assisted-plan-review-v0.1', 'document': document, 'mode': mode,
        'context_sha256': digest(packet_bytes), 'presented_sha256': digest(presented),
        'statement_source': statement_source, 'execution_authorized': False,
        'authority': 'CALLER_ATTESTED_HUMAN_ACCEPTANCE_NOT_AUTHENTICATED_IDENTITY_OR_EXECUTION_PERMISSION'}
    path = local_path(root, output)
    with path.open('xb') as handle:
        handle.write(encode(review))
    return review

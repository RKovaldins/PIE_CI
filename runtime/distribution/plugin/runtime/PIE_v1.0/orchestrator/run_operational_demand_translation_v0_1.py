from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / 'runs' / 'orchestrator_operational_demand_translation_v0_1'
RISK_RULES = PIE_ROOT / 'RISK ANALYSIS' / 'forms' / 'generic_risk_instance_form_rules_v0_1.json'
GENERIC_FORM = PIE_ROOT / 'RISK ANALYSIS' / 'forms' / 'GENERIC_RISK_INSTANCE_INPUT_FORM_v0_1.md'
FAILURE_TOOL = PIE_ROOT / 'tools' / 'run_failure_reintegrate_v0_1.py'
LIVE_EXTERNAL_AUTHORITY_SEAT = PIE_ROOT / 'runs' / 'aperture_interface_core_promotion_v0_1' / 'external_authority_seat_v0_1.json'

DEMO_TEXT = (
    'Keep the shared carrier stable while a translated witness crosses partitions. '
    'If sparse intake or alias pressure distorts the route, the board must preserve recoverability '
    'instead of collapsing the signal. Monitor the route continuously, compare clean and carried cases, '
    'and escalate when the same debt pattern repeats across branches.'
)

ROLE_CUES: dict[str, tuple[str, ...]] = {
    'invariant': (
        'must', 'should', 'need to', 'keep', 'maintain', 'preserve', 'protect',
        'ensure', 'avoid', 'stable', 'remain',
    ),
    'pressure': (
        'if', 'when', 'risk', 'threat', 'pressure', 'distort', 'breach', 'fail',
        'route', 'cross', 'trigger', 'leak',
    ),
    'control': (
        'control', 'mitigate', 'prevent', 'patch', 'guard', 'repair', 'resync', 'restore', 'compare',
    ),
    'evidence': (
        'observe', 'witness', 'trace', 'record', 'measure', 'metric', 'telemetry', 'signal', 'evidence', 'readout',
    ),
    'likelihood': (
        'likely', 'probability', 'chance', 'rate', 'uncertainty', 'forecast',
    ),
    'consequence': (
        'impact', 'damage', 'loss', 'collapse', 'outage', 'harm', 'consequence',
        'compare', 'comparison', 'compared', 'versus', 'better than', 'worse than',
        'greater than', 'less than', 'improve', 'improves', 'improved', 'outperform',
        'threshold',
    ),
    'decision': (
        'approve', 'accept', 'reject', 'escalate', 'defer', 'authorize', 'review',
    ),
    'monitoring': (
        'monitor', 'update', 'reanalysis', 'cadence', 'trigger', 'expiry', 'continuous', 'repeats',
    ),
    'common_cause': (
        'shared', 'common', 'same', 'coupled', 'dependency', 'across branches', 'across partitions',
    ),
    'authority': (
        'authority', 'owner', 'governing', 'approve', 'responsible',
    ),
}

STAGE_ORDER = [
    'EXACT_RISK_DERIVATION',
    'CURRENT_STATE_OBSERVATION',
    'LIKELIHOOD_CALIBRATION',
    'CONTROL_EFFECTIVENESS',
    'CONSEQUENCE_AND_PRIORITY',
    'DECISION_AUTHORIZATION',
    'MONITORING_AND_UPDATE',
]

STAGE_BY_ROLE = {
    'invariant': 'EXACT_RISK_DERIVATION',
    'pressure': 'EXACT_RISK_DERIVATION',
    'authority': 'EXACT_RISK_DERIVATION',
    'evidence': 'CURRENT_STATE_OBSERVATION',
    'likelihood': 'LIKELIHOOD_CALIBRATION',
    'control': 'CONTROL_EFFECTIVENESS',
    'consequence': 'CONSEQUENCE_AND_PRIORITY',
    'decision': 'DECISION_AUTHORIZATION',
    'monitoring': 'MONITORING_AND_UPDATE',
    'common_cause': 'CONTROL_EFFECTIVENESS',
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Cannot load module from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


FAILURE = load_module(FAILURE_TOOL, 'pie_failure_reintegrate_body_v0_1')


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def digest_text(*parts: str) -> str:
    blob = '||'.join(parts).encode('utf-8')
    return hashlib.sha256(blob).hexdigest()


def normalize_whitespace(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def split_clauses(text: str) -> list[str]:
    raw = re.split(r'(?<!\d)\.|\.(?!\d)|[\n;!?]+', text)
    return [item for item in (normalize_whitespace(x) for x in raw) if item]


def role_votes(clause: str) -> dict[str, int]:
    lowered = clause.lower()
    scores: dict[str, int] = {}
    for role, cues in ROLE_CUES.items():
        score = sum(1 for cue in cues if cue in lowered)
        if score:
            scores[role] = score
    return scores


def classify_clauses(text: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, clause in enumerate(split_clauses(text), start=1):
        rows.append({
            'clause_id': f'clause_{idx:03d}',
            'text': clause,
            'votes': role_votes(clause),
            'authority_state': 'DECLARED_AUTHORITATIVE_INPUT',
            'source_kind': 'user_text',
        })
    return rows


def normalize_typed_declared_inputs(items: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(items or [], start=1):
        text = normalize_whitespace(str(item.get('text') or ''))
        if not text:
            continue
        votes = {
            str(role): int(weight)
            for role, weight in dict(item.get('votes') or {}).items()
            if role in STAGE_BY_ROLE and int(weight) > 0
        }
        rows.append({
            'clause_id': normalize_whitespace(str(item.get('clause_id') or f'typed_clause_{index:03d}')),
            'text': text,
            'votes': votes,
            'authority_state': normalize_whitespace(
                str(item.get('authority_state') or 'OBSERVED_TYPED_INPUT')
            ),
            'source_kind': normalize_whitespace(str(item.get('source_kind') or 'typed_input')),
            'source_path': normalize_whitespace(str(item.get('source_path') or '')),
            'typed_value': item.get('typed_value'),
            'value_class': normalize_whitespace(str(item.get('value_class') or '')),
        })
    return rows


def infer_roles(reads: list[dict[str, Any]], role: str) -> list[dict[str, Any]]:
    return [row for row in reads if role in row['votes']]


def highest_stage(reads: list[dict[str, Any]]) -> str:
    seen: set[str] = set()
    for item in reads:
        for role in item['votes']:
            stage = STAGE_BY_ROLE.get(role)
            if stage:
                seen.add(stage)
    for stage in reversed(STAGE_ORDER):
        if stage in seen:
            return stage
    return 'EXACT_RISK_DERIVATION'


def stage_rows(rules: dict[str, Any], deepest_stage: str) -> list[dict[str, Any]]:
    deepest_index = STAGE_ORDER.index(deepest_stage)
    rows: list[dict[str, Any]] = []
    for row in sorted(rules['analysis_stages'], key=lambda item: item['order']):
        rows.append({**row, 'requested': row['order'] - 1 <= deepest_index, 'active': row['order'] - 1 <= deepest_index})
    return rows


def seat_state(prefill: Any, required: bool = True) -> str:
    if isinstance(prefill, dict):
        explicit = prefill.get('seat_state')
        if isinstance(explicit, str) and explicit:
            return explicit
    if prefill in (None, '', [], {}):
        return 'REQUIRED_UNSEATED' if required else 'PARTIAL_REQUIRES_CONFIRMATION'
    return 'SEATED'

def is_filled_state(state: str) -> bool:
    return state in {'SEATED', 'EXTERNALLY_SEATED'}


def realization_diagnostic(
    state: str,
    prefill: Any,
    local_instance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    local_instance = local_instance or {}
    realization_state = str(local_instance.get('realization_state') or '')
    capability_exists = local_instance.get('capability_exists')
    binding_active = local_instance.get('binding_active')

    if capability_exists is True and binding_active is False:
        diagnostic = 'MISBOUND'
        operation = 'REBIND'
    elif realization_state == 'PLAN_SEATED':
        diagnostic = 'MISBOUND'
        operation = 'REBIND'
    elif is_filled_state(state):
        diagnostic = 'SUFFICIENT'
        operation = 'USE'
    elif state == 'PARTIAL_REQUIRES_CONFIRMATION' or prefill not in (None, '', [], {}):
        diagnostic = 'UNDER_SPECIFIED'
        operation = 'REFINE'
    else:
        diagnostic = 'MISSING'
        operation = 'ADD'

    return {
        'class': diagnostic,
        'operation': operation,
        'capability_exists': capability_exists is True or diagnostic in {'SUFFICIENT', 'UNDER_SPECIFIED', 'MISBOUND'},
        'binding_active': binding_active is not False and diagnostic != 'MISBOUND',
        'same_seat_refinement': diagnostic == 'UNDER_SPECIFIED',
        'preserves_old_domain': diagnostic in {'SUFFICIENT', 'UNDER_SPECIFIED', 'MISBOUND'},
        'new_operator_class_required': diagnostic == 'MISSING',
    }

def load_live_external_authority_prefill() -> dict[str, Any] | None:
    if not LIVE_EXTERNAL_AUTHORITY_SEAT.exists():
        return None
    data = load_json(LIVE_EXTERNAL_AUTHORITY_SEAT)
    return {
        'seat_state': data.get('seat_state', 'EXTERNALLY_SEATED'),
        'accountable_authority': data.get('accountable_organization'),
        'competent_authorities': data.get('competent_authorities', []),
        'lineage_claim': data.get('lineage_claim'),
        'provenance': data.get('provenance', []),
    }


def has_structural_ambiguity(reads: list[dict[str, Any]]) -> bool:
    for item in reads:
        text = item['text'].lower()
        if re.search(r'\b(either|maybe|perhaps)\b', text):
            return True
    return False


def stage_prefill(reads: list[dict[str, Any]], required_by_stage: str) -> dict[str, Any] | None:
    """Route language to the invariant it names.

    A clause votes for roles, STAGE_BY_ROLE carries each role to a stage, and a
    domain field declares the stage it is required by. Both sides already
    carried the key; the join was never performed, so votes were computed one
    line above and dropped, and no field except the raw-text dump and the
    external authority was reachable from prose at all.

    The result is PARTIAL_REQUIRES_CONFIRMATION rather than SEATED on purpose: a
    clause naming a role means the language arrived at the seat, not that the
    seat carries an accountable authority, a response, and a version.
    """
    matched: list[dict[str, Any]] = []
    for row in reads:
        votes = row.get('votes') or {}
        roles = [role for role in votes if STAGE_BY_ROLE.get(role) == required_by_stage]
        if not roles:
            continue
        matched.append({
            'clause_id': row['clause_id'],
            'text': row['text'],
            'roles': sorted(roles),
            'score': sum(votes[role] for role in roles),
        })
    if not matched:
        return None
    matched.sort(key=lambda item: (-item['score'], item['clause_id']))
    return {
        'seat_state': 'PARTIAL_REQUIRES_CONFIRMATION',
        'language_routed_clauses': matched,
        'strongest_clause_id': matched[0]['clause_id'],
        'strongest_text': matched[0]['text'],
    }


COMPARISON_RELATION_RE = re.compile(
    r'(?:<=|>=|<|>|≤|≥|\\leq?|\\geq?|\bless than\b|\bgreater than\b|'
    r'\bat most\b|\bat least\b|\bthreshold\b)',
    re.IGNORECASE,
)
COMPARISON_EQUATION_RE = re.compile(r'(?:=|\\equiv\b)')
COMPARISON_MEASURE_RE = re.compile(
    r'\b(fidelity|probability|rate|score|loss|error|risk|impact|metric|measure|readout)\b',
    re.IGNORECASE,
)
COMPARISON_BASELINE_RE = re.compile(
    r'\b(without|baseline|raw|uncorrected|before|reference)\b',
    re.IGNORECASE,
)
COMPARISON_CANDIDATE_RE = re.compile(
    r'\b(with|corrected|after|candidate|scheme|protocol|treatment)\b',
    re.IGNORECASE,
)


def explicit_comparison_contract(reads: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Bind a source-declared comparison without importing a global fallback metric.

    A lawful local contract needs all three faces: a measured quantity, at least
    two explicit equations or routes, and a separator/ordering threshold. This
    prevents a generic request to "compare" from being mistaken for a completed
    comparison scale while allowing a supplied derivation to seat itself.
    """
    comparison_rows = [
        row
        for row in reads
        if 'consequence' in (row.get('votes') or {})
        or COMPARISON_RELATION_RE.search(row['text'])
    ]
    threshold_rows = [row for row in comparison_rows if COMPARISON_RELATION_RE.search(row['text'])]
    equation_rows = [
        row
        for row in reads
        if COMPARISON_EQUATION_RE.search(row['text'])
        and COMPARISON_MEASURE_RE.search(row['text'])
    ]
    measure_rows = [row for row in reads if COMPARISON_MEASURE_RE.search(row['text'])]
    if not comparison_rows or not threshold_rows or len(equation_rows) < 2 or not measure_rows:
        return None

    baseline_rows = [row for row in reads if COMPARISON_BASELINE_RE.search(row['text'])]
    candidate_rows = [row for row in reads if COMPARISON_CANDIDATE_RE.search(row['text'])]
    source_ids = sorted({
        row['clause_id']
        for row in comparison_rows + threshold_rows + equation_rows + baseline_rows + candidate_rows
    })
    return {
        'seat_state': 'SEATED',
        'binding': 'EXPLICIT_SOURCE_COMPARISON_CONTRACT',
        'measure_clauses': [row['text'] for row in measure_rows],
        'equation_clauses': [row['text'] for row in equation_rows],
        'baseline_clauses': [row['text'] for row in baseline_rows],
        'candidate_clauses': [row['text'] for row in candidate_rows],
        'separator_clauses': [row['text'] for row in threshold_rows],
        'source_clause_ids': source_ids,
        'aggregation_rule': 'source-declared comparison; preserve every equation and separator without scalar averaging',
        'fallback_metric_used': False,
    }


def domain_fields(
    rules: dict[str, Any],
    source_text: str,
    deepest_stage: str,
    reads: list[dict[str, Any]] | None = None,
    local_seat_instances: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    reads = reads or []
    local_by_field = {
        str(row.get('field_id')): row
        for row in (local_seat_instances or [])
        if row.get('field_id')
    }
    rows: list[dict[str, Any]] = []
    for rule in sorted(rules['domain_field_rules'], key=lambda item: item['field_id']):
        field_id = rule['field_id']
        if field_id == 'exact_domain_boundary':
            prefill = {'raw_operational_demand': source_text}
        elif field_id == 'competent_authority':
            prefill = load_live_external_authority_prefill()
        elif field_id == 'consequence_comparison_scale':
            prefill = explicit_comparison_contract(reads) or stage_prefill(reads, rule['required_by_stage'])
        else:
            prefill = stage_prefill(reads, rule['required_by_stage'])
        local_instance = local_by_field.get(field_id)
        if local_instance is not None:
            prefill = local_instance.get('response')
        row = {
            'seat_id': f'seat__domain__{field_id}',
            'field_id': field_id,
            'required_by_stage': rule['required_by_stage'],
            'question': rule['question'],
            'response_type': rule['response_type'],
            'state': local_instance.get('state', 'SEATED') if local_instance else seat_state(prefill),
            'structural_prefill': prefill,
            'source_input_ids': ['language_demand'],
            'derived_from': ['operational_demand'],
            'response': local_instance.get('response') if local_instance else None,
            'accountable_authority': local_instance.get('accountable_authority') if local_instance else None,
            'provenance': local_instance.get('provenance') if local_instance else None,
            'effective_date_or_version': local_instance.get('effective_date_or_version') if local_instance else None,
            'requested': STAGE_ORDER.index(rule['required_by_stage']) <= STAGE_ORDER.index(deepest_stage),
        }
        if local_instance is not None:
            row['realization_state'] = local_instance.get('realization_state', 'LOCAL_INSTANCE_CALLABLE')
            row['authority_scope'] = local_instance.get('authority_scope')
            row['derived_from'] = sorted(set(row['derived_from'] + list(local_instance.get('derived_from') or [])))
        row['realization_diagnostic'] = realization_diagnostic(row['state'], prefill, local_instance)
        rows.append(row)
    return rows


def make_obligation_field(seat_prefix: str, rule: dict[str, Any], placeholder_key: str, placeholder_value: str, source_ids: list[str], derived_from: list[str], deepest_stage: str) -> dict[str, Any]:
    template = rule.get('question_template') or rule.get('question') or ''
    question = template.replace('{' + placeholder_key + '}', placeholder_value)
    prefill = {placeholder_key: placeholder_value}
    return {
        'seat_id': f'{seat_prefix}__{rule["field_id"]}',
        'field_id': rule['field_id'],
        'required_by_stage': rule['required_by_stage'],
        'question': question,
        'response_type': rule['response_type'],
        'state': seat_state(prefill),
        'structural_prefill': prefill,
        'source_input_ids': source_ids,
        'derived_from': derived_from,
        'response': None,
        'accountable_authority': None,
        'provenance': None,
        'effective_date_or_version': None,
        'requested': STAGE_ORDER.index(rule['required_by_stage']) <= STAGE_ORDER.index(deepest_stage),
    }


def invariant_cards(rules: dict[str, Any], reads: list[dict[str, Any]], deepest_stage: str) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for idx, item in enumerate(infer_roles(reads, 'invariant'), start=1):
        invariant_id = f'translated_invariant_{idx:02d}'
        fields = [
            make_obligation_field(
                f'seat__invariant__{invariant_id}',
                rule,
                'invariant_id',
                invariant_id,
                [item['clause_id']],
                [f'clause::{item["clause_id"]}', 'role::invariant'],
                deepest_stage,
            )
            for rule in sorted(rules['invariant_field_rules'], key=lambda row: row['field_id'])
        ]
        cards.append({'invariant_id': invariant_id, 'statement': item['text'], 'role_votes': item['votes'], 'derived_from_clause_ids': [item['clause_id']], 'fields': fields})
    return cards


def pressure_cards(rules: dict[str, Any], reads: list[dict[str, Any]], deepest_stage: str) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for idx, item in enumerate(infer_roles(reads, 'pressure'), start=1):
        pressure_id = f'translated_pressure_{idx:02d}'
        fields = [
            make_obligation_field(
                f'seat__pressure__{pressure_id}',
                rule,
                'pressure_id',
                pressure_id,
                [item['clause_id']],
                [f'clause::{item["clause_id"]}', 'role::pressure'],
                deepest_stage,
            )
            for rule in sorted(rules['pressure_field_rules'], key=lambda row: row['field_id'])
        ]
        cards.append({'pressure_id': pressure_id, 'description': item['text'], 'role_votes': item['votes'], 'derived_from_clause_ids': [item['clause_id']], 'fields': fields})
    return cards


def control_cards(rules: dict[str, Any], reads: list[dict[str, Any]], deepest_stage: str) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for idx, item in enumerate(infer_roles(reads, 'control'), start=1):
        control_id = f'translated_control_{idx:02d}'
        fields = [
            make_obligation_field(
                f'seat__control__{control_id}',
                rule,
                'control_id',
                control_id,
                [item['clause_id']],
                [f'clause::{item["clause_id"]}', 'role::control'],
                deepest_stage,
            )
            for rule in sorted(rules['control_field_rules'], key=lambda row: row['field_id'])
        ]
        cards.append({'control_id': control_id, 'description': item['text'], 'role_votes': item['votes'], 'derived_from_clause_ids': [item['clause_id']], 'fields': fields})
    return cards


def common_cause_cards(rules: dict[str, Any], reads: list[dict[str, Any]], deepest_stage: str) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for idx, item in enumerate(infer_roles(reads, 'common_cause'), start=1):
        cause_id = f'translated_common_cause_{idx:02d}'
        fields = [
            make_obligation_field(
                f'seat__common_cause__{cause_id}',
                rule,
                'cause_id',
                cause_id,
                [item['clause_id']],
                [f'clause::{item["clause_id"]}', 'role::common_cause'],
                deepest_stage,
            )
            for rule in sorted(rules['common_cause_field_rules'], key=lambda row: row['field_id'])
        ]
        cards.append({'cause_id': cause_id, 'description': item['text'], 'role_votes': item['votes'], 'derived_from_clause_ids': [item['clause_id']], 'fields': fields})
    return cards


def declared_input_cards(reads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            'input_id': item['clause_id'],
            'raw_text': item['text'],
            'role_votes': item['votes'],
            'authority_state': item.get('authority_state', 'DECLARED_AUTHORITATIVE_INPUT'),
            'source_kind': item.get('source_kind', 'user_text'),
            'source_path': item.get('source_path', ''),
            'typed_value': item.get('typed_value'),
            'value_class': item.get('value_class', ''),
        }
        for item in reads
    ]


def summarize_completion(form: dict[str, Any]) -> dict[str, Any]:
    all_fields: list[dict[str, Any]] = []
    all_fields.extend(form['domain_fields'])
    for key in ('invariant_cards', 'pressure_cards', 'control_cards', 'common_cause_cards'):
        for card in form[key]:
            all_fields.extend(card['fields'])
    seated = sum(1 for field in all_fields if is_filled_state(field['state']))
    unseated = sum(1 for field in all_fields if field['state'] == 'REQUIRED_UNSEATED')
    partial = sum(1 for field in all_fields if field['state'] == 'PARTIAL_REQUIRES_CONFIRMATION')
    requested_domain_fields = [field for field in form['domain_fields'] if field.get('requested', True)]
    realization_counts: dict[str, int] = {}
    for field in requested_domain_fields:
        diagnostic = (field.get('realization_diagnostic') or {}).get('class', 'MISSING')
        realization_counts[diagnostic] = realization_counts.get(diagnostic, 0) + 1
    first_incomplete = 'NONE'
    for stage in STAGE_ORDER:
        if any(field['required_by_stage'] == stage and not is_filled_state(field['state']) for field in all_fields if field.get('requested', True)):
            first_incomplete = stage
            break
    return {
        'first_incomplete_stage': first_incomplete,
        'seated_field_count': seated,
        'unseated_field_count': unseated,
        'partial_field_count': partial,
        'domain_completion_state': (
            'DOMAIN_COMPLETE'
            if requested_domain_fields
            and all((field.get('realization_diagnostic') or {}).get('class') == 'SUFFICIENT' for field in requested_domain_fields)
            else 'DOMAIN_INCOMPLETE'
        ),
        'realization_diagnostic_counts': realization_counts,
    }


def build_residue_packet(source_text: str, reads: list[dict[str, Any]], form: dict[str, Any]) -> dict[str, Any] | None:
    invariant_count = len(form['invariant_cards'])
    pressure_count = len(form['pressure_cards'])
    ambiguity = has_structural_ambiguity(reads)
    evidence_seen = any('evidence' in item['votes'] for item in reads)
    indicators: dict[str, bool] = {}
    if invariant_count == 0:
        indicators['missing_seat'] = True
    if pressure_count == 0 or ambiguity:
        indicators['missing_separator'] = True
    if not evidence_seen:
        indicators['missing_witness'] = True
    if not indicators:
        return None
    forced_roles = sorted({role for item in reads for role in item['votes']})
    return {
        'schema': 'pie_residue_packet_v0_1',
        'residue_id': 'rho_lang_invariant_translation_gap',
        'source_domain': 'language',
        'residue_text': 'generic language demand did not fully seat invariant / pressure / witness structure under the admitted finite seat grammar',
        'forced_roles': forced_roles,
        'next_legality_pressure': 'derive the missing seats from the operational demand, keep residue explicit, and do not invent domain facts',
        'surviving_classes_gt_one': indicators.get('missing_separator', False),
        'operator_not_found': False,
        'repeated_residue_pattern': False,
        'unmapped_claim': indicators.get('missing_seat', False),
        'indicators': indicators,
    }


def build_form(
    source_text: str,
    rules: dict[str, Any],
    local_seat_instances: list[dict[str, Any]] | None = None,
    typed_declared_inputs: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    reads = classify_clauses(source_text)
    typed_reads = normalize_typed_declared_inputs(typed_declared_inputs)
    existing_ids = {row['clause_id'] for row in reads}
    for row in typed_reads:
        if row['clause_id'] in existing_ids:
            raise ValueError(f"duplicate declared input id: {row['clause_id']}")
        existing_ids.add(row['clause_id'])
        reads.append(row)
    typed_digest = json.dumps(typed_reads, sort_keys=True, ensure_ascii=False, default=str)
    deepest_stage = highest_stage(reads)
    form = {
        'schema': 'pie-risk-instance-input-form-v0.1',
        'form_id': 'translated_operational_demand_' + digest_text(source_text, typed_digest)[:12],
        'source_pack_id': 'orchestrator_operational_demand_translation_v0_1',
        'domain_binding': {'domain_id': 'generic_operational_demand_intake', 'domain_label': 'Generic Operational Demand Intake'},
        'owner_class_digest': digest_text(
            'RuntimeClosure(O_ring;I)|Y_risk_language_intake',
            source_text,
            typed_digest,
        ),
        'typed_declared_input_count': len(typed_reads),
        'analysis_stages': stage_rows(rules, deepest_stage),
        'domain_fields': domain_fields(rules, source_text, deepest_stage, reads, local_seat_instances),
        'declared_input_cards': declared_input_cards(reads),
        'invariant_cards': invariant_cards(rules, reads, deepest_stage),
        'pressure_cards': pressure_cards(rules, reads, deepest_stage),
        'control_cards': control_cards(rules, reads, deepest_stage),
        'common_cause_cards': common_cause_cards(rules, reads, deepest_stage),
    }
    form['completion_summary'] = summarize_completion(form)
    return form, reads, deepest_stage


def render_markdown(receipt: dict[str, Any]) -> str:
    summary = receipt['translation_form']['completion_summary']
    lines = [
        '# ORCHESTRATOR_OPERATIONAL_DEMAND_TRANSLATION_v0_1',
        '',
        r'\[',
        r'\text{generic language}\to\text{finite seat grammar}\to\text{Cycle 0010 input obligations}\to\rho_{\rm lang}\to\text{FailureReintegrate}',
        r'\]',
        '',
        f"- verdict: {receipt['verdict']}",
        f"- deepest_stage: {receipt['deepest_stage']}",
        f"- invariants: {len(receipt['translation_form']['invariant_cards'])}",
        f"- pressures: {len(receipt['translation_form']['pressure_cards'])}",
        f"- controls: {len(receipt['translation_form']['control_cards'])}",
        f"- common_causes: {len(receipt['translation_form']['common_cause_cards'])}",
        f"- first_incomplete_stage: {summary['first_incomplete_stage']}",
        f"- unseated_fields: {summary['unseated_field_count']}",
        f"- partial_fields: {summary['partial_field_count']}",
    ]
    residue = receipt.get('failure_reintegrate_receipt')
    if residue is not None:
        lines.extend([
            f"- residue_primary: {residue['primary_obstruction']}",
            f"- residue_next_action: {residue['next_action_class']}",
        ])
    return '\n'.join(lines) + '\n'


def build_receipt(
    source_text: str,
    local_seat_instances: list[dict[str, Any]] | None = None,
    typed_declared_inputs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    rules = load_json(RISK_RULES)
    form, reads, deepest_stage = build_form(
        source_text,
        rules,
        local_seat_instances,
        typed_declared_inputs,
    )
    residue_packet = build_residue_packet(source_text, reads, form)
    failure_receipt = FAILURE.build_receipt(residue_packet, 'ORCHESTRATOR_LANGUAGE_INPUT') if residue_packet is not None else None
    verdict = 'OBLIGATION_PACKET_EMITTED_WITH_RESIDUE' if failure_receipt else 'OBLIGATION_PACKET_EMITTED'
    return {
        'schema': 'pie_orchestrator_operational_demand_translation_receipt_v0_1',
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'source_text': source_text,
        'generic_form_path': str(GENERIC_FORM),
        'rules_path': str(RISK_RULES),
        'deepest_stage': deepest_stage,
        'translation_form': form,
        'residue_packet': residue_packet,
        'failure_reintegrate_receipt': failure_receipt,
        'direct_read': 'ordinary language -> typed seat obligations -> explicit residue when the invariant map stays underseated',
        'verdict': verdict,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Translate generic operational demands into Cycle 0010 invariant-derived input obligations.')
    parser.add_argument('--text', help='Operational demand text to translate')
    parser.add_argument('--input-file', type=Path, help='Path to a UTF-8 text file containing the demand')
    parser.add_argument('--output-dir', type=Path, default=RUN_DIR)
    parser.add_argument('--demo', action='store_true', help='Run the built-in demo demand')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.input_file is not None:
        source_text = args.input_file.read_text(encoding='utf-8')
    elif args.text:
        source_text = args.text
    else:
        source_text = DEMO_TEXT

    receipt = build_receipt(source_text)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / 'orchestrator_operational_demand_translation_receipt_v0_1.json', receipt)
    write_json(args.output_dir / 'orchestrator_operational_demand_form_v0_1.json', receipt['translation_form'])
    if receipt['residue_packet'] is not None:
        write_json(args.output_dir / 'orchestrator_operational_demand_residue_packet_v0_1.json', receipt['residue_packet'])
    if receipt['failure_reintegrate_receipt'] is not None:
        write_json(args.output_dir / 'orchestrator_operational_demand_failure_reintegrate_v0_1.json', receipt['failure_reintegrate_receipt'])
    write_text(args.output_dir / 'ORCHESTRATOR_OPERATIONAL_DEMAND_TRANSLATION_v0_1.md', render_markdown(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()



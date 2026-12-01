from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / 'operators' / 'pie_main_operator_v1_1.py'
RECURRENCE_TOOL = PIE_ROOT / 'sim' / 'ca' / 'run_recurrent_epoch_family_v1_1_v0_1.py'
RECURRENCE_JSON = PIE_ROOT / 'runs' / 'cycle_1_recurrent_epoch_family_v1_1_v0_1' / 'cycle_1_recurrent_epoch_family_v1_1_v0_1.json'
PLACEMENT_TOOL = PIE_ROOT / 'tools' / 'run_current_reality_placement_probe_v1_1_v0_1.py'
PLACEMENT_JSON = PIE_ROOT / 'runs' / 'cycle_1_current_reality_placement_v1_1_v0_1' / 'cycle_1_current_reality_placement_v1_1_v0_1.json'
LIVE0001_JSON = PIE_ROOT / 'runs' / 'cycle_1_pie_v1_1_live_iteration_0001_v0_1' / 'cycle_1_pie_v1_1_live_iteration_0001_v0_1.json'
OUT_DIR = PIE_ROOT / 'runs' / 'cycle_1_pie_v1_1_live_iteration_0002_v0_1'
JSON_OUT = OUT_DIR / 'cycle_1_pie_v1_1_live_iteration_0002_v0_1.json'
MD_OUT = OUT_DIR / 'PIE_V1_1_LIVE_ITERATION_0002_v0_1.md'


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Cannot load module from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location('pie_main_operator_v1_1', path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Cannot load operator module from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV11()
    recurrence = read_json(RECURRENCE_JSON)
    placement = read_json(PLACEMENT_JSON)
    live0001 = read_json(LIVE0001_JSON)

    incident = operator.typed_incident(
        source_condition='late-family recurrence attached to survey witness',
        payload_exact='representative epoch selected under promoted recurrence and current-reality class placement strengthened',
        transport_route='carried CA lane -> recurrent epoch family -> survey witness placement',
        witness='PROMOTE_CURRENT_REALITY_CLASS_STRONG && late_family_recurrence && survey_witness_live',
        residue='',
    )
    host = module.HostState(
        resident_tokens=('analytic_completion', 'recurrence_family', 'survey_witness', 'representative_epoch'),
        cached_routes=('ca_lane', 'recurrent_family', 'current_reality_placement'),
        blocked_guarantees=(),
    )
    selection = operator.mechanical_event_selection(host, incident)
    no_teleology = operator.no_teleology_holds(selection, dict(selection))

    launch_ready = (
        live0001['launch_ready']
        and placement['placement_status'] == 'PROMOTE_CURRENT_REALITY_CLASS_STRONG'
        and recurrence['late_family_recurrence']
        and recurrence['nonidentity_supported']
        and placement['predicates']['survey_witness_live']
        and no_teleology
    )

    next_seed = (
        'direct_sky_structure_compare',
        'added_anomaly_pressure_on_recurrence_family',
    )
    partition = operator.partition_residue(
        internal_open=(),
        external_pressure=tuple(placement['external_residue']),
        next_seed=next_seed,
    )

    representative_epoch = recurrence['representative_epoch']
    late_observable_band = recurrence['late_observable_band']
    late_q_q_band = recurrence['late_q_q_band']
    placement_loss = placement['placement_loss']

    if launch_ready:
        verdict = 'ITERATION_0002_LIVE'
        global_state = 'Epoch_2 seed imported; PIE_v1.1 Cycle 1 Iteration 0002 active'
        iteration_target = 'compare the representative recurrent epoch against stronger direct sky structure while preserving survey witness and nonidentity'
        resolved_statement = 'Iteration 0002 now extends the live PIE_v1.1 lane into multi-epoch recurrence with the survey witness still attached.'
    else:
        verdict = 'ITERATION_0002_BLOCKED'
        global_state = 'promotion active but recurrence extension not yet lawful'
        iteration_target = 'repair recurrence/placement gate'
        resolved_statement = 'The recurrence extension did not open lawfully.'

    return {
        'schema': 'pie_v1_1_live_iteration_v0_2',
        'core_version': operator.core_version,
        'cycle_local': 1,
        'iteration_local': 2,
        'global_state': global_state,
        'launch_ready': launch_ready,
        'verdict': verdict,
        'typed_incident': incident.__dict__,
        'selection': selection,
        'no_teleology': no_teleology,
        'representative_epoch': representative_epoch,
        'late_observable_band': late_observable_band,
        'late_q_q_band': late_q_q_band,
        'placement_status': placement['placement_status'],
        'placement_loss': placement_loss,
        'survey_witness_live': placement['predicates']['survey_witness_live'],
        'residue_partition': {
            'internal_open': list(partition.internal_open),
            'external_pressure': list(partition.external_pressure),
            'next_seed': list(partition.next_seed),
        },
        'iteration_target': iteration_target,
        'next_move': [
            'compare representative epoch against direct sky structure',
            'stress the recurrence family with added anomaly pressure',
        ],
        'resolved_statement': resolved_statement,
        'sources': {
            'recurrence': str(RECURRENCE_JSON),
            'placement': str(PLACEMENT_JSON),
            'live0001': str(LIVE0001_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_V1_1_LIVE_ITERATION_0002_v0_1',
        '',
        r'\[',
        rf"e_{{\rm rep}}={receipt['representative_epoch']},\qquad \Delta_{{\rm late,obs}}={receipt['late_observable_band']:.6f},\qquad \Delta_{{\rm late,q_Q}}={receipt['late_q_q_band']:.6f}",
        r'\]',
        '',
        r'\[',
        rf"\mathcal L_{{\rm reality}}={receipt['placement_loss']:.6f},\qquad \operatorname{{SurveyWitness}}={1 if receipt['survey_witness_live'] else 0},\qquad \operatorname{{NoTele}}={1 if receipt['no_teleology'] else 0}",
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{LaunchReady}}={1 if receipt['launch_ready'] else 0},\qquad \operatorname{{Verdict}}=\text{{{receipt['verdict']}}}",
        r'\]',
        '',
        f"- global_state: {receipt['global_state']}",
        f"- iteration_target: {receipt['iteration_target']}",
        f"- resolved_statement: {receipt['resolved_statement']}",
    ])


def main() -> None:
    load_module(RECURRENCE_TOOL, 'run_recurrent_epoch_family_v1_1_boot').main()
    load_module(PLACEMENT_TOOL, 'run_current_reality_placement_v1_1_boot').main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    MD_OUT.write_text(render_md(receipt) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()

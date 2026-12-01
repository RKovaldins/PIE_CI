from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / 'operators' / 'pie_main_operator_v1_1.py'
DOMAIN_PROBE = PIE_ROOT / 'runs' / 'cycle_1_epoch_domain_probe_v1_1_v0_1' / 'cycle_1_epoch_domain_probe_v1_1_v0_1.json'
RECURRENCE = PIE_ROOT / 'runs' / 'cycle_1_recurrent_epoch_family_v1_1_v0_1' / 'cycle_1_recurrent_epoch_family_v1_1_v0_1.json'
H0_RAYLAW = PIE_ROOT / 'runs' / 'cycle_1_h0_raylaw_candidate_v0_1' / 'cycle_1_h0_raylaw_candidate_v0_1.json'
S8_LANE = PIE_ROOT / 'runs' / 'cycle_1_s8_transverse_screen_candidate_v0_1' / 'cycle_1_s8_transverse_screen_candidate_v0_1.json'
BARYON_LANE = PIE_ROOT / 'runs' / 'cycle_1_baryon_column_candidate_v0_1' / 'cycle_1_baryon_column_candidate_v0_1.json'
CONSTANTS_LANE = PIE_ROOT / 'runs' / 'cycle_1_constants_crosslane_projection_v0_1' / 'cycle_1_constants_crosslane_projection_v0_1.json'
OUT_DIR = PIE_ROOT / 'runs' / 'cycle_1_current_reality_placement_v1_1_v0_1'
JSON_OUT = OUT_DIR / 'cycle_1_current_reality_placement_v1_1_v0_1.json'
MD_OUT = OUT_DIR / 'PIE_V1_1_CYCLE_1_CURRENT_REALITY_PLACEMENT_v0_1.md'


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
    domain = read_json(DOMAIN_PROBE)
    recurrence = read_json(RECURRENCE)
    h0 = read_json(H0_RAYLAW)
    s8 = read_json(S8_LANE)
    baryon = read_json(BARYON_LANE)
    constants = read_json(CONSTANTS_LANE)

    domain_ok = domain['domain_gate']['status'] == 'PROMOTE_DOMAIN'
    recurrence_ok = bool(recurrence['late_family_recurrence']) and bool(recurrence['nonidentity_supported'])
    h0_ok = h0['verdict'] == 'RAYLAW_H0_BRIDGE_STRONG'
    s8_ok = s8['verdict'] == 'S8_TRANSVERSE_SCREEN_BRIDGE_STRONG'
    baryon_ok = baryon['verdict'] == 'BARYON_COLUMN_BRIDGE_STRONG'
    constants_ok = constants['verdict'] == 'CONSTANTS_CROSSLANE_PROJECTION_STRONG'
    survey_witness_live = h0_ok and s8_ok and baryon_ok and constants_ok

    external_residue = [
        'direct_survey_numeric_identity',
        'survey_topology_vs_real_sky_structure',
    ]

    structural_residue_norm = len(external_residue) / 2.0
    observable_delta_norm = 0.0
    loss = operator.epoch_selection_loss(
        structural_residue_norm=structural_residue_norm,
        observable_delta_norm=observable_delta_norm,
        heritage_break_count=0.0,
        unscrubbed_count=0.0,
        weights=(1.0, 0.5, 0.5, 0.5),
    )

    if domain_ok and recurrence_ok and survey_witness_live:
        status = 'PROMOTE_CURRENT_REALITY_CLASS_STRONG'
        resolved = (
            'PIE_v1.1 now supports a stronger current-reality class placement: the toy epoch family is lawfully open, '
            'nonidentical under carried residue, late-family recurrent, and cross-supported by H0, S8, baryon, and constants lanes. '
            'Placement remains class-level rather than exact because direct sky-topology identity is still external.'
        )
    else:
        status = 'EXTERNAL_RESIDUE'
        resolved = 'Current-reality placement is not yet structurally promotable under the promoted framework.'

    return {
        'schema': 'pie_v1_1_cycle_1_current_reality_placement_v0_1',
        'core_version': operator.core_version,
        'inputs': {
            'domain_probe': str(DOMAIN_PROBE),
            'recurrence': str(RECURRENCE),
            'h0_raylaw': str(H0_RAYLAW),
            's8_lane': str(S8_LANE),
            'baryon_lane': str(BARYON_LANE),
            'constants_lane': str(CONSTANTS_LANE),
        },
        'predicates': {
            'domain_ok': domain_ok,
            'recurrence_ok': recurrence_ok,
            'h0_ok': h0_ok,
            's8_ok': s8_ok,
            'baryon_ok': baryon_ok,
            'constants_ok': constants_ok,
            'survey_witness_live': survey_witness_live,
        },
        'placement_status': status,
        'placement_loss': loss,
        'representative_epoch': recurrence['representative_epoch'],
        'late_observable_band': recurrence['late_observable_band'],
        'late_q_q_band': recurrence['late_q_q_band'],
        'external_residue': external_residue,
        'resolved_statement': resolved,
        'next_pressure': 'compare representative epoch against direct sky-structure or extend recurrence family under added anomaly pressure',
    }


def render_md(receipt: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_V1_1_CYCLE_1_CURRENT_REALITY_PLACEMENT_v0_1',
        '',
        r'\[',
        rf"\operatorname{{DomainOK}}={1 if receipt['predicates']['domain_ok'] else 0},\qquad \operatorname{{RecurrenceOK}}={1 if receipt['predicates']['recurrence_ok'] else 0},\qquad \operatorname{{SurveyWitness}}={1 if receipt['predicates']['survey_witness_live'] else 0}",
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{PlacementStatus}}=\text{{{receipt['placement_status']}}},\qquad \mathcal L_{{\rm reality}}={receipt['placement_loss']:.6f}",
        r'\]',
        '',
        r'\[',
        rf"e_{{\rm rep}}={receipt['representative_epoch']},\qquad \Delta_{{\rm late,obs}}={receipt['late_observable_band']:.6f},\qquad \Delta_{{\rm late,q_Q}}={receipt['late_q_q_band']:.6f}",
        r'\]',
        '',
        f"- resolved_statement: {receipt['resolved_statement']}",
        f"- next_pressure: {receipt['next_pressure']}",
    ])


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    MD_OUT.write_text(render_md(receipt) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()

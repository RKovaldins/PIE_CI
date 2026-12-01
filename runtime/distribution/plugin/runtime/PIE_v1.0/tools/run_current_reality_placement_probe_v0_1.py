from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / 'operators' / 'pie_main_operator_v1_0.py'
DOMAIN_PROBE = PIE_ROOT / 'runs' / 'cycle_1_epoch_domain_probe_v0_1' / 'cycle_1_epoch_domain_probe_v0_1.json'
RECURRENCE = PIE_ROOT / 'runs' / 'cycle_1_recurrent_epoch_family_v0_2' / 'cycle_1_recurrent_epoch_family_v0_2.json'
H0_RAYLAW = PIE_ROOT / 'runs' / 'cycle_1_h0_raylaw_candidate_v0_1' / 'cycle_1_h0_raylaw_candidate_v0_1.json'
OUT_DIR = PIE_ROOT / 'runs' / 'cycle_1_current_reality_placement_v0_1'
JSON_OUT = OUT_DIR / 'cycle_1_current_reality_placement_v0_1.json'
MD_OUT = OUT_DIR / 'PIE_V1_0_CYCLE_1_CURRENT_REALITY_PLACEMENT_v0_1.md'


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location('pie_main_operator_v1_0', path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Cannot load operator module from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV10()
    domain = read_json(DOMAIN_PROBE)
    recurrence = read_json(RECURRENCE)
    h0 = read_json(H0_RAYLAW)

    domain_ok = domain['domain_gate']['status'] == 'PROMOTE_DOMAIN'
    recurrence_ok = bool(recurrence['late_family_recurrence']) and bool(recurrence['nonidentity_supported'])
    h0_ok = h0['verdict'] == 'RAYLAW_H0_BRIDGE_STRONG'

    external_residue = [
        'S8_transverse_screen_compare',
        'baryon_column_compare',
        'constants_crosslane_projection',
        'direct_survey_numeric_identity',
    ]

    structural_residue_norm = len(external_residue) / 4.0
    observable_delta_norm = 0.0 if h0_ok else 1.0 - float(h0['structural_score'])
    loss = operator.epoch_selection_loss(
        structural_residue_norm=structural_residue_norm,
        observable_delta_norm=observable_delta_norm,
        heritage_break_count=0.0,
        unscrubbed_count=0.0,
        weights=(1.0, 1.0, 0.5, 0.5),
    )

    if domain_ok and recurrence_ok and h0_ok:
        status = 'PROMOTE_CURRENT_REALITY_CLASS_PARTIAL'
        resolved = (
            'PIE_v1.0 now supports an early current-reality class placement: the toy epoch family is lawfully open, '
            'nonidentical under carried residue, and structurally compatible with the archived H0 shell-uplift bridge '
            'under a tested ray-law readout candidate. Placement is still partial because only one anomaly family is '
            'promoted so far.'
        )
    else:
        status = 'EXTERNAL_RESIDUE'
        resolved = 'Current-reality placement is not yet structurally promotable.'

    return {
        'schema': 'pie_v1_0_cycle_1_current_reality_placement_v0_1',
        'core_version': operator.core_version,
        'inputs': {
            'domain_probe': str(DOMAIN_PROBE),
            'recurrence': str(RECURRENCE),
            'h0_raylaw': str(H0_RAYLAW),
        },
        'predicates': {
            'domain_ok': domain_ok,
            'recurrence_ok': recurrence_ok,
            'h0_ok': h0_ok,
        },
        'placement_status': status,
        'placement_loss': loss,
        'external_residue': external_residue,
        'resolved_statement': resolved,
        'next_pressure': 'test S8 / baryon / constants-crosslane under the same placement law',
    }


def render_md(receipt: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_V1_0_CYCLE_1_CURRENT_REALITY_PLACEMENT_v0_1',
        '',
        r'\[',
        rf"\operatorname{{DomainOK}}={1 if receipt['predicates']['domain_ok'] else 0},\qquad \operatorname{{RecurrenceOK}}={1 if receipt['predicates']['recurrence_ok'] else 0},\qquad \operatorname{{H0OK}}={1 if receipt['predicates']['h0_ok'] else 0}",
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{PlacementStatus}}=\text{{{receipt['placement_status']}}},\qquad \mathcal L_{{\rm reality}}={receipt['placement_loss']:.6f}",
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

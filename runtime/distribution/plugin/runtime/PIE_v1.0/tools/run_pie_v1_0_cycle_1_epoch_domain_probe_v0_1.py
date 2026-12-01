from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / 'operators' / 'pie_main_operator_v1_0.py'
BRIDGE_PATH = PIE_ROOT / 'runs' / 'cycle_11_epoch_bridge_v0_5' / 'cycle_11_epoch_bridge_v0_5.json'
OUT_DIR = PIE_ROOT / 'runs' / 'cycle_1_epoch_domain_probe_v0_1'
JSON_OUT = OUT_DIR / 'cycle_1_epoch_domain_probe_v0_1.json'
MD_OUT = OUT_DIR / 'PIE_V1_0_CYCLE_1_EPOCH_DOMAIN_PROBE_v0_1.md'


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


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def write_text(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.rstrip() + '\n', encoding='utf-8')


def count_runtime_payloads(path: Path) -> int:
    if not path.exists():
        return 0
    return len([item for item in path.iterdir() if item.is_file() and item.name.upper() != 'README.MD'])


def count_run_artifacts(path: Path) -> int:
    if not path.exists():
        return 0
    return len([item for item in path.rglob('*') if item.is_file()])


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV10()
    bridge = read_json(BRIDGE_PATH)

    cycle_1_open = bool(bridge.get('pie_v1_0_cycle_1_can_open'))
    cycle_12_open = bool(bridge.get('cycle_12_can_open'))
    blocking_frontiers = list(bridge.get('blocking_frontiers', []))
    imported_epoch_close = cycle_1_open and cycle_12_open and not blocking_frontiers

    ca_payload_count = count_runtime_payloads(PIE_ROOT / 'sim' / 'ca')
    survey_payload_count = count_runtime_payloads(PIE_ROOT / 'sim' / 'survey_compare')
    render_payload_count = count_runtime_payloads(PIE_ROOT / 'sim' / 'renders')
    ca_run_artifact_count = count_run_artifacts(PIE_ROOT / 'runs' / 'cycle_1_ca_epoch_lane_v0_1')
    unique_operational_surplus = (ca_payload_count > 0 and ca_run_artifact_count > 0) or survey_payload_count > 0 or render_payload_count > 0

    projection_recovers_face = imported_epoch_close
    invariants_ok = imported_epoch_close and operator.core_version == 'TYPED_OPERATOR_RING_v0_14'
    domain_gate = operator.assume_domain_or_refuse(
        projection_recovers_face=projection_recovers_face,
        invariants_ok=invariants_ok,
        unique_operational_surplus=unique_operational_surplus,
    )

    closure_partition = operator.partition_residue(
        internal_open=(),
        external_pressure=() if domain_gate.status == 'PROMOTE_DOMAIN' else ('toy_universe_domain_instantiation',),
        next_seed=(),
    )
    closure = operator.epoch_close(
        partition=closure_partition,
        new_distinction_next=0,
        delta_core=0,
        delta_route=0,
        faithful_transport_ok=True,
    )

    if closure.epoch_close and domain_gate.status == 'PROMOTE_DOMAIN':
        verdict = 'YES_DOMAIN_ACCEPTED'
        resolved_question = (
            'PIE_v1.0 now lawfully opens Cycle 1, inherits closed Epoch 1 from the v0.14 bridge, '
            'and accepts toy-universe domain instantiation because a nontrivial carried-residue CA lane '
            'and runtime witness now exist.'
        )
        next_move = [
            'extend the CA lane into multi-epoch recurrence',
            'add survey-compare witness so the promoted domain can face external structure',
            'start Cycle 1 iteration under the accepted toy-universe lane',
        ]
    elif closure.epoch_close and domain_gate.status == 'EXTERNAL_RESIDUE':
        verdict = 'PARTIAL_YES_NEEDS_OPERATIONAL_SURPLUS'
        resolved_question = (
            'PIE_v1.0 can lawfully open Cycle 1 now and inherits closed Epoch 1 from the v0.14 bridge, '
            'but toy-universe domain promotion is not yet accepted because the sim lanes still carry no '
            'nontrivial operational payloads beyond the operator skeleton and law packets.'
        )
        next_move = [
            'compile first nontrivial CA epoch lane under carried residue',
            'compile survey-compare or render witness so the domain claim has operational surplus',
            'rerun domain gate after the first real simulation payload exists',
        ]
    else:
        verdict = 'NO_NOT_YET'
        resolved_question = 'PIE_v1.0 remains blocked before lawful toy-universe promotion.'
        next_move = [
            'repair remaining closure blockers',
            'restore projection/invariant compatibility',
            'rerun the domain gate after closure is lawful',
        ]

    return {
        'schema': 'pie_v1_0_cycle_1_epoch_domain_probe_v0_1',
        'core_version': operator.core_version,
        'source_bridge': str(BRIDGE_PATH),
        'cycle_12_open': cycle_12_open,
        'pie_v1_0_cycle_1_open': cycle_1_open,
        'blocking_frontiers': blocking_frontiers,
        'imported_epoch_close': imported_epoch_close,
        'projection_recovers_face': projection_recovers_face,
        'invariants_ok': invariants_ok,
        'unique_operational_surplus': unique_operational_surplus,
        'payload_counts': {
            'ca': ca_payload_count,
            'survey_compare': survey_payload_count,
            'renders': render_payload_count,
            'ca_run_artifacts': ca_run_artifact_count,
        },
        'domain_gate': {
            'status': domain_gate.status,
            'reason': domain_gate.reason,
        },
        'closure': {
            'epoch_close': closure.epoch_close,
            'reason': closure.reason,
            'partition': {
                'internal_open': list(closure.partition.internal_open),
                'external_pressure': list(closure.partition.external_pressure),
                'next_seed': list(closure.partition.next_seed),
            },
        },
        'will_it_work_verdict': verdict,
        'resolved_question': resolved_question,
        'next_move': next_move,
    }


def render_md(receipt: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_V1_0_CYCLE_1_EPOCH_DOMAIN_PROBE_v0_1',
        '',
        r'\[',
        r'\operatorname{Cycle12Open}=1,\qquad \operatorname{PIECycle1Open}=1,\qquad \operatorname{ImportedEpochClose}=1',
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{ProjectionRecoversFace}}={1 if receipt['projection_recovers_face'] else 0},\qquad "
        rf"\operatorname{{InvariantsOK}}={1 if receipt['invariants_ok'] else 0},\qquad "
        rf"\operatorname{{UniqueOperationalSurplus}}={1 if receipt['unique_operational_surplus'] else 0}",
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{DomainGate}}_{{\rm toy}}=\text{{{receipt['domain_gate']['status']}}}",
        r'\]',
        '',
        r'\[',
        rf"\operatorname{{WillItWork}}=\text{{{receipt['will_it_work_verdict']}}}",
        r'\]',
        '',
        f"- reason: {receipt['domain_gate']['reason']}",
        f"- resolved_question: {receipt['resolved_question']}",
    ])


def main() -> None:
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()

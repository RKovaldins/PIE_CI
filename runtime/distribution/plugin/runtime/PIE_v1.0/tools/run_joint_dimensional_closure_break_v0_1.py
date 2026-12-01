# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / 'runs' / 'joint_dimensional_closure_break_v0_1'
JSON_OUT = OUT_DIR / 'joint_dimensional_closure_break_v0_1.json'
MD_OUT = OUT_DIR / 'JOINT_DIMENSIONAL_CLOSURE_BREAK_v0_1.md'

EPOCH8_LAW_BREAK_PATH = (
    PIE_ROOT
    / 'EPOCH 8'
    / 'lanes'
    / 'spontaneous_protein_folding_v0_1'
    / 'runs'
    / 'cycle_0006'
    / 'epoch_8_folding_cycle_0006_v0_1.json'
)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def classify_change(case_id: str, D_old: str, C_old: str, D_new: str, C_new: str, note: str, source: str | None = None) -> dict[str, Any]:
    dim_changed = D_old != D_new
    closure_changed = C_old != C_new
    if dim_changed and closure_changed:
        verdict = 'GLOBAL_LAW_BREAK'
    elif dim_changed or closure_changed:
        verdict = 'ORDINARY_PERTURBATION'
    else:
        verdict = 'NO_GLOBAL_BREAK'
    return {
        'id': case_id,
        'D_old': D_old,
        'C_old': C_old,
        'D_new': D_new,
        'C_new': C_new,
        'dim_changed': dim_changed,
        'closure_changed': closure_changed,
        'verdict': verdict,
        'note': note,
        'source': source,
    }


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        '# JointDimensionalClosureBreak v0.1',
        '',
        '- Files are receipts. The result is the seated tool shape reported here.',
        '',
        '## Direct',
        '',
        f"- Core object: {packet['core_object_read']}",
        f"- Global break rule: {packet['global_break_read']}",
        f"- Reclassification: {packet['ordinary_reclassification_read']}",
        f"- Parent search: {packet['parent_search_read']}",
        f"- Verdict: {packet['verdict']}",
        '',
        '## Guards',
        '',
    ]
    lines.extend(f"- {guard}" for guard in packet['guards'])
    lines.extend([
        '',
        '## Canonical Tests',
        '',
    ])
    lines.extend(
        f"- {case['id']}: {case['verdict']} (dim_changed={case['dim_changed']}, closure_changed={case['closure_changed']})"
        for case in packet['canonical_examples']
    )
    lines.extend([
        '',
        '## Imported Ordinary Perturbations',
        '',
    ])
    lines.extend(
        f"- {case['id']}: {case.get('audit_class', case['verdict'])} - {case['note']}"
        for case in packet['ordinary_perturbation_reclassifications']
    )
    lines.extend([
        '',
        '## Parent Conditions',
        '',
    ])
    lines.extend(f"- {item}" for item in packet['required_tests'])
    lines.extend([
        '',
        '## Limits',
        '',
    ])
    lines.extend(f"- {item}" for item in packet['limits'])
    lines.extend([
        '',
        '## Next Pressure',
        '',
    ])
    lines.extend(f"- {item}" for item in packet['next_pressure'])
    return '\n'.join(lines)


def main() -> None:
    canonical_examples = [
        classify_change(
            case_id='single_axis_dimensional_shift',
            D_old='D',
            C_old='C',
            D_new='D_prime',
            C_new='C',
            note='Changing only dimensionality is an ordinary perturbation under this tool.',
        ),
        classify_change(
            case_id='single_axis_closure_shift',
            D_old='D',
            C_old='C',
            D_new='D',
            C_new='C_prime',
            note='Changing only closure is an ordinary perturbation under this tool.',
        ),
        classify_change(
            case_id='joint_dimensional_closure_break',
            D_old='D',
            C_old='C',
            D_new='D_prime',
            C_new='C_prime',
            note='Only simultaneous D and C change is admitted as a global law break.',
        ),
    ]

    ordinary_reclassifications: list[dict[str, Any]] = []
    epoch8_imported = False
    if EPOCH8_LAW_BREAK_PATH.exists():
        epoch8_imported = True
        ordinary_reclassifications.extend([
            {**classify_change(
                case_id='epoch8_label_permutation_face',
                D_old='folding_dimension_fixed',
                C_old='observable_packet_fixed',
                D_new='folding_dimension_fixed',
                C_new='observable_packet_fixed',
                note='Label permutation changes a stated law face but does not reopen dimensionality or closure.',
                source=str(EPOCH8_LAW_BREAK_PATH),
            ), 'audit_class': 'ORDINARY_PERTURBATION_AUDIT'},
            {**classify_change(
                case_id='epoch8_ph_transform_face',
                D_old='same_protein_same_admissible_Q',
                C_old='folding_kinetic_closure_family',
                D_new='same_protein_same_admissible_Q',
                C_new='folding_kinetic_closure_family',
                note='The pH transform is a strong perturbation audit but not a joint dimensional-closure break execution.',
                source=str(EPOCH8_LAW_BREAK_PATH),
            ), 'audit_class': 'ORDINARY_PERTURBATION_AUDIT'},
        ])

    global_break_requires_both_axes = all(
        (case['verdict'] == 'GLOBAL_LAW_BREAK') == (case['dim_changed'] and case['closure_changed'])
        for case in canonical_examples
    )
    single_axis_is_ordinary = all(
        case['verdict'] == 'ORDINARY_PERTURBATION'
        for case in canonical_examples
        if case['dim_changed'] ^ case['closure_changed']
    )

    packet = {
        'schema': 'joint_dimensional_closure_break_v0_1',
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'tool_name': 'JointDimensionalClosureBreak',
        'core_object': {
            'S': '(D,C,L)',
            'D': 'spatial dimensionality',
            'C': 'closure rule',
            'L': 'full seated law family under D and C',
        },
        'core_object_read': 'S=(D,C,L) with D = dimensionality, C = closure, and L = the full seated law family.',
        'global_break_rule': {
            'operator': 'B_DC:(D,C)->(D_prime,C_prime)',
            'required': ['D_prime != D', 'C_prime != C'],
            'effect': 'B_DC(L_old)=bottom',
        },
        'global_break_read': 'A global law break requires simultaneous dimensional and closure change; one-axis change is ordinary only.',
        'guards': [
            'GlobalBreakRequiresBothAxes',
            'SingleAxisChangeIsOrdinaryPerturbation',
            'ParentMustBeSingleNotRenamedPair',
            'ParentDeletionMustReopenBothAxes',
            'RecoveryMustRestoreWholeLawFamily',
        ],
        'required_tests': [
            'Joint break: changing D and C together breaks the whole old law family.',
            'Double forbiddance: one J must independently forbid dimensional change and closure change.',
            'Parent deletion: deleting J must reopen both axes.',
            'Whole-family recovery: J plus old history must recover D_old, C_old, and L_old.',
            'Boundary: violating J must permit at least one genuine joint break.',
        ],
        'canonical_examples': canonical_examples,
        'ordinary_perturbation_reclassifications': ordinary_reclassifications,
        'ordinary_reclassification_read': 'The Epoch 8 label and pH experiments seat as perturbation audits here, not as global law-breaking executions.',
        'parent_search': {
            'status': 'OPEN',
            'target': 'Seek one invariant J that forbids both dimensional change and closure change without merely renaming the pair.',
            'deletion_rule': 'Delete(J) => there exists T with D_prime != D and C_prime != C',
            'recovery_rule': 'J + H_old => (D_old, C_old, L_old)',
        },
        'parent_search_read': 'The real unresolved job is now one-parent search: find one J that forbids both axes at once.',
        'self_test': {
            'global_break_requires_both_axes': global_break_requires_both_axes,
            'single_axis_is_ordinary': single_axis_is_ordinary,
            'epoch8_reclassification_imported': epoch8_imported,
        },
        'verdict': 'JOINT_DIMENSIONAL_CLOSURE_BREAK_TOOL_SEATED_PARENT_SEARCH_OPEN',
        'resolved_statement': 'The top-level law-break tool now exists. It compresses global break to a two-axis event and demotes the imported pH and label experiments to perturbation audits.',
        'next_pressure': [
            'seat one actual parent candidate J instead of only the tool scaffold',
            'run parent deletion against one concrete dimensional-closure family',
            'recover one whole old law family from J plus history',
        ],
        'limits': [
            'No actual parent J is seated yet; only the audit tool and guards are seated.',
            'The imported Epoch 8 examples justify ordinary-perturbation classification, not the dimensional-closure parent itself.',
            'This tool classifies break type; it does not yet derive which universe-family J actually governs.',
        ],
    }

    write_json(JSON_OUT, packet)
    write_text(MD_OUT, render_md(packet))
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()

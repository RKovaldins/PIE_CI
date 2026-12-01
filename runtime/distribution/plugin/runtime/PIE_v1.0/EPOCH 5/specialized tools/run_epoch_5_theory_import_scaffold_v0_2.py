from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
EPOCH5_OPEN_JSON = PIE_ROOT / 'runs' / 'epoch_5_cross_domain_object_open_v0_1' / 'epoch_5_cross_domain_object_open_summary_v0_1.json'
HANDOFF_JSON = PIE_ROOT / 'runs' / 'epoch_4_cross_domain_object_promotion_splitter_v0_1' / 'epoch_4_cross_domain_object_promotion_splitter_v0_1.json'
CURRENT_CORE = PIE_ROOT / 'core' / 'TYPED_OPERATOR_RING_v0_17_EPOCH_5_CROSS_DOMAIN_OBJECT_CANDIDATE.txt'
PRESSURE_MD = PIE_ROOT / 'EPOCH 5' / 'runs' / 'epoch_5_big_boy_plan_pressure_v0_1' / 'EPOCH_5_BIG_BOY_PLAN_PRESSURE_v0_1.md'

DOC_ARCH = PIE_ROOT / 'docs' / 'architecture'
SCHEMA_JSON = DOC_ARCH / 'PIE_EPOCH_5_THEORY_PACKET_SCHEMA_v0_2.json'
SCHEMA_MD = DOC_ARCH / 'PIE_EPOCH_5_THEORY_PACKET_SCHEMA_v0_2.md'
WITNESS_JSON = DOC_ARCH / 'PIE_EPOCH_5_THEORY_WITNESS_REGISTRY_v0_2.json'
WITNESS_MD = DOC_ARCH / 'PIE_EPOCH_5_THEORY_WITNESS_REGISTRY_v0_2.md'
CONTRACT_JSON = DOC_ARCH / 'PIE_EPOCH_5_IMPORT_CONTRACT_v0_1.json'
CONTRACT_MD = DOC_ARCH / 'PIE_EPOCH_5_IMPORT_CONTRACT_v0_1.md'

CAND_DIR = PIE_ROOT / 'candidates' / 'theory_import_packets_v0_2'
INDEX_JSON = CAND_DIR / 'THEORY_IMPORT_PACKET_INDEX_v0_2.json'
INDEX_MD = CAND_DIR / 'THEORY_IMPORT_PACKET_INDEX_v0_2.md'

OUT_DIR = PIE_ROOT / 'runs' / 'epoch_5_theory_import_scaffold_v0_2'
JSON_OUT = OUT_DIR / 'epoch_5_theory_import_scaffold_v0_2.json'
MD_OUT = OUT_DIR / 'EPOCH_5_THEORY_IMPORT_SCAFFOLD_v0_2.md'
EPOCH5_MIRROR = PIE_ROOT / 'EPOCH 5' / 'runs' / OUT_DIR.name

THEORY_SPECS = [
    {
        'theory_id': 'P_lambdacdm',
        'label': 'LambdaCDM',
        'priority': 1,
        'phase': 'near_observable',
        'family': 'cosmology',
        'domain_hint': 'background + perturbation cosmology',
        'suggested_mechanism_axes': ['background expansion', 'perturbation growth', 'dark-sector effective closure'],
        'suggested_observables': ['H0', 'S8', 'BAO', 'CMB', 'baryon accounting'],
        'theory_specific_witnesses': ['W_background_expansion', 'W_dark_sector_primitive', 'W_structure_growth'],
    },
    {
        'theory_id': 'P_standard_model',
        'label': 'Standard Model',
        'priority': 2,
        'phase': 'near_observable',
        'family': 'particle',
        'domain_hint': 'gauge and matter interactions',
        'suggested_mechanism_axes': ['gauge-matter grammar', 'renormalized interaction closure', 'spectrum readout'],
        'suggested_observables': ['couplings', 'mass ratios', 'scattering', 'flavor structure'],
        'theory_specific_witnesses': ['W_gauge_sector_inventory', 'W_renormalization_flow', 'W_mass_generation'],
    },
    {
        'theory_id': 'P_systems_theory',
        'label': 'Systems Theory',
        'priority': 3,
        'phase': 'structural_bridge',
        'family': 'meta-structural',
        'domain_hint': 'feedback and state transition systems',
        'suggested_mechanism_axes': ['feedback', 'selection', 'state transition', 'error carry'],
        'suggested_observables': ['stability', 'adaptation', 'control response'],
        'theory_specific_witnesses': ['W_feedback_selection', 'W_state_transition_closure', 'W_error_carry'],
    },
    {
        'theory_id': 'P_quantum_gravity_generic',
        'label': 'Quantum Gravity (generic)',
        'priority': 4,
        'phase': 'high_speculation',
        'family': 'gravity',
        'domain_hint': 'generic quantum-gravity requirement bundle',
        'suggested_mechanism_axes': ['quantized geometry', 'UV completion pressure', 'gravity/quantum reconciliation'],
        'suggested_observables': ['effective spacetime response', 'high-energy consistency', 'low-energy recovery'],
        'theory_specific_witnesses': ['W_quantization_primitive', 'W_low_energy_recovery', 'W_uv_completion'],
    },
    {
        'theory_id': 'P_loop_quantum_gravity',
        'label': 'Loop Quantum Gravity',
        'priority': 5,
        'phase': 'high_speculation',
        'family': 'gravity',
        'domain_hint': 'loop/spin-network gravity variants',
        'suggested_mechanism_axes': ['spin-network geometry', 'background independence', 'discrete area/volume'],
        'suggested_observables': ['geometric spectra', 'background-free closure', 'continuum recovery'],
        'theory_specific_witnesses': ['W_background_independence', 'W_loop_area_spectrum', 'W_continuum_recovery'],
    },
    {
        'theory_id': 'P_string_theory',
        'label': 'String Theory',
        'priority': 6,
        'phase': 'high_speculation',
        'family': 'unification',
        'domain_hint': 'extended-object and compactification families',
        'suggested_mechanism_axes': ['extended object dynamics', 'higher-dimensional projection', 'compactification/readout'],
        'suggested_observables': ['low-energy effective sectors', 'compactification residues', 'unification constraints'],
        'theory_specific_witnesses': ['W_extended_object', 'W_compactification_projection', 'W_unification_support'],
    },
]


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def build_schema(handoff: dict[str, Any], epoch5: dict[str, Any]) -> dict[str, Any]:
    basis = list(handoff['cross_domain_object']['shared_mechanism'].keys())
    q_align = list(handoff['cross_domain_object']['quotient_map_fields'])
    return {
        'schema': 'pie_theory_packet_schema_v0_2',
        'epoch': 5,
        'epoch_5_open': bool(epoch5['epoch_5_open']),
        'parent_object': 'M_star',
        'parent_core': CURRENT_CORE.name,
        'pressure_source': str(PRESSURE_MD),
        'packet_equation': 'P_k = (D_k,A_k,L_k,X_k,Pi_k,O_k,G_k,U_k,B_k,C_k,rho_k,W_k,Prov_k,lambda_k)',
        'import_loss_equation': 'I_k = (Z_k,rho_iota_k,R_k,Prov_iota_k)',
        'common_space_equation': 'P_k -> iota_k -> X_common -> Q_align -> Z_k -> Inv(H_k^common)',
        'class_test_equation': 'P_i ~ P_j iff ImportOK_i = ImportOK_j = 1 and ||Delta_M|| <= eps_M and D_H^inv <= eps_H and W^- = 0',
        'mechanism_basis': basis,
        'quotient_fields': q_align,
        'required_sections': [
            {'name': 'theory_id', 'type': 'string', 'role': 'stable packet id'},
            {'name': 'label', 'type': 'string', 'role': 'human-readable theory label'},
            {'name': 'family', 'type': 'string', 'role': 'broad import family'},
            {'name': 'import_priority', 'type': 'integer', 'role': 'ordering in Epoch 5 build-up'},
            {'name': 'import_phase', 'type': 'string', 'role': 'near_observable / structural_bridge / high_speculation'},
            {'name': 'status', 'type': 'string', 'role': 'scaffold / grounded / admitted / compared'},
            {'name': 'D_k', 'type': 'object', 'role': 'domain, scale, regime, declared scope'},
            {'name': 'A_k', 'type': 'object', 'role': 'primitive assumptions and admitted starting objects'},
            {'name': 'L_k', 'type': 'object', 'role': 'core laws, action, update law, or operator family'},
            {'name': 'X_k', 'type': 'object', 'role': 'state-bearing objects and state space'},
            {'name': 'Pi_k', 'type': 'object', 'role': 'projection, measurement, and readout route'},
            {'name': 'O_k', 'type': 'object', 'role': 'structural and empirical observables'},
            {'name': 'G_k', 'type': 'object', 'role': 'symmetries, gauge freedoms, quotient structure'},
            {'name': 'U_k', 'type': 'object', 'role': 'units, dimensions, normalization, coordinates'},
            {'name': 'B_k', 'type': 'object', 'role': 'boundaries, limits, low-energy recovery, validity conditions'},
            {'name': 'C_k', 'type': 'object', 'role': 'closure, admissibility, and selection rules'},
            {'name': 'rho_k', 'type': 'object', 'role': 'residue, failure, mismatch, unresolved structure rules'},
            {'name': 'W_k', 'type': 'object', 'role': 'agreement, split, non-comparability, and scope witnesses'},
            {'name': 'Prov_k', 'type': 'object', 'role': 'source ancestry and transformation receipts'},
            {'name': 'lambda_k', 'type': 'object', 'role': 'ontology/story labels as quotient-only metadata'},
            {'name': 'I_k', 'type': 'object', 'role': 'import-loss receipt and recovery contract'},
            {'name': 'audit_hooks', 'type': 'object', 'role': 'common-space, comparator, Hessian, and gate hooks'},
            {'name': 'admission_state', 'type': 'object', 'role': 'typed gate booleans from import through reuse'},
        ],
        'packet_template': {
            'schema': 'pie_theory_packet_v0_2',
            'theory_id': '',
            'label': '',
            'family': '',
            'import_priority': 0,
            'import_phase': '',
            'status': 'SCAFFOLD_ONLY',
            'D_k': {
                'declared_scope': '',
                'regime': '',
                'scale': '',
                'domain_exclusions': [],
            },
            'A_k': {
                'primitive_assumptions': [],
                'starting_objects': [],
                'admitted_defaults_forbidden': True,
            },
            'L_k': {
                'core_law_statements': [],
                'action_or_update_law': [],
                'operator_family': [],
            },
            'X_k': {
                'state_objects': [],
                'state_space': [],
                'degrees_of_freedom': [],
            },
            'Pi_k': {
                'projection_route': [],
                'measurement_route': [],
                'readout_route': [],
            },
            'O_k': {
                'structural_observables': [],
                'empirical_observables': [],
                'surrogate_observables': [],
            },
            'G_k': {
                'symmetries': [],
                'gauge_freedoms': [],
                'quotient_structure': [],
            },
            'U_k': {
                'unit_system': '',
                'dimension_conventions': [],
                'normalization_conventions': [],
                'coordinate_conventions': [],
            },
            'B_k': {
                'validity_domain': [],
                'limits': [],
                'low_energy_recovery': [],
                'boundary_conditions': [],
            },
            'C_k': {
                'closure_rule': [],
                'admissibility_rule': [],
                'selection_rule': [],
            },
            'rho_k': {
                'residue_rule': [],
                'mismatch_rule': [],
                'unresolved_structure_rule': [],
            },
            'W_k': {
                'agreement_witnesses': [],
                'split_witnesses': [],
                'noncomparability_witnesses': [],
                'scope_witnesses': [],
            },
            'Prov_k': {
                'source_receipts': [],
                'transformation_receipts': [],
                'ancestry_notes': [],
            },
            'lambda_k': {field: 'unassigned' for field in q_align},
            'I_k': {
                'partial_embedding': 'iota_k : P_k -> X_common',
                'common_space_image': [],
                'import_residue': [],
                'recovery_map': [],
                'provenance_receipt': [],
                'recoverability_contract': 'R_k(iota_k(P_k), rho_iota_k) ~= P_k',
            },
            'audit_hooks': {
                'compare_target': 'M_star',
                'common_space_parent': 'M_star',
                'required_basis': basis,
                'hessian_invariants': ['rank', 'signature', 'nullity', 'spectrumBands', 'eigenspaceStructure'],
                'requires_import_ok': True,
                'requires_hessian_audit': True,
                'requires_nonquotient_witness_test': True,
            },
            'admission_state': {
                'SourceGrounded_k': False,
                'Typed_k': False,
                'UnitsExplicit_k': False,
                'ScopeExplicit_k': False,
                'Recoverable_k': False,
                'ProvenancePreserved_k': False,
                'NoncollapsePreserved_k': False,
                'ImportOK_k': False,
                'PacketAdmissionOK_k': False,
                'ComparatorAdmissionOK_k': False,
                'HessianAdmissionOK_k': False,
                'ClassPromotionOK_k': False,
                'ReuseOK_k': False,
                'ExternalAuditReady_k': False,
            },
        },
    }


def build_contract(schema_payload: dict[str, Any]) -> dict[str, Any]:
    return {
        'schema': 'pie_epoch_5_import_contract_v0_1',
        'epoch': 5,
        'parent_object': schema_payload['parent_object'],
        'import_invariant': 'translation may compress structure, but it may not silently destroy distinction',
        'import_loss_receipt': {
            'equation': 'I_k = (Z_k, rho_iota_k, R_k, Prov_iota_k)',
            'common_space_image': 'Z_k = Q_align(iota_k(P_k))',
            'recovery_requirement': 'R_k(iota_k(P_k), rho_iota_k) ~= P_k',
            'unmapped_rule': 'Unmapped(x) => rho_iota_k(x), not x = 0',
        },
        'gates': {
            'ImportOK_k': 'S_k and T_k and D_units_k and D_scope_k and R_recover_k and P_provenance_k and N_noncollapse_k',
            'PacketAdmissionOK_k': 'ImportOK_k and SourceGrounded_k and RecoveryDemonstrated_k',
            'ComparatorAdmissionOK_ij': 'PacketAdmissionOK_i and PacketAdmissionOK_j and AlignmentTyped_ij',
            'HessianAdmissionOK_ij': 'ComparatorAdmissionOK_ij and CoordinateAuditOK_ij and GaugeAuditOK_ij and NormalizationAuditOK_ij',
            'ClassPromotionOK': 'EquivalenceRelationChecked and AllSplitsReceipted and AllResidueCarried and NoFalseUniqueness',
            'ReuseOK': 'CompatibilityTyped and ProvenancePreserved and RecoveryPreserved and NoSilentHybridization',
            'ExternalAuditReady': 'ReplayBundleComplete and SourceReceiptsComplete and TransformReceiptsComplete and DisagreementSchemaPresent',
        },
        'forbidden_promotions': [
            'False import completion',
            'False ontology collapse',
            'False comparison',
            'Coordinate Hessian artifacts',
            'Story contamination',
            'Scope erasure',
            'Majority truth',
            'Shared-bias inflation',
            'Synthetic hybridization',
        ],
        'hessian_invariant_basis': ['rank', 'signature', 'nullity', 'spectrumBands', 'eigenspaceStructure'],
        'pullback_rule': 'H_k_common = J_k^T H_k J_k, with extra connection/nonstationary terms carried explicitly when needed',
    }


def build_witness_registry(schema_payload: dict[str, Any]) -> dict[str, Any]:
    return {
        'schema': 'pie_theory_witness_registry_v0_2',
        'epoch': 5,
        'parent_object': 'M_star',
        'quotient_fields': schema_payload['quotient_fields'],
        'witness_families': {
            'W_plus': {
                'meaning': 'shared recoverable mechanism under declared comparator',
                'required_receipt_fields': ['theories', 'domain', 'operator', 'projection', 'source', 'residue'],
            },
            'W_minus': {
                'meaning': 'non-quotient separating witness',
                'required_receipt_fields': ['theories', 'separating_feature', 'domain', 'projection', 'residue'],
            },
            'W_perp': {
                'meaning': 'current language cannot lawfully compare the relevant structures',
                'required_receipt_fields': ['theories', 'blocking_layer', 'missing_language', 'residue'],
            },
            'W_D': {
                'meaning': 'apparent disagreement belongs to different domains or regimes',
                'required_receipt_fields': ['theories', 'domain_i', 'domain_j', 'scope_boundary'],
            },
        },
        'common_witnesses': [
            {'id': 'W_projection_bridge', 'family': 'W_plus', 'kind': 'mechanism', 'question': 'How does the theory project full state into observable state?'},
            {'id': 'W_readability_null', 'family': 'W_plus', 'kind': 'mechanism', 'question': 'Can unreadable structure be non-absent?'},
            {'id': 'W_lawful_comparator', 'family': 'W_plus', 'kind': 'mechanism', 'question': 'What transport/alignment makes states lawfully comparable?'},
            {'id': 'W_hessian_response', 'family': 'W_plus', 'kind': 'curvature', 'question': 'What local perturbation geometry does the theory induce?'},
            {'id': 'W_carry_residue', 'family': 'W_plus', 'kind': 'closure', 'question': 'What lawful remainder persists after imperfect cancellation?'},
            {'id': 'W_closure_selection', 'family': 'W_plus', 'kind': 'closure', 'question': 'How are stable admissible states selected?'},
            {'id': 'W_epoch_reseed', 'family': 'W_plus', 'kind': 'succession', 'question': 'How does lawful successor state inherit or reseed prior structure?'},
            {'id': 'W_counterfactual_branching', 'family': 'W_plus', 'kind': 'branching', 'question': 'Can the theory support alternative lawful lanes?'},
            {'id': 'W_sky_structure_compare', 'family': 'W_plus', 'kind': 'observable', 'question': 'Can the theory face H0/S8/baryon/sky structure witnesses?'},
            {'id': 'W_constants_anchor_reuse', 'family': 'W_plus', 'kind': 'observable', 'question': 'Can constants be seated as derived/readout-facing rather than arbitrary imports?'},
            {'id': 'W_constraint_admissibility', 'family': 'W_plus', 'kind': 'admissibility', 'question': 'What distinguishes allowed from disallowed states?'},
        ],
        'split_witnesses': [
            {'id': 'W_background_expansion', 'family': 'W_minus', 'kind': 'cosmology', 'question': 'What is the explicit expansion/background law?'},
            {'id': 'W_dark_sector_primitive', 'family': 'W_minus', 'kind': 'cosmology', 'question': 'Is dark sector primitive, effective, or derived?'},
            {'id': 'W_structure_growth', 'family': 'W_minus', 'kind': 'cosmology', 'question': 'How does structure growth arise under perturbation?'},
            {'id': 'W_gauge_sector_inventory', 'family': 'W_minus', 'kind': 'particle', 'question': 'How is gauge inventory and matter coupling typed?'},
            {'id': 'W_renormalization_flow', 'family': 'W_minus', 'kind': 'particle', 'question': 'How does scale dependence or RG closure work?'},
            {'id': 'W_mass_generation', 'family': 'W_minus', 'kind': 'particle', 'question': 'What seats mass or hierarchy generation?'},
            {'id': 'W_feedback_selection', 'family': 'W_minus', 'kind': 'systems', 'question': 'How do feedback and selection generate lawful persistence?'},
            {'id': 'W_state_transition_closure', 'family': 'W_minus', 'kind': 'systems', 'question': 'How is state-transition closure typed?'},
            {'id': 'W_error_carry', 'family': 'W_minus', 'kind': 'systems', 'question': 'How does the system carry and reuse mismatch?'},
            {'id': 'W_quantization_primitive', 'family': 'W_minus', 'kind': 'gravity', 'question': 'What exactly is quantized?'},
            {'id': 'W_low_energy_recovery', 'family': 'W_minus', 'kind': 'gravity', 'question': 'How does low-energy classical recovery occur?'},
            {'id': 'W_uv_completion', 'family': 'W_minus', 'kind': 'gravity', 'question': 'How is UV inconsistency resolved or deferred?'},
            {'id': 'W_background_independence', 'family': 'W_minus', 'kind': 'gravity', 'question': 'Is the geometry background-free or background-seated?'},
            {'id': 'W_loop_area_spectrum', 'family': 'W_minus', 'kind': 'gravity', 'question': 'Are discrete area/volume spectra structurally essential?'},
            {'id': 'W_continuum_recovery', 'family': 'W_minus', 'kind': 'gravity', 'question': 'How does discrete structure recover continuum readout?'},
            {'id': 'W_extended_object', 'family': 'W_minus', 'kind': 'unification', 'question': 'Are strings/branes extended primitives or derived faces?'},
            {'id': 'W_compactification_projection', 'family': 'W_minus', 'kind': 'unification', 'question': 'How do higher-dimensional degrees project into lower readout?'},
            {'id': 'W_unification_support', 'family': 'W_minus', 'kind': 'unification', 'question': 'What mechanism unifies sectors without mere label collapse?'},
        ],
        'noncomparability_rule': 'If coordinate, gauge, or normalization alignment cannot be established, return W_perp rather than a numeric distance.',
        'scope_rule': 'If disagreement belongs to distinct regimes or validity domains, return W_D rather than a global split.',
        'split_rule': 'Split only when a witness survives Q_align and produces either nu > 0, Delta_M != 0, or D_H^inv > eps_H.',
        'import_phases': [
            {'phase': 'near_observable', 'goal': 'seat theories already touching current constants, anomaly, and sky lanes'},
            {'phase': 'structural_bridge', 'goal': 'seat theories that may match the outer-half mechanism without direct physics closure'},
            {'phase': 'high_speculation', 'goal': 'seat proposals that likely require stronger transport, projection, or import residue witnesses'},
        ],
    }


def build_packet(spec: dict[str, Any], schema_payload: dict[str, Any]) -> dict[str, Any]:
    packet = copy.deepcopy(schema_payload['packet_template'])
    packet['theory_id'] = spec['theory_id']
    packet['label'] = spec['label']
    packet['family'] = spec['family']
    packet['import_priority'] = spec['priority']
    packet['import_phase'] = spec['phase']
    packet['D_k']['declared_scope'] = spec['domain_hint']
    packet['D_k']['regime'] = spec['phase']
    packet['O_k']['empirical_observables'] = list(spec['suggested_observables'])
    packet['W_k']['split_witnesses'] = list(spec['theory_specific_witnesses'])
    packet['Prov_k']['ancestry_notes'] = [
        'Populate from source-backed receipts before any class-membership claim.',
        'Do not collapse mechanism and ontology story during import.',
        'Add non-quotient split witnesses before final tournament placement.',
    ]
    packet['L_k']['operator_family'] = list(spec['suggested_mechanism_axes'])
    packet['lambda_k']['scope_label'] = 'candidate'
    return packet


def render_schema_md(schema_payload: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_EPOCH_5_THEORY_PACKET_SCHEMA_v0_2',
        '',
        r'\[',
        r'\mathcal P_k=(D_k,A_k,L_k,X_k,\Pi_k,O_k,G_k,U_k,B_k,C_k,\rho_k,W_k,\operatorname{Prov}_k,\lambda_k)',
        r'\]',
        '',
        r'\[',
        r'\mathcal I_k=(Z_k,\rho_{\iota_k},R_k,\operatorname{Prov}_{\iota_k})',
        r'\]',
        '',
        r'\[',
        r'\mathcal P_k\to \iota_k\to X_{\rm common}\to Q_{\rm align}\to Z_k\to \operatorname{Inv}(H_k^{\rm common})',
        r'\]',
        '',
        r'\[',
        r'P_i\sim P_j\iff \operatorname{ImportOK}_i=\operatorname{ImportOK}_j=1\ \land\ \|\Delta M\|\le \epsilon_M\ \land\ D_H^{\rm inv}\le \epsilon_H\ \land\ W^-_{ij}=0',
        r'\]',
        '',
        f"- parent_object: {schema_payload['parent_object']}",
        f"- parent_core: {schema_payload['parent_core']}",
    ])


def render_contract_md(contract: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_EPOCH_5_IMPORT_CONTRACT_v0_1',
        '',
        r'\[',
        r'\mathcal I_k=(Z_k,\rho_{\iota_k},R_k,\operatorname{Prov}_{\iota_k})',
        r'\]',
        '',
        r'\[',
        r'R_k(\iota_k(\mathcal P_k),\rho_{\iota_k})\simeq \mathcal P_k',
        r'\]',
        '',
        r'\[',
        r'\operatorname{ImportOK}_k = S_k\land T_k\land D_k^{\rm units}\land D_k^{\rm scope}\land R_k^{\rm recover}\land P_k^{\rm provenance}\land N_k^{\rm noncollapse}',
        r'\]',
        '',
        f"- forbidden_promotions: {', '.join(contract['forbidden_promotions'])}",
    ])


def render_witness_md(registry: dict[str, Any]) -> str:
    return '\n'.join([
        '# PIE_EPOCH_5_THEORY_WITNESS_REGISTRY_v0_2',
        '',
        r'\[',
        r'W^+_{ij}: \text{shared recoverable mechanism}',
        r'\]',
        '',
        r'\[',
        r'W^-_{ij}: \text{non-quotient separating witness}',
        r'\]',
        '',
        r'\[',
        r'W^\perp_{ij}: \text{current language cannot lawfully compare}',
        r'\]',
        '',
        r'\[',
        r'W^D_{ij}: \text{apparent disagreement belongs to different domains}',
        r'\]',
        '',
        f"- common_witness_count: {len(registry['common_witnesses'])}",
        f"- split_witness_count: {len(registry['split_witnesses'])}",
    ])


def render_index_md(index_payload: dict[str, Any]) -> str:
    labels = ', '.join(item['label'] for item in index_payload['packets'])
    return '\n'.join([
        '# THEORY_IMPORT_PACKET_INDEX_v0_2',
        '',
        r'\[',
        rf'\operatorname{{PacketCount}}={index_payload["packet_count"]}',
        r'\]',
        '',
        r'\[',
        rf'\mathcal P_{{\rm import}}=\{{{labels}\}}',
        r'\]',
        '',
        f"- import_order: {', '.join(index_payload['import_order'])}",
    ])


def render_scaffold_md(receipt: dict[str, Any]) -> str:
    return '\n'.join([
        '# EPOCH_5_THEORY_IMPORT_SCAFFOLD_v0_2',
        '',
        r'\[',
        rf'\operatorname{{Epoch5Open}}={1 if receipt["epoch_5_open"] else 0},\qquad \operatorname{{PacketCount}}={receipt["packet_count"]},\qquad \operatorname{{WitnessCount}}={receipt["witness_count"]}',
        r'\]',
        '',
        r'\[',
        r'\text{import theory}\to\text{type packet}\to\text{demonstrate recoverability}\to\text{admit comparator}\to\text{run invariant Hessian audit}\to\text{classify or split}',
        r'\]',
        '',
        f"- improvements: {', '.join(receipt['improvements'])}",
        f"- next_pressure: {receipt['next_pressure']}",
    ])


def mirror_outputs() -> None:
    if EPOCH5_MIRROR.exists():
        shutil.rmtree(EPOCH5_MIRROR)
    shutil.copytree(OUT_DIR, EPOCH5_MIRROR)


def main() -> None:
    epoch5 = read_json(EPOCH5_OPEN_JSON)
    handoff = read_json(HANDOFF_JSON)

    schema_payload = build_schema(handoff, epoch5)
    contract = build_contract(schema_payload)
    registry = build_witness_registry(schema_payload)

    packets = []
    for spec in sorted(THEORY_SPECS, key=lambda item: item['priority']):
        packet = build_packet(spec, schema_payload)
        packet_path = CAND_DIR / f"{spec['theory_id']}_v0_2.json"
        write_json(packet_path, packet)
        packets.append({
            'theory_id': spec['theory_id'],
            'label': spec['label'],
            'priority': spec['priority'],
            'phase': spec['phase'],
            'packet_path': str(packet_path),
        })

    index_payload = {
        'schema': 'theory_import_packet_index_v0_2',
        'epoch': 5,
        'parent_object': 'M_star',
        'packet_count': len(packets),
        'packets': packets,
        'import_order': [item['label'] for item in sorted(packets, key=lambda item: item['priority'])],
    }

    receipt = {
        'schema': 'epoch_5_theory_import_scaffold_v0_2',
        'epoch': 5,
        'epoch_5_open': bool(epoch5['epoch_5_open']),
        'parent_object': 'M_star',
        'parent_core': CURRENT_CORE.name,
        'pressure_source': str(PRESSURE_MD),
        'packet_schema_path': str(SCHEMA_JSON),
        'witness_registry_path': str(WITNESS_JSON),
        'import_contract_path': str(CONTRACT_JSON),
        'packet_index_path': str(INDEX_JSON),
        'packet_count': len(packets),
        'witness_count': len(registry['common_witnesses']) + len(registry['split_witnesses']),
        'import_order': index_payload['import_order'],
        'improvements': [
            'expanded D/A/L/X/Pi/O/G/U/B/C/rho/W/Prov/lambda packet fields',
            'import-loss receipt I_k and recovery contract',
            'explicit ImportOK / PacketAdmissionOK / ComparatorAdmissionOK / HessianAdmissionOK gates',
            'typed W_plus / W_minus / W_perp / W_D witness families',
            'invariant Hessian basis instead of raw matrix-only compare',
            'forbidden-promotion contract from the Epoch 5 pressure note',
        ],
        'phases': registry['import_phases'],
        'first_targets': ['LambdaCDM', 'Standard Model'],
        'structural_bridge_target': ['Systems Theory'],
        'high_speculation_targets': ['Quantum Gravity (generic)', 'Loop Quantum Gravity', 'String Theory'],
        'next_pressure': 'Populate source-backed LambdaCDM and Standard Model packets under ImportOK_k, then build the first import-loss receipts before any class-membership claim.',
        'reason': 'Epoch 5 scaffold now matches the compiler-boundary pressure more closely and forbids premature theory comparison before recoverability is demonstrated.',
    }

    write_json(SCHEMA_JSON, schema_payload)
    write_text(SCHEMA_MD, render_schema_md(schema_payload) + '\n')
    write_json(CONTRACT_JSON, contract)
    write_text(CONTRACT_MD, render_contract_md(contract) + '\n')
    write_json(WITNESS_JSON, registry)
    write_text(WITNESS_MD, render_witness_md(registry) + '\n')
    write_json(INDEX_JSON, index_payload)
    write_text(INDEX_MD, render_index_md(index_payload) + '\n')
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_scaffold_md(receipt) + '\n')
    mirror_outputs()

    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()



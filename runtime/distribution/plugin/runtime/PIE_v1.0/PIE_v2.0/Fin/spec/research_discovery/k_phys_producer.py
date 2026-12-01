"""Realize a scoped K_phys transformation filter on actual coupled constructions.

Numeric tolerance is floating-point reconstruction tolerance, not a physical fit
threshold. Candidate/physical disagreement is retained, never used as admission.
"""
from pathlib import Path
from copy import deepcopy
import ast
import hashlib
import json
import math
import sys
import z3

HERE = Path(__file__).resolve().parent
PILE = HERE.parents[1]
ROOT = PILE.parents[2]


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def equal(a, b):
    return math.isclose(a, b, rel_tol=1e-11, abs_tol=0)


def check_sources(bindings):
    return [b['source_id'] for b in bindings
            if not Path(b['path']).is_file() or digest(b['path']) != b['sha256']]


def literal_inputs(path):
    main = next(n for n in ast.parse(Path(path).read_text(encoding='utf-8')).body
                if isinstance(n, ast.FunctionDef) and n.name == 'main')
    return {target.id: n.value.value for n in main.body
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
            for target in n.targets if isinstance(target, ast.Name)}


def load_inputs(bindings):
    stale = check_sources(bindings)
    if stale:
        raise ValueError('SOURCE_CHANGED: '+', '.join(stale))
    byid = {b['source_id']: Path(b['path']) for b in bindings}
    telemetry = read(byid['telemetry'])['natural_constants']
    coordinates = telemetry['anchor_basis']
    source = literal_inputs(byid['em_experiment'])
    raw = telemetry['raw_constants']
    return dict(n=11, k=5, orbit=2*math.pi, beta=coordinates['beta'],
        omega_retained=2640/2641, rho=1/2641,
        epsilon=coordinates['epsilon'], omega_q=coordinates['q_Q_0_scalars']['Omega'],
        s0=coordinates['q_Q_0_scalars']['s0'], C=telemetry['normalization_anchor']['C_constants'],
        raw_reference=dict(alpha=1/raw['alpha_inv']['value'], r=raw['proton_electron_ratio']['value']),
        mass_ratio_comparator=raw['proton_electron_ratio']['comparison_value'],
        physical=dict(k=source['coulomb_k_n_m2_c2'], e=source['elementary_charge_c'],
            G=source['gravitational_g_m3_kg_s2'], mp=source['proton_mass_kg'],
            hbar=source['hbar_j_s'], c=source['speed_of_light_m_s']),
        unit_scale=1., q_bridge_available=True, binding_policy='FIXED_ARCHIVED_COMPARATORS',
        provenance_residue=['q_Q scalar producer not derived here',
            'external electron/Planck bridge; no independent physical realization witness',
            'baseline hierarchy mismatch is carried, not fitted'])


def construct(inputs):
    """Rebuild both routes from coordinates; no caller-supplied passed flags."""
    x = deepcopy(inputs)
    n, k = x['n'], x['k']
    S, I, R = k*k, 2*k*(n-k), (n-k)**2
    beta, omega = x['beta'], x['omega_retained']
    alpha_raw = 11*beta/(4*x['orbit']*omega)
    r_raw = x['omega_q']/x['epsilon']*(1+beta/4)*(1+x['s0']*beta/44)
    # Optional law-breaking interventions are explicit post-construction changes.
    alpha = alpha_raw*x.get('alpha_factor', 1.)
    r = r_raw*x.get('mass_factor', 1.)
    p, u = x['physical'], x['unit_scale']
    # Change kg-based mass/force coordinates to a unit u times smaller.
    mp, G, hbar, coulomb = p['mp']*u, p['G']/u, p['hbar']*u, p['k']*u
    mpl = math.sqrt(hbar*p['c']/G)
    physical_alpha = coulomb*p['e']**2/(hbar*p['c'])
    physical_force = coulomb*p['e']**2/(G*mp**2)
    q = (mp/mpl)/x['mass_ratio_comparator'] if x['q_bridge_available'] else None
    if q is not None:
        q *= x.get('q_factor', 1.)
    force = alpha/(r*q)**2 if q is not None else None
    candidate_log = 36+11/(2*I)+math.log10(1+8*beta*beta/5)
    return dict(inputs=x, carrier=dict(S=S, I=I, R=R),
        raw=dict(alpha=alpha_raw, r=r_raw), alpha=alpha, r=r, q=q,
        force=force, candidate_log=candidate_log,
        k_phys_recovered=(11/(4*alpha))/(x['orbit']/beta),
        physical=dict(alpha=physical_alpha, force=physical_force),
        log_residual=None if force is None else math.log10(force)-candidate_log,
        comparator_log_residual=math.log10(physical_force)-candidate_log)


def evaluate(base, candidate):
    """Separate known failures from missing information on a declared invariant."""
    x, c = candidate['inputs'], candidate['carrier']
    checks = {
        'rank_carrier': x['n'] == 11 and x['k'] in (5, 6) and c['S']+c['I']+c['R'] == 121,
        'support_beta': equal(x['beta'], 1/c['I']),
        'retained_integer_route': equal(x['omega_retained'], 44*c['I']/(44*c['I']+1)),
        'whole_and_residue': equal(x['omega_retained']+x['rho'], 1.),
        'retained_domain': 0 < x['omega_retained'] <= 1 and x['rho'] >= 0,
        'orbit_closure': equal(x['orbit'], 2*math.pi),
        'fine_structure_route': equal(candidate['k_phys_recovered'], x['omega_retained']),
        'mass_branch_generated': equal(candidate['r'], candidate['raw']['r']),
        'fixed_comparator': candidate['physical'] == base['physical'] or
            all(equal(candidate['physical'][k], base['physical'][k]) for k in ('alpha','force')),
        'no_bridge_retuning': x.get('q_factor', 1.) == 1.,
        'same_alpha_readout': equal(candidate['alpha'], base['alpha']),
        'same_force_readout': None if candidate['force'] is None else equal(candidate['force'], base['force']),
    }
    failed = [k for k, v in checks.items() if v is False]
    missing = [k for k, v in checks.items() if v is None]
    status = ('REJECTED_FOR_DECLARED_CONSTRUCTION' if failed else
              'NEEDS_BINDINGS' if missing else 'ADMISSIBLE_ON_TESTED_FACE')
    return dict(status=status, checks=checks, failed_relations=failed, unresolved_relations=missing,
        physical_agreement_certified=False,
        scope='K_PHYS_COUPLED_CONSTRUCTION_ADMISSIBILITY_NOT_UNIVERSAL_PHYSICAL_CERTIFICATION',
        consequences=dict(alpha_factor=candidate['alpha']/base['alpha'],
            force_factor=None if candidate['force'] is None else candidate['force']/base['force'],
            log_residual=candidate['log_residual'],
            comparator_log_residual=candidate['comparator_log_residual'],
            k_phys_recovered=candidate['k_phys_recovered']),
        residue=x['provenance_residue'] + missing)


def transformations(original):
    cases = []
    def case(name, changes, intent):
        x = deepcopy(original)
        x.update(changes)
        cases.append(dict(identity=name, input=x, intent=intent))
    case('identity', {}, 'positive control')
    case('complement_fixed_EM_channel', {'k':6}, 'exchange S/R while retaining this explicitly selected EM export channel')
    case('mass_unit_kg_to_g', {'unit_scale':1000.}, 'transport all mass/force unit coordinates together')
    case('drop_orbit_closure', {'orbit':1.}, 'algebraic alpha/Omega equality survives but the physical readout changes')
    case('erase_carried_residue', {'rho':0.}, 'test loss of the unretained face')
    case('promote_retained_face_to_whole', {'omega_retained':1., 'rho':0.}, 'whole sum survives but integer and physical construction change')
    case('uncoupled_beta_change', {'beta':original['beta']*1.01}, 'test support and physical consequences of a counted-floor change')
    case('merge_two_Omega_objects', {'omega_q':original['omega_retained']}, 'test symbol-name merger across distinct scalar roles')
    case('archived_C_normalization', {'alpha_factor':original['C'], 'mass_factor':original['C']}, 'existing postprocessor; not assumed to preserve the raw construction')
    case('missing_mass_bridge', {'q_bridge_available':False}, 'keep the unsupported physical readout open')
    # A deliberately compensating negative preserves both scalar readouts. It
    # must still fail the structural/provenance face, never repair its comparator.
    x = deepcopy(original)
    x['beta'] *= 1.01
    x['omega_retained'] *= 1.01
    x['rho'] = 1-x['omega_retained']
    base, altered = construct(original), construct(x)
    x['q_factor'] = math.sqrt(altered['force']/base['force'])
    cases.append(dict(identity='scalar_camouflage_with_retuning', input=x,
                      intent='preserve alpha/F by changing the anchored bridge; should be refused'))
    return cases


def symbolic_response():
    a, b, o, r, q = z3.Reals('alpha_factor beta_factor omega_factor mass_factor bridge_factor')
    s = z3.Solver()
    s.add(a>0,b>0,o>0,r>0,q>0,a*o==b,a==(r*q)**2,
          z3.Not(b==o*(r*q)**2))
    # Same alpha and force do not uniquely identify the generating construction.
    underdetermined = z3.Solver()
    underdetermined.add(a>0,b>0,o>0,r>0,q>0,a*o==b,a==1,a==(r*q)**2,
                        z3.Or(b!=1,o!=1,r!=1,q!=1))
    return dict(joint_relation='beta_factor/Omega_factor=(mass_factor*bridge_factor)^2',
        compatibility_counterexample=str(s.check()),
        readout_only_nonidentity=str(underdetermined.check()),
        log_response_rows=dict(alpha=[1,-1,0,0], force=[1,-1,-2,-2]),
        coordinates=['log_beta','log_Omega_retained','log_proton_electron_ratio','log_electron_Planck_bridge'],
        interpretation='common rescaling of beta/Omega and reciprocal mass/bridge changes are invisible to these two readouts; construction/source constraints must also travel')


def run(bindings):
    inputs = load_inputs(bindings)
    base = construct(inputs)
    assert equal(base['raw']['alpha'], inputs['raw_reference']['alpha'])
    assert equal(base['raw']['r'], inputs['raw_reference']['r'])
    rows = []
    for item in transformations(inputs):
        candidate = construct(item['input'])
        rows.append(dict(identity=item['identity'], intent=item['intent'],
            construction=candidate, result=evaluate(base,candidate)))
    rejected = [r for r in rows if r['result']['failed_relations']]
    grammar_return = {}
    for row in rejected:
        for relation in row['result']['failed_relations']:
            grammar_return.setdefault(relation, []).append(row['identity'])
    return dict(schema='pie_k_phys_em_gravity_realization_v0_1',
        target='Original K_phys idea: physical construction restricts internal transformations',
        baseline=base, cases=rows, symbolic_response=symbolic_response(),
        grammar_return=grammar_return,
        same_construction_invariants=['raw fine-structure/readout route','whole/retained/residue','rank/counting face','fixed physical comparator and mass bridge'],
        open_relations=['Numeric R^a_i/action realization is not supplied by this readout adapter.',
            'The tested transformation set is finite and declared, not exhaustive.',
            'The external bridge remains externally anchored; its generative ancestry is open.',
            'Generic installed Abstract_Y/inversion/LawBreak composition remains plugin-update work.'],
        authority='EXECUTED_LOCAL_TRANSFORMATION_EXPERIMENT_WITH_SOURCE_BOUND_PARENT')


if __name__ == '__main__':
    bindings = read(HERE/'SOURCE_BINDINGS.json')
    report = run(bindings)
    if '--check' in sys.argv:
        assert report == read(HERE/'RESULTS.json'), 'Result drift'
    else:
        with (HERE/'RESULTS.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(report, indent=2)+'\n')
    print(json.dumps({r['identity']:r['result']['status'] for r in report['cases']}))

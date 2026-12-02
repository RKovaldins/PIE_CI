"""Build the portable K_phys discovery case from its immutable executed parent."""
from pathlib import Path
import hashlib
import json

V2=Path(__file__).resolve().parents[1]
OUT=V2/'Fin/spec/research_discovery'
PARENT=V2/'piles/research_process_discovery_update_v0_1/experiments/k_phys_em_gravity_realization_v0_1'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    (OUT/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def ref(name):return {'path':'./'+name,'sha256':sha(OUT/name)}


def main():
    old=json.loads((PARENT/'MANIFEST.json').read_text())
    assert all(sha(PARENT/r['path'])==r['sha256'] for r in old['members'])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'k_phys_producer.py').write_bytes((PARENT/'k_phys_experiment.py').read_bytes())
    result=json.loads((PARENT/'RESULTS.json').read_text())
    write('k_phys_inputs.json',result['baseline']['inputs'])
    (OUT/'policy.py').write_text('''"""Three-valued admission policy on explicitly computed Boolean faces."""
def admit(values, required):
    selected=[values[name] for name in required]
    return False if False in selected else None if None in selected else True
''',encoding='utf-8')
    names=['support','residue','physical','provenance']
    terms=[{'id':n,'expression':{'op':'eq','args':[{'var':n},True]}} for n in names]
    members={'support':['K_rank_cut','K_omega_admissibility'],
        'residue':['K_doodle_carrier','K_formal_open_boundary'],
        'physical':['K_joint_mass_transport','K_em_gravity_scaling'],
        'provenance':['K_collision_receipt','K_separated_reference']}
    pile=V2/'piles/research_process_discovery_update_v0_1/expansions/em_gravity_collision_v0_3/PILE_SPEC_v0_3.json'
    oldpile=json.loads(pile.read_text());used={x for xs in members.values() for x in xs}
    write('authority.json',{'schema':'pie-discovery-authority-projection-v0.1',
        'origin_pile_sha256':sha(pile),'projection_scope':'Selected resident obligations; full parent remains in the research pile.',
        'residents':[r for r in oldpile['residents'] if r['id'] in used]})
    write('domain.json',{'terms':terms,'variable_meanings':'Boolean groups computed by the bound producer, not NLP-inferred predicates.',
        'scope':'K_phys_coupled_construction','gauge':'computed_test_faces','invariant':'Same source-bound construction and retained mismatch.'})
    vars={'admitted':'Bool',**{n:'Bool' for n in names}}
    common={'scope':'K_phys_coupled_construction','gauge':'computed_test_faces','invariant':'Same source-bound construction and retained mismatch.'}
    ownerfiles=[]
    for identity,indices in [('internal_closure_only',[0]),('physical_scalars_only',[2]),('coupled_K_phys',[0,1,2,3])]:
        rule={'op':'eq','args':[{'var':'admitted'},{'op':'and','args':[terms[i]['expression'] for i in indices]}]}
        write(identity+'.json',{'schema':'pie-runtime-contract-v0.1','identity':identity,
            'description':'Admission rule on explicitly computed domain groups: '+identity,**common,'variables':vars,
            'parents':[ref('domain.json')],'dependencies':[ref('domain.json'),ref('policy.py')],
            'precondition':True,'transition':rule,'consequence':True,
            'trace':{'construction':'Explicit candidate policy on recovered executable checks. Symbolic sufficiency is separate from physical certification.','premises':[]},
            'mechanism':{'steps':[{'identity':'admit','implementation':ref('policy.py'),'symbol':'admit',
                'input_port':'ComputedGroups','output_port':'Admission','precondition':True,'transition':rule,'consequence':True}], 'interfaces':[]}})
        ownerfiles.append(identity+'.json')
    write('request.json',{'variables':vars,**common,'field':[],'formal':[],'context':[],
        'goal':{'op':'implies','args':[{'var':'admitted'},{'op':'and','args':[t['expression'] for t in terms]}]},
        'alternative_ids':['internal_closure_only','physical_scalars_only','coupled_K_phys'],
        'coverage':{'complete':True,'boundary':'Only these three supplied policy candidates over four explicitly computed groups.','source':ref('domain.json')},
        'unencoded_residue':[]})
    write('k_phys_case.json',{'schema':'pie-research-discovery-case-v0.1','request_source':ref('request.json'),
        'owner_sources':[ref(n) for n in ownerfiles],
        'decision_face':{'decision_variable':'admitted','terms':terms},'authority_source':ref('authority.json'),
        'term_residents':members,'observation_adapter':'bundled_k_phys',
        'observation_inputs':ref('k_phys_inputs.json'),'observation_producer':ref('k_phys_producer.py'),
        'observation_groups':{
            'support':['rank_carrier','support_beta','retained_integer_route','orbit_closure'],
            'residue':['whole_and_residue','retained_domain'],
            'physical':['fine_structure_route','same_alpha_readout','same_force_readout'],
            'provenance':['fixed_comparator','no_bridge_retuning','mass_branch_generated']},
        'carried_residue':['Baseline physical mismatch is retained, not fitted.',
            'External mass bridge and q_Q producer ancestry remain open.',
            'Numeric R^a_i/action realization is not supplied by this finite readout case.',
            'Temporal inversion requires a separately bound causal-history face.']})
    write('ORIGIN.json',{'parent_packet_sha256':sha(PARENT/'MANIFEST.json'),
        'producer_sha256':sha(PARENT/'k_phys_experiment.py'),'executed_result_sha256':sha(PARENT/'RESULTS.json'),
        'role':'Portable exact producer copy and frozen inputs from the executed parent; reexecution occurs during ResearchDiscovery.'})
    print(json.dumps({'directory':str(OUT),'members':len(list(OUT.iterdir()))}))


if __name__=='__main__':
    import argparse,sys
    parser=argparse.ArgumentParser();parser.add_argument('--effect-root',type=Path)
    args=parser.parse_args()
    main()
    if args.effect_root:
        effect=args.effect_root.resolve();effect.mkdir(parents=True,exist_ok=True)
        producer={'path':str(Path(__file__).resolve()),'sha256':sha(Path(__file__))}
        bindings=[{'path':str(p.resolve()),'sha256':sha(p)} for p in sorted(OUT.iterdir()) if p.is_file()]
        witness=effect/'EXECUTED_GENERATION.json'
        witness.write_text(json.dumps({'schema':'pie-local-generation-witness-v0.1',
            'producer':producer,'executor':sys.executable,'passed':True,
            'meaning':'This process completed the source-bound example build and bound these actual output bytes; not physical certification.',
            'produced_artifacts':bindings},indent=2)+'\n',encoding='utf-8')
        contract={'schema':'pie-generated-effect-contract-v0.1','producer':producer,
            'outputs':[r['path'] for r in bindings],'output_bindings':bindings,
            'execution_witness':{'path':str(witness),'sha256':sha(witness)}}
        target=effect/'EFFECT_CONTRACT.json';target.write_text(json.dumps(contract,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'producer_effect':{'producer':producer,
            'contract':{'path':str(target),'sha256':sha(target)},'outputs':contract['outputs']}}))

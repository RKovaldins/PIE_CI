"""Recover exact archive excerpts and package declared executable clean faces."""
import copy
import hashlib
import json
from pathlib import Path
import shutil

V2=Path(__file__).resolve().parents[1]
FIELD=V2.parent.parent


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def main():
    folder=V2/'Fin/spec/response_selection';folder.mkdir(parents=True,exist_ok=True)
    origins=[]
    for path,spans in [(FIELD/'Harvey....s/seed transcripts/TYPED_VARIATIONAL_DISTINCTION_ENGINE.md',[(130,162),(415,478),(675,696)]),
                       (FIELD/'ARCHIVE/laikam ir beidzot/jauns/1/fin/Updated_11D_Registry_Compact_Handoff.txt',[(14,17),(35,50),(69,79)])]:
        lines=path.read_text(encoding='utf-8').splitlines()
        origins.append({'title':path.name,'sha256':sha(path),'excerpts':[{'line_span':[a,b],'text':lines[a-1:b]} for a,b in spans]})
    authority={'schema':'pie-response-constraint-face-v0.1','origins':origins,
        'translation_role':'DECLARED_EXECUTABLE_RESTRICTION_OF_SOURCED_CLEAN_FACE_NOT_A_FULL_ACTION_SOLUTION',
        'constraints':[{'id':'clean_anisotropy','parameter':'zeta','polynomial':[{'coefficient':1,'powers':[2]},{'coefficient':-2,'powers':[0]}],
            'source_origin':0,'line_span':[139,150],'meaning':'Clean readout of Z; positive zeta root, not an arbitrary identification of operator and scalar.'},
            {'id':'clean_scale','parameter':'Lambda','polynomial':[{'coefficient':4,'powers':[1]},{'coefficient':-11,'powers':[0]}],
             'source_origin':1,'line_span':[14,16],'meaning':'Archived clean branch premise; not a claim that all later conjugate scale branches are excluded.'}],
        'action_boundary':{'status':'FUNCTIONAL_ACTION_LOCATED_NUMERICAL_PULLBACK_OPEN','equation':'delta S_engine[Xi,R]/delta R=0',
            'required_relations':['BIND_CURVATURE_AND_DISTINCTION_FUNCTIONALS_OF_R','BIND_FIELDS_COUPLINGS_AND_BOUNDARY_DATA','BIND_ACTION_TO_CHOSEN_FINITE_PARAMETER_FAMILY'],
            'construction_blocked':False,'reason':'The sourced clean restriction can be instantiated while the full action pullback remains carried.'}}
    write(folder/'ACTION_AND_CONSTRAINTS.json',authority)
    source=V2/'Fin/spec/observer_mechanisms'
    shutil.copyfile(source/'FORMALISM.json',folder/'FORMALISM.json')
    shutil.copyfile(source/'construct_clean_producer.json',folder/'PRODUCER_TEMPLATE.json')
    base={'schema':'pie-response-selection-case-v0.1','scope':{'domain':'archived_clean_response_selection','basis':'explicit_spatial_chart','units':'dimensionless model coordinates'},
        'sources':[{'path':'./ACTION_AND_CONSTRAINTS.json','sha256':sha(folder/'ACTION_AND_CONSTRAINTS.json')}],
        'authority_source':{'path':'./ACTION_AND_CONSTRAINTS.json','sha256':sha(folder/'ACTION_AND_CONSTRAINTS.json')},
        'producer_template_source':{'path':'./PRODUCER_TEMPLATE.json','sha256':sha(folder/'PRODUCER_TEMPLATE.json')},
        'active_constraints':['clean_anisotropy'],
        'parameter_domains':{'Lambda':{'values':['11/4','11/5']},'zeta':{'derive_from':'clean_anisotropy','controls':[1,'3/2']},'orientation':{'values':[-1,1]}}}
    cases={'broad':base,'clean_branch':copy.deepcopy(base),'orientation_bound':copy.deepcopy(base),'empty':copy.deepcopy(base)}
    for key in ('clean_branch','orientation_bound'):
        cases[key]['active_constraints'].append('clean_scale')
        cases[key]['parameter_domains']['Lambda']={'derive_from':'clean_scale','controls':['11/5']}
    cases['orientation_bound']['parameter_domains']['orientation']={'values':[1]}
    cases['empty']['parameter_domains']['zeta']={'values':[1,'3/2']}
    for name,value in cases.items():write(folder/(name+'.json'),value)
    print(json.dumps({'cases':list(cases),'sources':len(origins),'action_numeric_pullback':'OPEN'}))


if __name__=='__main__':main()

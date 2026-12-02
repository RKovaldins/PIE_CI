"""Package a parameter-only input for the recovered archived clean producer."""
import json
from pathlib import Path

V2=Path(__file__).resolve().parents[1]


def main():
    folder=V2/'Fin/spec/observer_mechanisms'
    original=json.loads((folder/'clean_producer.json').read_text(encoding='utf-8'))
    case={k:original[k] for k in ('scope','sources','frame_axes','coordinate_axes','internal_axes','index_bridge','frame_metric','readouts')}
    case.update(schema='pie-response-producer-case-v0.1',rule='ARCHIVED_CLEAN_DIAGONAL',rule_source_index=0,
        variants=[{'id':'Lambda_A','Lambda':'11/4','zeta':{'sqrt':2},'orientation':1},
                  {'id':'Lambda_B','Lambda':'11/5','zeta':{'sqrt':2},'orientation':1},
                  {'id':'orientation_flip','Lambda':'11/4','zeta':{'sqrt':2},'orientation':-1}],
        carried_residue=['Explicit archived clean rule, spatial chart and metric; no solved variational action is claimed.'])
    target=folder/'construct_clean_producer.json'
    target.write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'case':str(target),'variants':len(case['variants']),'input_response_matrices':False}))


if __name__=='__main__':main()

"""Build portable observer-mechanism examples from attributed archive equations."""
from pathlib import Path
import copy
import hashlib
import json

V2=Path(__file__).resolve().parents[1]
OUT=V2/'Fin/spec/observer_mechanisms'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def ref(name):
    return {'path':'./'+name,'sha256':digest(OUT/name)}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    field=V2.parent.parent
    archive=field/'ARCHIVE/laikam ir beidzot/jauns/1/fin/Updated_11D_Registry_Compact_Handoff.txt'
    lines=archive.read_text(encoding='utf-8-sig').splitlines()
    # Only the short source excerpt travels. The original stays immutable and
    # source identity remains a hash, not a sender path needed at runtime.
    write('FORMALISM.json',{'schema':'pie-observer-formalism-excerpt-v0.1',
        'origin':{'title':archive.name,'sha256':digest(archive),'line_span':[58,80]},
        'source_excerpt':lines[57:80],
        'source_equations':['R^a_i=e^a_mu Pi^mu_i','g_obs_munu=eta_ab e^a_mu e^b_nu','R_clean=diag(Lambda/zeta,Lambda/zeta,Lambda)','g_L/g_T=zeta^2=2'],
        'instantiation_choices':['The clean example uses an explicit identity index bridge in a 3D spatial chart and eta=I. These are declared example choices, not an inferred universal observer.',
                                 'Lambda=11/4, zeta=sqrt(2); the second producer varies Lambda to 11/5, and the third reverses the frame orientation.'],
        'shell_ancestry':{'title':'shell_fermi_quotient_audit_v0_1.json','sha256':digest(V2/'geometry/shell_fermi_quotient_audit_v0_1.json')},
        'shell_equations':['Pplus=(I+J)/2','Pminus=(I-J)/2','full=(Pplus*x,Pminus*x)','visible=Pplus*x'],
        'attribution':'Archive formulas plus explicitly selected finite examples. No action solution, galaxy/civilization encoding or automatic physical interpretation.'})
    scope={'domain':'finite_shell_observer','basis':'fixed_two_sector_chart','units':'dimensionless intensity coordinates'}
    source_terms=[{'coefficient':1,'powers':[2,0]},{'coefficient':-2,'powers':[1,1]},{'coefficient':1,'powers':[0,2]}]
    shell={'schema':'pie-readout-transport-case-v0.1','scope':scope,'sources':[ref('FORMALISM.json')],
        'input_axes':['sector_5','sector_6'],
        'stages':[{'id':'lossless_split','input_axes':['sector_5','sector_6'],'output_axes':['even_5','even_6','odd_5','odd_6'],
            'matrix':[['1/2','1/2'],['1/2','1/2'],['1/2','-1/2'],['-1/2','1/2']]}],
        'visible_rows':[0,1],'residue_rows':[2,3],
        'states':[{'id':'baseline','values':[10,10]},{'id':'redistributed','values':[13,7]},{'id':'extra_even_beacon','values':[11,11]}],
        'probes':[{'id':'source_quadratic','on':'source','terms':source_terms},{'id':'downstream_quadratic','on':'visible','terms':source_terms}],
        'order_test':{'source_terms':source_terms,'visible_terms':source_terms},
        'carried_residue':['Actual galaxy encoding and observer coupling remain separate constructions. Same-shell identity propagation is not replaced by this split.']}
    write('shell_lossless.json',shell)
    erased=copy.deepcopy(shell)
    erased['stages'][0]['output_axes']=['even_5','even_6'];erased['stages'][0]['matrix']=erased['stages'][0]['matrix'][:2];erased['residue_rows']=[]
    write('shell_erasure.json',erased)
    def R(lam):
        transverse={'div':[lam,{'sqrt':2}]}
        return [[transverse,0,0],[0,transverse,0],[0,0,lam]]
    clean={'schema':'pie-response-geometry-case-v0.1','scope':{'domain':'archived_clean_producer','basis':'explicit_spatial_chart','units':'dimensionless normalized model coordinates'},
        'sources':[ref('FORMALISM.json')],'frame_axes':['a_x','a_y','a_z'],'coordinate_axes':['x','y','z'],'internal_axes':['i_x','i_y','i_z'],
        'index_bridge':[[1,0,0],[0,1,0],[0,0,1]],'frame_metric':[[1,0,0],[0,1,0],[0,0,1]],
        'producers':[{'id':'Lambda_A','matrix':R('11/4')},{'id':'Lambda_B','matrix':R('11/5')},{'id':'orientation_flip','matrix':R('-11/4')}],
        'readouts':[{'id':'longitudinal_over_transverse','ratio':[[2,2],[0,0]]},{'id':'transverse_magnitude','component':[0,0]}],
        'carried_residue':['The action selecting R and any spacetime-dependent derivative data are not supplied. The identity bridge is explicit example data.']}
    write('clean_producer.json',clean)
    gap={'schema':'pie-response-geometry-case-v0.1','scope':{'domain':'index_bridge_obstruction','basis':'declared_two_dimensional_chart','units':'dimensionless'},
        'sources':[ref('FORMALISM.json')],'frame_axes':['a_x','a_y'],'coordinate_axes':['x','y'],'internal_axes':['i'],
        'index_bridge':[[1],[0]],'frame_metric':[[1,0],[0,1]],'producers':[{'id':'underdetermined','matrix':[[1],[0]]}],
        'readouts':[{'id':'g_xx','component':[0,0]}]}
    write('bridge_gap.json',gap)
    print(json.dumps({'examples':4,'formalism_source':ref('FORMALISM.json')}))


if __name__=='__main__':
    main()

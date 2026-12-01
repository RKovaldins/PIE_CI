"""Source-bound response -> index bridge -> frame -> metric -> readout.

The formulas instantiate the archived producer route in declared finite charts.
An independent variational solution and a physical observer remain separate inputs.
"""
from .readout_transport import (SCOPE, axes, encoded, gap, load_case, matrix,
    scalar, sp, zero)


def index_pair(value,size):
    if not isinstance(value,list) or len(value)!=2 or any(type(x) is not int or not 0<=x<size for x in value):
        raise ValueError("BIND_METRIC_COMPONENT_INDICES")
    return tuple(value)


def geometry_case(case):
    a,mu,i=[axes(case[k]) for k in ("frame_axes","coordinate_axes","internal_axes")]
    if len(a)!=len(mu):
        raise ValueError("BIND_SQUARE_FRAME_CHART")
    bridge=matrix(case["index_bridge"],len(mu),len(i))
    eta=matrix(case["frame_metric"],len(a),len(a))
    if eta!=eta.T or eta.det()==0:
        raise ValueError("BIND_SYMMETRIC_NONDEGENERATE_FRAME_METRIC")
    producers=case["producers"]
    readouts=case["readouts"]
    if not isinstance(producers,list) or not 1<=len(producers)<=16 or len({p["id"] for p in producers})!=len(producers):
        raise ValueError("BIND_DISTINCT_RESPONSE_PRODUCERS")
    if not isinstance(readouts,list) or not 1<=len(readouts)<=16 or len({r["id"] for r in readouts})!=len(readouts):
        raise ValueError("BIND_DISTINCT_METRIC_READOUTS")
    results=[]
    metrics=[]
    for item in producers:
        R=matrix(item["matrix"],len(a),len(i))
        try:
            eT,parameters=bridge.T.gauss_jordan_solve(R.T)
        except ValueError:
            results.append({"id":item["id"],"status":"INCONSISTENT_INDEX_BRIDGE","required_relation":"BIND_COMPATIBLE_RESPONSE_AND_INDEX_BRIDGE"})
            continue
        if parameters.rows:
            results.append({"id":item["id"],"status":"NEEDS_BINDINGS","required_relation":"BIND_UNIQUE_RESPONSE_FRAME",
                "free_parameter_count":len(parameters),"bridge_rank":int(bridge.rank())})
            continue
        e=eT.T.applyfunc(sp.simplify)
        if not zero(e*bridge-R):
            raise ValueError("INDEX_BRIDGE_RECONSTRUCTION_FAILED")
        g=(e.T*eta*e).applyfunc(sp.simplify)
        if g.det()==0:
            results.append({"id":item["id"],"status":"DEGENERATE_METRIC","frame":encoded(e),"metric":encoded(g),"required_relation":"BIND_NONDEGENERATE_FRAME_OR_DECLARE_DEGENERATE_DOMAIN"})
            continue
        reads={}
        for readout in readouts:
            if ("component" in readout)==("ratio" in readout):
                raise ValueError("BIND_ONE_METRIC_READOUT_KIND")
            if "component" in readout:
                reads[readout["id"]]={"status":"READ","value":scalar(g[index_pair(readout["component"],len(mu))])}
            else:
                pair=readout["ratio"]
                if not isinstance(pair,list) or len(pair)!=2:
                    raise ValueError("BIND_METRIC_RATIO")
                n,d=[g[index_pair(p,len(mu))] for p in pair]
                reads[readout["id"]]={"status":"READ","value":scalar(n/d)} if d!=0 else {"status":"UNREAD_ZERO_DENOMINATOR","required_relation":"BIND_DEFINED_RATIO_DOMAIN"}
        results.append({"id":item["id"],"status":"GEOMETRY_EXECUTED","response":encoded(R),"frame":encoded(e),"metric":encoded(g),
            "metric_determinant":scalar(g.det()),"bridge_reconstruction":True,"readouts":reads})
        metrics.append((item["id"],R,g,reads))
    comparisons=[]
    for j,left in enumerate(metrics):
        for right in metrics[j+1:]:
            comparisons.append({"left":left[0],"right":right[0],"producer_equal":zero(left[1]-right[1]),"metric_equal":zero(left[2]-right[2]),
                "readout_equal":{k:left[3][k]==right[3][k] for k in left[3]},"metric_difference":encoded(right[2]-left[2])})
    unresolved=[{"producer":p["id"],"required_relation":p["required_relation"]} for p in results if p["status"]!="GEOMETRY_EXECUTED"]
    return {"status":"GEOMETRY_EXECUTED" if not unresolved else "GEOMETRY_WITH_OPEN_PRODUCERS","scope":case["scope"],
        "equations":["R=e*Pi","g=e^T*eta*e"],"producers":results,"comparisons":comparisons,
        "next_construction":{"requirements":unresolved,"execution_authorized":False},
        "residue":[*case.get("carried_residue",[]),"No connection/curvature is inferred without derivative data.",
            "The supplied R matrices are not a solved variational action or an automatically derived physical observer."]}


def response_geometry(payload,root,**_):
    try:
        case,source=load_case(payload,root,"pie-response-geometry-case-v0.1")
        return {"port":"ResponseGeometryResult","geometry_processed":True,**geometry_case(case),"case_source":source,"certificate_scope":SCOPE}
    except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as exc:
        return gap("geometry_processed",exc)

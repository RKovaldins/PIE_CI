"""Exact, source-bound finite transport and observer discrimination.

This realizes explicit maps. It does not infer a physical aperture from prose.
The same module is used by native tools, examples and model-side callers.
"""
from __future__ import annotations

import itertools
from pathlib import Path
import re

from .calibration import _read
from .runtime_contracts import file_digest, source_current

try:
    import sympy as sp
except ImportError:
    sp = None

SCOPE = "SOURCE_BOUND_OBSERVER_CONSTRUCTION_NOT_PHYSICAL_CERTIFICATION"
DATA = Path(__file__).resolve().parents[1] / "spec/observer_mechanisms"
MAX_DIM = 8
CASE_FORMS = {
    "readout": {
        "schema": "pie-readout-transport-case-v0.1",
        "required": ["scope", "sources", "input_axes", "stages", "visible_rows", "residue_rows", "states"],
        "scope": {"required": ["domain", "basis", "units"], "meaning": "Caller-declared common coordinates, never inferred or converted."},
        "sources": "1-16 current path/sha256 bindings for the supplied formalism, evidence or model.",
        "stages": "1-8 {id,input_axes,output_axes,matrix}; adjacent axes must match exactly. Matrices have 1-8 rows/columns.",
        "visible_rows": "Distinct final-output row indices. residue_rows must be disjoint and complete the output partition.",
        "states": "2-32 {id,values}; values are vectors on input_axes. Pair comparisons report exact source/visible/residue differences.",
        "probes": "Optional up to 8 {id,on: source|visible,terms:[{coefficient,powers}]}; degree <=4, at most 32 terms. Source probes are not granted to the visible observer.",
        "order_test": "Optional {source_terms,visible_terms}; compare supplied source polynomial with supplied polynomial after the visible map. This tests this factorization, not every possible one.",
        "numbers": "Integer, rational string, or explicit {sqrt:n}, {add:[...]}, {mul:[...]}, {div:[a,b]}, {pow:[a,k]}. No floats, code or arbitrary expression strings.",
    },
    "geometry": {
        "schema": "pie-response-geometry-case-v0.1",
        "required": ["scope", "sources", "frame_axes", "coordinate_axes", "internal_axes", "index_bridge", "frame_metric", "producers", "readouts"],
        "index_bridge": "Pi[coordinate,internal] in R[frame,internal] = e[frame,coordinate] Pi. Must determine e uniquely; no default bridge.",
        "frame_metric": "Explicit symmetric nondegenerate eta on frame_axes; no default signature.",
        "producers": "1-16 {id,matrix} response matrices R on the declared axes.",
        "readouts": "1-16 {id,component:[mu,nu]} or {id,ratio:[[mu,nu],[rho,sigma]]}. A zero denominator remains an unresolved readout.",
        "boundary": "Computes e and g=e^T eta e. Curvature, dynamics, action solution and a physical observer interpretation require their own supplied constructions.",
        "numbers": "Same bounded exact algebraic number grammar as readout cases.",
    },
}


def number(value, depth=0):
    if sp is None:
        raise ValueError("BIND_EXACT_ALGEBRA_RUNTIME: sympy is unavailable")
    if depth > 8:
        raise ValueError("NUMBER_DEPTH_EXCEEDED")
    if type(value) is int:
        if value.bit_length() > 128:
            raise ValueError("NUMBER_APERTURE_EXCEEDED")
        return sp.Integer(value)
    if isinstance(value, str) and len(value) <= 80 and re.fullmatch(r"-?\d+(?:/[1-9]\d*)?", value):
        parts=value.split("/")
        if any(int(p).bit_length()>128 for p in parts):
            raise ValueError("NUMBER_APERTURE_EXCEEDED")
        return sp.Rational(value)
    if isinstance(value, dict) and len(value)==1:
        key,args=next(iter(value.items()))
        if key=="sqrt" and type(args) is int and 0 < args <= 64:
            return sp.sqrt(args)
        if key in ("add","mul") and isinstance(args,list) and 1<=len(args)<=8:
            vals=[number(x,depth+1) for x in args]
            return sp.Add(*vals) if key=="add" else sp.Mul(*vals)
        if key=="div" and isinstance(args,list) and len(args)==2:
            a,b=[number(x,depth+1) for x in args]
            if b==0:
                raise ValueError("ZERO_DENOMINATOR")
            return sp.radsimp(a/b)
        if key=="pow" and isinstance(args,list) and len(args)==2 and type(args[1]) is int and -8<=args[1]<=8:
            a=number(args[0],depth+1)
            if a==0 and args[1]<0:
                raise ValueError("ZERO_DENOMINATOR")
            return sp.radsimp(a**args[1])
    raise ValueError("BIND_EXACT_NUMBER: unsupported scalar grammar")


def scalar(value):
    x=sp.radsimp(sp.simplify(value))
    if x.is_Rational:
        return str(x)
    if x.is_Add:
        return {"add":[scalar(a) for a in x.args]}
    if x.is_Mul:
        return {"mul":[scalar(a) for a in x.args]}
    if x.is_Pow and x.exp==sp.Rational(1,2) and x.base.is_Integer:
        return {"sqrt":int(x.base)}
    if x.is_Pow and x.exp.is_Integer and abs(int(x.exp))<=8:
        return {"pow":[scalar(x.base),int(x.exp)]}
    raise ValueError("UNSUPPORTED_ALGEBRAIC_OUTPUT")


def matrix(value, rows=None, cols=None):
    if not isinstance(value,list) or not 1<=len(value)<=MAX_DIM or not all(isinstance(r,list) for r in value):
        raise ValueError("BIND_BOUNDED_MATRIX")
    width=len(value[0])
    if not 1<=width<=MAX_DIM or any(len(r)!=width for r in value):
        raise ValueError("RAGGED_OR_OVERSIZE_MATRIX")
    if rows is not None and len(value)!=rows or cols is not None and width!=cols:
        raise ValueError("MATRIX_AXIS_MISMATCH")
    return sp.Matrix([[number(x) for x in r] for r in value])


def encoded(m):
    return [[scalar(x) for x in row] for row in m.tolist()]


def axes(value):
    if not isinstance(value,list) or not 1<=len(value)<=MAX_DIM or any(not isinstance(x,str) or not x for x in value) or len(set(value))!=len(value):
        raise ValueError("BIND_DISTINCT_AXES")
    return value


def zero(m):
    return all(sp.simplify(x)==0 for x in m)


def load_case(payload, root, schema):
    if sp is None:
        raise ValueError("BIND_EXACT_ALGEBRA_RUNTIME: sympy is unavailable")
    source=payload.get("case_source")
    case=_read(source,root)
    if not isinstance(case,dict) or case.get("schema")!=schema:
        raise ValueError("BIND_SUPPORTED_CASE_SCHEMA")
    # Bound exact arithmetic to one quadratic extension per case. Arbitrary
    # multi-radical matrix inversions would defeat this finite runtime budget.
    radicals=set()
    nodes=[case]
    count=0
    while nodes:
        value=nodes.pop()
        count+=1
        if count>12000:
            raise ValueError("CASE_NODE_APERTURE_EXCEEDED")
        if isinstance(value,dict):
            if set(value)=={"sqrt"}:
                q=number(value)
                radicals.update(int(a.base) for a in q.atoms(sp.Pow) if a.exp==sp.Rational(1,2))
            nodes.extend(value.values())
        elif isinstance(value,list):
            nodes.extend(value)
    if len(radicals)>1:
        raise ValueError("BIND_SINGLE_QUADRATIC_NUMBER_FIELD")
    scope=case.get("scope")
    if not isinstance(scope,dict) or any(not isinstance(scope.get(k),str) or not scope[k] for k in ("domain","basis","units")):
        raise ValueError("BIND_DOMAIN_BASIS_AND_UNITS")
    sources=case.get("sources")
    if not isinstance(sources,list) or not 1<=len(sources)<=16 or not all(isinstance(s,dict) and source_current(s,root) for s in sources):
        raise ValueError("BIND_CURRENT_MODEL_SOURCES")
    return case,source


def gap(flag, error):
    text=str(error)
    return {"port":{"transport_processed":"ReadoutTransportResult","geometry_processed":"ResponseGeometryResult"}.get(flag,"ObserverConstructionResult"),flag:True,"status":"NEEDS_BINDINGS",
        "required_relation":text.split(":",1)[0],"diagnosis":text,
        "construction_inputs":"Discover ObserverMechanismExamples for the complete supported grammar and a current case_source.",
        "scope":SCOPE,"execution_of_child_authorized":False}


def polynomial(terms, variables):
    if not isinstance(terms,list) or not 1<=len(terms)<=32:
        raise ValueError("BIND_BOUNDED_POLYNOMIAL")
    result=sp.Integer(0)
    for t in terms:
        p=t.get("powers") if isinstance(t,dict) else None
        if not isinstance(p,list) or len(p)!=len(variables) or any(type(x) is not int or x<0 for x in p) or sum(p)>4:
            raise ValueError("POLYNOMIAL_AXIS_OR_DEGREE_MISMATCH")
        result+=number(t["coefficient"])*sp.prod(x**n for x,n in zip(variables,p))
    return sp.expand(result)


def transport_case(case):
    initial=axes(case["input_axes"])
    current=initial
    total=sp.eye(len(initial))
    stages=case["stages"]
    if not isinstance(stages,list) or not 1<=len(stages)<=8:
        raise ValueError("BIND_BOUNDED_STAGE_CHAIN")
    ids=[]
    for stage in stages:
        if not isinstance(stage.get("id"),str) or not stage["id"] or stage["id"] in ids:
            raise ValueError("DUPLICATE_STAGE_ID")
        ids.append(stage["id"])
        if axes(stage["input_axes"])!=current:
            raise ValueError("BIND_MATCHED_STAGE_AXES")
        out=axes(stage["output_axes"])
        total=matrix(stage["matrix"],len(out),len(current))*total
        current=out
    visible,residue=case["visible_rows"],case["residue_rows"]
    if not isinstance(visible,list) or not visible or not isinstance(residue,list) or any(type(i) is not int for i in visible+residue):
        raise ValueError("BIND_VISIBLE_RESIDUE_ROWS")
    if len(set(visible+residue))!=len(visible+residue) or set(visible+residue)!=set(range(total.rows)):
        raise ValueError("BIND_DISJOINT_COMPLETE_CHANNEL_PARTITION")
    A=total[visible,:]
    B=total[residue,:] if residue else sp.zeros(0,total.cols)
    states=case["states"]
    if not isinstance(states,list) or not 2<=len(states)<=32 or any(not isinstance(s,dict) or not isinstance(s.get("id"),str) or not s["id"] for s in states) or len({s["id"] for s in states})!=len(states):
        raise ValueError("BIND_DISTINCT_SOURCE_STATES")
    values=[]
    for state in states:
        x=matrix([[v] for v in state["values"]],len(initial),1)
        values.append((state["id"],x,A*x,B*x))
    pairs=[]
    for left,right in itertools.combinations(values,2):
        delta=right[1]-left[1]
        hidden=not zero(delta) and zero(A*delta)
        pairs.append({"left":left[0],"right":right[0],"source_equal":zero(delta),
            "visible_equal":zero(A*delta),"residue_equal":zero(B*delta),
            "difference":encoded(delta),"visible_difference":encoded(A*delta),
            "residue_difference":encoded(B*delta),
            "status":"LOCALLY_NULL_RECOVERABLE" if hidden and total.rank()==total.cols else "LOCALLY_NULL_JOINTLY_LOST" if hidden else "DISTINGUISHED" if not zero(A*delta) else "SAME_SOURCE"})
    probes=[]
    requested=case.get("probes",[])
    if not isinstance(requested,list) or len(requested)>8:
        raise ValueError("PROBE_APERTURE_EXCEEDED")
    for probe in requested:
        on=probe["on"]
        if on not in ("source","visible"):
            raise ValueError("BIND_PROBE_MEASUREMENT_LOCATION")
        xs=sp.symbols("x0:"+str(total.cols if on=="source" else A.rows))
        f=polynomial(probe["terms"],xs)
        reads={}
        for identity,x,y,_ in values:
            vector=x if on=="source" else y
            reads[identity]=scalar(f.subs(dict(zip(xs,vector))))
        probes.append({"id":probe["id"],"on":on,"availability":"REQUIRES_SOURCE_OR_RESIDUE_ACCESS" if on=="source" else "VISIBLE_DOWNSTREAM", "values":reads})
    order=None
    if "order_test" in case:
        xs=sp.symbols("x0:"+str(total.cols))
        ys=sp.symbols("y0:"+str(A.rows))
        f=polynomial(case["order_test"]["source_terms"],xs)
        h=polynomial(case["order_test"]["visible_terms"],ys)
        after=h.subs(dict(zip(ys,A*sp.Matrix(xs))),simultaneous=True)
        diff=sp.expand(f-after)
        witness=None
        for state in values:
            difference=sp.simplify(diff.subs(dict(zip(xs,state[1]))))
            if difference!=0:
                witness={"state":state[0],"difference":scalar(difference)}
                break
        order={"given_factorization_holds":diff==0,"residual_polynomial":str(diff),"counterexample":witness,
               "scope":"Only the supplied source/downstream polynomial pair; not all possible downstream functions."}
    recoverer=None
    if total.rank()==total.cols:
        # Select independent rows by pivots of the transpose, avoiding a
        # positive-definite assumption on the channel's metric.
        selected=list(total.T.rref()[1])
        inverse=total[selected,:].inv()
        recoverer=sp.zeros(total.cols,total.rows)
        for j,row in enumerate(selected):
            recoverer[:,row]=inverse[:,j]
    return {"status":"TRANSPORT_EXECUTED","scope":case["scope"],"composite":encoded(total),
        "visible_map":encoded(A),"residue_map":encoded(B),"visible_rank":int(A.rank()),
        "joint_rank":int(total.rank()),"joint_recoverable":recoverer is not None,
        "visible_kernel_basis":[encoded(x) for x in A.nullspace()],
        "joint_recovery_map":encoded(recoverer) if recoverer is not None else None,
        "states":[{"id":i,"source":encoded(x),"visible":encoded(y),"residue":encoded(z)} for i,x,y,z in values],
        "comparisons":pairs,"probes":probes,"order_test":order,
        "next_construction":{"requirements":[] if recoverer is not None else ["Bind a carrier for the lost joint-kernel coordinates if recoverability is required."],"execution_authorized":False}}


def readout_transport(payload, root, **_):
    try:
        case,source=load_case(payload,root,"pie-readout-transport-case-v0.1")
        result=transport_case(case)
        return {"port":"ReadoutTransportResult","transport_processed":True,**result,"case_source":source,"certificate_scope":SCOPE,
                "residue":case.get("carried_residue",[])}
    except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as exc:
        return gap("transport_processed",exc)


def observer_examples(payload, root, **_):
    examples=[]
    for name,operation in [("shell_lossless.json","ReadoutTransport"),("shell_erasure.json","ReadoutTransport"),
                           ("clean_producer.json","ResponseGeometry"),("bridge_gap.json","ResponseGeometry"),
                           ("construct_clean_producer.json","ConstructResponseGeometry")]:
        p=DATA/name
        examples.append({"identity":p.stem,"operation":operation,"case_source":{"path":str(p),"sha256":file_digest(p)}})
    questions=DATA/"CONVENTIONAL_QUESTIONS.json"
    return {"port":"ObserverMechanismExamples","observer_examples_recovered":True,"cases":examples,
            "case_forms":CASE_FORMS,"research_prompts_source":{"path":str(questions),"sha256":file_digest(questions)} if questions.is_file() else None,"scope":SCOPE}


def operation_rows(root):
    root=Path(root)
    paths=[root/"PIE_v2.0/Fin/pie_runtime/readout_transport.py",root/"PIE_v2.0/Fin/pie_runtime/response_geometry.py",
           root/"PIE_v2.0/Fin/pie_runtime/calibration.py",root/"PIE_v2.0/architecture/OBSERVER_MECHANISMS_v0_1.md",
           *sorted((root/"PIE_v2.0/Fin/spec/observer_mechanisms").glob("*.json"))]
    ancestry=[{"path":p.relative_to(root).as_posix(),"sha256":file_digest(p)} for p in paths if p.is_file()]
    rows=[]
    for identity,module,symbol,flag,port,description,form in [
        ("ObserverMechanismExamples","readout_transport","observer_examples","observer_examples_recovered","ObserverMechanismExamples","Recover portable source-bound shell and response-producer cases, exact scalar grammar and complete case forms.",None),
        ("ReadoutTransport","readout_transport","readout_transport","transport_processed","ReadoutTransportResult","Execute a declared finite map chain, visible/residue split, exact kernels and recovery map, pair distinctions, and source-versus-downstream polynomial probes. Inspect status and obligations; processed is not successful model construction or physical certification.",CASE_FORMS["readout"]),
        ("ResponseGeometry","response_geometry","response_geometry","geometry_processed","ResponseGeometryResult","Solve the supplied R=e*Pi index bridge, compute g=e^T*eta*e and declared component/ratio readouts. Rank deficiency remains a construction obligation; no identity bridge, action solution, curvature or physical observer is invented.",CASE_FORMS["geometry"])]:
        start={"op":"eq","args":[{"var":"inputs"},1]}
        done={"op":"eq","args":[{"var":flag},True]}
        fields={} if form is None else {"case_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY","required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}},"description":"Current source-bound case; complete grammar is in case_form and ObserverMechanismExamples."}}
        intake={"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake."+identity.lower(),"description":description,
            "domain":"source_bound_observer_mechanisms","gauge":"declared_coordinates_and_apertures","invariant":"Preserve source, basis, units, measurement order and retained residue.",
            "fields":fields,"variables":{"inputs":"Int",flag:"Bool"},"formal":[start],"goal":done}
        if form is not None:
            intake["case_form"]=form
        rows.append({"identity":identity,"aliases":[identity],"ancestry":ancestry,"intake":intake,
            "components":[{"identity":identity+".execute","description":description,"implementation":"PIE_v2.0/Fin/pie_runtime/"+module+".py","symbol":symbol,
                "input_port":"BoundObserverCase","output_port":port,"precondition":start,"transition":done,"consequence":done}],"interfaces":[],
            "readout":{flag:{"pointer":"/actual_results/0/"+flag}}})
    return rows

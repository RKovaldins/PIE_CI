"""Source-bound calibration and retrospective premise-dependence recovery.

Finite aperture reads instantiate the canonical NullAperture law. Formal premise
variations use the existing forcing checker. Neither reads hidden meaning from
prose, treats expected human categories as truth, or certifies a universal theory.
"""
from __future__ import annotations

import copy
import json
import math
from fractions import Fraction
from pathlib import Path

from .runtime_contracts import (content_digest, file_digest, json_pointer,
    resolve_path, source_current, source_chart, transport_chart, expression_valid)
from .forcing_map import recover

SCHEMA = "pie-calibration-case-v0.1"
SCOPE = "SOURCE_BOUND_CALIBRATION_NOT_GLOBAL_IDENTITY_OR_SCIENTIFIC_CERTIFICATION"
DATA = Path(__file__).resolve().parents[1] / "spec/calibration"
EXAMPLE_FILES = ("index.json", "music_observation.json", "music_case.json",
    "premise_axioms.json", "premise_request.json", "premise_candidate.json", "premise_case.json", "premise_fixture.py",
    "CONVERSATION.json", "DISCOVERY_RECORD.md")
CASE_FORMS = {
    "finite_components": {"required": ["model_source"],
        "model": {"required": ["components", "recurrent_cycle", "boundary_cycle", "element"],
            "meaning": "Finite component sets and explicitly selected recurrence/boundary faces; maximum 64 states and 256 trajectory entries."},
        "adapter": "finite_components or music_chord_observation (bundled tab-derived 12-TET calibration only)"},
    "chart_transport": {"required": ["left", "right"],
        "meaning": "Existing source_chart bindings; optional left_transport/right_transport use existing invariant-preserving transport_chart. Compare only matching typed axes, gauge and invariant."},
    "premise_dependence": {"required": ["request_source", "candidate_sources", "variations"],
        "meaning": "Existing ForcingRequest and 1-64 runtime contracts. Every premise has id, role and source.pointer selecting the exact {expression,role} record. Variation removes explicitly named non-evidence premises, maximum 8. Evidence/goal/scope/gauge/invariant remain unchanged."}}


def _normalize(value, base):
    if isinstance(value, list):
        return [_normalize(item, base) for item in value]
    if isinstance(value, dict):
        result = {key: _normalize(item, base) for key, item in value.items()}
        if isinstance(result.get("path"), str) and result["path"].startswith("./"):
            path = (base / result["path"][2:]).resolve()
            if not path.is_relative_to(base.resolve()):
                raise ValueError("case-relative source escapes case directory")
            result["path"] = str(path)
        return result
    return value


def _read(binding, root):
    if not isinstance(binding, dict) or not source_current(binding, root):
        raise ValueError("BIND_CURRENT_SOURCE: missing or stale source bytes")
    path = resolve_path(binding["path"], root)
    if path.stat().st_size > 2_000_000:
        raise ValueError("source exceeds two-megabyte calibration aperture")
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    selected = json_pointer(data, binding.get("pointer", ""))
    return _normalize(selected, path.parent)


def _gap(relation, required, detail):
    return {"status": "NEEDS_BINDINGS", "required_relation": relation,
        "required_inputs": required, "diagnosis": detail,
        "object_refuted": False, "automatic_execution_authorized": False}


def calibration_examples(payload, *, root, runtime_python=None):
    """Return current, relocatable bundled case bindings from the loaded runtime."""
    index = DATA / "index.json"
    data = json.loads(index.read_text(encoding="utf-8"))
    cases = []
    for row in data["cases"]:
        path = DATA / row["file"]
        if path.name not in EXAMPLE_FILES:
            raise ValueError("unregistered calibration example")
        cases.append({**row, "case_source": {"path": str(path), "sha256": file_digest(path)}})
    return {"port": "CalibrationExamples", "examples_recovered": True,
        "cases": cases, "case_forms": CASE_FORMS,
        "history": [{"path":str(DATA/name),"sha256":file_digest(DATA/name)} for name in ("CONVERSATION.json","DISCOVERY_RECORD.md")],
        "guide": str(Path(__file__).resolve().parents[2] / "architecture/CALIBRATION_AND_PREMISE_RECOVERY_v0_1.md"),
        "scope": SCOPE}


def recover_calibration_input(payload, *, root, runtime_python=None):
    """Bind source bytes; absent faces locate construction instead of refutation."""
    binding = payload.get("case_source")
    result = {"port": "CalibrationInput", "calibration_input_recovered": True,
        "case_source": binding, "scope": SCOPE}
    try:
        case = _read(binding, root)
        if not isinstance(case, dict) or case.get("schema") != SCHEMA:
            raise ValueError("expected " + SCHEMA)
        if case.get("kind") not in CASE_FORMS:
            raise ValueError("supply a finite_components, chart_transport or premise_dependence face")
        if not case.get("question"):
            raise ValueError("bind the actual question; no unrequested necessity investigation")
        result.update(case=case, case_digest=content_digest(case), supported_input=True)
    except (ValueError, OSError, KeyError, TypeError, IndexError) as error:
        result.update(supported_input=False, construction=_gap("BIND_CALIBRATION_FACE",
            ["case_source {path, sha256, pointer?}", "schema/kind/question and the selected case form"], str(error)))
    return result


def _music_model(observation):
    facts = observation["source_facts"]
    roots = {"C":0,"C#":1,"Db":1,"D":2,"D#":3,"Eb":3,"E":4,"F":5,"F#":6,"Gb":6,"G":7,"G#":8,"Ab":8,"A":9,"A#":10,"Bb":10,"B":11}
    names = [*facts["sounding_face"], facts["sounding_boundary_insertion"]]
    def chord(name):
        minor = name.endswith("m")
        root = roots[name[:-1] if minor else name]
        return sorted((root + interval) % 12 for interval in (0, 3 if minor else 4, 7))
    return {"components": {name: chord(name) for name in names},
        "recurrent_cycle": [*names[:3], names[0]],
        "boundary_cycle": [*names, names[0]], "element": names[3],
        "transport": {"offset": facts["capo"], "modulus": 12},
        "unread": observation.get("residue", []),
        "role_basis": "Source-declared recurrence and sparse boundary insertion, not automatic inference of musical importance",
        "adapter_scope": "12-TET triad pitch classes, no audio, voicing or perceptual-closure measurement"}


def _finite(case, root):
    observation = _read(case["model_source"], root)
    model = _music_model(observation) if case.get("adapter") == "music_chord_observation" else observation
    components = model["components"]
    if not isinstance(components, dict) or not 0 < len(components) <= 64:
        raise ValueError("one to 64 finite component states required")
    sets = {}
    for name, atoms in components.items():
        if not isinstance(atoms, list) or len(atoms) > 256 or any(type(a) not in (str, int) for a in atoms):
            raise ValueError("finite component atoms must be strings or integers")
        if len(set(atoms)) != len(atoms):
            raise ValueError("component atoms must be unique")
        sets[name] = set(atoms)
    recurrence, boundary, element = model["recurrent_cycle"], model["boundary_cycle"], model["element"]
    for cycle in (recurrence, boundary):
        if not 3 <= len(cycle) <= 256 or cycle[0] != cycle[-1] or any(x not in sets for x in cycle):
            raise ValueError("bind a closed, finite, source-declared trajectory")
    if element not in sets or element in recurrence or boundary.count(element) != 1:
        raise ValueError("this insertion face requires one boundary element outside the recurrent trajectory")
    reduced = [node for node in boundary if node != element]
    if reduced != recurrence:
        raise ValueError("deletion does not preserve the supplied recurrence face")
    def overlaps(cycle, objects=sets):
        result = []
        for a, b in zip(cycle, cycle[1:]):
            intersection, union = objects[a] & objects[b], objects[a] | objects[b]
            result.append({"from":a, "to":b, "common_count":len(intersection),
                "common_components":sorted(intersection, key=str),
                "jaccard": str(Fraction(len(intersection), len(union))) if union else "0"})
        return result
    index = boundary.index(element)
    a, b = boundary[index-1], boundary[index+1]
    direct = overlaps([a,b])[0]
    inserted = overlaps([a,element,b])
    gain = sum((Fraction(edge["jaccard"]) for edge in inserted), Fraction()) - Fraction(direct["jaccard"])
    # Concrete finite instance of N_A(e)=q_A R_proj(e), with declared reads.
    reads = {"recurrence": 0, "boundary": 1, "interface_gain": str(gain)}
    transport = None
    if model.get("transport"):
        t = model["transport"]
        offset, modulus = t["offset"], t["modulus"]
        if type(offset) is not int or type(modulus) is not int or modulus < 1 or any(type(a) is not int or not 0 <= a < modulus for values in sets.values() for a in values):
            raise ValueError("bind an integer cyclic component transport")
        moved = {name: {(a+offset) % modulus for a in atoms} for name, atoms in sets.items()}
        transport = {"offset":offset,"modulus":modulus,
            "all_pairwise_intersections_preserved": all(len(sets[a]&sets[b]) == len(moved[a]&moved[b]) for a in sets for b in sets),
            "boundary_overlap_counts_preserved": [e["common_count"] for e in overlaps(boundary)] == [e["common_count"] for e in overlaps(boundary,moved)]}
    return {"status":"CALIBRATION_READ", "classification":"LOCALLY_NULL_GLOBALLY_READABLE",
        "reference_aperture":"recurrence", "element":element, "aperture_reads":reads,
        "universal_null":{"scope":"only the three declared reads","values":[0,0,0]},
        "delete_response":{"recurrence_preserved":True,"boundary_path_changed":boundary != reduced,
            "before":boundary,"after":reduced,"direct_return":direct,"inserted_return":inserted},
        "transport":transport,"conserved":["declared recurrence under boundary deletion"],
        "changed":["boundary transition path and component-overlap read"],
        "unread":model.get("unread",[]),"model_source":case["model_source"],
        "readout_meaning":"interface_gain is the sum of inserted-edge Jaccards minus direct-edge Jaccard; no elegance score or proof of perceived musical closure",
        "global_identity_claimed":False,"canonical_law":"N_A(e)=0 does not imply e=0 or Delete(e)"}


def _charts(case, root):
    charts = []
    for side in ("left", "right"):
        chart = source_chart(case[side], root)
        if side+"_transport" in case:
            chart = transport_chart(chart, case[side+"_transport"], root)
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in chart["values"]):
            raise ValueError("finite numeric chart required")
        charts.append(chart)
    a,b = charts
    if any(a.get(k) != b.get(k) for k in ("axes","gauge","invariant")):
        return {"status":"NONCOMPARABLE", "construction":_gap("BIND_COMMON_FACE_TRANSPORT",
            ["source-bound common typed axes, gauge, invariant and any required transport"],
            "Different descriptions are not a counterexample until a common face is bound"), "object_refuted":False}
    equal = all(Fraction(str(x)) == Fraction(str(y)) for x,y in zip(a["values"],b["values"]))
    return {"status":"COMPARED", "verdict":"EQUAL_ON_BOUND_COMMON_FACE" if equal else "DIFFERENT_ON_BOUND_COMMON_FACE",
        "left":a,"right":b,"global_identity_claimed":False,
        "expected_human_classification_used":False}


def _premises(case, root, runtime_python):
    request = _read(case["request_source"], root)
    if "observed_return" in request:
        raise ValueError("bind observations as retained premises, not a conclusion-locking observed_return")
    locations = ("field","formal","context","constructor_constraints")
    by_id = {}
    for group in locations:
        for row in request.get(group,[]):
            identity, role = row["id"], row["role"]
            if identity in by_id or role not in {"evidence","descriptive_choice","hypothesis","interpretation","unknown"}:
                raise ValueError("distinct premise IDs and explicit attribution roles required")
            actual = _read(row["source"],root)
            if not isinstance(actual,dict) or actual.get("expression") != row["expression"] or actual.get("role") != role:
                raise ValueError("premise expression/role differs from selected source record")
            if not expression_valid(row["expression"],request["variables"]):
                raise ValueError("unencoded premise expression")
            by_id[identity] = row
    candidates = [_read(source,root) for source in case["candidate_sources"]]
    if not 1 <= len(candidates) <= 64 or len({c["identity"] for c in candidates}) != len(candidates):
        raise ValueError("one to 64 distinct source-bound candidates required")
    variations = case["variations"]
    if not 1 <= len(variations) <= 8:
        raise ValueError("one to eight explicit premise variations required")
    baseline = recover(request,candidates,source_root=root,runtime_python=runtime_python)
    unresolved = {"UNENCODED_OR_UNBOUND_DEMAND","INCONSISTENT_PREMISES","UNKNOWN","SOLVER_UNAVAILABLE","UNSUPPORTED_TYPED_DEMAND"}
    if baseline.get("verdict") in unresolved or not baseline.get("survivors"):
        return {"status":"COMPARISON_UNRESOLVED","baseline":baseline,
            "construction":_gap("RECOVER_SUPPORTED_PREMISE_COMPARISON",["current source-bound typed request, contracts and configured solver"],baseline["verdict"]),
            "object_refuted":False,"scientific_claim_refuted":False}
    results = []
    for variant in variations:
        removed = variant["remove_premise_ids"]
        if not removed or len(set(removed)) != len(removed) or any(i not in by_id for i in removed):
            raise ValueError("name distinct existing premise IDs to remove")
        if any(by_id[i]["role"] == "evidence" for i in removed):
            raise ValueError("retained evidence cannot be removed as a descriptive choice")
        reduced = copy.deepcopy(request)
        for group in locations:
            reduced[group] = [row for row in reduced.get(group,[]) if row["id"] not in removed]
        compared = recover(reduced,candidates,source_root=root,runtime_python=runtime_python)
        lost = sorted(set(baseline.get("survivors",[]))-set(compared.get("survivors",[])))
        recovered = [row for row in compared.get("excluded",[]) if row.get("identity") in lost and row.get("reason") == "REQUESTED_CONSEQUENCE_NOT_DERIVED" and row.get("counterexample") is not None]
        results.append({"id":variant["id"],"removed_premises":[by_id[i] for i in removed],
            "retained_evidence_ids":[i for i,r in by_id.items() if r["role"] == "evidence"],
            "comparison":compared,"lost_survivors":lost,
            "dependency_witnesses":recovered,
            "dependence_recovered":bool(recovered),
            "interpretation":"Claim depends on the named attributed premise within this encoded face" if recovered else "No dependence established by this variation"})
    return {"status":"PREMISE_VARIATIONS_COMPARED", "baseline":baseline,"variations":results,
        "premise_attribution":"supplied source roles, not inferred truth about hidden intent",
        "hypothesis_proven_by_role_label":False,"scientific_claim_refuted":False,
        "automatic_execution_authorized":False}


def evaluate_calibration(payload, *, root, runtime_python=None):
    """Consume the recovered source again; run actual finite reads or forcing."""
    if payload.get("port") != "CalibrationInput":
        raise ValueError("CalibrationInput required")
    actual = recover_calibration_input({"case_source":payload.get("case_source")},root=root)
    result = dict(actual, port="CalibrationComparison", calibration_evaluated=True)
    if not actual["supported_input"]:
        return result
    if payload.get("case_digest") != actual["case_digest"]:
        raise ValueError("recovered case changed across the interface")
    case = actual["case"]
    try:
        result["comparison"] = {"finite_components":lambda:_finite(case,root),
            "chart_transport":lambda:_charts(case,root),
            "premise_dependence":lambda:_premises(case,root,runtime_python)}[case["kind"]]()
    except (ValueError,OSError,KeyError,TypeError,IndexError,ZeroDivisionError) as error:
        result["comparison"] = {"status":"NEEDS_BINDINGS", "construction":_gap("BIND_SUPPORTED_CALIBRATION_COMPONENTS",
            list(CASE_FORMS[case["kind"]]["required"]),str(error)), "object_refuted":False}
    return result


def summarize_calibration(payload, *, root, runtime_python=None):
    """Carry actual readouts and construction questions with bounded explanations."""
    if payload.get("port") != "CalibrationComparison":
        raise ValueError("CalibrationComparison required")
    result = dict(payload, port="CalibrationReadout", calibration_processed=True)
    result.pop("case",None)
    result["execution_scope"] = SCOPE
    result["new_investigation_authorized"] = False
    result["human_expected_classification_is_authority"] = False
    return result


def operation_rows(root):
    """Native declarations; implementation and example closure ship together."""
    root = Path(root)
    module = root/"PIE_v2.0/Fin/pie_runtime/calibration.py"
    paths = [module,root/"PIE_v2.0/Fin/pie_runtime/runtime_contracts.py",
        root/"PIE_v2.0/Fin/pie_runtime/forcing_map.py",
        root/"docs/architecture/NULL_APERTURE_OPERATOR_v0_1.md",
        root/"PIE_v2.0/architecture/CALIBRATION_AND_PREMISE_RECOVERY_v0_1.md",
        *[root/"PIE_v2.0/Fin/spec/calibration"/name for name in EXAMPLE_FILES]]
    ancestry = [{"path":p.relative_to(root).as_posix(),"sha256":file_digest(p)} for p in paths]
    def flag(name):return {"op":"eq","args":[{"var":name},True]}
    start = {"op":"eq","args":[{"var":"inputs"},1]}
    def row(identity, fields, steps, description):
        components = [{"identity":identity+"."+symbol,"description":meaning,
            "implementation":"PIE_v2.0/Fin/pie_runtime/calibration.py","symbol":symbol,
            "input_port":incoming,"output_port":outgoing,
            "precondition":start if i == 0 else flag(steps[i-1][3]),
            "transition":flag(observed),"consequence":flag(observed)}
            for i,(symbol,incoming,outgoing,observed,meaning) in enumerate(steps)]
        return {"identity":identity,"aliases":[identity],"ancestry":ancestry,
            "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake."+identity.lower(),
                "description":description,"domain":"source_bound_calibration","gauge":"declared_case_faces_and_premise_roles",
                "invariant":"retain evidence, attribution, source bytes and unresolved faces; recognition failure is not refutation",
                "fields":fields,"variables":{"inputs":"Int",**{s[3]:"Bool" for s in steps}},"formal":[start],"goal":flag(steps[-1][3])},
            "components":components,"interfaces":[{"output_port":steps[i][2],"input_port":steps[i+1][1],
                "relation":flag(steps[i][3]),"runtime_binding":{"pointer":"","target":"input"}} for i in range(len(steps)-1)],
            "readout":{steps[-1][3]:{"pointer":"/actual_results/"+str(len(steps)-1)+"/"+steps[-1][3]}}}
    return [row("CalibrationExamples",{},[("calibration_examples","CalibrationExampleRequest","CalibrationExamples","examples_recovered","Return the loaded runtime's current bundled case bindings and full case grammar.")],"Discover music calibration, synthetic premise-dependence example and full source-bound case forms. No case is executed by discovery."),
        row("CalibrateReadout",{"case_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
            "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}},
            "description":"Bind a case returned by CalibrationExamples or a current authored case. Case-relative nested sources use ./ within the case directory. Hidden premises must be proposed and source-bound; prose is not automatically compiled.","case_forms":CASE_FORMS}},
            [("recover_calibration_input","CalibrationRequest","CalibrationInput","calibration_input_recovered","Recover the actual source-bound question and explicitly supported case face."),
             ("evaluate_calibration","CalibrationInput","CalibrationComparison","calibration_evaluated","Execute finite NullAperture/transport readouts or existing forcing recovery on explicit premise variations."),
             ("summarize_calibration","CalibrationComparison","CalibrationReadout","calibration_processed","Return conserved/changed/unread properties or located construction inputs; do not invent refutation or authorize new work.")],
            "Calibrate a source-bound case or recover dependence on an attributed descriptive premise. Uses canonical finite null reads, existing chart transport and forcing recovery. Complete forms are in case_source.case_forms and CalibrationExamples. calibration_processed means a readout was returned, not that the case passed or a scientific claim was certified.")]

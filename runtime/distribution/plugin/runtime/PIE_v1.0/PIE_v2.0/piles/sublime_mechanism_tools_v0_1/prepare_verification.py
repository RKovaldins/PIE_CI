"""Bind actual execution observations to the original pile's trial field.

No hand-filled success faces: every exposed face selects actual saved content.
The native certificate remains open on broader obligations and unobserved seats.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from contracts import HERE, digest, load, save, source


def prepare(evidence):
    evidence=Path(evidence).resolve()
    actual=load(evidence/"ALL_TRIALS.json")
    by_id={row["id"]:row for row in actual["trials"]}
    parent_path=HERE.parent/"sublime_mechanism_codegen_research_v0_1/PILE_SPEC.json"
    parent=load(parent_path)
    specification={key:copy.deepcopy(parent[key]) for key in ("pile_id","unknown","residents","hyperedges")}
    specification["schema"]="source_bound_artifact_verification_field_v0_1"
    specification["parent_pile"]=source(parent_path)
    specification["current_authorization"]=source(HERE/"BUILD_SCOPE.md")
    for resident in specification["residents"]:
        if resident["id"]=="R_authority":
            resident["relation"]="Build and trial the four local callable tools under the current explicit user request."
            resident["obligations"]=["Preserve actual source, artifact and trial returns and explicit scope limits.",
                                     "Retain failed candidates and measurement/correspondence boundaries.",
                                     "Keep source/artifact construction distinct from installed-plugin deployment, core promotion and publication."]
    specification["pile_id"]+="::current_build_trial_field"
    save(evidence/"TRIAL_FIELD.json",specification)
    observations={
        "R_mechanism":{"brief":by_id["L10_new_brief"]},
        "R_content":{"content":by_id["L04_content"]},
        "R_projection":{"words":by_id["L06_words_only"]},
        "R_whole":{"uniform":by_id["L05_uniform_cadence"],"padding":by_id["L07_ornamental_addition_boundary"]},
        "R_scores":{"human":by_id["L11_no_fake_human_score"]},
        "R_reuse":{"resume":by_id["L09_persistent_resume"]},
        "R_representation":{"source":by_id["G05_stale_binding"]},
        "R_codegen":{"execution":by_id["M05_derivative_execution"]},
        "R_fidelity":{"domain":by_id["M08_cancelled_domain_mutant"],"pole":by_id["M11_hidden_pole"],"conservative":by_id["M22_conservative_domain_boundary"]},
        "R_trials":{"counterexample":by_id["M17_finite_examples_do_not_bind_semantics"]}
    }
    save(evidence/"VERIFICATION_OBSERVATIONS.json",{"schema":"actual-trial-observations-v0.1","trial_source":source(evidence/"ALL_TRIALS.json"),"observations":observations})
    laws=[]
    def law(resident,pointer,operator,expected,label):
        laws.append({"id":"law_"+str(len(laws)),"resident_id":resident,
                     "pointer":"/exact_state/"+resident+"/claims/0/data/"+pointer,
                     "operator":operator,"expected":expected,"referenced_obligation":label,
                     "predicate_scope":"EXACT_SAVED_OBSERVATION_NOT_FULL_RESIDENT_OBLIGATION"})
    law("R_mechanism","brief/actual/selected_indices","eq",[0],"A new supplied brief constructs and selects argument-dependent delivery.")
    law("R_content","content/actual/failed_gates","contains","protected_content","The independent authority detects the altered content.")
    law("R_projection","words/actual/status","eq","NEEDS_BINDINGS","Words alone withhold a required delivery reading.")
    law("R_whole","uniform/actual/sublime_score","ne",100,"Changing the bound role contour changes its rubric reading.")
    law("R_whole","padding/actual/sublime_score","eq",100,"The padding counterexample remains a measured boundary.")
    law("R_scores","human/actual/human_aesthetic_score","eq",None,"Absent human response remains absent.")
    for key in ("complete","duplicate_free","same_binding"):
        law("R_reuse","resume/actual/"+key,"eq",True,"Actual independent-process continuation.")
    law("R_representation","source/actual/rejected","eq",True,"A stale input binding is refused.")
    law("R_codegen","execution/actual","eq",{"-3":"29","0":"2","1":"5","2":"14","3/2":"35/4"},"Actual exact derivative execution.")
    law("R_fidelity","domain/actual/failed_gates","contains","same_input_domain","The cancelled formula does not erase the source domain.")
    law("R_fidelity","pole/actual/failed_gates","contains","arithmetic_defined","The Python AST retains a pole erased by normalization.")
    law("R_fidelity","conservative/actual/status","eq","REJECTED","Conservative domain-equivalence refusal remains visible.")
    law("R_trials","counterexample/actual/sample_values","eq",["0"]*3,"The false candidate fits the finite examples.")
    law("R_trials","counterexample/actual/assessment/status","eq","REJECTED","The symbolic semantic trial separates that candidate.")
    parameters={"schema":"pie_matched_hessian_parameters_v0_1","step":0.05,
                "sectors":{"linguistic":[r["id"] for r in specification["residents"] if r["id"] in {"R_mechanism","R_content","R_projection","R_whole","R_calibration","R_scores","R_reuse"}],
                           "compilation_and_continuation":[r["id"] for r in specification["residents"] if r["id"] not in {"R_mechanism","R_content","R_projection","R_whole","R_calibration","R_scores","R_reuse"}]},
                "biases":{},"meaning":"Declared native support-score action on this trial field; not curvature of literary response or the compiled mathematical function. Step 0.05 is an explicit engineering parameter."}
    save(evidence/"HESSIAN_PARAMETERS.json",parameters)
    files=["contracts.py","writing.py","math_codegen.py","tool_gateway.py","run_trials.py","prepare_verification.py"]
    manifest={"schema":"mechanism-tools-build-v0.1","kind":"local_callable_source_artifact",
              "source_files":[source(HERE/name) for name in files],"grammar_source":source(HERE.parent/"executable_linguistic_composition_v0_1/composition.py"),
              "research_parent":source(parent_path),"current_authorization":source(HERE/"BUILD_SCOPE.md"),
              "actual_trials":source(evidence/"ALL_TRIALS.json"),"trial_count":len(actual["trials"]),
              "failed_trial_ids":[r["id"] for r in actual["trials"] if not r["passed"]],
              "target_scope":"Local tools and actual artifacts; no browser catalogue installation or universal proof claimed."}
    save(HERE/"BUILD_MANIFEST.json",manifest)
    input={"authority":{"specification":specification,
                         "specification_sources":[{"source_id":"parent",**source(parent_path)},{"source_id":"field",**source(evidence/"TRIAL_FIELD.json")},{"source_id":"current-request",**source(HERE/"BUILD_SCOPE.md")}],
                         "theory_zoo_bindings":[{"source_face":r,"target_resident":r} for r in observations],"executable_laws":laws},
           "contestant":{"identity":"sublime_mechanism_tools_v0_1_actual_source_and_returns",
                         "source_bindings":[{"source_id":"observations",**source(evidence/"VERIFICATION_OBSERVATIONS.json")},{"source_id":"actual-trials",**source(evidence/"ALL_TRIALS.json")}],
                         "translation":{"mode":"document","text":"Construction execution observation"},
                         "faces":[{"id":"face_"+r,"source_id":"observations","source_face":r,"data_pointer":"/observations/"+r,"statement":"Actual saved observations; see exact source pointer."} for r in observations]},
           "parameters_source":source(evidence/"HESSIAN_PARAMETERS.json"),
           "claim_scope":[r["id"] for r in specification["residents"]],
           "claim_target":{"kind":"artifact","source":source(HERE/"BUILD_MANIFEST.json")},
           "certification_dependencies":{"pile":{"source":source(parent_path)},"plan":{"source":source(HERE.parent/"sublime_mechanism_codegen_research_v0_1/native/authored_plan/context.json")}},
           }
    save(evidence/"VERIFY_INPUT.json",input)
    transfer={"schema":"observed-mechanism-transfer-v0.1","language_source":source(evidence/"LANGUAGE_TRIALS.json"),
              "math_source":source(evidence/"MATH_TRIALS.json"),"shared_assessment_source":source(HERE/"contracts.py"),
              "surviving_operations":["external authority separated from contestant assertions","source/actual artifact binding","three-valued mandatory conditions","explicit conditional numerical rubric","cost retained outside fidelity","counterexample preservation"],
              "actual_common_implementation":all(row["actual"]["implementation"]["sha256"]==source(HERE/"contracts.py")["sha256"] for row in actual["trials"] if isinstance(row.get("actual"),dict) and "implementation" in row["actual"]),
              "breaks":["Linguistic conformance does not supply observed aesthetic response.","Protected spans admit additions that the contract does not interrogate.","Source-to-formula adequacy remains an authored binding.","Factor-set domain equivalence has conservative false refusals.","A shared report does not make literary response and rational identity the same carrier or measurement."]}
    save(evidence/"TRANSFER.json",transfer)
    return {"input_bytes":len(json.dumps(input,separators=(",",":"))),"native_laws":len(laws),"observed_residents":len(observations),"open_residents":[r["id"] for r in specification["residents"] if r["id"] not in observations]}


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("evidence");args=parser.parse_args();print(json.dumps(prepare(args.evidence)))

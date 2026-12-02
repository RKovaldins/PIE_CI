"""Actual source-bound trials. Negative and open results remain in the report."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from fractions import Fraction
import random

from contracts import HERE, digest, grammar, load, save, source
import writing

PARENT = HERE.parent / "executable_linguistic_composition_v0_1"


def trial(rows, identity, operation, predicate, purpose):
    try:
        observed = operation()
        passed = bool(predicate(observed))
        rows.append({"id": identity, "passed": passed, "purpose": purpose, "actual": observed})
    except Exception as exc:
        rows.append({"id": identity, "passed": False, "purpose": purpose,
                     "exception": {"type": type(exc).__name__, "message": str(exc)}})


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def author_contract():
    return {"schema": "writing-contract-v0.1", "undertaking": "Realize the author's independently recorded delivery and preserve its distinctions.",
            "sources": [source(PARENT / "author_score.json")],
            "protected_text": ["The immediate pressure", "establish that shared", "compositional discipline.",
                               "The manuscript's transformation into a siren's song", "follows from it.", "AN example."],
            "ordered_text": ["The immediate pressure", "establish that shared", "compositional discipline.",
                             "The manuscript's transformation into a siren's song", "follows from it.", "AN example."],
            "dependencies": [{"key": "consequence", "target": "follows"}],
            "focus": [{"id": "stress_it", "distinction": "the consequence refers back to the shared compositional discipline", "text": "it."},
                      {"id": "singleton_AN", "distinction": "singleton: one example among others", "text": "AN"}],
            "contours": [{"id": "strong_to_soft", "role": "opening", "start": "strong", "end": "soft"}],
            "cadences": [{"id": "three_step", "count": 3}],
            "weights": {"dependency_coverage": 2, "focus_coverage": 2, "role_delivery": 2, "content_order": 2, "cadence_coverage": 1},
            "word_budget": 60}


def mutation(program, kind):
    program = copy.deepcopy(program)
    # Keep the authority unchanged; weaken only the contestant's own assertions.
    program["requirements"] = []
    if kind == "content":
        program["protected_text"] = []
    for node in list(walk(program)):
        op = node.get("op")
        if kind == "focus" and op == "focus":
            child = copy.deepcopy(node["body"]); node.clear(); node.update(child)
        elif kind == "cadence" and op == "cadence":
            items = node["items"]; node.clear(); node.update(op="seq", items=items)
        elif kind == "content" and op == "say":
            node["text"] = node["text"].replace("AN", "many")
        elif kind == "uniform" and op == "contour":
            node["start"] = node["end"] = "normal"
        elif kind == "padding" and op == "say":
            node["text"] += " magnificent magnificent magnificent"
    return program


def language_trials(out):
    module = grammar()
    rows = []
    author = load(PARENT / "author_score.json")
    contract = author_contract()
    base = module.compile_program(author, {"continuation": "linked"})
    save(out/"author_contract.json", contract)
    trial(rows, "L01_author_execution", lambda: writing.write(author, contract, out/"author_variants", module=module),
          lambda r: len(r["variants"]) == 3 and len(r["selected_indices"]) == 1 and sum(x["grammar_status"] == "REJECTED" for x in r["variants"]) == 2,
          "Execute and render admitted author variant; retain premature-pause and forgotten-resolution rejections.")
    for identity, kind in [("L02_focus", "focus"), ("L03_cadence", "cadence"), ("L04_content", "content")]:
        trial(rows, identity, lambda k=kind: writing.score(contract, bundle=module.compile_program(mutation(author,k), {"continuation":"linked"}), module=module),
              lambda r: r["status"] == "REJECTED", "External authority survives deletion of contestant requirements: " + kind)
    trial(rows, "L05_uniform_cadence", lambda: writing.score(contract, bundle=module.compile_program(mutation(author,"uniform"), {"continuation":"linked"}), module=module),
          lambda r: r["status"] == "ADMITTED" and r["sublime_score"] < 100,
          "Same words and preserved focus/dependency; wrong role contour lowers the declared rubric.")
    trial(rows, "L06_words_only", lambda: writing.score(contract, text=base["text"], module=module),
          lambda r: r["status"] == "NEEDS_BINDINGS" and r["sublime_score"] is None,
          "A word-only aperture cannot read erased delivery distinctions.")
    # Preserve all required spans but append unexamined material: the bounded
    # contract cannot establish semantic/aesthetic adequacy of arbitrary additions.
    padded = copy.deepcopy(author)
    padded["root"] = {"op":"seq", "items":[padded["root"], {"op":"say","text":" Magnificent stellar crystalline transcendence."}]}
    trial(rows, "L07_ornamental_addition_boundary", lambda: writing.score(contract, bundle=module.compile_program(padded,{"continuation":"linked"}), module=module),
          lambda r: r["sublime_score"] == 100 and r["human_aesthetic_score"] is None,
          "Observed boundary: protected-span/trace rubric admits an ornamental addition. Human effect is unobserved; this is not an aesthetic success.")
    tampered = copy.deepcopy(base); tampered["events"][0]["op"] = "say"
    trial(rows, "L08_tampered_trace", lambda: writing.score(contract,bundle=tampered,module=module),
          lambda r: r["status"] == "REJECTED" and "grammar_execution" in r["failed_gates"], "Recompile and bind events, not supplied scores.")
    trial(rows, "L09_persistent_resume", lambda: resume_trial(module, load(PARENT/"milton_suspension.json"), out),
          lambda r: r["pending_before"] and r["complete"] and r["duplicate_free"] and r["same_binding"],
          "An independent process recovers the Milton dependency and does not duplicate effects.")
    brief = load(HERE/"examples/inquiry_brief.json")
    program, new_contract = writing.compose(brief)
    save(out/"inquiry_program.json", program); save(out/"inquiry_contract.json", new_contract)
    trial(rows, "L10_new_brief", lambda: writing.write(program,new_contract,out/"inquiry_variants",module=module),
          lambda r: len(r["variants"]) == 3 and r["selected_indices"] == [0],
          "An independently supplied brief creates role-dependent productions and real writing variants.")
    trial(rows, "L11_no_fake_human_score", lambda: writing.score(contract,bundle=base,module=module),
          lambda r: r["human_aesthetic_score"] is None and r["human_aesthetic_status"] == "NEEDS_OBSERVATIONS",
          "Conformance observations do not become fabricated human response.")
    save(out/"LANGUAGE_TRIALS.json", {"schema":"language-trials-v0.1","trials":rows})
    return rows


def resume_trial(module, program, out):
    bundle = module.compile_program(program)
    store = out/"milton_resume.sqlite"
    first = module.execute(bundle,store,limit=5)
    code = "import sys,json;sys.path.insert(0,sys.argv[1]);from contracts import grammar;m=grammar();b=m.recover_run(sys.argv[2]);print(json.dumps(m.execute(b,sys.argv[2])))"
    process = subprocess.run([sys.executable,"-c",code,str(HERE),str(store)],capture_output=True,text=True,check=True)
    second = json.loads(process.stdout)
    third = module.execute(module.recover_run(store),store)
    return {"pending_before":bool(first["state"]["pending"]),"complete":second["complete"],
            "duplicate_free":second["cursor"] == third["cursor"],"same_binding":first["binding_sha256"] == second["binding_sha256"],
            "first":first,"resumed":second,"resumed_again":third}


def const(value): return {"op":"const","value":str(value)}
def var(name): return {"op":"var","name":name}
def add(*args): return {"op":"add","args":list(args)}
def mul(*args): return {"op":"mul","args":list(args)}
def power(base,n): return {"op":"pow","base":base,"exponent":n}


def math_spec(name,variables,expression,assumptions=None,bound=None):
    return {"schema":"math-mechanism-v0.1","name":name,"undertaking":name,"domain":"Q","variables":variables,
            "bound_symbols":bound or [],"expression":expression,"assumptions":assumptions or []}


def expect_error(operation):
    try: operation()
    except (ValueError,TypeError) as exc: return {"rejected":True,"reason":str(exc)}
    return {"rejected":False}


def math_trials(out, language_rows):
    import math_codegen as mathcode
    if not all(r["passed"] for r in language_rows):
        raise ValueError("language trial failure must be resolved or carried before asserting surviving common machinery")
    rows=[]
    examples=out/"math"; examples.mkdir()
    x,y,z,a,b=map(var,["x","y","z","a","b"])
    derivative=math_spec("Derivative of a newly supplied polynomial",["x"],
                         {"op":"derivative","expr":add(power(x,3),mul(const(2),x)),"var":"x","order":1})
    rational=math_spec("A rational function with a bound excluded locus",["x","y"],
                       {"op":"div","left":add(x,const(1)),"right":{"op":"sub","left":y,"right":const(2)}},
                       [{"op":"nonzero","expr":{"op":"sub","left":y,"right":const(2)}}])
    cancellation=math_spec("A cancelled expression retains its source domain",["x"],
                           {"op":"div","left":x,"right":x},[{"op":"nonzero","expr":x}])
    modulus=mul(power(z,2),{"op":"sub","left":z,"right":const(1)})
    family=add(const(3),mul(const(2),z),mul(const(5),power(z,2)),mul(add(a,mul(b,z)),modulus))
    quotient=math_spec("Value at 2 of the polynomial remainder, not the raw source",["a","b"],
                       {"op":"at","expr":{"op":"remainder","expr":family,"modulus":modulus,"var":"z"},"var":"z","value":"2"},bound=["z"])
    specs={"derivative":derivative,"rational":rational,"cancellation":cancellation,"quotient":quotient}
    built={}
    for name,spec in specs.items():
        code,receipt=mathcode.construct(spec); built[name]=code
        save(examples/(name+".json"),spec);(examples/(name+".py")).write_text(code,encoding="utf-8")
        save(examples/(name+"_BUILD.json"),receipt)
        trial(rows,"M_build_"+name,lambda s=spec,c=code:mathcode.score(s,c),lambda r:r["status"]=="ADMITTED" and r["fidelity_score"]==100,
              "Actual standalone Python emitted and independently read against the declared source semantics: "+name)
    trial(rows,"M05_derivative_execution",lambda:{str(q):mathcode.execute(built["derivative"],derivative,{"x":q}) for q in [-3,0,1,2,"3/2"]},
          lambda r:r=={"-3":"29","0":"2","1":"5","2":"14","3/2":"35/4"},"Execute generated exact code on signed and rational inputs against a separately calculated derivative.")
    trial(rows,"M06_rational_execution",lambda:mathcode.execute(built["rational"],rational,{"x":"1/3","y":"5/2"}),
          lambda r:r=="8/3","Fraction execution preserves rational values.")
    trial(rows,"M07_excluded_input",lambda:expect_error(lambda:mathcode.execute(built["cancellation"],cancellation,{"x":0})),
          lambda r:r["rejected"],"The cancelled expression still refuses x=0.")
    missing_guard=built["cancellation"].replace("    if x == 0:\n        raise ValueError('outside admitted nonzero domain')\n","")
    save(examples/"missing_guard_source.json",cancellation);(examples/"missing_guard.py").write_text(missing_guard,encoding="utf-8")
    trial(rows,"M08_cancelled_domain_mutant",lambda:mathcode.score(cancellation,missing_guard),
          lambda r:r["status"]=="REJECTED" and r["details"]["symbolic_difference"]=="0" and "same_input_domain" in r["failed_gates"],
          "Equal normalized formula with a changed domain must fail.")
    wrong_sign=built["derivative"].replace("Fraction(3, 1)","Fraction(-3, 1)")
    trial(rows,"M09_wrong_sign",lambda:mathcode.score(derivative,wrong_sign),lambda r:r["status"]=="REJECTED" and "semantic_identity" in r["failed_gates"],
          "Wrong coefficients fail the symbolic identity, without a preferred example value.")
    stronger=built["derivative"].replace("    return ","    if x == 0:\n        raise ValueError('outside admitted nonzero domain')\n    return ")
    trial(rows,"M10_extra_exclusion",lambda:mathcode.score(derivative,stronger),lambda r:r["status"]=="REJECTED" and "same_input_domain" in r["failed_gates"],
          "An implementation cannot silently shrink the admitted input domain.")
    constant=math_spec("Constant readout on Q",["x"],const(1))
    constant_code,_=mathcode.construct(constant)
    hole=constant_code.replace("return Fraction(1, 1)","return (x / x)")
    trial(rows,"M11_hidden_pole",lambda:mathcode.score(constant,hole),
          lambda r:r["status"]=="REJECTED" and r["details"]["symbolic_difference"]=="0" and "arithmetic_defined" in r["failed_gates"],
          "Normalization may erase an executable pole; the AST observer must retain it.")
    half=math_spec("Exact rational constant",[],const("1/2"));half_code,_=mathcode.construct(half)
    trial(rows,"M12_integer_division_float",lambda:mathcode.score(half,half_code.replace("Fraction(1, 2)","(1 / 2)")),
          lambda r:r["status"]=="REJECTED","Syntactically plausible integer division creates a Python float and is outside exact Fraction semantics.")
    trial(rows,"M13_quotient_execution",lambda:[mathcode.execute(built["quotient"],quotient,{"a":aa,"b":bb}) for aa,bb in [(0,0),(1,0),(0,1),(-7,"3/2")]],
          lambda r:r==["27"]*4,"Unknown source directions disappear from the required quotient readout by calculation.")
    raw_code=built["quotient"].replace("return Fraction(27, 1)","return (Fraction(27, 1) + Fraction(4, 1)*a + Fraction(8, 1)*b)")
    trial(rows,"M14_raw_value_is_different_query",lambda:mathcode.score(quotient,raw_code),
          lambda r:r["status"]=="REJECTED" and "semantic_identity" in r["failed_gates"],"The raw value and quotient value are different tasks; retain their separating directions.")
    trial(rows,"M15_missing_source_domain",lambda:expect_error(lambda:mathcode.construct(math_spec("Unbound pole",["x"],{"op":"div","left":x,"right":x}))),
          lambda r:r["rejected"],"The source grammar requires a nonzero-domain binding before construction.")
    trial(rows,"M16_unsupported_mechanism",lambda:expect_error(lambda:mathcode.construct(math_spec("Sine",["x"],{"op":"sin","arg":x}))),
          lambda r:r["rejected"],"An unsupported mechanism remains a located failure; it is not approximated silently.")
    zero=math_spec("Zero on every rational input",["x"],const(0));zero_code,_=mathcode.construct(zero)
    fake=zero_code.replace("return Fraction(0, 1)","return (x * (x-Fraction(1, 1)) * (x+Fraction(1, 1)))")
    namespace={};exec(fake,namespace)
    sample_values=[str(namespace["evaluate"](n)) for n in [-1,0,1]]
    trial(rows,"M17_finite_examples_do_not_bind_semantics",lambda:{"sample_values":sample_values,"assessment":mathcode.score(zero,fake)},
          lambda r:r["sample_values"]==["0"]*3 and r["assessment"]["status"]=="REJECTED",
          "A candidate fits every supplied sample while failing the declared identity on Q.")
    trial(rows,"M18_additional_code",lambda:mathcode.score(derivative,built["derivative"]+"\nprint('unbound effect')\n"),
          lambda r:r["status"]=="REJECTED","Reject unbound executable effects before execution.")
    trial(rows,"M19_random_polynomial_family",lambda:random_polynomials(mathcode),lambda r:r["comparisons"]==84 and not r["mismatches"],
          "New seeded coefficient/degree/input families execute against an independent Fraction/Horner reference.")
    trial(rows,"M20_fresh_process",lambda:fresh_math_process(examples),lambda r:r=="14",
          "The emitted program executes in a fresh process without SymPy or the compiler imported.")
    float_ns={};exec(built["derivative"],float_ns)
    trial(rows,"M21_float_input_rejected",lambda:expect_error(lambda:float_ns["evaluate"](0.1)),lambda r:r["rejected"],
          "The runtime input contract refuses lossy float conversion.")
    redundant=math_spec("A conservative guard-equivalence boundary",["x"],const(1),[{"op":"nonzero","expr":add(power(x,2),const(1))}])
    redundant_code,_=mathcode.construct(redundant)
    without_guard="\n".join(line for line in redundant_code.splitlines() if not line.startswith("    if (") and not line.startswith("        raise ValueError"))+"\n"
    trial(rows,"M22_conservative_domain_boundary",lambda:mathcode.score(redundant,without_guard),
          lambda r:r["status"]=="REJECTED" and r["details"]["symbolic_difference"]=="0",
          "Observed conservative refusal: x^2+1 is nonzero on Q, but the factor-set domain checker rejects dropping its explicit guard. Domain equivalence is sufficient, not complete.")
    save(out/"MATH_TRIALS.json",{"schema":"mathematical-translation-trials-v0.1","trials":rows})
    return rows


def random_polynomials(mathcode):
    rng=random.Random(20261130);comparisons=0;mismatches=[]
    for case in range(12):
        coefficients=[Fraction(rng.randint(-8,8),rng.randint(1,5)) for _ in range(1+case%6)]
        expression=add(*(mul(const(c),power(var("x"),n)) for n,c in enumerate(coefficients)))
        spec=math_spec("Seeded polynomial "+str(case),["x"],expression);code,_=mathcode.construct(spec)
        for value in [Fraction(-3),Fraction(-1),Fraction(0),Fraction(1,3),Fraction(1),Fraction(2),Fraction(7,2)]:
            expected=Fraction(0)
            for coefficient in reversed(coefficients): expected=expected*value+coefficient
            actual=mathcode.execute(code,spec,{"x":value});comparisons+=1
            if actual!=str(expected):mismatches.append({"case":case,"x":str(value),"expected":str(expected),"actual":actual})
    return {"comparisons":comparisons,"mismatches":mismatches,"seed":20261130}


def fresh_math_process(examples):
    code="import importlib.util,sys;s=importlib.util.spec_from_file_location('generated',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);assert 'sympy' not in sys.modules;print(m.evaluate(2))"
    return subprocess.run([sys.executable,"-I","-c",code,str(examples/"derivative.py")],capture_output=True,text=True,check=True).stdout.strip()


def gateway_trials(out):
    import tool_gateway
    rows=[];folder=out/"gateway";folder.mkdir()
    trial(rows,"G01_writing_construct",lambda:tool_gateway.invoke({"tool":"writing.construct","arguments":{"brief_source":source(HERE/"examples/inquiry_brief.json"),"output":str(folder/"writing")}}),
          lambda r:r["result"]["selected_indices"]==[0],"The source-bound tool gateway executes writing, persistence, rendering and assessment.")
    trial(rows,"G02_writing_assess",lambda:tool_gateway.invoke({"tool":"writing.assess","arguments":{"contract_source":source(folder/"writing/authority.json"),"bundle_source":source(folder/"writing/0/events.json"),"output":str(folder/"writing_assessment.json")}}),
          lambda r:r["result"]["status"]=="ADMITTED","The independent callable writing scorer consumes the actual bundle.")
    trial(rows,"G03_math_construct",lambda:tool_gateway.invoke({"tool":"math.construct","arguments":{"specification_source":source(out/"math/rational.json"),"output":str(folder/"math")}}),
          lambda r:r["result"]["status"]=="ADMITTED","The mathematical constructor gateway emits actual standalone code.")
    trial(rows,"G04_math_assess",lambda:tool_gateway.invoke({"tool":"math.assess","arguments":{"specification_source":source(out/"math/rational.json"),"code_source":source(folder/"math/generated.py"),"output":str(folder/"math_assessment.json")}}),
          lambda r:r["result"]["status"]=="ADMITTED","The mathematical scorer gateway consumes actual emitted bytes.")
    stale=source(out/"math/rational.json");stale["sha256"]="0"*64
    trial(rows,"G05_stale_binding",lambda:expect_error(lambda:tool_gateway.invoke({"tool":"math.construct","arguments":{"specification_source":stale,"output":str(folder/"must_not_exist")}})),
          lambda r:r["rejected"] and not (folder/"must_not_exist").exists(),"Changed source binding refuses before an artifact is created.")
    save(out/"GATEWAY_TRIALS.json",{"trials":rows});return rows


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--out",required=True); parser.add_argument("--language-only",action="store_true")
    args=parser.parse_args(); out=Path(args.out); out.mkdir(parents=True,exist_ok=False)
    rows=language_trials(out)
    if not args.language_only:
        rows+=math_trials(out,rows)
        rows+=gateway_trials(out)
    save(out/"ALL_TRIALS.json",{"schema":"mechanism-tools-trials-v0.1","trials":rows,
                                "source_bindings":[source(HERE/name) for name in ["contracts.py","writing.py","math_codegen.py","run_trials.py","tool_gateway.py"]]})
    result={"passed":all(r["passed"] for r in rows),"cases":len(rows),"failed":[r["id"] for r in rows if not r["passed"]]}
    save(out/"SUMMARY.json",result); print(json.dumps(result)); return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

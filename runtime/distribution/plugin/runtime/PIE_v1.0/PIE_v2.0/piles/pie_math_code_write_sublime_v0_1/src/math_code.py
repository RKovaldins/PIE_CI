"""Ordinary mathematical expression -> source-bound code -> actual certification.

The ingress constructs its own typed AST and nonzero-domain bindings. It never
evals/sympifies input strings. The old exact compiler and independent target AST
reader remain unchanged reusable parents.
"""
from __future__ import annotations

import argparse
import ast
from fractions import Fraction
import itertools
import json
import math
from pathlib import Path

from common import PACKAGE, ROOT, diagnostic, digest, load, load_legacy_math, missing, save, source


def parse_expression(text, *, undertaking=None):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("mathematical expression of 1..16000 characters required")
    tree = ast.parse(text.strip().replace("^", "**"), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 512:
        raise ValueError("mathematical ingress AST bound exceeded")
    variables, bound, denominators = set(), set(), []

    def integer(node):
        if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) < 10**128:
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -integer(node.operand)
        raise ValueError("exact bounded integer required")

    def symbol(node):
        if not isinstance(node, ast.Name) or not node.id.isascii() or not node.id.isidentifier() or node.id.startswith("_"):
            raise ValueError("ordinary mathematical variable required")
        variables.add(node.id)
        return node.id

    def read(node):
        if isinstance(node, (ast.Constant, ast.UnaryOp)):
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and not isinstance(node.operand,ast.Constant):
                return {"op":"mul","args":[{"op":"const","value":-1},read(node.operand)]}
            return {"op":"const","value":integer(node)}
        if isinstance(node,ast.Name):
            return {"op":"var","name":symbol(node)}
        if isinstance(node,ast.BinOp):
            if isinstance(node.op, ast.Pow):
                exponent = integer(node.right)
                if exponent < 0:
                    denominator = {"op":"pow","base":read(node.left),"exponent":-exponent}
                    denominators.append(denominator)
                    return {"op":"div","left":{"op":"const","value":1},"right":denominator}
                return {"op":"pow","base":read(node.left),"exponent":exponent}
            left,right=read(node.left),read(node.right)
            for kind,op in [(ast.Add,"add"),(ast.Mult,"mul"),(ast.Sub,"sub"),(ast.Div,"div")]:
                if isinstance(node.op,kind):
                    if op == "div": denominators.append(right)
                    return {"op":op,"args":[left,right]} if op in ("add","mul") else {"op":op,"left":left,"right":right}
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and not node.keywords:
            name,args=node.func.id,node.args
            if name in ("diff","D") and len(args) in (2,3):
                var=symbol(args[1]);return {"op":"derivative","expr":read(args[0]),"var":var,"order":integer(args[2]) if len(args)==3 else 1}
            if name in ("rem","remainder") and len(args)==3:
                var=symbol(args[2]);return {"op":"remainder","expr":read(args[0]),"modulus":read(args[1]),"var":var}
            if name == "at" and len(args)==3:
                var=symbol(args[1]);bound.add(var)
                value=Fraction(ast.unparse(args[2]))
                return {"op":"at","expr":read(args[0]),"var":var,"value":str(value)}
        raise ValueError("operation outside mathematical ingress: " + type(node).__name__)

    expression=read(tree.body)
    runtime=sorted(variables-bound)
    # Domain restrictions are derived before algebraic cancellation, retaining
    # denominator information that a simplified expression would erase.
    assumptions=[{"op":"nonzero","expr":v} for v in denominators]
    spec={"schema":"math-mechanism-v0.1","name":"Ordinary mathematical input",
          "undertaking":undertaking or "Realize the supplied exact mathematical operation on its declared nonzero rational domain",
          "domain":"Q","variables":runtime,"bound_symbols":sorted(bound),"expression":expression,"assumptions":assumptions}
    return spec,{"schema":"automatic-math-ingress-v0.1","original":text,"syntax":"restricted mathematical expression; ^, diff/D, rem/remainder, at",
                 "variables_inferred":runtime,"bound_symbols_inferred":sorted(bound),"domain_assumptions_derived":assumptions,
                 "binding_scope":"Declared expression syntax -> typed operation, not arbitrary prose intent"}


def score(spec,code,*,out=None):
    backend=load_legacy_math()
    report=backend.score(spec,code)
    model=backend.interpret(spec)
    tests=[]
    samples=[]
    values=[Fraction(-2),Fraction(-1),Fraction(0),Fraction(1,3),Fraction(1),Fraction(2)]
    if report["status"] == "ADMITTED":
        symbols=model["inputs"]
        for ix,point in enumerate(itertools.product(values,repeat=len(symbols))):
            if ix>=48: break
            bindings=dict(zip(symbols,point))
            substitutions={symbols[n]:backend.sp.Rational(v.numerator,v.denominator) for n,v in bindings.items()}
            admitted=all(g.subs(substitutions)!=0 for g in model["guards"].values())
            if not admitted:
                try: backend.execute(code,spec,bindings)
                except ValueError: samples.append({"inputs":{k:str(v) for k,v in bindings.items()},"domain":"EXCLUDED","guard_refused":True})
                else: samples.append({"inputs":{k:str(v) for k,v in bindings.items()},"domain":"EXCLUDED","guard_refused":False})
                continue
            actual=backend.execute(code,spec,bindings)
            expected=str(model["expression"].subs(substitutions))
            samples.append({"inputs":{k:str(v) for k,v in bindings.items()},"actual":actual,"reference":expected,"equal":Fraction(actual)==Fraction(expected)})
        tests.append(diagnostic("actual_exact_execution",all(s.get("equal",s.get("guard_refused",False)) for s in samples),True,evidence=samples))
        poisoned=code+"\nprint('unbound effect')\n"
        tests.append(diagnostic("unbound_effect_refusal",backend.score(spec,poisoned)["status"],"REJECTED"))
        wrong=code.rsplit("    return ",1)
        if len(wrong)==2:
            mutant=wrong[0]+"    return ("+wrong[1].strip()+") + Fraction(1, 1)\n"
            tests.append(diagnostic("changed_consequence_refusal",backend.score(spec,mutant)["status"],"REJECTED"))
        if model["guards"]:
            stripped="\n".join(line for line in code.splitlines() if not line.startswith("    if (") and not line.startswith("        raise ValueError"))+"\n"
            tests.append(diagnostic("domain_erasure_refusal",backend.score(spec,stripped)["status"],"REJECTED"))
        # Independently decoded target operation supplies an actual reverse leg.
        candidate=backend.inspect_code(code,spec)
        reverse={"expression":str(backend.sp.cancel(candidate["expression"])),"domain_guards":[str(x) for x in candidate["guards"].values()],
                 "source_expression":str(model["expression"]),"scope":"operative rational-function class and domain, not source algorithm/history"}
        variables=list(symbols.values())
        sh=backend.sp.hessian(model["expression"],variables) if variables else backend.sp.zeros(0)
        th=backend.sp.hessian(candidate["expression"],variables) if variables else backend.sp.zeros(0)
        tests.append(diagnostic("symbolic_hessian_face",all(backend.sp.cancel(v)==0 for v in sh-th),True,
                                evidence={"source":str(sh),"target":str(th),"chart":[str(v) for v in variables],"scope":"same exact rational coordinates; native matched-response stage is separate"}))
    else:
        reverse=None
        tests.append(missing("actual_execution","Only independently admitted code may execute",evidence=report))
    result={"schema":"PIE_math_code-score-v0.1","status":report["status"],"fidelity":report,"diagnostics":tests,"reverse_recovery":reverse,
            "source_binding":source(backend.__file__),"cost":{"code_bytes":len(code.encode("utf-8")),"sample_count":len(samples)},
            "missing_semantic_bindings":["Arbitrary human prose intent -> supplied mathematical expression remains outside the expression parser.","Universal Python/Fraction implementation refinement is separate from particular generated-expression certification."]}
    if out:save(out,result)
    return result


def execute(expression,out,*,undertaking=None,code=None,certify=True):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    spec,ingress=parse_expression(expression,undertaking=undertaking)
    save(out/"INPUT.json",{"expression":expression,"undertaking":undertaking})
    save(out/"SPECIFICATION.json",spec);save(out/"INGRESS.json",ingress)
    backend=load_legacy_math()
    if code is None:code,build=backend.construct(spec)
    else:build={"candidate":"caller-supplied code; no execution until independent assessment"}
    (out/"generated.py").write_text(code,encoding="utf-8")
    save(out/"BUILD.json",build)
    assessment=score(spec,code,out=out/"SCORE.json")
    certification=None
    if certify:
        import lean_certify
        certification=lean_certify.certify(spec,code,out/"certification",diagnostics=assessment)
    status=assessment["status"]
    if certify and status=="ADMITTED":
        status="SCOPED_FORMAL_CERTIFICATE" if certification.get("formal_status")=="ORIGINAL_THREE_KERNELS_ACCEPTED" else "NEEDS_BINDINGS"
    result={"schema":"PIE_math_code-return-v0.1","status":status,"execution_status":assessment["status"],"input":source(out/"INPUT.json"),"specification":source(out/"SPECIFICATION.json"),
            "code":source(out/"generated.py"),"assessment":source(out/"SCORE.json"),"certification":certification,
            "route":"ordinary expression -> auto-bound typed mechanism -> actual code -> independent recovery/score -> Colosseum/Lean",
            "implementation":source(__file__)}
    save(out/"RESULT.json",result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("execute");g=p.add_mutually_exclusive_group(required=True);g.add_argument("--expr");g.add_argument("--input",type=Path)
    p.add_argument("--purpose");p.add_argument("--out",type=Path,required=True);p.add_argument("--code",type=Path);p.add_argument("--no-certify",action="store_true",help="explicit diagnostic-only exit; default runs certification")
    p=sub.add_parser("score");p.add_argument("--expr",required=True);p.add_argument("--code",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    args=parser.parse_args(argv)
    if args.command=="execute":
        expression=args.expr if args.expr is not None else args.input.read_text(encoding="utf-8-sig")
        result=execute(expression,args.out,undertaking=args.purpose,code=args.code.read_text(encoding="utf-8") if args.code else None,certify=not args.no_certify)
    else:
        spec,_=parse_expression(args.expr);result=score(spec,args.code.read_text(encoding="utf-8"),out=args.out)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"] in {"ADMITTED","SCOPED_FORMAL_CERTIFICATE"} else 2


if __name__=="__main__":raise SystemExit(main())

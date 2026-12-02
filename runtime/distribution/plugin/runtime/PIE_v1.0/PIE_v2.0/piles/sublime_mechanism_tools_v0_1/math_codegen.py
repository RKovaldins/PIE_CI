"""Bounded exact mathematics -> standalone Fraction code -> independent validation.

Source JSON and the emitted Python AST have separate interpreters. Equality is
symbolic rational identity under an explicit domain. The trusted algebra system
is SymPy; this is not a kernel proof of arbitrary Python.
"""
from __future__ import annotations

import argparse
import ast
from fractions import Fraction
import json
import keyword
from pathlib import Path
import re

import sympy as sp

from contracts import assess, digest, gate, load, save, source

PRELUDE = "from fractions import Fraction\n\n"
RESERVED = {"Fraction", "evaluate", "type", "int", "TypeError", "ValueError"}


def rational(value):
    if type(value) not in (int, str) or len(str(value)) > 128 or not re.fullmatch(r"-?\d+(?:/[1-9]\d*)?", str(value)):
        raise ValueError("exact rational literal required, at most 128 characters")
    result = Fraction(value)
    return sp.Rational(result.numerator, result.denominator)


def identifiers(names):
    if not isinstance(names,list) or len(names) > 16 or len(names) != len(set(names)):
        raise ValueError("unique symbol list, at most 16")
    if any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",n) or keyword.iskeyword(n) or n in RESERVED for n in names):
        raise ValueError("unsupported/reserved symbol name")
    return {n:sp.Symbol(n) for n in names}


def factors(expression, symbols):
    expression = sp.cancel(expression)
    if expression == 0:
        raise ValueError("empty nonzero domain")
    if not expression.free_symbols <= set(symbols):
        raise ValueError("nonzero domain must refer only to runtime inputs")
    if not symbols:
        return {}
    polynomial = sp.Poly(expression,*symbols,domain=sp.QQ)
    if polynomial.total_degree() > 24 or len(polynomial.terms()) > 256:
        raise ValueError("domain polynomial exceeds bounds")
    result={}
    for factor,_ in sp.factor_list(polynomial.as_expr(),*symbols)[1]:
        normalized=sp.Poly(factor,*symbols,domain=sp.QQ).monic().as_expr()
        result[sp.srepr(normalized)]=normalized
    return result


def interpret(spec):
    if spec.get("schema") != "math-mechanism-v0.1" or spec.get("domain") != "Q" or not spec.get("undertaking"):
        raise ValueError("explicit math-mechanism-v0.1 undertaking over Q required")
    if set(spec)-{"schema","name","undertaking","domain","variables","bound_symbols","expression","assumptions","sources"}:
        raise ValueError("unknown specification fields")
    inputs=identifiers(spec["variables"]); bound=identifiers(spec.get("bound_symbols",[]))
    if inputs.keys() & bound.keys():
        raise ValueError("input and bound symbol sets overlap")
    symbols={**inputs,**bound}; input_symbols=list(inputs.values()); needed={}; count=0
    def read(node,depth=0):
        nonlocal count
        count+=1
        if count > 256 or depth > 32 or not isinstance(node,dict):
            raise ValueError("source grammar bound exceeded")
        op=node.get("op")
        fields={"const":{"op","value"},"var":{"op","name"},"add":{"op","args"},"mul":{"op","args"},
                "sub":{"op","left","right"},"div":{"op","left","right"},"pow":{"op","base","exponent"},
                "derivative":{"op","expr","var","order"},"remainder":{"op","expr","modulus","var"},
                "at":{"op","expr","var","value"}}
        if op not in fields or set(node) != fields[op]:
            raise ValueError("unsupported/malformed source operation: "+str(op))
        if op == "const": return rational(node["value"])
        if op == "var":
            if node["name"] not in symbols: raise ValueError("unbound mathematical symbol")
            return symbols[node["name"]]
        if op in ("add","mul"):
            if not isinstance(node["args"],list) or not 1 <= len(node["args"]) <= 32: raise ValueError("arity 1..32 required")
            children=[read(c,depth+1) for c in node["args"]]
            result=sp.Add(*children) if op == "add" else sp.Mul(*children)
        elif op in ("sub","div"):
            left,right=read(node["left"],depth+1),read(node["right"],depth+1)
            if op == "div":
                needed.update(factors(right,input_symbols))
                result=left/right
            else: result=left-right
        elif op == "pow":
            power=node["exponent"]
            if type(power) is not int or not 0 <= power <= 12: raise ValueError("source exponent must be 0..12")
            result=read(node["base"],depth+1)**power
        elif op in ("derivative","remainder","at"):
            if node["var"] not in symbols: raise ValueError("operation uses an unbound symbol")
            var=symbols[node["var"]]; expression=read(node["expr"],depth+1)
            poly=sp.Poly(expression,var)
            if poly.degree() > 12: raise ValueError("polynomial degree bound 12 exceeded")
            if op == "derivative":
                order=node["order"]
                if type(order) is not int or not 0 <= order <= 8: raise ValueError("derivative order 0..8 required")
                result=sp.diff(expression,var,order)
            elif op == "remainder":
                modulus=sp.Poly(read(node["modulus"],depth+1),var)
                if not 1 <= modulus.degree() <= 12 or modulus.LC() != 1:
                    raise ValueError("a monic modulus of degree 1..12 is required")
                result=sp.rem(poly,modulus).as_expr()
            else: result=expression.subs(var,rational(node["value"]))
        else: raise ValueError("unreachable operation")
        numerator,denominator=sp.fraction(sp.cancel(result))
        if symbols and (sp.Poly(numerator,*symbols.values()).total_degree() > 24 or sp.Poly(denominator,*symbols.values()).total_degree() > 24):
            raise ValueError("result degree bound 24 exceeded")
        if sp.count_ops(result) > 512: raise ValueError("expression complexity bound exceeded")
        return result
    expression=read(spec["expression"])
    guards={}
    for assumption in spec.get("assumptions",[]):
        if set(assumption)!={"op","expr"} or assumption["op"]!="nonzero": raise ValueError("only explicit nonzero polynomial assumptions are supported")
        guards.update(factors(read(assumption["expr"]),input_symbols))
    if not needed.keys() <= guards.keys():
        raise ValueError("missing nonzero domain bindings: "+str([str(needed[k]) for k in needed.keys()-guards.keys()]))
    if not expression.free_symbols <= set(input_symbols):
        raise ValueError("bound polynomial symbols remain in the scalar output; supply a query")
    for ref in spec.get("sources",[]):
        from contracts import check_source
        check_source(ref)
    return {"expression":sp.cancel(expression),"inputs":inputs,"guards":guards,"source_nodes":count}


def emit(expression):
    if isinstance(expression,sp.Rational): return f"Fraction({expression.p}, {expression.q})"
    if isinstance(expression,sp.Symbol): return str(expression)
    if isinstance(expression,(sp.Add,sp.Mul)):
        op=" + " if isinstance(expression,sp.Add) else " * "
        return "("+op.join(emit(a) for a in expression.args)+")"
    if isinstance(expression,sp.Pow) and expression.exp.is_Integer and abs(int(expression.exp))<=24:
        return "("+emit(expression.base)+" ** "+str(int(expression.exp))+")"
    raise ValueError("normal form has no bound Python emitter")


def prefix(names):
    lines=["def evaluate("+", ".join(names)+"):"]
    for name in names:
        lines.extend([f"    if type({name}) not in (int, Fraction):", "        raise TypeError('inputs must be exact int or Fraction')", f"    {name} = Fraction({name})"])
    return lines


def construct(spec):
    model=interpret(spec); lines=prefix(spec["variables"])
    for _,condition in sorted(model["guards"].items()):
        lines.extend(["    if "+emit(condition)+" == 0:","        raise ValueError('outside admitted nonzero domain')"])
    lines.append("    return "+emit(model["expression"]))
    code=PRELUDE+"\n".join(lines)+"\n"
    return code,{"schema":"mathematical-code-build-v0.1","specification_sha256":digest(spec),
                 "source_expression":str(model["expression"]),"domain_guards":[str(v) for _,v in sorted(model["guards"].items())],
                 "generator_source":source(__file__),"normalizer":"SymPy "+sp.__version__,
                 "standalone_runtime":"Python standard library fractions.Fraction", "interpretation":"exact rational scalar function on the declared nonzero domain"}


def inspect_code(code, spec):
    """Read a restricted executable Python body; never eval arbitrary input code."""
    if len(code)>100000: raise ValueError("code size bound exceeded")
    tree=ast.parse(code)
    if sum(1 for _ in ast.walk(tree))>10000: raise ValueError("AST size bound exceeded")
    if len(tree.body)!=2 or ast.dump(tree.body[0])!=ast.dump(ast.parse(PRELUDE).body[0]) or not isinstance(tree.body[1],ast.FunctionDef):
        raise ValueError("expected Fraction import and one evaluate function")
    function=tree.body[1]
    expected=ast.parse(PRELUDE+"\n".join(prefix(spec["variables"]))+"\n    return Fraction(0, 1)\n").body[1]
    if function.name!="evaluate" or function.decorator_list or function.returns or function.type_comment or ast.dump(function.args)!=ast.dump(expected.args):
        raise ValueError("function interface changed")
    # Each input contributes an if statement and an assignment, not three AST nodes.
    count=2*len(spec["variables"])
    if [ast.dump(n) for n in function.body[:count]] != [ast.dump(n) for n in expected.body[:count]]:
        raise ValueError("exact input conversion/guard changed")
    if not function.body[count:] or not isinstance(function.body[-1],ast.Return):
        raise ValueError("single final return required")
    symbols=identifiers(spec["variables"]); poles={}
    def integer(node):
        if isinstance(node,ast.Constant) and type(node.value) is int and abs(node.value)<10**128: return node.value
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub): return -integer(node.operand)
        raise ValueError("bounded integer literal expected")
    def read(node):
        if isinstance(node,ast.Name) and node.id in symbols: return symbols[node.id]
        if isinstance(node,(ast.Constant,ast.UnaryOp)):
            raise ValueError("arithmetic constants must use Fraction(p, q); bare integer division/negative powers can create floats")
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="Fraction" and len(node.args)==2 and not node.keywords:
            denominator=integer(node.args[1])
            if denominator==0: raise ValueError("zero rational denominator")
            return sp.Rational(integer(node.args[0]),denominator)
        if isinstance(node,ast.BinOp):
            left=read(node.left)
            if isinstance(node.op,ast.Pow):
                power=integer(node.right)
                if abs(power)>24: raise ValueError("target exponent bound exceeded")
                if power<0: poles.update(factors(left,list(symbols.values())))
                return left**power
            right=read(node.right)
            if isinstance(node.op,ast.Add): return left+right
            if isinstance(node.op,ast.Sub): return left-right
            if isinstance(node.op,ast.Mult): return left*right
            if isinstance(node.op,ast.Div):
                poles.update(factors(right,list(symbols.values())))
                return left/right
        raise ValueError("Python construct outside the admitted exact arithmetic language")
    actual_guards={}
    for statement in function.body[count:-1]:
        if not isinstance(statement,ast.If) or statement.orelse or len(statement.body)!=1:
            raise ValueError("only nonzero-domain guards may precede return")
        test=statement.test
        if not isinstance(test,ast.Compare) or len(test.ops)!=1 or not isinstance(test.ops[0],ast.Eq) or len(test.comparators)!=1 or integer(test.comparators[0])!=0:
            raise ValueError("domain guard must test equality to zero")
        expected_raise=ast.parse("raise ValueError('outside admitted nonzero domain')").body[0]
        if ast.dump(statement.body[0])!=ast.dump(expected_raise): raise ValueError("domain guard action changed")
        actual_guards.update(factors(read(test.left),list(symbols.values())))
    expression=read(function.body[-1].value)
    return {"expression":expression,"guards":actual_guards,"poles":poles,"ast_nodes":sum(1 for _ in ast.walk(tree))}


def score(spec, code):
    model=interpret(spec)
    try:
        candidate=inspect_code(code,spec)
        identity=sp.cancel(candidate["expression"]-model["expression"])==0
        domain=candidate["guards"].keys()==model["guards"].keys()
        defined=candidate["poles"].keys()<=candidate["guards"].keys()
        gates=[gate("admitted_python",True),gate("semantic_identity",bool(identity)),gate("same_input_domain",domain),gate("arithmetic_defined",defined)]
        features={"semantic_fidelity":float(identity),"domain_fidelity":float(domain),"defined_execution":float(defined)}
        detail={"symbolic_difference":str(sp.cancel(candidate["expression"]-model["expression"])),
                "expected_guards":[str(v) for v in model["guards"].values()],"actual_guards":[str(v) for v in candidate["guards"].values()],
                "arithmetic_poles":[str(v) for v in candidate["poles"].values()]}
        size=candidate["ast_nodes"]
    except (ValueError,KeyError,TypeError,SyntaxError,sp.PolynomialError) as exc:
        gates=[gate("admitted_python",False,str(exc))]; features={"semantic_fidelity":None,"domain_fidelity":None,"defined_execution":None}
        detail={"validation_error":str(exc)};size=None
    result=assess("mathematical_translation",{"code":code},spec,gates,features,
                  {"semantic_fidelity":2,"domain_fidelity":2,"defined_execution":1},
                  ["Source undertaking-to-formula adequacy remains an explicit authored specification binding.",
                   "Symbolic identity uses trusted SymPy normalization and this restricted AST semantics; it is not a Lean/kernel certificate.",
                   "Nonlinear stateful, stochastic, floating-point and unrestricted Python semantics are outside this backend."],
                  {"source_nodes":model["source_nodes"],"python_ast_nodes":size,"code_characters":len(code)})
    result.update({"fidelity_score":result["mechanism_score"],"evidence_scope":"SYMBOLIC_RATIONAL_IDENTITY_AND_DOMAIN_CHECK_ON_RESTRICTED_PYTHON_AST",
                   "details":detail,"scorer_source":source(__file__),"normalizer":"SymPy "+sp.__version__})
    return result


def execute(code, spec, inputs):
    """Execute only after the independent restricted-language checker admits it."""
    report=score(spec,code)
    if report["status"]!="ADMITTED": raise ValueError("code not admitted: "+str(report["failed_gates"]))
    if set(inputs)!=set(spec["variables"]): raise ValueError("input bindings must exactly match the specification")
    namespace={}
    exec(compile(code,"<validated-generated-math>","exec"),namespace)
    values={k:Fraction(str(v)) if type(v) in (int,str) else v for k,v in inputs.items()}
    output=namespace["evaluate"](**values)
    return str(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("build");p.add_argument("specification");p.add_argument("out")
    p=sub.add_parser("score");p.add_argument("specification");p.add_argument("code");p.add_argument("out")
    p=sub.add_parser("run");p.add_argument("specification");p.add_argument("code");p.add_argument("inputs")
    args=parser.parse_args(); spec=load(args.specification)
    if args.command=="build":
        code,receipt=construct(spec);out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
        (out/"generated.py").write_text(code,encoding="utf-8");save(out/"BUILD.json",receipt)
        report=score(spec,code);save(out/"ASSESSMENT.json",report);print(json.dumps(report,indent=2))
    elif args.command=="score":
        report=score(spec,Path(args.code).read_text(encoding="utf-8"));save(args.out,report);print(json.dumps(report,indent=2))
    else: print(execute(Path(args.code).read_text(encoding="utf-8"),spec,load(args.inputs)))


if __name__=="__main__":
    main()

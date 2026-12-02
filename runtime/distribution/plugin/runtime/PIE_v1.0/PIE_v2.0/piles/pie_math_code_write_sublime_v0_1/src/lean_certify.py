"""Per-artifact rational semantics -> original three-kernel Comparator -> PIE Verify.

Source JSON and Python arithmetic are translated independently to Lean. The
statement quantifies over every rational input and retains source/target domains.
This certifies the submitted mathematical interpretation of a restricted program;
the Python interpreter, AST adapter and source-intent binding remain explicit.
No frozen publication/checker result is modified or reused as a fresh acceptance.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[4]
LEGACY = ROOT / "PIE_v2.0/piles/sublime_mechanism_tools_v0_1"
ORIGINAL = ROOT / "PIE_v2.0/piles/cognition_claim_certification_v0_1"
ENVIRONMENT = ROOT / "PIE_v2.0/piles/whole_manuscript_certification_successor_v0_1/LEAN_ENVIRONMENT.json"


def bind(path):
    p = Path(path).resolve()
    return {"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def save(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rational(value):
    q = Fraction(str(value))
    return f"(({q.numerator} : ℚ) / ({q.denominator} : ℚ))"


def conjunction(parts):
    return " ∧ ".join(f"({p})" for p in parts) if parts else "True"


def _legacy():
    # Existing admission/scoring is retained. The Lean source expression below
    # is NOT obtained from that scorer's normalized SymPy expression.
    if str(LEGACY) not in sys.path:
        sys.path.insert(0, str(LEGACY))
    import math_codegen
    return math_codegen


def source_expression(node, environment):
    """Direct structural interpretation of the supplied mathematical JSON AST."""
    op = node["op"]
    if op == "const":
        return rational(node["value"])
    if op == "var":
        if node["name"] not in environment:
            raise ValueError("unconsumed polynomial symbol: " + node["name"])
        return environment[node["name"]]
    if op in ("add", "mul"):
        symbol = " + " if op == "add" else " * "
        return "(" + symbol.join(source_expression(c, environment) for c in node["args"]) + ")"
    if op in ("sub", "div"):
        return "(" + source_expression(node["left"], environment) + (" - " if op == "sub" else " / ") + source_expression(node["right"], environment) + ")"
    if op == "pow":
        return "(" + source_expression(node["base"], environment) + " ^ " + str(node["exponent"]) + ")"
    if op == "at":
        env = dict(environment)
        env[node["var"]] = rational(node["value"])
        return source_expression(node["expr"], env)
    if op in ("derivative", "remainder"):
        var = node["var"]
        if var not in environment:
            raise ValueError("polynomial operation needs an admitted evaluation point: " + var)
        p = polynomial(node["expr"], var, environment)
        if op == "derivative":
            for _ in range(node["order"]):
                p = f"Polynomial.derivative ({p})"
        else:
            q = polynomial(node["modulus"], var, environment)
            p = f"Polynomial.modByMonic ({p}) ({q})"
        return f"Polynomial.eval ({environment[var]}) ({p})"
    raise ValueError("source operation has no Lean denotation: " + str(op))


def polynomial(node, var, environment):
    op = node["op"]
    if op == "var" and node["name"] == var:
        return "(Polynomial.X : Polynomial ℚ)"
    if op in ("const", "var"):
        return "Polynomial.C (" + source_expression(node, environment) + ")"
    if op in ("add", "mul"):
        sep = " + " if op == "add" else " * "
        return "(" + sep.join(polynomial(c, var, environment) for c in node["args"]) + ")"
    if op == "sub":
        return "(" + polynomial(node["left"], var, environment) + " - " + polynomial(node["right"], var, environment) + ")"
    if op == "pow":
        return "(" + polynomial(node["base"], var, environment) + " ^ " + str(node["exponent"]) + ")"
    if op == "div":
        def contains(n):
            if isinstance(n, dict):
                return (n.get("op") == "var" and n.get("name") == var) or any(contains(v) for v in n.values())
            return isinstance(n, list) and any(contains(v) for v in n)
        if contains(node["right"]):
            raise ValueError("rational function is not a polynomial in " + var)
        return "(" + polynomial(node["left"], var, environment) + " * Polynomial.C (1 / (" + source_expression(node["right"], environment) + ")))"
    if op == "derivative" and node["var"] == var:
        p = polynomial(node["expr"], var, environment)
        for _ in range(node["order"]):
            p = f"Polynomial.derivative ({p})"
        return p
    if op == "remainder" and node["var"] == var:
        return f"Polynomial.modByMonic ({polynomial(node['expr'], var, environment)}) ({polynomial(node['modulus'], var, environment)})"
    if op == "at":
        return "Polynomial.C (" + source_expression(node, environment) + ")"
    raise ValueError("nested polynomial operation needs an explicit multivariate binding")


def target_expression(node, environment, poles):
    """Independent Python AST -> exact rational Lean expression, no eval/SymPy."""
    if isinstance(node, ast.Name) and node.id in environment:
        return environment[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Fraction" and len(node.args) == 2:
        def integer(n):
            if isinstance(n, ast.Constant) and type(n.value) is int:
                return n.value
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
                return -integer(n.operand)
            raise ValueError("integer Fraction coefficient required")
        return rational(Fraction(integer(node.args[0]), integer(node.args[1])))
    if isinstance(node, ast.BinOp):
        left = target_expression(node.left, environment, poles)
        if isinstance(node.op, ast.Pow):
            exponent = ast.literal_eval(node.right)
            if type(exponent) is not int or abs(exponent) > 24:
                raise ValueError("bounded integral exponent required")
            if exponent < 0:
                poles.append(left)
                return f"(({left}) ^ {abs(exponent)})⁻¹"
            return f"(({left}) ^ {exponent})"
        right = target_expression(node.right, environment, poles)
        operators = {ast.Add: " + ", ast.Sub: " - ", ast.Mult: " * ", ast.Div: " / "}
        if type(node.op) not in operators:
            raise ValueError("unbound Python arithmetic")
        if isinstance(node.op, ast.Div):
            poles.append(right)
        return "(" + left + operators[type(node.op)] + right + ")"
    raise ValueError("target construct has no admitted Lean interpretation")


SIMPLIFY = "Polynomial.eval_add, Polynomial.eval_sub, Polynomial.eval_mul, Polynomial.eval_pow, Polynomial.eval_C, Polynomial.eval_X, Polynomial.eval_one, Polynomial.eval_zero, Polynomial.derivative_add, Polynomial.derivative_sub, Polynomial.derivative_mul, Polynomial.derivative_pow, Polynomial.derivative_X, Polynomial.derivative_C, Polynomial.derivative_one, Polynomial.derivative_zero"


def formal_sources(spec, code):
    env = {name: "v" + str(i) for i, name in enumerate(spec["variables"])}
    source = source_expression(spec["expression"], env)
    fn = ast.parse(code).body[-1]
    poles = []
    target = target_expression(fn.body[-1].value, env, poles)
    guard_nodes = fn.body[2*len(spec["variables"]):-1]
    target_guards = [target_expression(s.test.left, env, []) for s in guard_nodes]
    source_guards = [source_expression(a["expr"], env) for a in spec.get("assumptions", [])]
    # Construct algebraic guard normalizations, then prove each identity in
    # Lean. SymPy proposes the factorization; `ring` checks it independently.
    backend=_legacy();guard_lemmas=[];guard_names=[]
    symbols=backend.identifiers(spec["variables"])
    for i,assumption in enumerate(spec.get("assumptions",[])):
        probe=dict(spec,expression=assumption["expr"],assumptions=[])
        expression=backend.interpret(probe)["expression"]
        if symbols:
            coefficient,factors=backend.sp.factor_list(expression,*symbols.values())
        else:coefficient,factors=expression,[]
        product=[]
        for factor,power in factors:
            polynomial=backend.sp.Poly(factor,*symbols.values(),domain=backend.sp.QQ)
            coefficient*=polynomial.LC()**power
            monic=polynomial.monic().as_expr()
            lean_factor=target_expression(ast.parse(backend.emit(monic),mode="eval").body,env,[])
            product.append("("+lean_factor+") ^ "+str(power))
        normalized=" * ".join([rational(coefficient)]+product)
        name="guard_nf_"+str(i);guard_names.append(name)
        guard_lemmas.append("  have "+name+" : ("+source_guards[i]+" : ℚ) = ("+normalized+") := by ring\n")
    guard_setup="".join(guard_lemmas)
    guard_simp=", ".join(guard_names)
    params = " ".join(f"({v} : ℚ)" for v in env.values())
    args = " ".join(env.values())
    apply = (" " + args) if args else ""
    forall = ("∀ " + params + ", ") if params else ""
    def uses_polynomial(value):
        if isinstance(value,dict):
            return value.get("op") in {"derivative","remainder"} or any(uses_polynomial(v) for v in value.values())
        return isinstance(value,list) and any(uses_polynomial(v) for v in value)
    poly = uses_polynomial(spec["expression"])
    imports = "import Mathlib.Data.Rat.Defs\n"
    if poly:imports += "import Mathlib.Algebra.Polynomial.Derivative\nimport Mathlib.Algebra.Polynomial.Div\n"
    definitions = f'''{imports}
set_option autoImplicit false
set_option maxHeartbeats 4000000
noncomputable section
namespace PIEMathCode
def sourceValue {params} : ℚ := {source}
def targetValue {params} : ℚ := {target}
def sourceDomain {params} : Prop := {conjunction([f"({p}) ≠ 0" for p in source_guards])}
def targetDomain {params} : Prop := {conjunction([f"({p}) ≠ 0" for p in target_guards])}
def targetDefined {params} : Prop := {conjunction([f"({p}) ≠ 0" for p in poles])}
def claim : Prop :=
  ({forall}(sourceDomain{apply} ↔ targetDomain{apply})) ∧
  ({forall}sourceDomain{apply} → sourceValue{apply} = targetValue{apply}) ∧
  ({forall}targetDomain{apply} → targetDefined{apply})
end PIEMathCode
'''
    intros = "intro " + args if args else "skip"
    # All source/target domains remain in the statement. A failed algebraic
    # domain proof is an actual missing proof, not silently dropped guards.
    domain_proof = f'''  {intros}
{guard_setup}  first
  | solve | unfold sourceDomain targetDomain; norm_num [{guard_simp + ", " if guard_simp else ""}mul_ne_zero_iff, pow_ne_zero_iff]; aesop
  | solve | unfold sourceDomain targetDomain; ring_nf; simp_all [mul_ne_zero_iff, pow_ne_zero_iff]
  | solve | simp_all [sourceDomain, targetDomain, mul_ne_zero_iff, pow_ne_zero_iff]
  | solve | unfold sourceDomain targetDomain; constructor <;> intro h <;> aesop
'''
    unpack = ""
    if len(source_guards) > 1:
        unpack = "  rcases h with ⟨" + ", ".join("h"+str(i) for i in range(len(source_guards))) + "⟩\n"
    faithful_proof = f'''  {intros}
{guard_setup}  intro h
  simp only [sourceDomain] at h
{unpack}  norm_num [sourceValue, targetValue{", " + guard_simp if guard_simp else ""}{", " + SIMPLIFY if poly else ""}] at * <;> ring_nf at * <;> field_simp [*] <;> ring
'''
    defined_proof = f'''  {intros}
  first
  | solve | unfold targetDomain targetDefined; ring_nf; simp_all [mul_ne_zero_iff, pow_ne_zero_iff]
  | solve | simp_all [targetDomain, targetDefined, mul_ne_zero_iff, pow_ne_zero_iff]
  | solve | intro h; unfold targetDomain at h; unfold targetDefined; aesop
'''
    proof = f'''import Statement
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.NormNum
import Aesop
set_option autoImplicit false
set_option maxHeartbeats 4000000
noncomputable section
namespace PIEMathCode
theorem certified : claim := by
  unfold claim
  refine ⟨?_, ?_, ?_⟩
  ·
{''.join('  '+l+'\n' for l in domain_proof.splitlines())}  ·
{''.join('  '+l+'\n' for l in faithful_proof.splitlines())}  ·
{''.join('  '+l+'\n' for l in defined_proof.splitlines())}
#print axioms certified
end PIEMathCode
'''
    challenge = "import Statement\nnamespace PIEMathCode\ntheorem certified : claim := by sorry\nend PIEMathCode\n"
    return {"Statement": definitions, "Challenge": challenge, "Main": proof}, {"variables": env, "source_expression": source,
            "target_expression": target, "source_domain": source_guards, "target_domain": target_guards,
            "target_arithmetic_poles": poles, "target": "PIEMathCode.certified"}


def _execute(argv, cwd, env, out, label, timeout):
    start = time.monotonic()
    stdout, stderr = out/(label+".stdout"), out/(label+".stderr")
    with stdout.open("wb") as so, stderr.open("wb") as se:
        try:
            p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, stdout=so, stderr=se, timeout=timeout)
            code, timed_out = p.returncode, False
        except subprocess.TimeoutExpired:
            code, timed_out = None, True
    return {"argv": list(map(str, argv)), "exit_code": code, "timed_out": timed_out,
            "elapsed_seconds": time.monotonic()-start, "stdout": bind(stdout), "stderr": bind(stderr)}


def _native_verify(out, facts, sources, dependencies=None):
    """Execute the existing four-component verification path and actual Hessians."""
    native = out/"native_colosseum"
    native.mkdir()
    rows = {name: {"passed": bool(value)} for name, value in facts.items()}
    measurements = native/"MEASUREMENTS.json"
    save(measurements, {"measurements": rows, "sources": sources, "scope": "ACTUAL_THIS_ARTIFACT_PROOF_AND_ADMISSION_RETURNS"})
    residents = [{"id": name, "relation": name, "scope": "bounded mathematical code artifact", "independence_family": name,
                  "aptitudo": name, "valentia": "ACTUAL_EXECUTION", "obligations": [name], "source_ids": ["actual"]} for name in rows]
    authority = {"specification": {"schema": "math-code-proof-trial-v0.1", "pile_id": "math_code_proof", "unknown": "Which scoped proof and implementation predicates are witnessed?", "residents": residents,
                                  "hyperedges": [{"id": "H_actual_proof", "members": list(rows), "joint_obligations": ["Bind actual per-artifact admission and proof returns."]}]},
                 "specification_sources": [{**bind(measurements), "source_id": "actual"}],
                 "theory_zoo_bindings": [{"source_face": k, "target_resident": k} for k in rows],
                 "executable_laws": [{"id": "L_"+k, "resident_id": k, "pointer": "/exact_state/"+k+"/claims/0/data/passed", "operator": "eq", "expected": True,
                                      "obligation": k, "predicate_scope": "ACTUAL_ARTIFACT_PROOF_RECEIPT"} for k in rows]}
    params = native/"ACTION_PARAMETERS.json"
    save(params, {"schema": "pie_matched_hessian_parameters_v0_1", "step": 0.05, "sectors": {"artifact": list(rows)}, "biases": {},
                  "meaning": "Declared receipt predicate discrepancies; not a physical action or proof of general implementation refinement."})
    request = {"authority": authority, "contestant": {"identity": "PIE_math_code::"+bind(measurements)["sha256"],
               "source_bindings": [{**bind(measurements), "source_id": "actual"}], "translation": {"mode": "operation", "query": "ColosseumTrial"},
               "faces": [{"id": k, "source_id": "actual", "source_face": k, "data_pointer": "/measurements/"+k} for k in rows]},
               "parameters_source": bind(params), "claim_scope": list(rows), "claim_target": {"kind": "artifact", "source": bind(measurements)},
               "certification_dependencies": dependencies or {}}
    save(native/"VERIFY_INPUT.json", request)
    if str(ROOT/"PIE_v2.0/Fin") not in sys.path:
        sys.path.insert(0, str(ROOT/"PIE_v2.0/Fin"))
    from pie_runtime import verification_path as verification
    old = os.environ.get("PLUGIN_DATA")
    os.environ["PLUGIN_DATA"] = str(native/"runtime_receipts")
    try:
        current = request
        for index, fn in enumerate([verification.verification_bind, verification.verification_admit, verification.verification_trial, verification.verification_compare]):
            current = fn(current, root=ROOT, runtime_python=sys.executable)
            save(native/(str(index)+"_"+current["port"]+".json"), current)
        return {"status": "EXECUTED", "source": bind(native/"3_VerificationResult.json"), "certificate": current["certificate"],
                "hessian_verdict": current["hessian"].get("verdict"), "stages": list(current["trial"]["stages"]),
                "verification_implementation": bind(ROOT/"PIE_v2.0/Fin/pie_runtime/verification_path.py")}
    finally:
        if old is None:
            os.environ.pop("PLUGIN_DATA", None)
        else:
            os.environ["PLUGIN_DATA"] = old


def certify(spec, code, out, *, sources=None, diagnostics=None, lean_bin=None, mathlib_root=None, timeout=180, certification_dependencies=None):
    """Build and execute this artifact's formal proof and native Colosseum route.

    out is a fresh directory. Optional sources are evidence bindings; optional
    diagnostics are recorded as attributed inputs, never treated as proof.
    Toolchain overrides avoid requiring this development checkout elsewhere.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    save(out/"SPECIFICATION.json", spec)
    (out/"candidate.py").write_text(code, encoding="utf-8")
    save(out/"CALLER_DIAGNOSTICS.json", diagnostics or {})
    report = {"schema": "pie-math-code-colosseum-lean-v0.1", "status": "NEEDS_BINDINGS", "formal_status": "NEEDS_BINDINGS",
              "specification": bind(out/"SPECIFICATION.json"), "code": bind(out/"candidate.py"), "sources": sources or [],
              "scope": "THIS_SOURCE_AST_AND_RESTRICTED_PYTHON_AST_RATIONAL_DENOTATION_FOR_ALL_ADMITTED_INPUTS",
              "universal_python_refinement": "UNESTABLISHED", "source_intent_binding": "CALLER_DECLARED",
              "trusted_boundaries": ["JSON/Python-AST to Lean adapter", "Python/Fraction runtime", "Lean toolchain and permitted original axioms"],
              "execution_journal": [], "open_bindings": []}
    try:
        admission = _legacy().score(spec, code)
        save(out/"ADMISSION.json", admission)
        report["admission"] = bind(out/"ADMISSION.json")
        if admission["status"] != "ADMITTED":
            report["status"] = "REJECTED"
            report["open_bindings"].append("restricted source/target admission failed")
        else:
            formal, meaning = formal_sources(spec, code)
            save(out/"FORMAL_BINDING.json", meaning)
            report["formal_binding"] = bind(out/"FORMAL_BINDING.json")
            folder = out/"formal"
            folder.mkdir()
            for name, text in formal.items():
                (folder/(name+".lean")).write_text(text, encoding="utf-8")
            cfg = json.loads(ENVIRONMENT.read_text()) if ENVIRONMENT.exists() else {}
            binary = Path(lean_bin) if lean_bin else Path(cfg.get("compiler", "lean.exe")).parent
            binary = binary.resolve()
            mathlib = Path(mathlib_root).resolve() if mathlib_root else ROOT/".formal/mathlib-v4.36.0"
            if not all((binary/name).exists() for name in ["lean.exe", "lake.exe", "leanexport.exe", "leanchecker-paranoid.exe", "nanoda_bin.exe"]):
                raise ValueError("BIND_LEAN_TOOLCHAIN: original Lean 4.36.0 / export / independent kernels are required")
            env = os.environ.copy()
            env["PATH"] = str(binary)+os.pathsep+str(Path("C:/Program Files/Git/usr/bin"))+os.pathsep+env.get("PATH", "")
            leans = [folder, mathlib/".lake/build/lib/lean", binary.parent/"lib/lean"]
            packages = mathlib/".lake/packages"
            leans.extend(p/".lake/build/lib/lean" for p in packages.iterdir() if (p/".lake/build/lib/lean").is_dir())
            env["LEAN_PATH"] = os.pathsep.join(map(str, leans))
            env["LEAN_SRC_PATH"] = str(mathlib)
            journal = report["execution_journal"]
            version = _execute([binary/"lean.exe", "--version"], folder, env, out, "version", timeout)
            journal.append(version)
            if version["exit_code"] or "4.36.0" not in Path(version["stdout"]["path"]).read_text(encoding="utf-8"):
                raise ValueError("Original Lean 4.36.0 required")
            for name in ["Statement", "Challenge", "Main"]:
                event = _execute([binary/"lean.exe", "-o", folder/(name+".olean"), folder/(name+".lean")], folder, env, out, "compile_"+name, timeout)
                journal.append(event)
                save(out/"JOURNAL.json", journal)
                if event["exit_code"] != 0:
                    raise ValueError("LEAN_PROOF_OPEN: "+name+"; inspect actual compiler stdout/stderr")
            report["formal_status"] = "LEAN_KERNEL_ACCEPTED"
            original_config = ORIGINAL/"verification_sources/rh_comparator.json"
            prior = json.loads(original_config.read_text())
            primitive_source = binary.parent/"src/lean/lake/Lake/CLI/Check.lean"
            text = primitive_source.read_text(encoding="utf-8")
            region = text[text.index("def primitiveTargets"):text.index("def verifyMatch")]
            primitives = re.findall(r"``([A-Za-z_][A-Za-z0-9_.]*)", "\n".join(line.split("--",1)[0] for line in region.splitlines()))
            names = list(dict.fromkeys(["PIEMathCode.certified"]+prior["permitted_axioms"]+primitives))
            for module in ["Challenge", "Main"]:
                export = out/(module+".export")
                event = _execute([binary/"leanexport.exe", module, "--", *names], folder, env, out, "export_"+module, timeout)
                journal.append(event)
                if event["exit_code"] != 0:
                    raise ValueError("proof export failed: " + module)
                export.write_bytes(Path(event["stdout"]["path"]).read_bytes())
            comparator = {**prior, "challenge_module": "Challenge", "solution_module": "Main", "theorem_names": ["PIEMathCode.certified"],
                          "external_kernels": {key: [(binary/(value[0]+".exe")).as_posix(), *value[1:]] for key,value in prior["external_kernels"].items()}}
            save(out/"comparator.json", comparator)
            event = _execute([binary/"lake.exe", "comparator", "--config", out/"comparator.json", "--challenge-from-export", out/"Challenge.export", "--solution-from-export", out/"Main.export", "--inadvisably-no-sandbox"], folder, env, out, "original_comparator", timeout)
            journal.append(event)
            stdout = Path(event["stdout"]["path"]).read_text(encoding="utf-8")
            accepted = event["exit_code"] == 0 and "Your solution is okay!" in stdout
            kernel_lines = [l for l in stdout.splitlines() if "accepts the solution" in l]
            report["original_comparator"] = {"accepted": accepted, "kernel_acceptance_lines": kernel_lines, "original_config": bind(original_config),
                                              "config": bind(out/"comparator.json"), "challenge": bind(out/"Challenge.export"), "solution": bind(out/"Main.export"),
                                              "source_target": "PIEMathCode.certified", "environment_difference": "original no-sandbox Windows checking of own exports; Linux source-build sandbox is not reproduced"}
            if accepted and len(kernel_lines) == 3:
                report["formal_status"] = "ORIGINAL_THREE_KERNELS_ACCEPTED"
                report["status"] = "SCOPED_FORMAL_CERTIFICATE"
            else:
                report["open_bindings"].append("original three-kernel Comparator acceptance incomplete")
    except Exception as exc:
        report["open_bindings"].append(type(exc).__name__+": "+str(exc))
    save(out/"JOURNAL.json", report["execution_journal"])
    facts = {"R_admission": report.get("admission") is not None and json.loads((out/"ADMISSION.json").read_text())["status"] == "ADMITTED",
             "R_formal_compilation": report["formal_status"] in {"LEAN_KERNEL_ACCEPTED", "ORIGINAL_THREE_KERNELS_ACCEPTED"},
             "R_original_kernels": report["formal_status"] == "ORIGINAL_THREE_KERNELS_ACCEPTED",
             "R_actual_source_binding": bind(out/"candidate.py") == report["code"] and bind(out/"SPECIFICATION.json") == report["specification"]}
    save(out/"PROOF_RESULT.json", report)
    try:
        report["colosseum"] = _native_verify(out, facts, [bind(out/"PROOF_RESULT.json"), bind(__file__)], certification_dependencies)
    except Exception as exc:
        report["colosseum"] = {"status": "NEEDS_BINDINGS", "error": type(exc).__name__+": "+str(exc)}
    report["adapter_source"] = bind(__file__)
    save(out/"RESULT.json", report)
    return report

from __future__ import annotations

"""Finite, source-bound forcing recovery. No prose/name-based selection.

ZP supplies versioned protected rules; ZS supplies the current typed premises
and declared alternative fiber. Counterexamples, not asserted readiness, decide
applicability. Construction and execution authority remain outside this checker.
"""

import copy
import itertools
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any, Mapping

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from pie_runtime.runtime_contracts import content_digest, contract_residue, source_current
else:
    from .runtime_contracts import content_digest, contract_residue, source_current

SCOPE = "CURRENT_APPLICABILITY_NOT_EXECUTION"


def protected_projection_source() -> str:
    """Explicit typed projection of v0.35's candidate-routing/return clauses.

    These laws constrain candidates. They do not claim that every core law has
    been translated, or that a role string certifies an execution.
    """
    return """from z3 import Bool, Int, Implies, Not, Or
candidate_is_meta = Bool('candidate_is_meta')
candidate_route = Int('candidate_route')
candidate_is_description = Bool('candidate_is_description')
candidate_has_actual_return = Bool('candidate_has_actual_return')
candidate_enacts_change = Bool('candidate_enacts_change')
solver.add(Implies(candidate_is_meta, candidate_route == 1))
solver.add(Implies(Not(candidate_is_meta), Or(candidate_route == 0, candidate_route == 2)))
solver.add(Implies(candidate_enacts_change, candidate_has_actual_return))
solver.add(Implies(candidate_is_description, Not(candidate_enacts_change)))
"""


def check_candidate_level(candidate: dict) -> dict:
    import z3
    solver = z3.Solver()
    namespace = {"solver":solver}
    exec(protected_projection_source(), namespace)
    routes = {"Sort_2":0,"CoreUpdatePath":1,"Gen_2":2}
    solver.add(namespace["candidate_is_meta"] == (candidate["level"] == "meta"),
               namespace["candidate_route"] == routes[candidate["route"]],
               namespace["candidate_is_description"] == bool(candidate.get("description_only")),
               namespace["candidate_has_actual_return"] == bool(candidate.get("actual_return")),
               namespace["candidate_enacts_change"] == bool(candidate.get("enacts_change")))
    return {"satisfiable":solver.check() == z3.sat,"system_smt2":solver.to_smt2()}


def _check_local(request: dict, candidates: list[dict], root: Path) -> dict:
    import z3

    result = {"schema": "pie-forcing-recovery-v0.1", "certificate_scope": SCOPE,
              "survivors": [], "excluded": [], "residue": list(request.get("unencoded_residue") or []),
              "coverage": request.get("coverage"), "qwen_faces_generated": False,
              "proof_receipt_opened": False, "execution_certified": False}
    if request.get("candidate"):
        level = check_candidate_level(request["candidate"])
        result["system_model"] = level
        if not level["satisfiable"]:
            return result | {"verdict":"PROTECTED_CORE_CONFLICT"}
    variables = {key: {"Bool": z3.Bool, "Int": z3.Int, "Real": z3.Real, "String": z3.String}[kind](key)
                 for key, kind in request["variables"].items()}

    def expr(value, env=variables):
        if isinstance(value, bool):
            return z3.BoolVal(value)
        if isinstance(value, int):
            return z3.IntVal(value)
        if isinstance(value, float):
            return z3.RealVal(str(value))
        if isinstance(value, str):
            return z3.StringVal(value)
        if "var" in value:
            return env[value["var"]]
        args = [expr(item, env) for item in value["args"]]
        binary = {"eq": lambda a,b:a == b, "ne":lambda a,b:a != b, "lt":lambda a,b:a < b,
                  "le":lambda a,b:a <= b, "gt":lambda a,b:a > b, "ge":lambda a,b:a >= b,
                  "sub":lambda a,b:a-b, "implies":z3.Implies}
        name = value["op"]
        if name in binary:
            return binary[name](*args)
        if name == "and": return z3.And(*args)
        if name == "or": return z3.Or(*args)
        if name == "not": return z3.Not(args[0])
        if name == "add": return z3.Sum(*args)
        if name == "mul":
            product = z3.IntVal(1)
            for arg in args: product = product * arg
            return product
        raise ValueError("unsupported operator")

    def query(formulas):
        solver = z3.Solver()
        solver.set(timeout=1500)
        solver.add(*formulas)
        status = solver.check()
        return status, ({str(var): str(solver.model().eval(var, model_completion=True)) for var in variables.values()}
                        if status == z3.sat else None)

    premises = (list(request.get("field") or []) + list(request.get("formal") or [])
                + list(request.get("context") or []) + list(request.get("constructor_constraints") or []))
    # Every interpreted premise retains its source, including context-cluster additions.
    for row in premises:
        if not source_current(row.get("source") or {}, root):
            result["residue"].append("unbound_current_premise")
    if result["residue"]:
        return result | {"verdict": "UNENCODED_OR_UNBOUND_DEMAND"}
    gamma = [expr(row["expression"]) for row in premises]
    status, counterexample = query(gamma)
    if status != z3.sat:
        return result | {"verdict": "INCONSISTENT_PREMISES" if status == z3.unsat else "UNKNOWN",
                         "premise_sources": [row["source"] for row in premises]}
    goal = expr(request["goal"])
    if "observed_return" in request:
        observed = request["observed_return"]
        unknown_names = set(observed).difference(variables)
        if unknown_names:
            return result | {"verdict":"UNSUPPORTED_RETURN_READOUT", "residue":sorted(unknown_names)}
        gamma += [variables[name] == expr(value) for name,value in observed.items()]
        if query(gamma)[0] != z3.sat:
            return result | {"verdict":"OBSERVED_RETURN_CONFLICT"}
        result["requested_goal_observed"] = query(gamma + [z3.Not(goal)])[0] == z3.unsat
        if not result["requested_goal_observed"]:
            return result | {"verdict":"OBSERVED_GOAL_NOT_ESTABLISHED"}
    semantic_relations = {}
    missing = set(request.get("alternative_ids") or []).difference(packet["identity"] for packet in candidates)
    result["excluded"].extend({"identity":identity,"reason":"MISSING_TRACE"} for identity in sorted(missing))
    unknown = bool(missing)
    for packet in candidates:
        identity = packet["identity"]
        residue = contract_residue(packet, root)
        if any(packet.get(key) != request.get(key) for key in ("scope", "gauge", "invariant")):
            residue.append("scope_gauge_invariant_transport_missing")
        transport = (request.get("transports") or {}).get(identity)
        bindings = transport.get("bindings", {}) if transport else {key:key for key in packet["variables"]}
        if transport and not source_current(transport.get("witness") or {}, root):
            residue.append("unbound_transport")
        if any(target not in variables or packet["variables"][key] != request["variables"].get(target)
               for key,target in bindings.items()) or set(bindings) != set(packet["variables"]):
            residue.append("typed_variable_transport_missing")
        if residue:
            result["excluded"].append({"identity":identity, "reason":"MISSING_INTERFACE", "residue":residue})
            unknown = True
            continue
        env = {key:variables[target] for key,target in bindings.items()}
        pre = z3.And(expr(packet["precondition"], env),
                     *[expr(row["expression"], env) for row in packet["trace"].get("premises") or []])
        checks = [("PRECONDITION_NOT_ENTAILED", gamma + [z3.Not(pre)], z3.unsat)]
        steps = packet["mechanism"]["steps"]
        edges = packet["mechanism"].get("interfaces") or []
        relation = z3.And(*[expr(step["transition"], env) for step in steps],
                          *[expr(edge["relation"], env) for edge in edges])
        for step in steps:
            step_pre, step_rel = expr(step["precondition"], env), expr(step["transition"], env)
            checks.extend([("EMPTY_STEP_RELATION", gamma + [step_pre, step_rel], z3.sat),
                ("STEP_CONSEQUENCE_NOT_DERIVED", gamma + [step_pre, step_rel, z3.Not(expr(step["consequence"], env))], z3.unsat)])
        for index, edge in enumerate(edges):
            bridge = [expr(steps[index]["consequence"], env), expr(edge["relation"], env)]
            checks.extend([("EMPTY_INTERFACE", gamma + bridge, z3.sat),
                ("NEXT_INPUT_NOT_DISCHARGED", gamma + bridge + [z3.Not(expr(steps[index+1]["precondition"], env))], z3.unsat)])
        internal = [env[name] for name in packet.get("internal_variables") or []]
        projected = z3.Exists(internal, relation) if internal else relation
        checks.extend([("COMPOSITION_RELATION_NOT_RECOVERED", gamma + [z3.Xor(projected, expr(packet["transition"], env))], z3.unsat),
            ("EMPTY_CONSEQUENCE_RELATION", gamma + [pre, relation], z3.sat),
            ("REQUESTED_CONSEQUENCE_NOT_DERIVED", gamma + [pre, relation, z3.Not(z3.And(expr(packet["consequence"], env), goal))], z3.unsat)])
        failed = None
        for label, formulas, expected in checks:
            status, counterexample = query(formulas)
            if status != expected:
                failed = {"identity":identity, "reason": "UNKNOWN" if status == z3.unknown else label,
                          "counterexample":counterexample}
                unknown |= status == z3.unknown
                break
        if failed:
            result["excluded"].append(failed)
        else:
            result["survivors"].append(identity)
            semantic_relations[identity] = projected
    survivors = result["survivors"]
    classes = [{identity} for identity in survivors]
    for witness in request.get("equivalences") or []:
        members = set(witness.get("members") or []).intersection(survivors)
        if len(members) < 2 or not source_current(witness.get("source") or {}, root):
            continue
        members_ordered = sorted(members)
        if all(query(gamma + [z3.Xor(semantic_relations[members_ordered[0]], semantic_relations[item])])[0] == z3.unsat
               for item in members_ordered[1:]):
            classes = [item for item in classes if not item.intersection(members)] + [members]
        else:
            result["residue"].append("equal_force_witness_not_recovered")
    result["survivor_classes"] = [sorted(item) for item in classes]
    coverage = request.get("coverage") or {}
    covered = bool(coverage.get("boundary") and coverage.get("complete") and source_current(coverage.get("source") or {}, root))
    if not survivors:
        verdict = "MISSING_TRACE_OR_INTERFACE" if unknown else "MISSING_REALIZATION"
    elif len(classes) > 1:
        verdict = "UNRESOLVED_OR"
    elif covered and not unknown and not result["residue"]:
        verdict = "FORCED_WITHIN_DECLARED_FIBER"
    else:
        verdict = "APPLICABLE_FAMILY"
    result["verdict"] = verdict
    result["necessity_scope"] = coverage.get("boundary") if verdict == "FORCED_WITHIN_DECLARED_FIBER" else None
    result["domain_model_smt2"] = _domain_smt2(gamma, goal)
    if request.get("recover_minimal_bases"):
        variable_rows = list(request.get("formal") or []) + list(request.get("context") or [])
        if len(variable_rows) > 6:
            result["residue"].append("minimal_basis_aperture_exceeds_six_premise_enumeration")
        else:
            bases = []
            for size in range(len(variable_rows) + 1):
                for subset in itertools.combinations(range(len(variable_rows)), size):
                    reduced = dict(request, recover_minimal_bases=False, context=[], formal=[variable_rows[index] for index in subset])
                    compared = _check_local(reduced, candidates, root)
                    if compared.get("survivors") == survivors and compared.get("verdict") != "INCONSISTENT_PREMISES":
                        bases.append(list(subset))
                if bases:
                    break
            result["minimal_sufficient_premise_bases"] = bases
    return result


def _domain_smt2(gamma, goal):
    import z3
    solver = z3.Solver()
    solver.add(*gamma)
    # Goal is a query, never added as a premise that would prove itself.
    return {"premises": solver.to_smt2(), "goal": str(goal)}


def recover(request: Mapping[str, Any], candidates: list[dict], *, source_root: Path, runtime_python: Path | None = None) -> dict:
    """Use the handoff's Z3 runtime when the host Python has no Z3 package."""
    if len(candidates) > 64:
        raise ValueError("alternative fiber exceeds bounded checker capacity")
    try:
        import z3  # noqa: F401
    except ImportError:
        if runtime_python is None:
            return {"verdict":"SOLVER_UNAVAILABLE", "residue":["Z3 runtime not configured"], "survivors":[]}
        try:
            worker = subprocess.run([str(runtime_python), str(Path(__file__).resolve()), "--worker"],
                input=json.dumps({"request":dict(request),"candidates":candidates,"root":str(source_root)}),
                text=True, encoding="utf-8", capture_output=True, timeout=30, check=False,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except (OSError, subprocess.TimeoutExpired) as error:
            return {"verdict":"UNKNOWN", "residue":[str(error)], "survivors":[], "certificate_scope":SCOPE}
        if worker.returncode:
            return {"verdict":"UNKNOWN", "residue":[worker.stderr[-2000:]], "survivors":[]}
        return json.loads(worker.stdout)
    try:
        return _check_local(dict(request), candidates, source_root)
    except (KeyError, TypeError, ValueError, z3.Z3Exception) as error:
        return {"verdict":"UNSUPPORTED_TYPED_DEMAND", "residue":[str(error)], "survivors":[], "certificate_scope":SCOPE}


def construction_request(request: Mapping[str, Any], recovery: Mapping[str, Any]) -> dict:
    """The located gap is passed to existing construction, not auto-executed."""
    return {"schema":"pie-located-construction-gap-v0.1", "kind":recovery["verdict"],
        "demand":dict(request), "parents":request.get("parents") or [],
        "constructor_constraints":request.get("constructor_constraints") or [],
        "existing_surface":"tools/construct_forced_generator_g_v0_1.py::load_ratio_operator",
        "route":"Gen_2/RatioConstruendi", "authorized":False,
        "unresolved_interfaces":recovery.get("excluded") or [], "source_observation_certificate_separate":True}


def _solver_python_error(executable: Path) -> str | None:
    """Check the actual interpreter, not a neighbouring executable's name."""
    if os.path.normcase(os.path.abspath(executable)) == os.path.normcase(os.path.abspath(sys.executable)):
        try:
            import z3
            z3.get_version_string()
            return None
        except Exception as error:
            # Z3 native-library failures may use Z3Exception rather than an
            # ImportError. Readiness failures share the same located contract.
            return str(error)
    try:
        run = subprocess.run(
            [str(executable), "-c", "import z3; z3.get_version_string(); print('PIE_Z3_READY')"],
            capture_output=True, text=True, encoding="utf-8", timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    if run.returncode or run.stdout.strip() != "PIE_Z3_READY":
        return (run.stderr or run.stdout or "Z3 probe did not return its readiness marker")[-1024:]
    return None


def _checked_solver_python(raw: str, source: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(source + ": Python interpreter binding is empty")
    path = Path(os.path.expandvars(raw)).expanduser()
    if not path.is_absolute():
        if "/" in raw or "\\" in raw:
            raise ValueError(source + ": bind an absolute Python path or a bare command")
        found = shutil.which(raw)
        if not found:
            raise ValueError(source + ": Python command not found: " + raw)
        path = Path(found)
    # Do not resolve a venv symlink into its base interpreter: that loses its
    # site-packages. Preserve the selected executable's platform-specific name.
    path = path.absolute()
    if not path.is_file():
        raise ValueError(source + ": Python interpreter not found: " + str(path))
    error = _solver_python_error(path)
    if error:
        raise ValueError(source + ": Python/Z3 runtime unavailable at " + str(path) + ": " + error)
    return path


def configured_solver_python(workspace: Path) -> Path:
    """Select one usable receiver runtime; never guess by rewriting a name."""
    if "PIE_RUNTIME_PYTHON" in os.environ:
        # An invalid explicit binding is an obligation to repair it, not
        # permission to silently choose a different interpreter.
        return _checked_solver_python(os.environ["PIE_RUNTIME_PYTHON"], "PIE_RUNTIME_PYTHON")
    try:
        return _checked_solver_python(sys.executable, "current interpreter")
    except ValueError as host_error:
        config_path = workspace / "Fin/codex_plugin_pie_host_v0_1/.mcp.json"
        if not config_path.is_file():
            raise ValueError("Z3 runtime not configured; " + str(host_error)) from host_error
        config = json.loads(config_path.read_text(encoding="utf-8"))
        server = config["mcpServers"]["pie-plugin-solver"]
        legacy = (server.get("env") or {}).get("PIE_SYSTEM_Z3_EXECUTABLE")
        if not legacy:
            return _checked_solver_python(server["command"], str(config_path) + " command")
        candidate = Path(os.path.expandvars(legacy)).expanduser()
        if candidate.name.lower() in {"z3", "z3.exe"}:
            # Historical bindings sometimes name the solver executable. Retain
            # that layout only when a real Python sibling passes the probe.
            errors = []
            names = ("python.exe",) if candidate.suffix.lower() == ".exe" else ("python3", "python")
            for name in names:
                try:
                    return _checked_solver_python(str(candidate.with_name(name)), "legacy Z3 Python sibling")
                except ValueError as error:
                    errors.append(str(error))
            raise ValueError("Legacy solver has no usable Python sibling: " + "; ".join(errors))
        return _checked_solver_python(legacy, "legacy PIE_SYSTEM_Z3_EXECUTABLE")


def matched_chart_hessians(pair: dict, *, root: Path) -> dict:
    from pie_runtime.runtime_contracts import source_chart, transport_chart
    if len(pair.get("charts") or []) != 2:
        raise ValueError("matched comparison requires two chart sources")
    charts=[source_chart(binding,root) for binding in pair["charts"]]
    for index,binding in enumerate(pair.get("transports") or [None,None]):
        if binding:
            charts[index]=transport_chart(charts[index],binding,root)
    a,b=charts
    if a["axes"] != b["axes"] or a["gauge"] != b["gauge"] or a["invariant"] != b["invariant"]:
        return {"verdict":"MISSING_COMMON_FACE_TRANSPORT", "native_charts":charts,
                "residue":["derive matching labeled coordinates, gauge and invariant before curvature comparison"]}
    path=root / "tools/run_cross_lane_hessian_upgrade_v0_1.py"
    spec=importlib.util.spec_from_file_location("pie_matched_hessian_runtime",path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    source=pair["parameters_source"]
    if not source_current(source,root):
        raise ValueError("Hessian parameters have no current source")
    from pie_runtime.runtime_contracts import resolve_path
    parameters=json.loads(resolve_path(source["path"],root).read_text(encoding="utf-8"))
    from pie_runtime.runtime_contracts import json_pointer
    parameters=json_pointer(parameters,str(pair.get("parameters_pointer") or ""))
    basis=[axis["id"] for axis in a["axes"]]
    indices={key:[basis.index(axis) for axis in members] for key,members in parameters["sectors"].items()}
    scales,na,nb=module.normalize_vectors(a["values"],b["values"])
    weights=[module.sector_weights(vector,indices,parameters.get("biases") or {}) for vector in (na,nb)]
    step=float(parameters["step"])
    if step <= 0:
        raise ValueError("Hessian probe step must be positive")
    ha,hb=[module.finite_difference_hessian(vector,indices,weight,step) for vector,weight in zip((na,nb),weights)]
    delta=[[left-right for left,right in zip(row_a,row_b)] for row_a,row_b in zip(ha,hb)]
    return {"verdict":"MATCHED_SOURCE_BOUND_HESSIANS","axes":a["axes"],"charts":charts,
        "normalization_scales":scales,"sector_weights":weights,"H_a":ha,"H_b":hb,"delta_H":delta,
        "frobenius_delta":sum(value*value for row in delta for value in row)**0.5,
        "implementation":{"path":str(path),"sha256":__import__('hashlib').sha256(path.read_bytes()).hexdigest()},
        "meaning":"Curvature of the declared local action, not a universal similarity metric or a physics certificate."}


def construct_composition(request: dict, proposal: dict, parts: list[dict], *, root: Path, runtime_python: Path) -> tuple[dict | None, dict]:
    """Construct only an ordered realization of retained parts and witnessed glue.

    Ratio Construendi is invoked after the finite relation checks, not replaced
    by a second constructor or by a list of tool names.
    """
    if not parts or proposal.get("parts") != [part["identity"] for part in parts]:
        return None, {"verdict":"MISSING_CONSTRUCTION_PARENTS"}
    dependencies = {(row["path"],row["sha256"]):row for part in parts for row in part["dependencies"]}
    witnesses = proposal.get("witnesses") or []
    dependencies.update({(row["path"],row["sha256"]):row for row in witnesses})
    steps = [copy.deepcopy(step) for part in parts for step in part["mechanism"]["steps"]]
    interfaces = proposal.get("interfaces") or []
    relations = [step["transition"] for step in steps] + [edge["relation"] for edge in interfaces]
    packet = {"schema":"pie-runtime-contract-v0.1", "identity":proposal["identity"],
        "description":"Ordered construction from retained component contracts and witnessed interfaces",
        "scope":request["scope"],"gauge":request["gauge"],"invariant":request["invariant"],
        "variables":request["variables"], "precondition":steps[0]["precondition"],
        "transition":{"op":"and","args":relations}, "consequence":request["goal"],
        "mechanism":{"steps":steps,"interfaces":interfaces},
        "parents":[row for part in parts for row in part["parents"]],"dependencies":list(dependencies.values()),
        "trace":{"construction":[{"parent":part["identity"],"trace":part["trace"]} for part in parts],
                 "premises":[row for part in parts for row in part["trace"].get("premises") or []]},
        "residue":[]}
    packet["readout"] = copy.deepcopy(proposal.get("readout") or {})
    checked = recover(request,[packet],source_root=root,runtime_python=runtime_python)
    if packet["identity"] not in checked.get("survivors",[]):
        return None, checked
    builder_path = root / "PIE_v2.0/tools/construct_forced_generator_g_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_existing_g_builder_transport",builder_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    ratio = builder.load_ratio_operator()
    construction = ratio.ratio_construendi(pressure_id=packet["identity"], diagnostic="under_specified",
        expected_action_class="operator_refinement", active_invariants=[request["invariant"]],
        admissible_transforms=["ordered_composition","witnessed_interface_transport"], candidates=[{
            "route_id":packet["identity"], "action_class":"operator_refinement",
            "preserves_invariants":bool(checked["survivors"]), "recoverable_after_transform":not contract_residue(packet,root),
            "preserves_parent":all(source_current(row,root) for row in packet["parents"]),
            "trajectory":["intake","admit","attach","intersect","classify_fiber","recover_minimal_basis","compile","execute","bind","perturb","carry"],
            "shortcut_claim":False,"executable":bool(steps),"binds_state":False,
            "provenance":list(dependencies.values()),"receipt_id":"construction::"+content_digest(checked)}])
    # The compiler result is retained as construction evidence, not execution.
    checked["ratio_compile"] = construction if isinstance(construction,dict) else repr(construction)
    checked["construction_state"] = "COMPILED_AWAITING_ACTUAL_RETURN"
    packet["trace"]["ratio_compile_digest"] = content_digest(checked["ratio_compile"])
    for path in (builder_path,root / "operators/pie_main_operator_v1_13.py"):
        row={"path":str(path),"sha256":__import__('hashlib').sha256(path.read_bytes()).hexdigest()}
        packet["dependencies"].append(row)
    return packet, checked


def bind_constructed_contract(packet: dict, consequence: dict, *, root: Path) -> dict:
    """Return an actually observed construction through the existing Ratio tool."""
    witness = consequence.get("execution_witness") or {}
    if not consequence.get("passed") or not source_current(witness, root):
        return {"closure":"CONSTRUCTION_OPEN_CARRIED", "carried_residue":["actual_construction_return_missing"]}
    builder_path = root / "PIE_v2.0/tools/construct_forced_generator_g_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_existing_g_return_transport", builder_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    ratio = builder.load_ratio_operator()
    return ratio.ratio_construendi(pressure_id=packet["identity"], diagnostic="under_specified",
        expected_action_class="operator_refinement", active_invariants=[packet["invariant"]],
        admissible_transforms=["ordered_composition", "witnessed_interface_transport"], candidates=[{
            "route_id":packet["identity"], "action_class":"operator_refinement",
            "preserves_invariants":bool(consequence["passed"]),
            "recoverable_after_transform":not contract_residue(packet, root),
            "preserves_parent":all(source_current(row, root) for row in packet["parents"]),
            "trajectory":[step["identity"] for step in packet["mechanism"]["steps"]],
            "shortcut_claim":False, "executable":bool(consequence["actual_results"]),
            "binds_state":True, "provenance":packet["dependencies"] + [witness],
            "receipt_id":witness["sha256"]}])


if __name__ == "__main__" and "--worker" in sys.argv:
    payload = json.load(sys.stdin)
    print(json.dumps(recover(payload["request"], payload["candidates"], source_root=Path(payload["root"]))))

"""Finite polynomial program construction from returned observations, not answers.

This is one explicitly bounded construction domain, not unrestricted synthesis.
The source-bound evaluator is external to the learner and runs through OpenCode.
"""
import hashlib
import json
import sympy as sp


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def hypothesis(task):
    observations = task["observations"]
    if not observations:
        return None
    for degree in range(task["grant"]["max_degree"] + 1):
        matrix = sp.Matrix([[sp.Rational(row["x"])**i for i in range(degree+1)] for row in observations])
        values = sp.Matrix([sp.Rational(row["y"]) for row in observations])
        if matrix.rank() != matrix.row_join(values).rank():
            continue
        if matrix.rank() < degree+1:
            return None
        coefficients = [str(v) for v in matrix.gauss_jordan_solve(values)[0]]
        terms = ["(Fraction(%r) * x ** %d)" % (c, i) for i,c in enumerate(coefficients)]
        source = ("from fractions import Fraction\n\ndef predict(x):\n"
                  "    x = Fraction(x)\n    return " + " + ".join(terms) + "\n")
        return {"degree":degree,"coefficients":coefficients,"source":source,
                "id":hashlib.sha256(source.encode()).hexdigest(),"evidence":digest(observations)}
    raise ValueError("observations contradict the admitted polynomial carrier")


def candidates(task):
    """Recover enabled coding operations from present evidence and missing goals."""
    if task["status"] != "running":
        return []
    h = hypothesis(task)
    if h is None:
        used = {row["x"] for row in task["observations"]}
        # Rank gain is computed from the admitted carrier, not a guessed response.
        return [{"kind":"probe","x":str(x),"gain":1.,"reason":"unobserved separating input"}
                for x in task["grant"]["inputs"] if str(x) not in used]
    known = task["artifacts"].get(h["id"], {})
    for kind, predecessor in [("write",None),("read","written"),("compile","read"),("validate","compiled")]:
        done = {"write":"written","read":"read","compile":"compiled","validate":"validated"}[kind]
        if not known.get(done) and (predecessor is None or known.get(predecessor)):
            return [{"kind":kind,"hypothesis":h,"gain":1.,
                     "reason":"missing %s witness for evidence-derived hypothesis" % done}]
    return []


def observation(task, x, y, origin):
    x, y = str(sp.Rational(x)), str(sp.Rational(y))
    for previous in task["observations"]:
        if previous["x"] == x:
            if previous["y"] != y:
                raise ValueError("conflicting observations within one epoch")
            return
    task["observations"].append({"x":x,"y":y,"origin":origin})


def absorb(task, action, result):
    """Only actual file/job returns advance goals or add empirical constraints."""
    kind = action["kind"]
    if kind == "probe":
        if result["exit"] != 0:
            raise ValueError("oracle probe failed")
        value = result["value"]
        if str(value["epoch"]) != task["epoch"] or str(value["x"]) != action["x"]:
            raise ValueError("stale or mismatched probe return")
        observation(task, value["x"], value["y"], result["job_id"])
        return "separating_observation"
    h = action["hypothesis"]
    artifact = task["artifacts"].setdefault(h["id"], {"degree":h["degree"],"coefficients":h["coefficients"],
        "path":action["path"],"epoch":task["epoch"],"returns":[]})
    artifact["returns"].append(result)
    if kind == "write":
        artifact["written"] = True
    elif kind == "read":
        if result["sha256"] != h["id"]:
            raise ValueError("actual OpenCode read differs from constructed source")
        artifact["read"] = True
    elif kind == "compile":
        if result["exit"] != 0:
            raise ValueError("constructed source did not compile")
        artifact["compiled"] = True
    elif kind == "validate":
        value = result["value"]
        if str(value["epoch"]) != task["epoch"]:
            raise ValueError("validation crossed an epoch boundary")
        artifact["validated"] = True
        if result["exit"] == 0 and value.get("passed") is True:
            artifact["passed"] = True
            task["status"] = "completed"
            task["solution"] = {"id":h["id"],"path":action["path"],"degree":h["degree"],
                "coefficients":h["coefficients"],"witness":result["job_id"],"scope":value["scope"]}
            return "validated_program"
        if result["exit"] != 1 or value.get("passed") is not False or "counterexample" not in value:
            raise ValueError("validator did not return a typed refutation")
        counterexample = value["counterexample"]
        observation(task, counterexample["x"], counterexample["expected"], result["job_id"])
        task["refutations"].append({"hypothesis":h["id"],"degree":h["degree"],"counterexample":counterexample,
                                    "job_id":result["job_id"]})
        return "refuted_hypothesis_new_constraint"
    return "actual_" + kind + "_witness"


def distinctions(task):
    rows = task["observations"]
    width = task["grant"]["max_degree"] + 1
    matrix = sp.Matrix([[sp.Rational(row["x"])**i for i in range(width)] for row in rows])
    rank = matrix.rank() if rows else 0
    h = hypothesis(task) if task["status"] not in ("fault","blocked") else None
    return {"empirical_constraints":len(rows),"carrier_dimension":width,"rank":rank,"nullity":width-rank,
            "provisional_degree":h["degree"] if h else None,"refutations":len(task["refutations"]),
            "epoch":task["epoch"],"status":task["status"]}

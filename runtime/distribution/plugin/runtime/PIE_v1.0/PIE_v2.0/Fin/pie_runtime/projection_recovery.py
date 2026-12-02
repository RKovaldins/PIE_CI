"""Source-bound core entry to the existing rational-linear recovery constructor.

No new recovery law is introduced. Projection maps are declared model inputs;
the existing affine fibre, action-closed frame and quotient builder do the work.
"""
from __future__ import annotations

import json

from .runtime_contracts import json_pointer, resolve_path, source_current
from .thought_gremlin import quotient_domain as quotient
from .thought_gremlin import recovery_kernel as kernel

CASE_SCHEMA = "pie-projection-recovery-case-v0.1"
MODEL_SCHEMA = "pie-rational-linear-projection-model-v0.1"


def _read(binding, root):
    if not isinstance(binding, dict) or not binding.get("path") or not binding.get("sha256"):
        raise ValueError("BIND_SOURCE_PATH_AND_HASH")
    if not source_current(binding, root):
        raise ValueError("STALE_OR_UNAVAILABLE_SOURCE: " + str(binding["path"]))
    path = resolve_path(binding["path"], root)
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    value = json_pointer(value, binding.get("pointer", ""))
    return value, {**binding, "path": str(path.resolve())}


def _rational(value):
    if isinstance(value, (bool, float)) or not isinstance(value, (int, str)):
        raise ValueError("BIND_EXACT_RATIONAL_VALUE")
    return str(kernel.sp.Rational(value))


def recover_projection_class(payload, *, root):
    """Recover a task-relative class and construct its existing quotient program.

    Inputs are byte-bound case/model/observation JSON, not user-supplied verdicts.
    Generated source is returned; external execution is a separate admitted step.
    """
    result = {"port": "ProjectionRecoveryResult", "processed": True,
              "status": "NEEDS_BINDINGS", "construction": None, "probes": [],
              "source_bindings": [], "external_execution_performed": False,
              "scope": "declared finite rational-linear carrier, queries and operations",
              "new_mathematical_primitive": False}
    try:
        case, case_source = _read(payload.get("case_source"), root)
        result["source_bindings"].append(case_source)
        if not isinstance(case, dict) or case.get("schema") != CASE_SCHEMA:
            raise ValueError("BIND_PROJECTION_RECOVERY_CASE")
        result["case_source"] = case_source
        model, model_source = _read(case.get("model_source"), root)
        result["source_bindings"].append(model_source)
        if not isinstance(model, dict) or model.get("schema") != MODEL_SCHEMA:
            raise ValueError("BIND_DECLARED_RATIONAL_LINEAR_MODEL")
        dimension = model.get("dimension")
        if isinstance(dimension, bool) or not isinstance(dimension, int) or not 1 <= dimension <= 8:
            raise ValueError("BIND_CARRIER_DIMENSION_1_TO_8")
        if model.get("algebra") != "rational_linear":
            raise ValueError("BIND_COMPATIBLE_ALGEBRA_CONSTRUCTOR")
        queries, actions = model.get("queries"), model.get("actions")
        if not isinstance(queries, dict) or not 1 <= len(queries) <= 8:
            raise ValueError("BIND_ONE_TO_EIGHT_QUERIES")
        if not isinstance(actions, dict) or len(actions) > 8:
            raise ValueError("BIND_DECLARED_OPERATION_FAMILY")
        if model.get("coordinate_units") != ["dimensionless"] * dimension:
            raise ValueError("BIND_COMPARABLE_COORDINATE_UNITS")
        if model.get("query_units") != {key: "dimensionless" for key in queries}:
            raise ValueError("BIND_COMPARABLE_QUERY_UNITS")
        normalized_queries = {key: [_rational(v) for v in row] for key, row in queries.items()}
        normalized_actions = {key: [[_rational(v) for v in row] for row in matrix] for key, matrix in actions.items()}
        references = case.get("observation_sources")
        if not isinstance(references, list) or len(references) > 128:
            raise ValueError("BIND_OBSERVATION_SOURCE_INVENTORY")
        observations = []
        for binding in references:
            value, actual_source = _read(binding, root)
            result["source_bindings"].append(actual_source)
            if value is None:
                raise ValueError("NULL_OBSERVATION_RETAINS_UNBOUND_PROJECTION_VALUE")
            if not isinstance(value, dict) or "row" not in value or "value" not in value:
                raise ValueError("BIND_OBSERVED_ROW_AND_VALUE")
            row = [_rational(v) for v in value["row"]]
            if len(row) != dimension:
                raise ValueError("BIND_OBSERVATION_CARRIER")
            observations.append({"row": row, "value": _rational(value["value"]), "origin": actual_source})
        contract = {"dimension": dimension, "queries": normalized_queries,
                    "actions": normalized_actions, "algebra": "rational_linear",
                    "coordinate_units": model["coordinate_units"], "query_units": model["query_units"],
                    "source_bindings": result["source_bindings"]}
        task = {"status": "running", "contract": contract, "observations": observations,
                "artifacts": {}, "grant": {"domain": "quotient_transition_program_v0_2",
                                            "model_sources": result["source_bindings"]}}
        quotient.require_contract(task, contract)
        frame = quotient.frame(task)
        supported = kernel.recover_coordinates(frame, observations)
        result.update(frame=frame, source_fibre=supported["snapshot"], queries=supported["queries"],
                      coordinates=supported.get("coordinates", []),
                      unresolved_source_dimensions=supported["snapshot"]["remaining_dimension"],
                      status=supported["status"], admitted=supported["admitted"])
        if supported["status"] == "INCONSISTENT_FIBRE":
            result["residue"] = ["Observed constraints have an empty source fibre; retain and investigate the conflicting sources."]
        elif not supported["admitted"]:
            result["probes"] = quotient.candidates(task)
            result["residue"] = ["Required action-closed frame coordinates remain unobserved."]
        else:
            # Existing constructor generates the program; no inferred answer is supplied.
            result["construction"] = quotient.hypothesis(task)
            result["status"] = "PROJECTION_CLASS_CONSTRUCTED"
            result["residue"] = (["Source directions outside the required frame remain unresolved."]
                                 if supported["snapshot"]["remaining_dimension"] else [])
        result["model_source"] = model_source
        result["attribution"] = "Declared model/projection relations and source-recorded observations; semantic adequacy remains with their source bindings."
        return result
    except (ValueError, KeyError, TypeError, OSError, IndexError, ZeroDivisionError) as exc:
        result.update(status="NEEDS_BINDINGS", required_relation=str(exc), admitted=False,
                      construction=None, probes=[], residue=[str(exc)])
        return result

from __future__ import annotations

"""Source-bound packets shared by recovery and construction.

Bindings describe supported predicates, not natural-language entailment. Byte
recovery, current applicability and an executed consequence remain distinct.
"""

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

CONTRACT_SCHEMA = "pie-runtime-contract-v0.1"
CONTRACT_SCOPE = "SOURCE_BOUND_CONTRACT_NOT_EXECUTION"
EXPRESSION_OPERATORS = {"and", "or", "not", "implies", "eq", "ne", "lt", "le", "gt", "ge", "add", "sub", "mul"}


def content_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_path(raw: str, root: Path) -> Path:
    path = Path(raw)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def source_current(row: Mapping[str, Any], root: Path) -> bool:
    try:
        path = resolve_path(str(row["path"]), root)
        return path.is_file() and file_digest(path) == row["sha256"]
    except (OSError, KeyError, TypeError, ValueError):
        return False


def runtime_contract_packets(context: Mapping[str, Any], *, root: Path) -> list[dict]:
    """Read the compact packet reference, preserving explicit inline overrides."""
    if "runtime_contracts" in context:
        packets = context.get("runtime_contracts") or []
    elif context.get("runtime_contracts_source"):
        binding = context["runtime_contracts_source"]
        if not source_current(binding, root):
            raise ValueError("stale retained runtime contracts")
        path = resolve_path(binding["path"], root)
        if path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("retained runtime contracts exceed their aperture")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("schema") != "pie-retained-runtime-contracts-v0.1":
            raise ValueError("invalid retained runtime contracts")
        packets = record["packets"]
    else:
        packets = []
    if not isinstance(packets, list) or len(packets) > 64 or not all(isinstance(p, dict) for p in packets):
        raise ValueError("bind at most 64 typed runtime contracts")
    return list(packets)


def expression_valid(value: Any, variables: Mapping[str, str], depth: int = 0) -> bool:
    if depth > 32:
        return False
    if isinstance(value, (bool, int, float, str)):
        return True
    if not isinstance(value, Mapping):
        return False
    if set(value) == {"var"}:
        return value["var"] in variables
    if set(value) != {"op", "args"} or value["op"] not in EXPRESSION_OPERATORS:
        return False
    args = value["args"]
    if not isinstance(args, list) or len(args) > 64:
        return False
    arity = 1 if value["op"] == "not" else 2
    if value["op"] not in {"and", "or", "add", "mul"} and len(args) != arity:
        return False
    return all(expression_valid(item, variables, depth + 1) for item in args)


def contract_residue(packet: Mapping[str, Any], root: Path) -> list[str]:
    residue: list[str] = []
    if packet.get("schema") != CONTRACT_SCHEMA:
        residue.append("contract_schema")
    for key in ("identity", "mechanism", "description", "scope", "gauge", "invariant", "parents", "dependencies", "trace"):
        if not packet.get(key):
            residue.append("missing::" + key)
    variables = packet.get("variables") or {}
    if not variables or any(kind not in {"Bool", "Int", "Real", "String"} for kind in variables.values()):
        residue.append("unsupported_variable_types")
    for key in ("precondition", "transition", "consequence"):
        if key not in packet or not expression_valid(packet[key], variables):
            residue.append("unsupported_expression::" + key)
    dependencies = packet.get("dependencies") or []
    for row in dependencies:
        if not source_current(row, root):
            residue.append("stale_dependency::" + str(row.get("path")))
    dep_ids = {(str(row.get("path")), str(row.get("sha256"))) for row in dependencies}
    for row in packet.get("parents") or []:
        if (str(row.get("path")), str(row.get("sha256"))) not in dep_ids:
            residue.append("unbound_parent::" + str(row.get("path")))
    trace = packet.get("trace") or {}
    if not trace.get("construction"):
        residue.append("missing_construction_trace")
    for premise in trace.get("premises") or []:
        source = premise.get("source") or {}
        if (str(source.get("path")), str(source.get("sha256"))) not in dep_ids or not expression_valid(premise.get("expression"), variables):
            residue.append("unbound_trace_premise")
    mechanism = packet.get("mechanism") or {}
    steps = mechanism.get("steps") or []
    if not steps:
        residue.append("missing_mechanism_steps")
    interfaces = mechanism.get("interfaces") or []
    if len(interfaces) != max(0, len(steps) - 1):
        residue.append("missing_composition_interface")
    for step in steps:
        implementation = step.get("implementation") or {}
        if (str(implementation.get("path")), str(implementation.get("sha256"))) not in dep_ids or not step.get("symbol"):
            residue.append("unbound_implementation")
        for key in ("precondition", "transition", "consequence"):
            if key not in step or not expression_valid(step[key], variables):
                residue.append("unsupported_step::" + key)
    for index, edge in enumerate(interfaces):
        witness = edge.get("witness") or {}
        if (str(witness.get("path")), str(witness.get("sha256"))) not in dep_ids:
            residue.append("unbound_interface_witness")
        if index + 1 >= len(steps) or edge.get("from") != steps[index].get("identity") or edge.get("to") != steps[index + 1].get("identity"):
            residue.append("unordered_interface")
        if not expression_valid(edge.get("relation"), variables):
            residue.append("unsupported_interface_relation")
        if edge.get("output_port") != steps[index].get("output_port") or edge.get("input_port") != steps[index + 1].get("input_port"):
            residue.append("interface_port_mismatch")
    return sorted(set(residue))


def normalized_identity(raw: str, root: Path) -> str:
    path = Path(raw)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return str(path.resolve())
    # Canonical callers may use either PIE-v1-relative or PIE-v2-relative paths.
    if str(raw).replace("\\", "/").startswith("Fin/") and (root / "PIE_v2.0").is_dir():
        path = Path("PIE_v2.0") / path
    return path.as_posix()


def json_pointer(value: Any, pointer: str) -> Any:
    if not pointer:
        return value
    for raw in pointer.strip("/").split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def source_chart(binding: Mapping[str, Any], root: Path) -> dict:
    """Recover a chart from its actual source bytes, not supplied vector prose."""
    source = binding["source"]
    if not source_current(source, root):
        raise ValueError("stale chart source")
    payload = json.loads(resolve_path(source["path"],root).read_text(encoding="utf-8"))
    chart = json_pointer(payload,str(binding.get("pointer") or ""))
    if binding.get("adapter") == "epoch5_zoo_profile":
        import importlib.util
        path = root / "EPOCH 5/specialized tools/run_epoch_5_theory_zoo_expansion_v0_1.py"
        implementation = binding.get("adapter_source") or {}
        if resolve_path(implementation.get("path",""),root) != path.resolve() or not source_current(implementation,root):
            raise ValueError("zoo profile requires its exact current existing implementation")
        spec=importlib.util.spec_from_file_location("pie_existing_zoo_profile",path)
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        profile=module.build_profile(chart)
        chart={"axes":[{"id":name,"label":name,"type":"Real","unit":"structural clause-response",
                        "value_convention":"clause_count + 0.5 route_depth + 0.1 unique_token_count"}
                       for name in profile["shared_coordinate_basis"]],
            "values":profile["raw_response_vector"],"gauge":"epoch5_zoo_raw_response_v0_1",
            "invariant":"source-bound coordinate_paths and clause_metrics definitions",
            "adapter_source":dict(implementation),"native_profile":profile,
            "source_sections":{key:chart.get(key) for key in ("D_k","L_k","O_k","B_k","Prov_k","W_k")},
            "meaning":"Existing authored packet response; not a measurement, truth rank, or applicability proof."}
    axes = chart["axes"]
    if not 0 < len(axes) <= 32 or len(axes) != len(chart["values"]):
        raise ValueError("chart dimension/value mismatch")
    ids = [axis["id"] for axis in axes]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate chart dimension")
    for axis in axes:
        if any(key not in axis for key in ("id","label","type","unit","value_convention")):
            raise ValueError("chart dimension lacks its labeled type/convention")
    if not chart.get("gauge") or not chart.get("invariant"):
        raise ValueError("chart gauge/invariant missing")
    return dict(chart, source=dict(source), source_pointer=binding.get("pointer") or "")


def transport_chart(chart: Mapping[str, Any], binding: Mapping[str, Any], root: Path) -> dict:
    if not source_current(binding["source"],root):
        raise ValueError("stale transport witness")
    payload=json.loads(resolve_path(binding["source"]["path"],root).read_text(encoding="utf-8"))
    transport=json_pointer(payload,str(binding.get("pointer") or ""))
    if transport["source_axes"] != [axis["id"] for axis in chart["axes"]]:
        raise ValueError("transport source basis mismatch")
    matrix=transport["matrix"]; target=transport["target_axes"]
    if len(matrix) != len(target) or any(len(row) != len(chart["axes"]) for row in matrix):
        raise ValueError("transport matrix dimensions")
    left=transport["source_invariant_covector"]; right=transport["target_invariant_covector"]
    if len(left) != len(chart["axes"]) or len(right) != len(target):
        raise ValueError("invariant covector dimensions")
    # Verify H_target T = H_source using exact rational arithmetic.
    from fractions import Fraction
    if any(sum(Fraction(str(right[i]))*Fraction(str(matrix[i][j])) for i in range(len(target))) != Fraction(str(left[j])) for j in range(len(left))):
        raise ValueError("transport does not preserve the declared invariant")
    values=[sum(float(weight)*float(value) for weight,value in zip(row,chart["values"])) for row in matrix]
    return {"axes":target,"values":values,"gauge":transport["target_gauge"],
        "invariant":chart["invariant"],"native_chart":dict(chart),"transport_source":dict(binding),
        "omissions":"Native coordinates retained; this projection is not claimed invertible."}


def producer_outputs(declarations: list, root: Path) -> tuple[list[str], list[str]]:
    """Admit exact outputs from a current, byte-bound producer contract.

    A caller cannot authorize an arbitrary directory by labeling it generated.
    The JSON contract must bind the same producer and list the exact outputs.
    """
    outputs: list[str] = []
    residue: list[str] = []
    for declaration in declarations:
        try:
            contract_ref, producer = declaration["contract"], declaration["producer"]
            if not source_current(contract_ref, root) or not source_current(producer, root):
                raise ValueError("stale producer/contract")
            contract = json.loads(resolve_path(contract_ref["path"], root).read_text(encoding="utf-8"))
            if contract.get("producer") != producer:
                raise ValueError("producer mismatch")
            declared = set(contract.get("outputs") or [])
            requested = declaration.get("outputs") or []
            if not set(requested).issubset(declared):
                raise ValueError("output absent from contract")
            if contract.get('schema') == 'pie-generated-effect-contract-v0.1':
                bindings = contract.get('output_bindings') or []
                if (set(p['path'] for p in bindings) != declared
                        or not all(source_current(p, root) for p in bindings)):
                    raise ValueError('generated output bytes changed')
                witness = contract.get('execution_witness') or {}
                if not source_current(witness, root):
                    raise ValueError('generated effect execution witness is stale')
                observed = json.loads(resolve_path(witness['path'], root).read_text(encoding='utf-8'))
                if observed.get('passed') is not True or observed.get('produced_artifacts') != bindings:
                    raise ValueError('generated effects differ from actual execution witness')
            for raw in requested:
                path = resolve_path(raw, root)
                if not path.is_relative_to(root.resolve()):
                    raise ValueError("output outside PIE root")
                outputs.append(normalized_identity(str(path), root))
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            residue.append("producer_effect::" + str(error))
    return sorted(set(outputs)), residue

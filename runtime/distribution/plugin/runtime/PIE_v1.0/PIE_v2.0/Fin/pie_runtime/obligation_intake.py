from __future__ import annotations

"""Compile source-bound filled forms; never infer predicates from prose.

The existing translator checks the declared grammar bridge. The schema owns
types, premises, independent goal and coverage; the caller fills value ports.
"""
import copy
import importlib.util
import json
import uuid
from pathlib import Path
from typing import Any, Mapping
from .runtime_contracts import (CONTRACT_SCHEMA, content_digest, expression_valid,
                                file_digest, json_pointer, resolve_path, source_current,
                                source_chart, transport_chart, runtime_contract_packets)
from .modular_operations import recover_operation, operation_schema, compile_composition, declarations

SCHEMA = "pie-obligation-intake-schema-v0.1"
V2 = Path(__file__).resolve().parents[2]

def op(name, *args): return {"op": name, "args": list(args)}
def var(name): return {"var": name}
def source(path): return {"path": str(path.resolve()), "sha256": file_digest(path)}

def persist(value, directory):
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/(content_digest(value)+".json")
    temporary=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    temporary.write_text(json.dumps(value,sort_keys=True,ensure_ascii=False),encoding="utf-8")
    temporary.replace(path)
    return source(path)

def builtin_schemas():
    """Only the two already-seated executors, not invented tool capabilities."""
    return [
        {"schema": SCHEMA, "identity": "pie.intake.incremental_atlas",
         "description": "Refresh affected executable ancestry, preserving unaffected history.",
         "domain": "repository_ancestry", "gauge": "exact_source_binding",
         "invariant": "retained unaffected ancestry",
         "fields": {"changed_artifacts": {"type": "array", "items": "path", "min_items": 1},
                    "ancestry_bindings": {"type":"array", "optional":True}},
         "variables": {"inputs": "Int", "affected": "Int", "history_preserved": "Bool"},
         "formal": [op("eq", var("inputs"), {"field": "changed_artifacts", "measure": "length"})],
         "goal": op("eq", var("history_preserved"), True),
         "capability": {"identity": "pie.capability.incremental_atlas",
             "implementation": "Fin/pie_runtime/derivation_atlas.py",
             "symbol": "PIEDerivationAtlas.refresh_changed", "input_port": "ChangedArtifacts", "output_port": "AtlasDelta",
             "precondition": op("ge", var("inputs"), 1),
             "transition": op("and", op("ge", var("affected"), 0), op("eq", var("history_preserved"), True)),
             "consequence": op("eq", var("history_preserved"), True),
             "readout": {"inputs": {"pointer": "/input_paths", "measure": "length"},
                         "affected": {"pointer": "/actual_results/0/affected", "measure": "length"},
                         "history_preserved": {"pointer": "/unaffected_history_preserved"}}}},
        {"schema": SCHEMA, "identity": "pie.intake.matched_hessians",
         "description": "Compare source-bound charts through the existing matched-Hessian executor.",
         "domain": "matched_charts", "gauge": "exact_source_binding",
         "invariant": "retained native labeled charts and declared common face",
         "fields": {"chart_pair": {"type": "object", "required": ["charts", "parameters_source"]}},
         "variables": {"inputs": "Int", "pair_ready": "Bool", "verdict": "String"},
         "formal": [op("eq", var("inputs"), {"field": "chart_pair", "pointer": "/charts", "measure": "length"})],
         "goal": op("eq", var("verdict"), "MATCHED_SOURCE_BOUND_HESSIANS"),
         "capability": {"identity": "pie.capability.matched_hessians",
             "implementation": "../tools/run_cross_lane_hessian_upgrade_v0_1.py",
             "symbol": "finite_difference_hessian", "input_port": "SourceBoundChartPair", "output_port": "MatchedHessians",
             "precondition": op("and", op("eq", var("inputs"), 2), op("eq", var("pair_ready"), True)),
             "transition": op("eq", var("verdict"), "MATCHED_SOURCE_BOUND_HESSIANS"),
             "consequence": op("eq", var("verdict"), "MATCHED_SOURCE_BOUND_HESSIANS"),
             "readout": {"verdict": {"pointer": "/actual_results/0/verdict"}}}},
    ]

def _bridge(schema):
    path = V2 / "tools/run_pie_universal_translation_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_intake_existing_translator", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    registry = copy.deepcopy(module.load_registry())
    # Source-declared faces, not aliases guessed from the user's sentence.
    shared = {"name": schema["identity"], "symbols": [], "arity": len(schema["fields"]),
              "family": "typed_request_compilation", "invariant": schema["invariant"],
              "carrier": "filled source-bound form", "effect": schema["description"],
              "properties": ["source_bound", "goal_not_premise"], "conjugate": None,
              "boundary": "schema, input sources and scope remain explicit"}
    registry["entries"].extend([
        dict(shared, id=schema["identity"], domain=schema["domain"]),
        dict(shared, id=schema["identity"] + ".obligation", domain="pie_obligation")])
    module.validate_registry(registry)
    return module.translate(registry, schema["identity"], schema["domain"], "pie_obligation"), source(path)

def _instantiate(value, fields):
    if isinstance(value, dict) and "field" in value:
        selected = json_pointer(fields[value["field"]], value.get("pointer", ""))
        return len(selected) if value.get("measure") == "length" else selected
    if isinstance(value, dict): return {key: _instantiate(item, fields) for key, item in value.items()}
    if isinstance(value, list): return [_instantiate(item, fields) for item in value]
    return value


def validate_values(value, rule, path="context.intake.values"):
    """Check the complete source-declared nested form and locate missing ports."""
    if "anyOf" in rule:
        failures=[]
        for choice in rule["anyOf"]:
            try: return validate_values(value,choice,path)
            except ValueError as error: failures.append(str(error))
        raise ValueError("invalid union field "+path+": "+"; ".join(failures))
    if value is None and rule.get("default",object()) is None:
        return []
    kinds={"array":isinstance(value,list),"object":isinstance(value,dict),"string":isinstance(value,str),
           "integer":type(value) is int,"number":type(value) in (int,float),"boolean":type(value) is bool,"null":value is None}
    if rule.get("type") and not kinds.get(rule["type"],False): raise ValueError("invalid field "+path)
    if "enum" in rule and value not in rule["enum"]: raise ValueError("value outside declared choices: "+path)
    missing=[]
    if isinstance(value,dict):
        missing += [path+"."+key for key in rule.get("required",[]) if key not in value]
        props=rule.get("properties",{})
        if rule.get("additionalProperties") is False and set(value)-set(props):
            raise ValueError("undeclared fields in "+path+": "+str(sorted(set(value)-set(props))))
        for key,item in value.items():
            if key in props: missing+=validate_values(item,props[key],path+"."+key)
            elif isinstance(rule.get("additionalProperties"),dict): missing+=validate_values(item,rule["additionalProperties"],path+"."+key)
    elif isinstance(value,list):
        if len(value)<rule.get("min_items",0): raise ValueError("too few items: "+path)
        if isinstance(rule.get("items"),dict):
            for i,item in enumerate(value): missing+=validate_values(item,rule["items"],path+"["+str(i)+"]")
    return missing

def compile_intake(question: str, context: Mapping[str, Any], scope: str, *, root: Path, storage: Path, admitted_paths=()) -> tuple[dict, dict | None]:
    """Return a fillable form or a compiled context; no hand-written obligation."""
    schemas = builtin_schemas()
    schema_ref = source(Path(__file__))
    try:
        pressure_ref = persist({"schema":"pie-intake-pressure-v0.1", "question":question,
            "scope":scope, "intake":context.get("intake"), "primary_artifact":context.get("primary_artifact")}, storage/"pressures")
        intake = dict(context.get("intake") or {})
        operations, operation_trace = recover_operation(question, context, field_root=root)
        schemas += [operation_schema(row) for row in operations]
        selected = next((row for row in schemas if row["identity"] == intake.get("schema_id")), None)
        if selected is None and not intake.get("schema_id") and not intake.get("schema_ref") and len(operations) == 1:
            selected = operation_schema(operations[0])
        if selected and selected.get("operation_declaration",{}).get("kind") == "gap":
            row=selected["operation_declaration"]
            return {"status":"CAPABILITY_GAP","schema_id":selected["identity"],
                "gap":{"identity":row["identity"],"reason":row["gap"],"ancestry":row["ancestry"],
                    "declaration":selected["source_declaration"]},
                "operation_recovery":operation_trace,
                "instruction":"The source declaration has no executable binding. Do not run its printer or substitute another operation."},None
        if selected and selected.get("operation_declaration",{}).get("kind") == "selector":
            selector=selected["operation_declaration"]
            chosen=(intake.get("values") or {}).get("realization")
            alternatives=[row for row in declarations(context,field_root=root) if row["identity"] in selector["realizations"]]
            if chosen not in selector["realizations"]:
                return {"status":"NEEDS_BINDINGS","operational_role":"construction_obligation",
                    "required_relation":"SELECT_DECLARED_REALIZATION", "schema_id":selected["identity"],"form":{
                    "required":["context.intake.values.realization","context.intake.values.arguments"],
                    "fields":selected["fields"],"realizations":[{"identity":row["identity"],"description":row["intake"]["description"],
                        "arguments":row["intake"]["fields"]["arguments"]} for row in alternatives],
                    "operation_recovery":operation_trace,
                    "instruction":"Choose a declared realization by its actual signature; a catalogue is not execution."}},None
            selected=operation_schema(next(row for row in alternatives if row["identity"]==chosen))
        if selected is not None and selected.get("operation_declaration"):
            schema_ref = selected["operation_declaration"]["declaration_source"]
        if intake.get("schema_ref"):
            binding = intake["schema_ref"]
            if not source_current(binding, root): raise ValueError("schema_ref is absent or stale")
            selected = json_pointer(json.loads(resolve_path(binding["path"], root).read_text(encoding="utf-8")), binding.get("pointer", ""))
            schema_ref = {key: binding[key] for key in ("path", "sha256")}
        if selected is None:
            return {"status": "NEEDS_BINDINGS", "operational_role":"construction_obligation",
                "required_relation":"BIND_DECLARED_INTAKE_SCHEMA", "form": {
                "required": ["context.intake.schema_id OR context.intake.schema_ref", "context.intake.values"],
                "schemas": [{key: row[key] for key in ("identity", "description", "domain", "fields")} for row in schemas],
                "operation_recovery": operation_trace,
                "schema_source": schema_ref, "pressure_source":pressure_ref, "unencoded_demand": question,
                "instruction": "Choose a declared action/domain form or bind an existing domain schema. Fill values, not predicates."}}, None
        if selected.get("operation_declaration",{}).get("kind") == "gateway":
            row=selected["operation_declaration"]
            values=copy.deepcopy(dict(intake.get("values") or {}))
            missing=validate_values(values,row["gateway"]["input_schema"])
            if missing:
                return {"status":"NEEDS_BINDINGS","operational_role":"construction_obligation",
                    "required_relation":"FILL_NATIVE_GATEWAY_VALUES", "schema_id":selected["identity"],"form":{
                    "required":missing,"fields":selected["fields"],"input_schema":row["gateway"]["input_schema"],
                    "operation_recovery":operation_trace,
                    "schema_source":schema_ref,"instruction":"Fill the native gateway values; do not write an obligation."}},None
            for binding in row["ancestry"]:
                if not source_current(binding,root): raise ValueError("native gateway source changed")
            action={"tool":row["gateway"]["tool"],"arguments":values,
                    "authority":"NATIVE_GATEWAY_AUTHORITY_UNCHANGED","source":schema_ref}
            return {"status":"NATIVE_ACTION_READY","schema_id":selected["identity"],"next_action":action,
                    "schema_source":schema_ref,"pressure_source":pressure_ref},dict(context,gateway_action=action)
        if not isinstance(selected, dict) or selected.get("schema") != SCHEMA: raise ValueError("unsupported intake schema")
        for key in ("identity", "description", "domain", "gauge", "invariant", "fields", "variables", "formal", "goal"):
            if key not in selected: raise ValueError("schema lacks " + key)
        if any(kind not in {"Bool", "Int", "Real", "String"} for kind in selected["variables"].values()):
            raise ValueError("unsupported variable type")
        if not expression_valid(selected["goal"], selected["variables"]): raise ValueError("unsupported independent goal")
        values = copy.deepcopy(dict(intake.get("values") or {}))
        for key in selected["fields"]:
            if key not in values and key in context: values[key] = copy.deepcopy(context[key])
            if key not in values and selected["fields"][key].get("optional"):
                values[key] = copy.deepcopy(selected["fields"][key].get("default",[]))
        missing = [key for key in selected["fields"] if key not in values]
        if missing:
            return {"status": "NEEDS_BINDINGS", "operational_role":"construction_obligation",
                "required_relation":"FILL_DECLARED_INTAKE_FIELDS", "schema_id": selected["identity"], "form": {
                "required": ["context.intake.values." + key for key in missing],
                "fields": selected["fields"], "operation_recovery":operation_trace,
                "schema_source": schema_ref, "pressure_source":pressure_ref, "unencoded_demand": question}}, None
        for key, rule in selected["fields"].items():
            value = values[key]; kind = rule["type"]
            nested_missing=validate_values(value,rule,"context.intake.values."+key)
            if nested_missing:
                return {"status":"NEEDS_BINDINGS","operational_role":"construction_obligation",
                    "required_relation":"FILL_NESTED_INTAKE_FIELDS", "schema_id":selected["identity"],"form":{
                    "required":nested_missing,"fields":selected["fields"],
                    "operation_recovery":operation_trace,"schema_source":schema_ref}},None
            valid = {"array": isinstance(value, list), "object": isinstance(value, dict),
                     "string": isinstance(value, str), "integer": type(value) is int,
                     "number": type(value) in (int, float), "boolean": type(value) is bool}.get(kind, False)
            if not valid or (kind == "array" and len(value) < rule.get("min_items", 0)):
                raise ValueError("invalid field " + key)
            if kind == "object" and any(name not in value for name in rule.get("required", [])):
                raise ValueError("incomplete field " + key)
            if rule.get("items") == "path":
                if not all(isinstance(raw, str) for raw in value): raise ValueError("path field must contain strings")
                values[key] = [str(resolve_path(raw, root)) for raw in value]
                if not all(Path(raw).is_file() for raw in values[key]): raise ValueError("field paths must bind existing files")
        if selected["identity"] == "pie.intake.incremental_atlas":
            from .derivation_atlas import EXECUTABLE_SEED_ROOTS
            admitted = set(admitted_paths)
            def eligible(path):
                try: relative = Path(path).resolve().relative_to(root.resolve()).as_posix()
                except ValueError: return False
                return relative in admitted or any(relative == seed or relative.startswith(seed+"/") for seed in EXECUTABLE_SEED_ROOTS)
            bound_children = set()
            for binding in values["ancestry_bindings"]:
                child = binding.get("child") or {}; parents = binding.get("parents") or []
                if source_current(child,root) and resolve_path(child["path"],root).is_relative_to(root.resolve()) and parents and all(source_current(row,root) and eligible(resolve_path(row["path"],root)) for row in parents):
                    bound_children.add(str(resolve_path(child["path"],root)))
            outside = [path for path in values["changed_artifacts"] if not eligible(path) and path not in bound_children]
            if outside:
                return {"status":"NEEDS_BINDINGS", "operational_role":"construction_obligation",
                    "required_relation":"LIFT_PROVENANCE_TO_EXECUTABLE_ANCESTRY", "schema_id":selected["identity"], "form":{
                    "required":["context.intake.values.ancestry_bindings"], "unadmitted_paths":outside,
                    "operation_recovery":operation_trace,
                    "fields":{"ancestry_bindings":{"type":"array", "items":{"child":{"path":"exact child", "sha256":"current bytes"},
                        "parents":[{"path":"actual admitted producer/ancestor", "sha256":"current bytes"}]}}},
                    "instruction":"Bind actual source ancestry; caller file admission is not executable-cone membership."}}, None
        translation, translator_ref = _bridge(selected)
        if translation["verdict"] not in {"TRANSLATED_EXACT", "TRANSLATED_WITH_TYPED_BRIDGE"}:
            raise ValueError("schema operation bridge remains unresolved")
        input_record = {"schema": "pie-intake-values-v0.1", "scope": scope, "schema_source": schema_ref, "values": values}
        storage.mkdir(parents=True, exist_ok=True)
        input_path = storage / (content_digest(input_record) + ".json")
        temporary = input_path.with_name(input_path.name + "." + uuid.uuid4().hex + ".tmp")
        temporary.write_text(json.dumps(input_record, sort_keys=True, ensure_ascii=False), encoding="utf-8")
        temporary.replace(input_path)
        input_ref = source(input_path)
        formal = [{"expression": _instantiate(row, values), "source": input_ref} for row in selected["formal"]]
        if selected["identity"] == "pie.intake.matched_hessians":
            pair = values["chart_pair"]
            charts = [source_chart(row, root) for row in pair["charts"]]
            for index, binding in enumerate(pair.get("transports") or [None, None]):
                if binding: charts[index] = transport_chart(charts[index], binding, root)
            parameter_ref = pair["parameters_source"]
            if not source_current(parameter_ref, root): raise ValueError("stale Hessian parameters")
            parameters = json_pointer(json.loads(resolve_path(parameter_ref["path"], root).read_text(encoding="utf-8")), pair.get("parameters_pointer", ""))
            if float(parameters["step"]) <= 0: raise ValueError("Hessian probe step must be positive")
            ready = len(charts) == 2 and all(charts[0][key] == charts[1][key] for key in ("axes", "gauge", "invariant"))
            if ready and any(axis not in {row["id"] for row in charts[0]["axes"]} for members in parameters["sectors"].values() for axis in members):
                raise ValueError("sector references an absent chart coordinate")
            formal.append({"expression":op("eq", var("pair_ready"), ready), "source":input_ref})
        if any(not expression_valid(row["expression"], selected["variables"]) for row in formal): raise ValueError("unsupported compiled premise")
        request_aperture = context.get("_pie_request_aperture") or context.get("request_aperture")
        request = {"scope": scope, "gauge": selected["gauge"], "invariant": selected["invariant"],
                   "variables": selected["variables"], "field": selected.get("field", []), "formal": formal,
                   "context": selected.get("context", []), "unencoded_residue": list(intake.get("unencoded_residue") or []),
                   "goal": selected["goal"], "parents": [schema_ref, input_ref, translator_ref],
                   "operational_role": "compiled_demand",
                   "request_aperture": request_aperture,
                   "candidate": {"level": "process", "route": "Sort_2", "description_only": False, "enacts_change": False}}
        compiled = dict(context, **values, obligation=request)
        capability = selected.get("capability")
        if capability:
            implementation = source((V2 / capability["implementation"]).resolve())
            dependencies = [schema_ref, input_ref, translator_ref, implementation]
            dependencies.extend(source(Path(raw)) for raw in values.get("changed_artifacts", []))
            for binding in values.get("ancestry_bindings", []):
                dependencies.extend([binding["child"], *binding["parents"]])
            if "chart_pair" in values:
                dependencies.extend(row["source"] for row in values["chart_pair"]["charts"])
                dependencies.append(values["chart_pair"]["parameters_source"])
                for binding in values["chart_pair"].get("transports") or []:
                    if binding: dependencies.append(binding["source"])
                for binding in values["chart_pair"]["charts"]:
                    if binding.get("adapter_source"): dependencies.append(binding["adapter_source"])
            identity = capability["identity"] + "::" + content_digest({"scope": scope, "dependencies": dependencies})[:20]
            step = dict(capability, identity=identity, implementation=implementation); step.pop("readout", None)
            packet = {"schema": CONTRACT_SCHEMA, "identity": identity, "scope": scope,
                      "gauge": selected["gauge"], "invariant": selected["invariant"], "variables": selected["variables"],
                      "description": selected["description"], "parents": [schema_ref, input_ref], "dependencies": dependencies,
                      "precondition": capability["precondition"], "transition": capability["transition"],
                      "consequence": capability["consequence"], "mechanism": {"steps": [step], "interfaces": []},
                      "trace": {"construction": ["source-bound schema -> universal translation -> typed demand -> existing capability"],
                                "premises": formal}, "readout": capability["readout"], "residue": []}
            compiled["runtime_contracts"] = runtime_contract_packets(context, root=root) + [packet]
            request["alternative_ids"] = [identity]
            request["coverage"] = {"complete": True, "boundary": "only this declared existing capability; not all PIE tools", "source": schema_ref}
        elif selected.get("operation_declaration"):
            parts, construction = compile_composition(selected, request, input_ref, schema_ref, translator_ref, values=values, root=root)
            compiled["runtime_contracts"] = runtime_contract_packets(context, root=root) + parts
            compiled["construction"] = construction
            compiled.pop("operation_declaration", None)
            compiled["operation_declaration_source"] = persist({
                "schema": "pie-retained-operation-declaration-v0.1",
                "declaration": selected["operation_declaration"]}, storage / "declarations")
            compiled["operation_values"] = values
            request["alternative_ids"] = [construction["identity"]]
            request["coverage"] = {"complete": True, "boundary": "only the explicitly requested source-declared composition; not all owner laws", "source": schema_ref}
        else:
            request["alternative_ids"] = list(selected.get("alternative_ids") or [])
            request["coverage"] = dict(selected.get("coverage") or {"complete": False, "boundary": "unclosed external-schema fiber", "source": schema_ref})
        if "runtime_contracts" in compiled and selected.get("operation_declaration"):
            compiled["runtime_contracts_source"] = persist({
                "schema": "pie-retained-runtime-contracts-v0.1",
                "packets": compiled.pop("runtime_contracts")}, storage / "contracts")
        compiled["derive_on_miss"] = context.get("derive_on_miss", True)
        face = {"status": "COMPILED", "schema_id": selected["identity"], "schema_source": schema_ref,
                "pressure_source":pressure_ref,
                "input_source": input_ref, "obligation_digest": content_digest(request),
                "translation": {key: translation[key] for key in ("contract_id", "verdict", "receipt_sha256")},
                "unencoded_demand": question, "prose_entailment_claimed": False}
        face["operation_recovery"] = operation_trace
        return face, compiled
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        return {"status": "NEEDS_BINDINGS", "operational_role":"construction_obligation",
            "required_relation":"CORRECT_BOUND_SCHEMA_OR_INPUT", "form": {"required": ["correct the bound schema/input field"],
                "error": str(error), "operation_recovery":locals().get("operation_trace"),
                "schema_source": schema_ref, "unencoded_demand": question}}, None

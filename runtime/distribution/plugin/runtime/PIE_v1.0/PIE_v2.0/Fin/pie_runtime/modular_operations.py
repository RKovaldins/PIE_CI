from __future__ import annotations

"""Source-backed operation recovery and packet execution.

Names locate declarations, not applicability proofs.  An operation may also
carry a source-declared demand signature.  That signature is a deterministic
intake coordinate, not model semantic inference; the existing forcing checker
and Ratio Construendi still decide whether the composition is usable.
"""
import copy
import importlib.util
import json
import re
import sys
from dataclasses import asdict
from pathlib import Path
from .runtime_contracts import (CONTRACT_SCHEMA, content_digest, file_digest,
    json_pointer, resolve_path, source_current, contract_residue)

RUNTIME_ROOT = Path(__file__).resolve().parents[3]
REGISTRY = RUNTIME_ROOT / "PIE_v2.0/Fin/spec/runtime_operations_v0_1.json"


def current_operator():
    path = RUNTIME_ROOT / "operators/pie_main_operator_v1_17.py"
    name = "pie_modular_current_operator_" + file_digest(path)[:16]
    existing = sys.modules.get(name)
    if existing is None or not all(source_current(row, RUNTIME_ROOT) for row in getattr(existing, "_pie_dependency_hashes", [])):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec); sys.modules[name] = module; spec.loader.exec_module(module)
    module = sys.modules[name]
    classes = [value for key, value in vars(module).items() if key.startswith("PIEMainOperator") and isinstance(value, type)]
    module._pie_dependency_hashes = [source(Path(sys.modules[cls.__module__].__file__)) for cls in classes[-1].__mro__ if cls is not object]
    return classes[-1]


def operator_sources():
    return [source(Path(sys.modules[cls.__module__].__file__)) for cls in current_operator().__mro__
            if cls is not object and cls.__module__ in sys.modules]


def source(path):
    return {"path": str(path.resolve()), "sha256": file_digest(path)}


def declarations(context, *, runtime_root=RUNTIME_ROOT, field_root=RUNTIME_ROOT):
    """Only explicit registry sources; no repository crawl or similarity guess."""
    bindings = [source(runtime_root / REGISTRY.relative_to(RUNTIME_ROOT))]
    config = json.loads(resolve_path(bindings[0]["path"], runtime_root).read_text(encoding="utf-8"))
    bindings += [source(resolve_path(path,runtime_root)) for path in config.get("registries",[])]
    internal_count = len(bindings)
    bindings += list(context.get("operation_sources") or [])
    rows = []
    resolved = {}
    for binding_index, binding in enumerate(bindings):
        binding_root = runtime_root if binding_index < internal_count else field_root
        if not source_current(binding, binding_root):
            raise ValueError("stale operation declaration: " + str(binding.get("path")))
        binding = dict(binding, path=str(resolve_path(binding["path"], binding_root)))
        data = json.loads(resolve_path(binding["path"], binding_root).read_text(encoding="utf-8"))
        entries = json_pointer(data, binding.get("pointer", ""))
        entries = entries.get("operations", []) if isinstance(entries, dict) else entries
        if not isinstance(entries, list) or len(entries) > 4096:
            raise ValueError("operation declaration aperture exceeds 4096")
        for index, entry in enumerate(entries):
            row = copy.deepcopy(entry)
            pointer = binding.get("pointer", "") + ("/operations" if isinstance(json_pointer(data, binding.get("pointer", "")), dict) else "") + "/" + str(index)
            row["declaration_source"] = dict(binding, pointer=pointer)
            for parent in row.get("ancestry", []):
                key=(str(binding_root),parent["path"])
                if key not in resolved: resolved[key]=str(resolve_path(parent["path"],binding_root))
                parent["path"] = resolved[key]
            rows.append(row)
    return rows


def recover_operation(question, context, *, runtime_root=RUNTIME_ROOT, field_root=RUNTIME_ROOT):
    rows = declarations(context, runtime_root=runtime_root, field_root=field_root)
    explicit = (context.get("intake") or {}).get("operation") or context.get("operation")
    schema_id = (context.get("intake") or {}).get("schema_id")
    matches = []
    evidence = {}
    referents = []
    for row in rows:
        aliases = [row["identity"], *row.get("aliases", [])]
        mentioned = [alias for alias in aliases if re.search(
            r"(?<![\w])" + re.escape(alias) + r"(?![\w])", question, re.I)]
        if mentioned:
            referents.append({"identity": row["identity"], "matched_aliases": mentioned,
                              "role": "REFERENCE_NOT_EXECUTION"})
        matched = row["intake"]["identity"] == schema_id or (explicit in aliases if explicit else False)
        # The prepare surface admits an entire named-form selection or a
        # bounded invocation phrase. A name merely occurring inside a report,
        # question, quotation or prohibition still belongs only to referents.
        named_alias = None
        if not explicit and not schema_id:
            named_alias = next((alias for alias in aliases if re.fullmatch(
                r"(?:(?:use|run|execute|invoke|call)\s+(?:the\s+)?)?"
                + re.escape(alias) + r"(?:\s+tool)?[.!]?", question.strip(), re.I)), None)
        if matched:
            matches.append(row)
            evidence[row["identity"]] = {"mode":"caller_selected_form", "matched_groups":[]}
        elif named_alias is not None:
            matches.append(row)
            evidence[row["identity"]] = {"mode":"caller_named_form", "matched_alias":named_alias,
                "role":"FORM_SELECTION_NOT_EXECUTION", "grammar":"whole named surface or bounded invocation"}
    # A fresh client does not carry the historical operation name.  If no
    # explicit identity/alias/schema matched, consult only applicability
    # signatures declared by the operation itself.  Each required group is an
    # OR-face; every group must be witnessed.  Ties remain ties, so intake will
    # expose alternatives instead of guessing a closest tool.
    if not matches and not explicit and not schema_id:
        for row in rows:
            signature=row.get("applicability") or {}
            groups=signature.get("required_groups") or []
            excluded=signature.get("excluded_phrases") or []
            if not groups or any(re.search(r"(?<![\w])"+re.escape(phrase)+r"(?![\w])",question,re.I)
                                 for phrase in excluded):
                continue
            witnessed=[]
            for group in groups:
                hits=[phrase for phrase in group if re.search(
                    r"(?<![\w])"+re.escape(phrase)+r"(?![\w])",question,re.I)]
                if not hits:
                    break
                witnessed.append(hits)
            if len(witnessed) == len(groups):
                matches.append(row)
                evidence[row["identity"]] = {"mode":"declared_applicability", "matched_groups":witnessed,
                    "authority":signature.get("authority","SOURCE_DECLARED_DEMAND_SIGNATURE")}
    for row in matches:
        for parent in row.get("ancestry",[]):
            if not source_current(parent,field_root):
                raise ValueError("selected operation ancestry changed: "+parent["path"])
    method = "caller-selected operation/form" if any(
        item.get("mode") in {"caller_selected_form", "caller_named_form"} for item in evidence.values()) else "deterministic source-declared positive applicability"
    aperture = context.get("_pie_request_aperture") or context.get("request_aperture") or {}
    trace = {"method": method+"; not semantic entailment",
             "candidates": [{"identity": row["identity"], "source": row["declaration_source"],
                              "evidence":evidence.get(row["identity"],{})} for row in matches],
             "referents": referents,
             "request_aperture": {"aperture_id": aperture.get("aperture_id"),
                                  "structural_signature_digest": aperture.get("structural_signature_digest"),
                                  "role": "DEMAND_RELATIVE_DOMAIN_EVIDENCE"} if aperture else None}
    return matches, trace


def operation_schema(row):
    schema = copy.deepcopy(row["intake"])
    schema["operation_declaration"] = row
    return schema


def input_sources(values, fields, root):
    """Recover declared source references, including their explicitly linked data."""
    found = {}
    def visit(value, remaining=4, containing_directory=None):
        if isinstance(value, dict):
            if "path" in value and "sha256" in value:
                # Explicit ./ and ../ links belong to their containing source;
                # repository-relative paths retain the declared field root.
                raw=str(value['path']).replace('\\','/')
                base=containing_directory if containing_directory is not None and raw.startswith(('./','../')) else root
                if not source_current(value, base):
                    raise ValueError("stale input/ancestry source: " + str(value["path"]))
                path = resolve_path(value["path"], base)
                key = (str(path), value["sha256"], value.get('pointer',''))
                if key in found:
                    return
                found[key] = dict(value, path=str(path))
                if remaining and path.suffix == ".json" and path.stat().st_size <= 256 * 1024:
                    selected=json_pointer(json.loads(path.read_text(encoding="utf-8")),value.get('pointer',''))
                    visit(selected, remaining-1,path.parent)
            else:
                for child in value.values(): visit(child, remaining,containing_directory)
        elif isinstance(value, list):
            for child in value: visit(child, remaining,containing_directory)
        if len(found) > 128:
            raise ValueError("source closure exceeds 128; refine the input field")
    for name, rule in fields.items():
        if rule.get("source_bound"):
            # An immutable historical return is data, not an instruction to
            # re-admit all of its old executable dependencies as current.
            visit(values[name], 0 if rule.get("source_closure") == "BOUND_OBJECT_ONLY" else 4)
    return list(found.values())


def compile_composition(schema, request, input_ref, schema_ref, translator_ref, *, values, root, runtime_root=RUNTIME_ROOT):
    row = schema["operation_declaration"]
    declaration = row["declaration_source"]
    declaration_root = runtime_root if resolve_path(declaration["path"], root).is_relative_to(runtime_root) else root
    deps = [dict(schema_ref), input_ref, translator_ref, *row.get("ancestry", [])]
    deps += input_sources(values, schema["fields"], root)
    deps += operator_sources()
    parts = []
    steps = row["components"]
    for index, raw in enumerate(steps):
        part = copy.deepcopy(raw)
        implementation = source(resolve_path(part.pop("implementation"), declaration_root))
        deps.append(implementation)
        capability = dict(declaration, pointer=declaration["pointer"] + "/components/" + str(index))
        step_id = part["identity"] + "::" + content_digest({"scope": request["scope"], "input": input_ref, "implementation": implementation, "declaration": declaration})[:20]
        part.update(identity=step_id, implementation=implementation, capability_source=capability)
        part["invocation"] = {"protocol": "pie-packet-call-v0.1"}
        target = part.get("target")
        if target:
            target = copy.deepcopy(target)
            target["source"]["path"] = str(resolve_path(target["source"]["path"],declaration_root))
            if not source_current(target["source"],declaration_root): raise ValueError("stale declared callable")
            part["target"] = target
            deps.append(target["source"])
        part_deps = [*deps]
        packet = {"schema": CONTRACT_SCHEMA, "identity": step_id, "scope": request["scope"],
            "gauge": request["gauge"], "invariant": request["invariant"], "variables": request["variables"],
            "description": raw["description"], "parents": [schema_ref, input_ref], "dependencies": part_deps,
            "precondition": part["precondition"], "transition": part["transition"], "consequence": part["consequence"],
            "mechanism": {"steps": [part], "interfaces": []}, "trace": {"construction": [capability], "premises": []}, "residue": []}
        parts.append(packet)
    # Every part retains the same complete declaration/ancestry closure.
    for part in parts:
        part["dependencies"] = list({(x["path"], x["sha256"]): x for x in deps}.values())
    edges = []
    for index, raw in enumerate(row["interfaces"]):
        edge = copy.deepcopy(raw)
        # Declaration compatibility and constructor relations occupy the same
        # witnessed interface face, but use different wire grammars.
        if "compatibility" in edge:
            if "relation" in edge and edge["relation"] != edge["compatibility"]:
                raise ValueError("conflicting declared interface relations")
            edge["relation"] = edge.pop("compatibility")
        if "relation" not in edge:
            raise ValueError("missing declared interface relation")
        edge.update({"from": parts[index]["identity"], "to": parts[index+1]["identity"], "witness": schema_ref})
        edges.append(edge)
    identity = row["identity"] + "::" + content_digest({"input": input_ref, "scope": request["scope"], "dependencies": deps})[:20]
    proposal = {"identity": identity, "parts": [p["identity"] for p in parts], "interfaces": edges,
                "witnesses": deps, "readout": row["readout"]}
    return parts, proposal


def bound_operation_declaration(context, *, root):
    """Recover the retained declaration without duplicating it in the wire context."""
    binding = context.get("operation_declaration_source")
    if binding:
        if not source_current(binding, root):
            raise ValueError("stale retained operation declaration")
        path = resolve_path(binding["path"], root)
        if path.stat().st_size > 1024 * 1024:
            raise ValueError("retained operation declaration exceeds its aperture")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("schema") != "pie-retained-operation-declaration-v0.1":
            raise ValueError("invalid retained operation declaration")
        row = record["declaration"]
        if not source_current(row.get("declaration_source") or {}, root):
            raise ValueError("stale original operation declaration")
        original_ref = row["declaration_source"]
        original = json_pointer(json.loads(resolve_path(original_ref["path"], root).read_text(encoding="utf-8")),
                                original_ref.get("pointer", ""))
        if {k:v for k,v in row.items() if k not in {"ancestry", "declaration_source"}} != {
                k:v for k,v in original.items() if k not in {"ancestry", "declaration_source"}}:
            raise ValueError("retained declaration differs from its original source")
        ancestors = row.get("ancestry", [])
        if len(ancestors) != len(original.get("ancestry", [])) or any(
                a.get("sha256") != b.get("sha256") or not source_current(a, root)
                for a,b in zip(ancestors, original.get("ancestry", []))):
            raise ValueError("retained declaration ancestry differs or is stale")
        return row
    return context.get("operation_declaration") or {}


def transport_cached(packet, request, context, *, root):
    """Rebind host scope only under the retained declaration's explicit rule."""
    row = bound_operation_declaration(context, root=root)
    proposal = context.get("construction") or {}
    if not row.get("host_scope_transport") or not proposal.get("identity"):
        return None
    if any(packet.get(key) != request.get(key) for key in ("gauge", "invariant", "variables")):
        return None
    declaration = row["declaration_source"]
    if not any(ref.get("path") == declaration["path"] and ref.get("sha256") == declaration["sha256"] for ref in packet["dependencies"]):
        return None
    current_input = request["parents"][1]
    current = json.loads(resolve_path(current_input["path"], root).read_text(encoding="utf-8"))
    for parent in packet["parents"]:
        path = resolve_path(parent["path"], root)
        if path.suffix != ".json" or not source_current(parent, root): continue
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("schema") != "pie-intake-values-v0.1" or old.get("values") != current["values"]: continue
        result = copy.deepcopy(packet)
        result.update(identity=proposal["identity"], scope=request["scope"])
        result["dependencies"].append(current_input)
        result["parents"].append(current_input)
        for premise in result["trace"].get("premises", []):
            if premise["source"] == parent: premise["source"] = current_input
        result["trace"]["scope_transport"] = {"source": declaration, "parent": packet["identity"],
            "from": packet["scope"], "to": request["scope"], "unchanged": ["values", "gauge", "invariant", "variables", "mechanism"]}
        return result
    return None


def bind_generated_proposals(faces, *, root):
    """Carry Qwen's explicit source proposals into construction, never its labels."""
    bindings = []
    residue = []
    for face in faces:
        ref = (face.get("proposal") or {}).get("construction_source")
        if not ref: continue
        try:
            if not source_current(ref, root): raise ValueError("stale generated proposal source")
            proposal = json_pointer(json.loads(resolve_path(ref["path"], root).read_text(encoding="utf-8")), ref.get("pointer", ""))
            if not isinstance(proposal, dict) or proposal.get("schema") != "pie-construction-proposal-v0.1":
                raise ValueError("generated source is not a typed construction proposal")
            parts = []
            for binding in proposal["part_sources"]:
                if not source_current(binding, root): raise ValueError("stale generated component source")
                part = json_pointer(json.loads(resolve_path(binding["path"], root).read_text(encoding="utf-8")), binding.get("pointer", ""))
                if contract_residue(part, root): raise ValueError("unbound generated component")
                parts.append(part)
            construction = copy.deepcopy(proposal["construction"])
            construction["witnesses"] = [ref, *proposal["part_sources"], *construction.get("witnesses", [])]
            if construction["parts"] != [part["identity"] for part in parts]: raise ValueError("generated part order mismatch")
            bindings.append({"construction": construction, "runtime_contracts": parts, "source": ref})
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            residue.append(str(error))
    return bindings, residue


def execute_step(step, payload, *, root, runtime_python=None, services=None):
    """Resolve the capability from its declaration, never from a guessed label."""
    witness = step.get("capability_source") or {}
    if not source_current(witness, root) or not source_current(step["implementation"], root):
        raise ValueError("stale executable declaration/implementation")
    declared = json_pointer(json.loads(resolve_path(witness["path"], root).read_text(encoding="utf-8")), witness["pointer"])
    declaration_root = RUNTIME_ROOT if resolve_path(witness["path"], root).is_relative_to(RUNTIME_ROOT) else root
    expected = resolve_path(declared["implementation"], declaration_root)
    actual = resolve_path(step["implementation"]["path"], root)
    if expected != actual or any(step.get(key) != declared.get(key) for key in (
            "symbol", "input_port", "output_port", "precondition", "transition", "consequence", "service_ports")):
        raise ValueError("step differs from its declared capability")
    if not actual.is_relative_to(declaration_root.resolve()) or step["symbol"].startswith("_"):
        raise ValueError("executable outside declared runtime")
    if len(json.dumps(payload).encode()) > 256 * 1024:
        raise ValueError("packet execution aperture exceeds 256 KiB")
    name = "pie_capability_" + file_digest(actual)[:20]
    module = sys.modules.get(name)
    if module is None:
        # Package modules keep their relative imports; standalone modules do not.
        name = "pie_runtime._capability_" + file_digest(actual)[:20] if actual.parent == Path(__file__).parent else name
        spec = importlib.util.spec_from_file_location(name, actual)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    function = getattr(module, step["symbol"], None)
    if not callable(function):
        raise ValueError("declared callable unavailable")
    bound_payload=copy.deepcopy(payload)
    if declared.get("target"):
        target=copy.deepcopy(declared["target"])
        target["source"]["path"] = str(resolve_path(target["source"]["path"],declaration_root))
        if step.get("target") != target: raise ValueError("step callable differs from source declaration")
        bound_payload["_declared_target"]=target
        # Executable modules belong to this verified declaration's root;
        # writable inputs/outputs still belong to the independently bound field.
        bound_payload["_declared_target_root"]=str(declaration_root)
    required_services = declared.get("service_ports") or []
    if any(key not in (services or {}) for key in required_services):
        raise ValueError("declared resident service unavailable")
    kwargs = {"root":root, "runtime_python":runtime_python}
    if required_services:
        kwargs["runtime_services"] = {key:services[key] for key in required_services}
    result = function(bound_payload, **kwargs)
    if not isinstance(result, dict) or result.get("port") != step["output_port"]:
        raise ValueError("component returned a different typed port")
    return result


def export_descendants(payload, *, root, runtime_python=None):
    """Export a declared finite descendant field relevant to Y, with parents."""
    binding = payload["history_source"]
    if not source_current(binding, root):
        raise ValueError("stale history source")
    history = json_pointer(json.loads(resolve_path(binding["path"], root).read_text(encoding="utf-8")), binding.get("pointer", ""))
    target = payload["target"]
    if history.get("schema") != "pie-abstraction-history-v0.1" or target not in history.get("targets", {}):
        raise ValueError("target has no typed descendant field in this history")
    request = history["targets"][target]
    descendants = [row for row in history["descendants"] if target in row.get("targets", [])]
    if not 0 < len(descendants) <= 64:
        raise ValueError("empty or oversized descendant aperture")
    candidates = []
    for row in descendants:
        ref = row["contract_source"]
        if not source_current(ref, root):
            raise ValueError("stale descendant contract")
        contract = json_pointer(json.loads(resolve_path(ref["path"], root).read_text(encoding="utf-8")), ref.get("pointer", ""))
        if contract_residue(contract, root):
            raise ValueError("descendant lacks a current owner contract")
        candidates.append(contract)
    return {"port": "DescendantField", "target": target, "history_source": binding,
            "descendants": descendants, "request": request, "candidates": candidates,
            "descendants_exported": True, "inputs": len(descendants)}


def sort_descendants(payload, *, root, runtime_python=None):
    """Constraint/ancestry face of Sort_2: retain applicable owner classes and OR."""
    from .forcing_map import recover
    if payload.get("port") != "DescendantField":
        raise ValueError("Sort_2 requires the exported descendant field")
    checked = recover(payload["request"], payload["candidates"], source_root=root, runtime_python=runtime_python)
    if checked["verdict"] in {"UNENCODED_OR_UNBOUND_DEMAND", "INCONSISTENT_PREMISES", "UNKNOWN", "SOLVER_UNAVAILABLE", "UNSUPPORTED_TYPED_DEMAND"}:
        raise ValueError("descendant sorting unresolved: " + checked["verdict"])
    phase = current_operator().runtime_sort_phase(
        same_operation_classes=[content_digest(row) for row in checked.get("survivor_classes", [])],
        real_separators=[content_digest(row) for row in checked.get("excluded", [])],
        ancestry_edges=[content_digest(p["parents"]) for p in payload["candidates"]],
        carried_residue=checked.get("residue", []))
    return dict(payload, port="SortedDescendantField", sorted=True, forcing=checked, operator_sort_phase=asdict(phase))


def recover_owner(payload, *, root, runtime_python=None):
    """Recover the source-backed owner-class; never manufacture a prose answer."""
    if payload.get("port") != "SortedDescendantField":
        raise ValueError("Recover_Y requires the sorted descendant field")
    checked = payload["forcing"]
    survivors = set(checked.get("survivors", []))
    owners = [{"identity": p["identity"], "description": p["description"], "parents": p["parents"],
               "trace": p["trace"]} for p in payload["candidates"] if p["identity"] in survivors]
    phase = current_operator().runtime_recover_phase(recovered_class=content_digest(checked.get("survivor_classes", [])),
        recovery_kind="source-bound finite owner-class" if owners else "located missing owner", primitive_fiber_active=False)
    return {"port": "RecoveredOwnerClass", "target": payload["target"], "owner_checked": True,
            "sorted": True, "descendants_exported": True, "owners": owners,
            "owner_classes": checked.get("survivor_classes", []), "verdict": checked["verdict"],
            "history_source": payload["history_source"], "residue": checked.get("residue", []),
            "operator_recover_phase": asdict(phase),
            "boundary": "finite source-encoded conditions; no arbitrary prose entailment or unencoded turtle-stability claim"}

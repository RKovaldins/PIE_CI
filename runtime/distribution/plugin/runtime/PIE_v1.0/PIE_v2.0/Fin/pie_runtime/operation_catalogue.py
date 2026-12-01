"""Compile the declared tool field into source-backed forms, not guessed routes.

This runs at build time. Runtime reads its content-addressed result: it does not
scan the repository, import catalogues, or invent a semantic operation from prose.
Python signatures specify invocation, NOT applicability to an arbitrary domain.
"""
from __future__ import annotations

import ast
import collections.abc
import copy
import dataclasses
import importlib.util
import inspect
import json
import sys
import types
import typing
from pathlib import Path
from .runtime_contracts import file_digest
from .script_rebinding import describe_script, binding_schema

CATALOGUE = "PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
ADAPTER = "PIE_v2.0/Fin/pie_runtime/operation_adapters.py"


def ref(path, root):
    return {"path": path.resolve().relative_to(root.resolve()).as_posix(), "sha256": file_digest(path)}


def expression(name):
    return {"op": "eq", "args": [{"var": name}, True]}


def annotation_schema(text, definitions=None, depth=0):
    """Retain the source type even where JSON has no corresponding runtime type."""
    text = text or "Any"
    schema = {"python_annotation": text}
    definitions = definitions or {}
    if depth > 7:
        return dict(schema, description="Recursive source type; retain its declared reference.")
    if text in definitions:
        node = definitions[text]
        props, required = {}, []
        for field in node.body:
            if isinstance(field, ast.AnnAssign) and isinstance(field.target, ast.Name):
                props[field.target.id] = annotation_schema(ast.unparse(field.annotation), definitions, depth+1)
                if field.value is None: required.append(field.target.id)
                else:
                    props[field.target.id]["default_expression"] = ast.unparse(field.value)
                    try: props[field.target.id]["default"] = ast.literal_eval(field.value)
                    except (ValueError, TypeError): pass
        if props:
            return dict(schema, type="object", properties=props, required=required, additionalProperties=False)
    try: annotation = ast.parse(text, mode="eval").body
    except SyntaxError: annotation = None
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        return dict(schema, anyOf=[annotation_schema(ast.unparse(n),definitions,depth+1) for n in (annotation.left,annotation.right)])
    if isinstance(annotation, ast.Subscript):
        family = ast.unparse(annotation.value).split(".")[-1]
        elements = annotation.slice.elts if isinstance(annotation.slice,ast.Tuple) else [annotation.slice]
        if family in {"Optional","Union"}:
            choices=[annotation_schema(ast.unparse(n),definitions,depth+1) for n in elements]
            if family == "Optional": choices.append({"type":"null"})
            return dict(schema,anyOf=choices)
        if family in {"Sequence","Iterable","list","tuple","set","frozenset"}:
            item=annotation_schema(ast.unparse(elements[0]),definitions,depth+1)
            return dict(schema,type="array",items=item)
        if family in {"dict","Mapping"}:
            return dict(schema,type="object",additionalProperties=annotation_schema(ast.unparse(elements[-1]),definitions,depth+1))
        if family == "Literal":
            return dict(schema,enum=[ast.literal_eval(n) for n in elements])
    if "Callable" in text or text in {"Transport", "Recover"}:
        schema.update(type="object", required=["path", "sha256", "symbol"], format="source-callable")
    elif text in {"None", "NoneType"}: schema["type"]="null"
    elif text in {"bool", "int", "float", "str", "Path"}:
        schema["type"] = {"bool":"boolean", "int":"integer", "float":"number", "str":"string", "Path":"string"}[text]
        if text == "Path": schema["format"] = "path"
    elif any(x in text for x in ("Sequence[", "Iterable[", "list[", "tuple[", "set[")):
        schema.update(type="array", items={})
    elif any(x in text for x in ("dict[", "Mapping[")):
        schema["type"] = "object"
    elif text not in {"Any", "object"}:
        schema.update(type="object", description="Source-declared structured Python argument; fields are retained by the callable's definition.")
    return schema


def argument_schema(node, definitions=None):
    args = node.args
    props, required, positional = {}, [], []
    regular = [*args.posonlyargs, *args.args]
    defaults = [None] * (len(regular)-len(args.defaults)) + list(args.defaults)
    for arg, default in [*zip(regular, defaults), *zip(args.kwonlyargs, args.kw_defaults)]:
        if arg.arg in {"self", "cls"}: continue
        item = annotation_schema(ast.unparse(arg.annotation) if arg.annotation else "Any",definitions)
        if default is None:
            required.append(arg.arg)
        else:
            item["default_expression"] = ast.unparse(default)
            try:
                value = ast.literal_eval(default)
                json.dumps(value)
                item["default"] = value
            except (ValueError, TypeError): pass
        props[arg.arg] = item
        if arg in args.posonlyargs: positional.append(arg.arg)
    return {"type":"object", "properties":props, "required":required, "additionalProperties":False}, positional


def live_type_schema(annotation, depth=0):
    """Expose actual dataclass fields in the already-loaded operator type graph."""
    if depth > 7: return {"python_annotation":str(annotation),"description":"recursive source type"}
    origin, args = typing.get_origin(annotation), typing.get_args(annotation)
    if dataclasses.is_dataclass(annotation):
        hints=typing.get_type_hints(annotation)
        props={}; required=[]
        for field in dataclasses.fields(annotation):
            if not field.init: continue
            rule=live_type_schema(hints.get(field.name,typing.Any),depth+1)
            if field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING: required.append(field.name)
            elif field.default is not dataclasses.MISSING:
                try: json.dumps(field.default); rule["default"]=field.default
                except TypeError: pass
            props[field.name]=rule
        return {"type":"object","properties":props,"required":required,"additionalProperties":False,"python_annotation":annotation.__name__}
    if origin in (typing.Union,types.UnionType): return {"anyOf":[live_type_schema(a,depth+1) for a in args]}
    if origin in (list,tuple,set,frozenset,collections.abc.Sequence,collections.abc.Iterable):
        return {"type":"array","items":live_type_schema(args[0],depth+1) if args else {}}
    if origin in (dict,collections.abc.Mapping):
        return {"type":"object","additionalProperties":live_type_schema(args[-1],depth+1) if args else {}}
    if origin is collections.abc.Callable: return annotation_schema("Callable")
    if origin is typing.Literal: return {"enum":list(args)}
    return annotation_schema(getattr(annotation,"__name__",str(annotation)))


def source_links(path, root, forward_only=False):
    """Resolve only literal declared path expressions; never execute a wrapper."""
    tree=ast.parse(path.read_text(encoding="utf-8-sig")); values={"__file__":path}
    def evaluate(node):
        if isinstance(node,ast.Constant): return node.value
        if isinstance(node,(ast.Tuple,ast.List)): return tuple(evaluate(child) for child in node.elts)
        if isinstance(node,ast.Name): return values[node.id]
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Div): return Path(evaluate(node.left))/evaluate(node.right)
        if isinstance(node,ast.Attribute):
            parent=evaluate(node.value)
            if isinstance(parent,Path) and node.attr in {"parent","parents"}: return getattr(parent,node.attr)
        if isinstance(node,ast.Subscript): return evaluate(node.value)[evaluate(node.slice)]
        if isinstance(node,ast.Call):
            if isinstance(node.func,ast.Name) and node.func.id == "Path": return Path(evaluate(node.args[0]))
            if isinstance(node.func,ast.Attribute):
                parent=evaluate(node.func.value)
                if isinstance(parent,Path) and node.func.attr in {"resolve","with_name","joinpath"}:
                    return getattr(parent,node.func.attr)(*[evaluate(n) for n in node.args])
        raise ValueError("not a literal source path")
    for node in tree.body:
        if isinstance(node,ast.Assign):
            try:
                value=evaluate(node.value)
                for name in node.targets:
                    if isinstance(name,ast.Name): values[name.id]=value
            except (ValueError,KeyError,TypeError,IndexError): pass
    links=set()
    output_names = values.get("PIE_OUTPUT_PATHS", ())
    if not isinstance(output_names, tuple) or any(not isinstance(name, str) for name in output_names):
        raise ValueError("PIE_OUTPUT_PATHS must declare a literal tuple/list of output variable names")
    if not forward_only:
        for name, value in values.items():
            if name in output_names: continue
            if isinstance(value,Path) and value.is_file() and value.is_relative_to(root) and value.suffix in {".py",".json"} and value != path:
                links.add(value.resolve())
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr == "spec_from_file_location" and len(node.args)>1:
            try:
                target=Path(evaluate(node.args[1])).resolve()
                if target.is_file() and target.is_relative_to(root): links.add(target)
            except (ValueError,KeyError,TypeError,IndexError): pass
    return tree, sorted(links)


def cli_owner_tree(path, root, seen=None):
    seen=set() if seen is None else seen
    if path in seen: return None
    seen.add(path)
    tree, forwarded=source_links(path,root,forward_only=True)
    if any(isinstance(n,ast.FunctionDef) and n.name == "main" for n in tree.body): return tree
    if len(forwarded) == 1: return cli_owner_tree(forwarded[0],root,seen)
    return None


def source_closure(path, root, seen=None):
    seen=set() if seen is None else seen
    if path in seen: return seen
    seen.add(path)
    if path.suffix != ".py": return seen
    _,links=source_links(path,root)
    for child in links: source_closure(child,root,seen)
    return seen


def invocation(identity, description, target, arguments, ancestry):
    goal = expression("invocation_returned")
    fields = {"arguments": dict(arguments, source_bound=True)}
    if target['kind'] != 'operator':
        fields['bindings'] = {'type':'object','optional':target['kind'] != 'script',
            'form_ref':'registry:rebinding_schema',
            'description':'Source-bound data bindings. Complete schema and source ports are exposed by pie_tools describe.'}
        target['binding_sources'] = [row for row in ancestry if row['path'].endswith('.py')]
    return {"identity":identity, "aliases":[], "ancestry":ancestry,
        "certificate_scope":"SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL",
        "host_scope_transport":"same declared callable, inputs and ancestry; host scope only",
        "intake":{"schema":"pie-obligation-intake-schema-v0.1", "identity":"pie.intake."+identity,
            "description":description, "domain":"declared_tool_invocation", "gauge":"exact_source_binding",
            "invariant":"callable identity, input signature, actual output and recoverable ancestry",
            "fields":fields, "variables":{"inputs":"Int", "invocation_returned":"Bool"},
            "formal":[{"op":"eq", "args":[{"var":"inputs"},1]}], "goal":goal},
        "components":[{"identity":identity+".call", "description":description,
            "implementation":ADAPTER, "symbol":"invoke_declared", "input_port":"DeclaredArguments", "output_port":"ToolReturn",
            "precondition":{"op":"ge", "args":[{"var":"inputs"},1]}, "transition":goal,"consequence":goal,
            "target":target}], "interfaces":[],
        "readout":{"invocation_returned":{"pointer":"/actual_results/0/invocation_returned"}}}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module; spec.loader.exec_module(module)
    return module


def surface_spec(tree):
    """Read literal emit_surface declarations without executing their print code."""
    def literal(value):
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "abs_path":
            return ast.literal_eval(value.args[0])
        if isinstance(value, ast.Dict): return {literal(k):literal(v) for k,v in zip(value.keys,value.values)}
        if isinstance(value, (ast.List, ast.Tuple)): return [literal(x) for x in value.elts]
        return ast.literal_eval(value)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "emit_surface":
            return literal(node.args[0])
    return None


def pile_specification_form(factory):
    """Nested value grammar of the existing factory, not a new pile semantics."""
    module=load(factory,"pie_catalogue_pile_grammar")
    strings={"type":"array","items":{"type":"string"}}
    resident_fields=["id","relation","scope","independence_family","aptitudo","valentia","obligations","source_ids"]
    constituent_fields=sorted(module.REQUIRED_CONSTITUENT_FIELDS)
    resident={"type":"object","required":resident_fields,"properties":{k:{} for k in resident_fields}}
    resident["properties"].update(id={"type":"string"},source_ids=strings,obligations=strings)
    edge={"type":"object","required":["id","members","joint_obligations"],"properties":{
        "id":{"type":"string"},"members":dict(strings,min_items=2),"joint_obligations":dict(strings,min_items=1)}}
    constituent={"type":"object","required":constituent_fields,"properties":{k:{} for k in constituent_fields}}
    constituent["properties"].update(id={"type":"string"},maps_to_residents=dict(strings,min_items=1),
        maps_to_hyperedges=strings,intake_status={"enum":["RECORDED_NOT_COMPILED_DIRECTLY"]})
    candidate={"type":"object","required":["id","constraint_results"],"properties":{
        "id":{"type":"string"},"constraint_results":{"type":"object","additionalProperties":{"anyOf":[
            {"type":"boolean"},{"type":"object","properties":{"structural_pass":{"type":"boolean"},
                "physical_witness":{"type":"boolean"},"status":{"type":"string"},"residue":{"type":"array"}}}]}}}}
    properties={"pile_id":{"type":"string"},"unknown":{},"historical_parent_epoch":{},
        "primitive_family_request":{"type":"object","required":["scope","output_directory"],
            "properties":{"scope":{"type":"string"},"output_directory":{"type":"string"},
                "variation_categories":{"type":"array","min_items":1,"items":{"type":"string"}}},
            "additionalProperties":False,
            "description":"Explicit structural-grounding route: use the current primitive operator's generator/evaluator, retain all constituent definitions, and save checked construction in a receiver-field directory. Variation names are validated against the actual generator. Does not fabricate history or derive new domain laws."},
        "structural_family_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
            "required":["path","sha256","scope"],"properties":{key:{"type":"string"} for key in ("path","sha256","scope")},
            "description":"Optional checked family construction; structural context, never historical ancestry. Explicit null historical_parent_epoch is lawful only with this checked source."},
        "construction_triad":{"type":"object","required":sorted(module.REQUIRED_TRIAD),
            "properties":{key:{} for key in module.REQUIRED_TRIAD},"additionalProperties":False},
        "residents":{"type":"array","min_items":1,"items":resident},
        "hyperedges":{"type":"array","min_items":1,"items":edge},
        "constituents":{"type":"array","min_items":1,"items":constituent},
        "candidates":{"type":"array","items":candidate},
        "execution_order":{"type":"array","default":module.REQUIRED_STAGES},
        "candidate_contract":{"type":"object","properties":{"required_parts":dict(strings,default=sorted(module.REQUIRED_CANDIDATE_PARTS))}}}
    return {"type":"object","required":["pile_id","unknown","historical_parent_epoch","construction_triad","residents","hyperedges","constituents"],
        "properties":properties,"description":"Factory grammar; source contribution, PIE inference and user connection stay separate. Domain witnesses are not supplied by construction."}


def discover_sources(root):
    root=Path(root).resolve()
    # These are explicit execution roots, not name-based semantic families.
    registry = root / "tools/TOOL_REGISTRY_v0_13.json"
    source_files = {p for directory in (root/"tools", root/"PIE_v2.0/tools", root/"PIE_v2.0/Fin/tools")
                    for p in directory.glob("*.py")}
    data = json.loads(registry.read_text(encoding="utf-8"))
    source_files.update((registry.parent / member.replace("\\", "/")).resolve()
        for family in data["families"] for member in family["members"] if member.endswith(".py"))
    pending=list(source_files)
    while pending:
        path=pending.pop()
        if not path.is_file() or not path.is_relative_to(root): continue
        try:
            tree, links=source_links(path,root)
            surface=surface_spec(tree)
            if surface:
                links += [root/s for s in surface.get("authoritative_scripts",[]) if s.endswith(".py") and not s.startswith("operators/")]
            for link in links:
                if link.suffix == ".py" and link not in source_files: source_files.add(link); pending.append(link)
        except (SyntaxError,UnicodeError): continue
    source_files = sorted(p for p in source_files if p.is_file() and p.is_relative_to(root) and "operators" not in p.parts)
    return source_files


def compile_catalogue(root, proxy):
    root, proxy = Path(root).resolve(), Path(proxy).resolve()
    rows, coverage, surfaces, script_operations = [], [], [], {}
    rebinding_contracts = {}
    registry=root/"tools/TOOL_REGISTRY_v0_13.json"
    source_files=discover_sources(root)
    for path in source_files:
        relative = path.relative_to(root).as_posix()
        try: tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        except (SyntaxError, UnicodeError) as error:
            coverage.append({"source":relative,"status":"SOURCE_SYNTAX_GAP", "reason":str(error)}); continue
        closure=sorted(source_closure(path,root)); ancestry=[ref(p,root) for p in closure]+[ref(registry,root)]
        contract = describe_script(path, root)
        rebinding_contracts[relative] = contract
        rebind_id = relative.removesuffix('.py').replace('/', '.') + '::REBIND'
        rebind_arguments = {'type':'object','additionalProperties':False,
            'properties':{'entrypoint':{'type':'string','enum':contract['entrypoints'],'default':'__main__'},
                'argv':{'type':'array','items':{'type':'string'}},
                'parameters':{'type':'object'},'positional':{'type':'array'}}}
        rebind_row = invocation(rebind_id,
            'Rebind this script through its declared data ports and execute its original body or public entrypoint: '+relative,
            {'kind':'script','source':ref(path,root),'symbol':'__main__','positional_only':[]}, rebind_arguments, ancestry)
        rows.append(rebind_row)
        surface = surface_spec(tree)
        if surface:
            script_operations[relative] = []
            surfaces.append((path,surface)); coverage.append({"source":relative,"status":"DECLARED_SURFACE", "tool":surface["tool"]}); continue
        admitted = [rebind_id]
        definitions={node.name:node for p in closure if p.suffix == ".py" for node in ast.parse(p.read_text(encoding="utf-8-sig")).body if isinstance(node,ast.ClassDef)}
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or node.name.startswith("_") or node.name in {"main", "parse_args"}: continue
            if isinstance(node, ast.AsyncFunctionDef) or node.args.vararg or node.args.kwarg:
                coverage.append({"source":relative,"symbol":node.name,"status":"DYNAMIC_SIGNATURE_GAP"}); continue
            args, positional = argument_schema(node,definitions)
            identity = relative.removesuffix(".py").replace("/", ".")+"::"+node.name
            target = {"kind":"function", "source":ref(path,root), "symbol":node.name, "positional_only":positional,
                      "return_annotation":ast.unparse(node.returns) if node.returns else "Any"}
            description = ast.get_docstring(node) or f"Invoke {relative}:{node.name} with its declared signature; return its actual result."
            row = invocation(identity,description,target,args,ancestry)
            row["aliases"] = [identity]
            rows.append(row); admitted.append(identity)
        is_main=any(isinstance(node,ast.FunctionDef) and node.name == "main" for node in tree.body)
        forwarded_main=any(isinstance(node,ast.If) and "__main__" in ast.unparse(node.test) and
            any(isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr == "main" for call in ast.walk(node)) for node in tree.body)
        if is_main or forwarded_main:
            options=[]
            owner=cli_owner_tree(path,root) or tree
            for node in ast.walk(owner):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr == "add_argument":
                    options.append({"names":[ast.unparse(a) for a in node.args],
                                    "settings":{item.arg:ast.unparse(item.value) for item in node.keywords}})
            identity=relative.removesuffix(".py").replace("/", ".")+"::CLI"
            arguments={"type":"object","properties":{"argv":{"type":"array","items":{"type":"string"},
                "description":"Exact command arguments. Empty argv executes this script's ORIGINAL defaults, not the current question.",
                "source_argument_declarations":options}},"required":["argv"],"additionalProperties":False}
            target={"kind":"cli","source":ref(path,root),"symbol":"main","positional_only":[]}
            if not options and not any(isinstance(n,ast.Attribute) and n.attr == "argv" for n in ast.walk(owner)):
                arguments["properties"]["argv"]["enum"]=[[]]
                arguments["properties"]["run_original_workflow"]={"type":"boolean","enum":[True],
                    "description":"This main has no input parser. Explicitly request its original, source-bound workflow rather than applying arbitrary flags or a new question."}
                arguments['properties']['run_original_workflow']['description'] = 'Select original defaults explicitly, or supply source-bound bindings to reuse this same script body with new inputs.'
                target['requires_explicit_defaults']=True
            row=invocation(identity,"Execute the source-declared CLI and retain its actual exit/output: "+relative,
                           target,arguments,ancestry)
            row["aliases"]=[identity,path.stem] if path.stem not in {"run_pie_development_assistant_v0_1"} else [identity]
            rows.append(row); admitted.insert(0,identity)
        script_operations[relative] = admitted
        coverage.append({"source":relative,"status":"CALLABLE_FORMS" if admitted else "NO_PUBLIC_VALUE_ENTRYPOINT",
                         "operation_count":len(admitted)})
    # Inherited current operator methods retain their actual defining source.
    from .modular_operations import current_operator, operator_sources
    operator = current_operator()
    method_rows = []
    methods_by_source = {}
    ownership = operator.operator_ownership_map()
    for name in dir(operator):
        if name.startswith("_") or name == "operator_ownership_map": continue
        function = getattr(operator,name)
        if not callable(function): continue
        path = Path(inspect.getsourcefile(function)).resolve()
        if not path.is_relative_to(root): continue
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        node = next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name == name)
        if node.args.vararg or node.args.kwarg: continue
        arguments, positional = argument_schema(node)
        try:
            for parameter,hint in typing.get_type_hints(function).items():
                if parameter in arguments["properties"]:
                    prior=arguments["properties"][parameter]
                    arguments["properties"][parameter]={**prior,**live_type_schema(hint)}
        except (NameError,TypeError): pass
        identity = "operator::"+name
        description = inspect.getdoc(function) or str(ownership.get(name) or f"Current inherited PIE operator method {name}.")
        target = {"kind":"operator", "source":ref(path,root), "symbol":name, "positional_only":positional,
                  "return_annotation":ast.unparse(node.returns) if node.returns else "Any"}
        ancestry = [dict(x,path=Path(x["path"]).relative_to(root).as_posix()) for x in operator_sources()]
        row = invocation(identity,description,target,arguments,ancestry)
        row["aliases"] = [identity,name]
        rows.append(row); method_rows.append(identity)
        methods_by_source.setdefault(path.relative_to(root).as_posix(),[]).append(identity)
    for path, surface in surfaces:
        options = []
        for script in surface.get("authoritative_scripts",[]):
            if script.startswith("operators/"): options.extend(methods_by_source.get(script,[]))
            else: options.extend(script_operations.get(script,[]))
        # Abstract_Y already has its proper composition; do not replace it by a catalogue.
        if surface["tool"] == "Abstract_Y": continue
        if options:
            rows.append({"identity":surface["tool"],"aliases":[surface["tool"]],"kind":"selector",
                "ancestry":[ref(path,root)], "realizations":list(dict.fromkeys(options)),
                "intake":{"identity":"pie.intake.surface."+surface["tool"], "description":surface["direct_read"],
                          "domain":"declared_tool_realizations", "fields":{"realization":{"type":"string","enum":list(dict.fromkeys(options))},"arguments":{"type":"object"}}}})
        else:
            coverage.append({"source":path.relative_to(root).as_posix(),"tool":surface["tool"],"status":"NO_BOUND_REALIZATION"})
            rows.append({"identity":surface["tool"],"aliases":[surface["tool"]],"kind":"gap",
                "ancestry":[ref(path,root)],"gap":"Declaration has no authoritative executable realization.",
                "intake":{"identity":"pie.intake.surface."+surface["tool"],"description":surface["direct_read"],
                    "domain":"declared_capability_gap","fields":{},"source_declaration":surface}})
    # Native lifecycle gateways preserve their exact MCP schema and authority.
    native = load(proxy,"pie_catalogue_proxy_source").TOOLS
    aliases = {"pie_engine_start":["ENGINE","start ENGINE"],"pie_engine_step":["ENGINE step"],
               "pie_plan_update":["planning","update path"],"pie_begin_update":["begin update"],
               "pie_return_result":["return result"],"pie_brain_sync":["BRAIN sync"],"pie_translate_packet":["universal translation"]}
    for tool in native:
        if tool["name"] in {"pie_prepare_request","pie_route_task","pie_execute_contract","pie_derive_gap","pie_hook_dispatch"}: continue
        fields = {name:dict(rule,optional=name not in tool["inputSchema"].get("required",[]))
                  for name,rule in tool["inputSchema"].get("properties",{}).items()}
        rows.append({"identity":tool["name"],"aliases":[tool["name"],*aliases.get(tool["name"],[])],"kind":"gateway",
            "ancestry":[ref(proxy,root)], "gateway":{"tool":tool["name"],"input_schema":tool["inputSchema"]},
            "intake":{"identity":"pie.intake.gateway."+tool["name"],"description":tool["description"],
                      "domain":"native_lifecycle_gateway","fields":fields}})
    # A pile constructor is a real filled-form -> factory compile, not a hook seat.
    factory=root/"PIE_v2.0/tools/run_constraint_pile_factory_v0_1.py"
    grammar=root/"PIE_v2.0/architecture/RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md"
    pile_goal=expression("pile_constructed")
    rows.append({"identity":"ConstructPile","aliases":["pile building","pile creation","build a pile","ConstructPile"],
        "ancestry":[ref(factory,root),ref(grammar,root),ref(root/"PIE_v2.0/Fin/pie_runtime/primitive_family_construction.py",root)]+operator_sources(),
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.construct_pile",
            "description":"Construct a source-bound constraint pile using the existing Ratio Construendi factory. Preserve candidates, OR and open realization.",
            "domain":"constraint_pile_construction","gauge":"exact_source_binding","invariant":"typed constituents, source/inference distinction and ancestry",
            "fields":{"specification":pile_specification_form(factory),
                "sources":{"type":"array","min_items":1,"source_bound":True,"items":{"type":"object","required":["source_id","path","sha256"],
                    "properties":{key:{"type":"string"} for key in ("source_id","path","sha256")}}}},
            "variables":{"inputs":"Int","pile_constructed":"Bool"},"formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":pile_goal},
        "components":[{"identity":"ConstructPile.factory","description":"Admit source constituents, validate the pile grammar, intersect the recorded candidate fiber and retain residue.",
            "implementation":ADAPTER,"symbol":"construct_pile","input_port":"PileConstituents","output_port":"ConstructedPile",
            "precondition":{"op":"ge","args":[{"var":"inputs"},1]},"transition":pile_goal,"consequence":pile_goal}],"interfaces":[],
        "readout":{"pile_constructed":{"pointer":"/actual_results/0/pile_constructed"}}})
    # The authoritative pile owns the trial field.  The plugin enters through
    # universal translation as a source-bound contestant; it never authors its
    # own coordinates or verdict.
    translator=root/"PIE_v2.0/tools/run_pie_universal_translation_v0_1.py"
    colosseum_pile=root/"PIE_v2.0/piles/pie_plugin_colosseum_trial_v0_1/PILE_SPEC_v0_1.json"
    colosseum_note=root/"PIE_v2.0/piles/pie_plugin_colosseum_trial_v0_1/COLOSSEUM_PLUGIN_TRIAL_NOTE_v0_1.md"
    compare_pile=root/"PIE_v2.0/piles/compare_verify/PILE_SPEC_v0_3.json"
    eleven_chart=root/"PIE_v2.0/piles/compare_verify/ELEVEN_PRESSURE_CHART_v0_1.json"
    adjacent_chart=root/"PIE_v2.0/piles/compare_verify/ADJACENT_SPEC_PRESSURES_v0_1.json"
    cold_witness=root/"PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/tests/test_modular_cold_v0_1.py"
    snapshot_goal={"op":"ge","args":[{"var":"inputs"},1]}
    admitted_goal=expression("admitted")
    trial_goal=expression("trial_complete")
    source_binding={"type":"object","required":["source_id","path","sha256"],
        "properties":{key:{"type":"string"} for key in ("source_id","path","sha256")}}
    rows.append({"identity":"ColosseumTrial",
        "aliases":["ColosseumTrial","plugin pre-commissioning","run the Colosseum"],
        "applicability":{"schema":"pie-operation-applicability-v0.1",
            "required_groups":[["plugin"],["certify","certification","verify","verification"],
                               ["compare","compares","compared","comparing","comparison","trial","colosseum"]],
            "excluded_phrases":["do not certify","do not verify"],
            "authority":"SOURCE_DECLARED_DEMAND_SIGNATURE_NOT_MODEL_INFERENCE"},
        "ancestry":[ref(translator,root),ref(colosseum_pile,root),ref(colosseum_note,root),
                    ref(compare_pile,root),ref(eleven_chart,root),ref(adjacent_chart,root),ref(cold_witness,root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.colosseum_trial",
            "description":"Translate and admit a source-bound contestant into an authoritative pile, then run Separation, Normalization, Exact-state construction, Law trial and Recoverability exit.",
            "domain":"structural_precommissioning","gauge":"authoritative_pile_with_source_bound_contestant",
            "invariant":"the pile owns coordinates and law; the contestant supplies state but no verdict",
            "fields":{
                "authority":{"type":"object","source_bound":True,"optional":True,"default":{},
                    "properties":{"specification":{"type":"object"},
                        "specification_sources":{"type":"array","min_items":1,"items":source_binding},
                        "theory_zoo_bindings":{"type":"array","items":{"type":"object"}},
                        "executable_laws":{"type":"array","items":{"type":"object"}}}},
                "contestant":{"type":"object","source_bound":True,"optional":True,"default":{},
                    "properties":{"identity":{"type":"string"},
                        "source_bindings":{"type":"array","min_items":1,"items":source_binding},
                        "translation":{"type":"object"},"faces":{"type":"array","items":{"type":"object"}}}}},
            "variables":{"inputs":"Int","admitted":"Bool","trial_complete":"Bool","recoverability":"String"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":trial_goal},
        "components":[
            {"identity":"ColosseumTrial.plugin_self_snapshot",
             "description":"Preserve caller-bound inputs or construct the installed plugin as a source-bound contestant against the compare_verify authority and measured cold-client witness.",
             "implementation":ADAPTER,"symbol":"colosseum_plugin_self_snapshot",
             "input_port":"ColosseumIntake","output_port":"ColosseumIntake",
             "precondition":snapshot_goal,"transition":snapshot_goal,"consequence":snapshot_goal},
            {"identity":"ColosseumTrial.translate_admit",
             "description":"Run the existing universal translator and admit only source-current faces through authority-owned theory-zoo bindings.",
             "implementation":ADAPTER,"symbol":"colosseum_translate_admit",
             "input_port":"ColosseumIntake","output_port":"AdmittedContestant",
             "precondition":{"op":"ge","args":[{"var":"inputs"},1]},
             "transition":admitted_goal,"consequence":admitted_goal},
            {"identity":"ColosseumTrial.trial",
             "description":"Execute the five ordered structural gates and return survivors, quarantine, killed alternatives, debt and recoverability residue.",
             "implementation":ADAPTER,"symbol":"colosseum_trial",
             "input_port":"AdmittedContestant","output_port":"ColosseumResult",
             "precondition":admitted_goal,"transition":trial_goal,"consequence":trial_goal}],
        "interfaces":[{"output_port":"ColosseumIntake","input_port":"ColosseumIntake",
            "relation":True,"preserves":"caller-bound input or source-bound plugin self-snapshot",
            "runtime_binding":{"pointer":"","target":"input"}},
            {"output_port":"AdmittedContestant","input_port":"AdmittedContestant",
            "relation":True,"preserves":"authoritative specification plus source-bound contestant",
            "runtime_binding":{"pointer":"","target":"input"}}],
        # Only scalar readouts enter the forcing proof.  The complete survivor
        # registry, quarantine, killed alternatives, debts, and residue remain
        # available as the returned ColosseumResult object.
        "readout":{"trial_complete":{"pointer":"/actual_results/2/trial_complete"},
            "recoverability":{"pointer":"/actual_results/2/recoverability/verdict"}}})
    # A callable path carries settings and actual packets through the existing
    # executors. It does not turn open update demands into permission to patch.
    verification = root/"PIE_v2.0/Fin/pie_runtime/verification_path.py"
    parameters = root/"PIE_v2.0/piles/compare_verify/MATCHED_HESSIAN_PARAMETERS_v0_1.json"
    verify_row = copy.deepcopy(rows[-1])
    verify_row.update(identity="Verify", aliases=["Verify", "Verify_2", "verify build", "run verification"])
    verify_row.pop("applicability", None)
    verify_row["ancestry"] += [ref(path,root) for path in (verification, parameters,
        root/"PIE_v2.0/Fin/pie_runtime/forcing_map.py",
        root/"PIE_v2.0/Fin/pie_runtime/runtime_contracts.py",
        root/"PIE_v2.0/piles/verification_path_v0_1/VERIFICATION_PATH_SPEC_v0_1.md",
        root/"PIE_v2.0/architecture/CERTIFICATION_DEPENDENCY_CLOSURE_v0_1.md")]
    intake = verify_row["intake"]
    intake.update(identity="pie.intake.verify", domain="verification_path",
                  description="Run source-bound admission, Colosseum comparison, matched Hessians and scoped executable-predicate certification. Return semantic update demands; never patch automatically. Supply parent_verification for Verify_2.")
    intake["fields"].update({
        "parameters_source":{"type":"object","source_bound":True,"default":ref(parameters,root),"optional":True,
            "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"}},
            "description":"Declared action parameters. Default is the plugin example; custom authority requires its matching sectors/action."},
        "parameters_pointer":{"type":"string","optional":True,"default":""},
        "claim_scope":{"type":"array","optional":True,"default":[],"items":{"type":"string"}},
        "claim_target":{"type":"object","optional":True,"default":{"kind":"executing_runtime"},
            "description":"Name the actual certification object/floor. A default self-trial is executing-runtime evidence, not an installed-host certificate. installed_plugin binds that process's current BUNDLE_MANIFEST.json and requires deploy/reload evidence.",
            "properties":{"kind":{"type":"string","enum":["artifact","executing_runtime","installed_plugin"]},
                "source":{"type":"object","required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"}}}}},
        "certification_dependencies":{"type":"object","optional":True,"default":{},
            "description":"Source-bound {pile,plan,build:{source:{path,sha256},pointer?},updates:[same binding]}. Pile/plan/build must select recognised typed records. Installed updates select pie-installed-update-receipt-v0.1 with target source and post_reload_verification selecting an actual VerificationResult for this loaded process. Missing dependencies are located open seats; checks still run. Reuse lawful records; no fixed ritual, automatic mutation or exhausted-prose certification.",
            "properties":{"pile":{"type":"object"},"plan":{"type":"object"},"build":{"type":"object"},
                "updates":{"type":"array","items":{"type":"object"}}}},
        "parent_transport":{"type":"object","optional":True,"default":{},"source_bound":True,
            "source_closure":"BOUND_OBJECT_ONLY","properties":{
            "source":{"type":"object","required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"}}},
            "pointer":{"type":"string"},"parent_authority":{"type":"object"}},
            "description":"Explicit current exact-content authority/action relocation for this parent and successor only. Historical parents without an authority object require parent_authority source and pointer matching their authority_digest."},
        "parent_verification":{"type":"object","optional":True,"default":{},"source_bound":True,
            "source_closure":"BOUND_OBJECT_ONLY","properties":{
            "source":{"type":"object","required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"}}},
            "pointer":{"type":"string"}},"description":"Actual prior VerificationResult: source bytes/hash and JSON pointer; not a copied vector."}})
    verification_goal=expression("verification_complete")
    intake["variables"]={"inputs":"Int","bound":"Bool","admitted":"Bool","trial_complete":"Bool","verification_complete":"Bool"}
    intake["goal"]=verification_goal
    specifications=[("bind","verification_bind","VerificationRequest","VerificationIntake",snapshot_goal,expression("bound")),
        ("admit","verification_admit","VerificationIntake","VerificationAdmitted",expression("bound"),admitted_goal),
        ("trial","verification_trial","VerificationAdmitted","VerificationTrial",admitted_goal,trial_goal),
        ("compare","verification_compare","VerificationTrial","VerificationResult",trial_goal,verification_goal)]
    verify_row["components"]=[{"identity":"Verify."+name,"description":"Verification path: "+name,
        "implementation":"PIE_v2.0/Fin/pie_runtime/verification_path.py","symbol":symbol,
        "input_port":ip,"output_port":op,"precondition":pre,"transition":post,"consequence":post}
        for name,symbol,ip,op,pre,post in specifications]
    verify_row["interfaces"]=[{"output_port":specifications[i][3],"input_port":specifications[i+1][2],
        "relation":True,"preserves":"actual typed packet, authority and verification settings",
        "runtime_binding":{"pointer":"","target":"input"}} for i in range(3)]
    verify_row["readout"]={"verification_complete":{"pointer":"/actual_results/3/verification_complete"}}
    rows.append(verify_row)
    library_path = root/"PIE_v2.0/Fin/spec/recovery_library_v0_1.json"
    library_module = root/"PIE_v2.0/Fin/pie_runtime/recovery_library.py"
    library = json.loads(library_path.read_text(encoding="utf-8"))
    knowledge_goal=expression("knowledge_recovered")
    rows.append({"identity":"RecoverLibrary","aliases":["RecoverLibrary","RecoverKnowledge","recover library"],
        "ancestry":[ref(library_path,root),ref(library_module,root),*library["parents"]],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.recovery_library",
            "description":"Recover reusable path knowledge and derived adaptation constraints alongside the lemma cache. This does not admit or execute the referenced capability.",
            "domain":"recovery_derivation_knowledge","gauge":"source_bound_recovery_records",
            "invariant":"historical derivation, declaration reference, current applicability and actual execution retain distinct roles",
            "fields":{"entry_ids":{"type":"array","optional":True,"default":[],"items":{"type":"string"}},
                "kind":{"type":"string","enum":["all","path","adapter_contract"],"optional":True,"default":"all"},
                "details":{"type":"boolean","optional":True,"default":False}},
            "variables":{"inputs":"Int","knowledge_recovered":"Bool"},"formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":knowledge_goal},
        "components":[{"identity":"RecoverLibrary.lookup","description":"Check library source records and hex/decoded recovery certificates; return typed knowledge and current declaration references, not execution authority.",
            "implementation":"PIE_v2.0/Fin/pie_runtime/recovery_library.py","symbol":"recover_library",
            "input_port":"RecoveryKnowledgeRequest","output_port":"RecoveryKnowledge",
            "precondition":snapshot_goal,"transition":knowledge_goal,"consequence":knowledge_goal}],
        "interfaces":[],"readout":{"knowledge_recovered":{"pointer":"/actual_results/0/recovered"}}})
    workflow_module = root/"PIE_v2.0/Fin/pie_runtime/workflow_runtime.py"
    evidence_goal = expression("evidence_checked")
    rows.append({"identity":"CheckEvidenceManifest", "aliases":["CheckEvidenceManifest","AcknowledgeEvidence"],
        "ancestry":[ref(workflow_module,root),ref(root/"PIE_v2.0/Fin/pie_runtime/runtime_contracts.py",root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.evidence_manifest",
            "description":"Check one bound pie-lane-exchange-v0.1 manifest through a real read-only executor. Immutable artifacts/parent seals and current dependency review remain separate. Return this new operation's actual witness in its own cell; do not fabricate a past handle, claim completion or executable ancestry for evidence documents.",
            "domain":"sealed_evidence_readout","gauge":"manifest_bytes_and_declared_binding_roles",
            "invariant":"checker completion, evidence integrity, live applicability, semantic truth and worker claim completion remain distinct",
            "fields":{"manifest_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}}},
            "variables":{"inputs":"Int","evidence_checked":"Bool"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":evidence_goal},
        "components":[{"identity":"CheckEvidenceManifest.check","description":"Actually check immutable receipt bytes and live-reference drift, retaining failed checks as typed readouts rather than certifying the evidence claims.",
            "implementation":"PIE_v2.0/Fin/pie_runtime/workflow_runtime.py","symbol":"check_evidence_manifest",
            "input_port":"EvidenceManifestRequest","output_port":"EvidenceManifestReadout",
            "precondition":snapshot_goal,"transition":evidence_goal,"consequence":evidence_goal}],
        "interfaces":[],"readout":{"evidence_checked":{"pointer":"/actual_results/0/evidence_checked"}}})
    lineage_goal = expression("lineage_recovered")
    rows.append({"identity":"RecoverWorkflowLineage", "aliases":["RecoverWorkflowLineage","recover workflow lineage"],
        "ancestry":[ref(workflow_module,root),ref(root/"PIE_v2.0/Fin/pie_runtime/runtime_contracts.py",root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.workflow_lineage",
            "description":"Recover recorded pile hyperedges and selected source-declared component contracts. Feed the actual output source/pointer as context.lineage_source to pie_plan_update; plan SAT does not certify source semantics.",
            "domain":"research_workflow_lineage", "gauge":"source_bound_recorded_relations",
            "invariant":"recorded relation, semantic entailment, current applicability and actual execution remain distinct",
            "fields":{"pile_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}},
                "operation_ids":{"type":"array","items":{"type":"string"},"min_items":1}},
            "variables":{"inputs":"Int","lineage_recovered":"Bool"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":lineage_goal},
        "components":[{"identity":"RecoverWorkflowLineage.recover","description":"Bind actual recorded relations and selected declaration ports, preserving source pointers and authority scope.",
            "implementation":"PIE_v2.0/Fin/pie_runtime/workflow_runtime.py","symbol":"recover_workflow_lineage",
            "input_port":"WorkflowLineageRequest","output_port":"WorkflowLineage",
            "precondition":snapshot_goal,"transition":lineage_goal,"consequence":lineage_goal}],
        "interfaces":[],"readout":{"lineage_recovered":{"pointer":"/actual_results/0/lineage_recovered"}}})
    plan_draft_goal = expression("plan_drafted")
    planning_inputs_goal = expression("planning_inputs_recovered")
    planning_module = root/"PIE_v2.0/Fin/pie_runtime/assisted_planning.py"
    rows.append({"identity":"AuthorPlan", "aliases":["AuthorPlan","author source-backed plan"],
        "ancestry":[ref(planning_module,root),ref(workflow_module,root),
                    ref(root/"PIE_v2.0/Fin/pie_runtime/forcing_map.py",root),
                    ref(root/"PIE_v2.0/architecture/ASSISTED_PLAN_AUTHORING_v0_1.md",root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.assisted_plan",
            "description":"Recover the bound demand pile and actual declaration interfaces, then derive a human-reviewable candidate plan. An optional pile.planning_comparison {path,sha256,pointer?} binds a pie-plan-comparison-face-v0.1 (request, resident_ids/hyperedge_ids, candidate_bindings[{operation_id,source}]); its already encoded request and matching source-bound runtime contracts enter the existing forcing checker. Missing faces remain typed obligations; no predicates are inferred from prose. Comparison never authorizes execution. Save with the immutable document helper.",
            "domain":"assisted_source_plan_authoring","gauge":"recorded_pile_and_declared_composition",
            "invariant":"human intent, interpreted coverage, declaration recovery, applicability, execution and acceptance remain distinct",
            "fields":{
                "pile_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                    "description":"For AuthorPlan use a POSIX path relative to the current declared field root (not an absolute host/runtime path); retain its current SHA-256.",
                    "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}},
                "operation_ids":{"type":"array","items":{"type":"string"},"min_items":1},
                "title":{"type":"string"},"intent":{"type":"string"},"summary":{"type":"string"},
                "user_inputs":{"type":"array","min_items":1,"items":{"type":"object","required":["id","text"],
                    "properties":{"id":{"type":"string","description":"Attributed user-input identity beginning U_, for example U_goal."},"text":{"type":"string"}}}},
                "coverage":{"type":"array","optional":True,"default":[],"items":{"type":"object","required":["operation_id"],
                    "properties":{"operation_id":{"type":"string"},"resident_ids":{"type":"array","items":{"type":"string"}},
                                  "hyperedge_ids":{"type":"array","items":{"type":"string"}}}}},
                "open_questions":{"type":"array","optional":True,"default":[],"items":{"type":"string"}}},
            "variables":{"inputs":"Int","planning_inputs_recovered":"Bool","plan_drafted":"Bool"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":plan_draft_goal},
        "components":[
            {"identity":"AuthorPlan.recover","description":"Recover actual pile relations and selected declaration interfaces using the existing workflow-lineage mechanism.",
             "implementation":"PIE_v2.0/Fin/pie_runtime/assisted_planning.py","symbol":"recover_planning_inputs",
             "input_port":"AssistedPlanRequest","output_port":"PlanningInputs",
             "precondition":snapshot_goal,"transition":planning_inputs_goal,"consequence":planning_inputs_goal},
            {"identity":"AuthorPlan.draft","description":"Recheck the recovered input and derive source-shaped candidate steps, dependencies, explicit coverage and open seats without executing them.",
             "implementation":"PIE_v2.0/Fin/pie_runtime/assisted_planning.py","symbol":"derive_planning_draft",
             "input_port":"PlanningInputs","output_port":"AssistedPlanDraft",
             "precondition":planning_inputs_goal,"transition":plan_draft_goal,"consequence":plan_draft_goal}],
        "interfaces":[{"output_port":"PlanningInputs","input_port":"PlanningInputs",
            "relation":planning_inputs_goal,"runtime_binding":{"pointer":"","target":"input"}}],
        "readout":{"plan_drafted":{"pointer":"/actual_results/1/plan_drafted"}}})
    saved_plan_goal = expression("plan_saved")
    rows.append({"identity":"SavePlan", "aliases":["SavePlan"],
        "ancestry":[ref(planning_module,root),ref(workflow_module,root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.save_plan",
            "description":"Materialize the source-bound actual AssistedPlanDraft output with the SAME installed runtime's immutable save/reload helper. Supply its current draft_source (execution-witness path/hash/pointer selecting the draft output) and a new receiver-field-relative output directory. Do not rewrite registry/source bindings to fit a repository copy. Saving is not human acceptance or execution of the plan.",
            "domain":"assisted_plan_materialization","gauge":"bound_draft_and_receiver_field",
            "invariant":"original draft/lineage preserved; immutable output; no inferred acceptance or build authority",
            "fields":{"draft_source":{"type":"object","source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                "required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}},
                "output":{"type":"string","description":"New POSIX directory relative to the declared receiver field; never an existing document or sender path."}},
            "variables":{"inputs":"Int","plan_saved":"Bool"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":saved_plan_goal},
        "components":[{"identity":"SavePlan.materialize","description":"Revalidate, save and reload the actual source-shaped draft without changing its source coordinate.",
            "implementation":"PIE_v2.0/Fin/pie_runtime/assisted_planning.py","symbol":"materialize_authored_plan",
            "input_port":"AssistedPlanSaveRequest","output_port":"SavedAssistedPlan",
            "precondition":snapshot_goal,"transition":saved_plan_goal,"consequence":saved_plan_goal}],
        "interfaces":[],"readout":{"plan_saved":{"pointer":"/actual_results/0/plan_saved"}}})
    proposal_goal = expression("proposal_processed")
    rows.append({"identity":"ProposeConstruction","aliases":["ProposeConstruction"],
        "ancestry":[ref(workflow_module,root),ref(root/"PIE_v2.0/Fin/pie_runtime/modular_operations.py",root)],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.propose_construction",
            "description":"Use the existing resident Qwen pair on explicitly admitted typed construction sources; preserve raw faces, checked materializations and residue. Processing is not successful construction.",
            "domain":"admitted_construction_proposals","gauge":"source_bound_proposal_generation",
            "invariant":"generation has zero evidence rank and no proposed-action authority",
            "fields":{"construction_sources":{"type":"array","min_items":1,"source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                "items":{"type":"object","required":["path","sha256"],"properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}}}},
            "variables":{"inputs":"Int","proposal_processed":"Bool"},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":proposal_goal},
        "components":[{"identity":"ProposeConstruction.generate","description":"Generate advisory faces with the already resident pair and materialize only admitted typed construction data.",
            "implementation":"PIE_v2.0/Fin/pie_runtime/workflow_runtime.py","symbol":"propose_construction",
            "service_ports":["resident_qwen","run_root"],"input_port":"ConstructionProposalRequest","output_port":"ConstructionProposals",
            "precondition":snapshot_goal,"transition":proposal_goal,"consequence":proposal_goal}],
        "interfaces":[],"readout":{"proposal_processed":{"pointer":"/actual_results/0/proposal_processed"}}})
    # Expose the witnessed four-tool research chain through the existing typed
    # constructor/executor, not just as Python files left for the agent to find.
    research_module = root / "PIE_v2.0/Fin/pie_runtime/research_compositions.py"
    research_steps = [
        ("freeze_lanes", "LaneBindingRequest", "FrozenLaneComparison", "frozen_lanes"),
        ("transport_lanes", "FrozenLaneComparison", "TransportedLanes", "lanes_transported"),
        ("compare_lanes", "TransportedLanes", "AuditedLaneComparator", "comparator_audited"),
        ("hessian_lanes", "AuditedLaneComparator", "CrossLaneHessianReturn", "cross_lane_hessian_built"),
    ]
    research_sources = [root / "tools" / name for name in (
        "run_cross_lane_freeze_probe_compare_v0_1.py", "run_cross_lane_transfer_package_v0_1.py",
        "run_cross_lane_comparator_apparatus_v0_1.py", "run_cross_lane_hessian_upgrade_v0_1.py")]
    research_parts = []
    for index, (symbol, incoming, outgoing, observed) in enumerate(research_steps):
        prior = expression(research_steps[index-1][3]) if index else {"op":"eq","args":[{"var":"inputs"},1]}
        research_parts.append({"identity":"CrossLaneRecoverableHessian."+symbol,
            "description":"Execute the existing mathematical builder with the bound lane/frame inputs: "+symbol,
            "implementation":"PIE_v2.0/Fin/pie_runtime/research_compositions.py", "symbol":symbol,
            "input_port":incoming,"output_port":outgoing,"precondition":prior,
            "transition":expression(observed),"consequence":expression(observed)})
    rows.append({"identity":"CrossLaneRecoverableHessian", "aliases":["CrossLaneRecoverableHessian"],
        'rebinding':{'kind':'composition','required_stages':['freeze','transport','comparator','hessian'],
            'stage_bindings':[
                {'stage':'freeze','script':'tools/run_cross_lane_freeze_probe_compare_v0_1.py','ports':['global:PROBE_BASIS','global:GROUPS']},
                {'stage':'transport','script':'tools/run_cross_lane_transfer_package_v0_1.py','ports':['global:GROUPS','global:QUOTIENT_FEATURES']},
                {'stage':'comparator','script':'tools/run_cross_lane_comparator_apparatus_v0_1.py','ports':[]},
                {'stage':'hessian','script':'tools/run_cross_lane_hessian_upgrade_v0_1.py','ports':['global:STEP','global:SECTOR_MAP']}],
            'lane_examples':[ref(root/'runs/cross_lane_freeze_probe_compare_v0_1'/name,root)
                for name in ('sigma_user_lane_v0_1.json','sigma_no_user_lane_v0_1.json')
                if (root/'runs/cross_lane_freeze_probe_compare_v0_1'/name).is_file()],
            'scope':'examples instantiate the declared state/readout interfaces; current sources can be rebound'},
        "ancestry":[ref(research_module,root),*[ref(p,root) for p in research_sources]],
        "intake":{"schema":"pie-obligation-intake-schema-v0.1","identity":"pie.intake.cross_lane_recoverable_hessian",
            "description":"Rebind and execute the full four-tool chain: freeze/compare -> transport -> comparator/audit -> matched Hessian. Bind lane_sources.left/right to current JSON state objects and optional source-bound readout/parameter values. Original defaults remain explicit. Every stage and actual output hash is retained; fibre-only results cannot complete this chain. The supplied objects/readouts must establish their domain's common comparison frame.",
            "domain":"source_bound_cross_lane_research_workflow","gauge":"explicit_lane_pair_and_readout_frame",
            "invariant":"same actual returned lane/comparator/debt objects and retained source ancestry",
            "fields":{"run_original_workflow":{"type":"boolean","optional":True,"default":False},
                "lane_sources":{"type":"object","optional":True,"default":None,"required":["left","right"],
                    "properties":{side:{"type":"object","required":["path","sha256"],
                        "source_bound":True,"source_closure":"BOUND_OBJECT_ONLY",
                        "properties":{"path":{"type":"string"},"sha256":{"type":"string"},"pointer":{"type":"string"}}}
                        for side in ('left','right')}},
                "parameters":{"type":"object","optional":True,"default":{},"additionalProperties":False,
                    "description":"Per-stage data bindings: freeze PROBE_BASIS/GROUPS; transport GROUPS/QUOTIENT_FEATURES; hessian STEP/SECTOR_MAP. Values use the script binding value/source/callable-map forms.",
                    "properties":{name:{"type":"object"} for name in ('freeze','transport','comparator','hessian')}}},
            "variables":{"inputs":"Int",**{s[3]:"Bool" for s in research_steps}},
            "formal":[{"op":"eq","args":[{"var":"inputs"},1]}],"goal":expression("cross_lane_hessian_built")},
        "components":research_parts,
        "interfaces":[{"output_port":research_steps[i][2],"input_port":research_steps[i+1][1],
            "relation":expression(research_steps[i][3]),"runtime_binding":{"pointer":"","target":"input"}} for i in range(3)],
        "readout":{"cross_lane_hessian_built":{"pointer":"/actual_results/3/cross_lane_hessian_built"}}})
    # Calibration is a reusable native composition; its cases/math travel with
    # the implementation instead of depending on this chat or sender files.
    from .calibration import operation_rows as calibration_operations
    rows.extend(calibration_operations(root))
    from .research_discovery import operation_rows as research_discovery_operations
    rows.extend(research_discovery_operations(root))
    from .readout_transport import operation_rows as observer_mechanism_operations
    rows.extend(observer_mechanism_operations(root))
    from .construction_preparation import operation_rows as construction_preparation_operations
    rows.extend(construction_preparation_operations(root))
    from .response_producer import operation_rows as response_producer_operations
    rows.extend(response_producer_operations(root))
    from .response_selection import operation_rows as response_selection_operations
    from .manuscript import operation_rows as manuscript_operations
    rows.extend(response_selection_operations(root))
    rows.extend(manuscript_operations(root))
    from .inquiry_context import operation_rows as inquiry_context_operations
    rows.extend(inquiry_context_operations(root))
    from .recoverable_understanding import operation_rows as understanding_operations
    rows.extend(understanding_operations(root))
    from factorio_factory.semantic_packet import operation_rows as semantic_packet_operations
    rows.extend(semantic_packet_operations(root))
    # User-requested instructions: agent/model-worker calls are never the default task route.
    AGENT_ENTRY_WARNING = 'THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.'
    for row in rows:
        worker = any('resident_qwen' in c.get('service_ports', []) for c in row.get('components', []))
        if worker or row['identity'].startswith('pie_agent_') or row['identity'] == 'pie_derive_gap':
            intake = row.get('intake', {})
            if not intake.get('description', '').startswith(AGENT_ENTRY_WARNING):
                intake['description'] = AGENT_ENTRY_WARNING + ' ' + intake.get('description', '')
            for component in row.get('components', []):
                if 'resident_qwen' in component.get('service_ports', []) and not component.get('description', '').startswith(AGENT_ENTRY_WARNING):
                    component['description'] = AGENT_ENTRY_WARNING + ' ' + component.get('description', '')
    merged={}
    for row in rows:
        target = next((c.get('target') for c in row.get('components',[]) if c.get('target')),None)
        if target and target['source']['path'] in rebinding_contracts:
            relative = target['source']['path']
            row['rebinding'] = {'script':relative,
                'operation':relative.removesuffix('.py').replace('/','.')+'::REBIND',
                'contract_pointer':'/rebinding_contracts/'+relative.replace('~','~0').replace('/','~1'),
                'preserves':'original bodies, declared stage requirements and source ancestry'}
        prior=merged.get(row["identity"])
        if prior is None: merged[row["identity"]]=row
        elif prior.get("kind") == row.get("kind") == "selector":
            prior["realizations"]=list(dict.fromkeys([*prior["realizations"],*row["realizations"]]))
            prior["intake"]["fields"]["realization"]["enum"]=prior["realizations"]
            prior["ancestry"] += [r for r in row["ancestry"] if r not in prior["ancestry"]]
        else: raise ValueError("conflicting operation identities: "+row["identity"])
    return {"schema":"pie-operation-registry-v0.1", "operations":list(merged.values()),
            'rebinding_contracts':rebinding_contracts,
            'rebinding_schema':binding_schema(),
            'rebinding_coverage':{'scripts':len(source_files),'covered':len(rebinding_contracts),
                'uncovered':[str(p.relative_to(root).as_posix()) for p in source_files if p.relative_to(root).as_posix() not in rebinding_contracts]},
            "coverage":coverage,"operator_method_count":len(method_rows),
            "coverage_boundary":"declared v1 registry, v1/v2/Fin tool roots, inherited current operator and native gateways; signatures are not domain proofs"}


def main():
    import argparse
    parser=argparse.ArgumentParser(); parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[3]); parser.add_argument("--proxy",type=Path); parser.add_argument("--output",type=Path)
    parser.add_argument("--inventory-only",action="store_true")
    args=parser.parse_args(); proxy=args.proxy or args.root/"PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py"
    if args.inventory_only:
        files=set()
        for path in discover_sources(args.root): files.update(source_closure(path,args.root))
        # The executable catalogue may bind non-Python authority such as pile
        # specifications, notes, and schemas.  Those declared ancestors are
        # part of the deployed operation closure even when no Python source
        # imports them.  Inventory them from the compiled catalogue so the
        # bundle cannot advertise an operation whose authority was left on the
        # sender's machine.
        compiled=compile_catalogue(args.root,proxy)
        root=args.root.resolve()
        for operation in compiled["operations"]:
            for binding in operation.get("ancestry",[]):
                path=(root/binding["path"]).resolve()
                if path.is_file() and path.is_relative_to(root): files.add(path)
        print(json.dumps({"sources":[p.relative_to(args.root.resolve()).as_posix() for p in sorted(files)]}))
        return
    result=compile_catalogue(args.root,proxy); output=args.output or args.root/CATALOGUE
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"operations":len(result["operations"]),"sources":len(result["coverage"]),"output":str(output)}))


if __name__ == "__main__": main()

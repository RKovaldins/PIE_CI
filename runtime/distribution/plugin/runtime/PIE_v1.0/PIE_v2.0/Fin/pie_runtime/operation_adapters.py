"""Isolated execution of compiled source-callable contracts, with real returns."""
from __future__ import annotations
import copy
import collections.abc
import dataclasses
import importlib.util
import inspect
import json
import os
import subprocess
import sys
import typing
import types
import uuid
import asyncio
import contextlib
import io
from pathlib import Path
from .runtime_contracts import file_digest, source_current, resolve_path


def json_value(value):
    if dataclasses.is_dataclass(value): return json_value(dataclasses.asdict(value))
    if isinstance(value, Path): return str(value)
    if isinstance(value, dict): return {str(k):json_value(v) for k,v in value.items()}
    if isinstance(value,(tuple,list,set,frozenset)): return [json_value(v) for v in value]
    if value is None or isinstance(value,(str,bool,int,float)): return value
    if hasattr(value,"tolist"): return json_value(value.tolist())
    raise ValueError("non-JSON result type requires an explicit adapter: "+type(value).__name__)


def decode(value, annotation, root):
    origin, args = typing.get_origin(annotation), typing.get_args(annotation)
    if origin in (typing.Union,types.UnionType):
        if value is None and type(None) in args: return None
        for choice in args:
            if choice is type(None): continue
            if dataclasses.is_dataclass(choice) and isinstance(value,dict): return decode(value,choice,root)
            if choice is Path and isinstance(value,str): return decode(value,choice,root)
            if typing.get_origin(choice) and isinstance(value,(dict,list)): return decode(value,choice,root)
        return value
    if annotation is Path: return resolve_path(value,root)
    if isinstance(annotation,type) and dataclasses.is_dataclass(annotation):
        hints=typing.get_type_hints(annotation)
        return annotation(**{k:decode(v,hints.get(k),root) for k,v in value.items()})
    if isinstance(value,list):
        converted=[decode(v,args[i] if origin is tuple and len(args)>1 and args[-1] is not Ellipsis else args[0] if args else None,root) for i,v in enumerate(value)]
        if origin in (tuple,set,frozenset): return origin(converted)
        return converted
    if origin in (dict,collections.abc.Mapping) and isinstance(value,dict):
        return {decode(k,args[0] if args else None,root):decode(v,args[-1] if args else None,root) for k,v in value.items()}
    if origin is collections.abc.Callable and isinstance(value,dict) and {"path","sha256","symbol"}.issubset(value):
        if not source_current(value,root): raise ValueError("stale callable argument")
        module=load(resolve_path(value["path"],root)); function=getattr(module,value["symbol"])
        if not callable(function) or value["symbol"].startswith("_"): raise ValueError("invalid callable argument")
        return function
    return value


def load(path):
    for entry in (path.parent,path.parents[1],path.parents[1]/"tools",path.parents[1]/"operators"):
        sys.path.insert(0,str(entry))
    name="pie_declared_callable_"+file_digest(path)[:20]
    spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module; spec.loader.exec_module(module); return module


def workspace_invocation(root):
    """Receiver-owned IO bindings; runtime sources never become output roots."""
    from pathlib import PurePosixPath, PureWindowsPath
    import os
    field = Path(root).resolve()
    manifest = field / "WORKSPACE.json"
    if not manifest.is_file():
        return None, dict(os.environ), None
    workspace = json.loads(manifest.read_text(encoding="utf-8"))
    if workspace.get("schema") != "pie-generated-workspace-v0.1":
        raise ValueError("unsupported receiver workspace")
    roots = workspace.get("roots") or {}
    if roots.get("field") != ".":
        raise ValueError("workspace field must be its manifest directory")
    env = {**os.environ, "PIE_REPOSITORY_ROOT": str(field),
           "PIE_WORKSPACE_ROOT": str(field / "PIE_v2.0")}
    resolved = {}
    for name in ("plans", "projects", "evidence", "runs", "exchange", "claims", "inbox"):
        raw = roots.get(name)
        if not isinstance(raw, str) or not raw or "\\" in raw:
            raise ValueError("missing workspace output binding: " + name)
        relative = PurePosixPath(raw)
        destination = (field / raw).resolve()
        if relative.is_absolute() or PureWindowsPath(raw).drive or ".." in relative.parts or not destination.is_relative_to(field):
            raise ValueError("workspace output escapes field: " + name)
        if not destination.is_dir():
            raise ValueError("workspace output directory unavailable: " + name)
        resolved[name] = str(destination)
        env["PIE_" + name.upper() + "_ROOT"] = str(destination)
    return field, env, {"field": str(field), "outputs": resolved,
        "scope": "WORKSPACE_CWD_AND_ENV_EXPLICIT_ARGV_PRESERVED",
        "legacy_source_relative_defaults_rewritten": False}


def call_target(target, arguments, root, bindings=None, binding_root=None):
    if not source_current(target["source"],root): raise ValueError("stale callable implementation")
    if bindings or target['kind'] == 'script':
        from .script_rebinding import BindingRuntime
        allowed = target.get('binding_sources') or [target['source']]
        with BindingRuntime(bindings, binding_root or root, allowed) as binding:
            result = _call_target(target, dict(arguments), root, binding)
            result['rebinding'] = binding.receipt()
            return result
    return _call_target(target, arguments, root)


def _call_target(target, arguments, root, binding=None):
    if target['kind'] in {'cli', 'script'} and binding is not None:
        from .script_rebinding import describe_script
        path=resolve_path(target['source']['path'],root)
        description=describe_script(path,root)
        entry=arguments.get('entrypoint','__main__')
        if entry not in description['entrypoints']:
            raise ValueError('SELECT_DECLARED_SCRIPT_ENTRYPOINT')
        argv=arguments.get('argv',[])
        if argv and not description['argv_declared']:
            raise ValueError('SCRIPT_HAS_DATA_PORTS_NOT_ARGV_FLAGS')
        captured=io.StringIO(); prior_argv=sys.argv
        try:
            sys.argv=[str(path),*argv]
            with contextlib.redirect_stdout(captured):
                module=binding.load(path,main=entry=='__main__')
                if entry!='__main__':
                    function=getattr(module,entry)
                    values=arguments.get('parameters',{})
                    try: hints=typing.get_type_hints(function)
                    except (TypeError,NameError): hints={}
                    values={k:decode(v,hints.get(k),root) for k,v in values.items()}
                    positional=arguments.get('positional',[])
                    inspect.signature(function).bind(*positional,**values)
                    returned=function(*positional,**values)
                    if inspect.isawaitable(returned): returned=asyncio.run(returned)
                else: returned=None
        except SystemExit as error:
            if error.code not in (None,0): raise ValueError('Rebound script exited: '+str(error.code)) from error
            returned=None
        finally:
            sys.argv=prior_argv
        text=captured.getvalue()
        if entry=='__main__':
            try: output=json.loads(text)
            except ValueError: output={'stdout':text}
        else: output=json_value(returned)
        return {'port':'ToolReturn','invocation_returned':True,'output':output,'exit_code':0,
            'implementation':target['source'],'symbol':entry,'diagnostic_output':text[-2000:] if entry!='__main__' else '',
            'certificate_scope':'SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL'}
    if target["kind"] == "cli":
        if (target.get("original_workflow_only") or target.get('requires_explicit_defaults')) and (arguments.get("argv") or arguments.get("run_original_workflow") is not True):
            raise ValueError("this script has no argument parser; bind its original workflow explicitly")
        path=resolve_path(target["source"]["path"],root)
        field, env, binding = workspace_invocation(root)
        run=subprocess.run([sys.executable,str(path),*arguments["argv"]],capture_output=True,
            text=True,encoding="utf-8",cwd=str(field or path.parent),env=env,timeout=105)
        if run.returncode: raise ValueError("CLI failed: "+run.stderr[-4000:]+run.stdout[-2000:])
        try: output=json.loads(run.stdout)
        except ValueError: output={"stdout":run.stdout,"stderr":run.stderr}
        return {"port":"ToolReturn","invocation_returned":True,"output":output,"exit_code":run.returncode,
                "workspace_binding":binding,
                "implementation":target["source"],"symbol":"main","certificate_scope":"SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL"}
    if target["kind"] == "operator":
        from .modular_operations import current_operator
        function=getattr(current_operator(),target["symbol"])
        if Path(inspect.getsourcefile(function)).resolve() != resolve_path(target["source"]["path"],root):
            raise ValueError("operator method owner changed")
    else:
        module = binding.load(resolve_path(target['source']['path'],root)) if binding else load(resolve_path(target['source']['path'],root))
        function=getattr(module,target['symbol'])
    if not callable(function) or target["symbol"].startswith("_"): raise ValueError("invalid declared callable")
    try: hints=typing.get_type_hints(function)
    except (NameError,TypeError): hints={}
    arguments={k:decode(v,hints.get(k),root) for k,v in arguments.items()}
    positions=[arguments.pop(k) for k in target.get("positional_only",[]) if k in arguments]
    inspect.signature(function).bind(*positions,**arguments)
    result=function(*positions,**arguments)
    return {"port":"ToolReturn","invocation_returned":True,"output":json_value(result),
            "implementation":target["source"],"symbol":target["symbol"],
            "certificate_scope":"SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL"}


def invoke_declared(payload, *, root, runtime_python=None):
    # Target is injected from the verified declaration, never supplied by prose.
    target=payload["_declared_target"]
    worker=Path(__file__).with_name("operation_worker.py")
    task={"root":str(root),"binding_root":payload.get('_declared_target_root',str(root)),
          "target":target,"arguments":payload["arguments"],"bindings":payload.get('bindings')}
    field, env, binding = workspace_invocation(root)
    run=subprocess.run([str(runtime_python or sys.executable),str(worker)],input=json.dumps(task),
        capture_output=True,text=True,encoding="utf-8",timeout=120,cwd=str(field or worker.parent),
        env={**env,"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"})
    if run.returncode: raise ValueError("declared tool failed: "+run.stderr[-4000:])
    return json.loads(run.stdout)


def construct_pile(payload, *, root, runtime_python=None):
    """Compile the filled generic pile form through the existing factory grammar."""
    module=load(resolve_path("PIE_v2.0/tools/run_constraint_pile_factory_v0_1.py",root))
    spec=copy.deepcopy(payload["specification"])
    spec.setdefault("schema","pie_v2_constraint_pile_spec_v0_1")
    spec.setdefault("execution_order",module.REQUIRED_STAGES)
    spec.setdefault("candidate_contract",{"required_parts":sorted(module.REQUIRED_CANDIDATE_PARTS)})
    snapshot={"sources":[]}
    for binding in payload["sources"]:
        if not source_current(binding,root): raise ValueError("pile constituent source absent/stale: "+binding["path"])
        snapshot["sources"].append({"source_id":binding["source_id"],"absolute_path":str(resolve_path(binding["path"],root)),"sha256":binding["sha256"]})
    produced=[]
    if "primitive_family_request" in spec:
        if "structural_family_source" in spec:
            raise ValueError("choose structural_family_source OR primitive_family_request, not both")
        request=spec["primitive_family_request"]
        if not isinstance(request,dict) or not request.get("output_directory"):
            raise ValueError("BIND_PRIMITIVE_FAMILY_OUTPUT_DIRECTORY")
        if "historical_parent_epoch" not in spec:
            raise ValueError("declare historical_parent_epoch explicitly; use null for no known ancestor")
        failures=module.validate_spec(spec,{b["source_id"] for b in payload["sources"]},root=root)
        failures=[failure for failure in failures if not (spec["historical_parent_epoch"] is None and failure.startswith("missing historical_parent_epoch;"))]
        if failures: raise ValueError("pile rejected before family generation: "+json.dumps(failures))
        field=Path(os.environ.get("PIE_REPOSITORY_ROOT") or root).resolve()
        output=resolve_path(request["output_directory"],field)
        if not output.is_relative_to(field):
            raise ValueError("primitive family output escapes receiver field")
        from .modular_operations import current_operator, operator_sources
        from .primitive_family_construction import from_operator, load_construction
        operator=current_operator()
        sources=operator_sources()+[{"path":str(Path(__file__).resolve()),"sha256":file_digest(Path(__file__))},
            {"path":str(Path(__file__).with_name("primitive_family_construction.py").resolve()),
             "sha256":file_digest(Path(__file__).with_name("primitive_family_construction.py"))}]
        family=from_operator(operator,request,source_bindings=sources)
        data=(json.dumps(family,sort_keys=True,ensure_ascii=True)+"\n").encode("utf-8")
        output.mkdir(parents=True,exist_ok=True)
        target=output/(family["identity"].split("::",1)[1]+".json")
        try:
            with target.open("xb") as stream: stream.write(data)
        except FileExistsError:
            if target.read_bytes()!=data: raise ValueError("immutable family output differs")
        source={"path":str(target),"sha256":file_digest(target),"scope":family["scope"]}
        load_construction(source,root=root)
        spec["structural_family_source"]=source
        # Retain the actual request without re-executing it at the factory boundary.
        spec["primitive_family_request_record"]=spec.pop("primitive_family_request")
        produced.append({"path":str(target),"sha256":source["sha256"]})
    family=module.load_structural_family(spec,root=root)
    if family is not None:
        for index,binding in enumerate([spec["structural_family_source"]]+family["source_bindings"]):
            source_id="__structural_family_"+str(index)
            if any(item["source_id"]==source_id for item in snapshot["sources"]):
                raise ValueError("reserved structural family source_id: "+source_id)
            snapshot["sources"].append({"source_id":source_id,"absolute_path":str(resolve_path(binding["path"],root)),"sha256":binding["sha256"]})
    receipt=module.build_receipt(spec,snapshot,root=root)
    if receipt.get("closure") == "CONSTRAINT_PILE_REJECTED":
        raise ValueError("pile rejected: "+json.dumps(receipt))
    return {"port":"ConstructedPile","pile_constructed":True,"pile":spec,"source_snapshot":snapshot,"factory_receipt":receipt,
            "structural_family_construction":family,
            "produced_artifacts":produced,
            "certificate_scope":"CONSTRUCTED_SOURCE_BOUND_PILE_NOT_REALIZATION_OR_PROMOTION"}


_MISSING = object()


def _json_pointer(value, pointer):
    if pointer in ("", "/"):
        return value
    current=value
    for token in str(pointer).strip("/").split("/"):
        token=token.replace("~1","/").replace("~0","~")
        if isinstance(current,dict) and token in current:
            current=current[token]
        elif isinstance(current,list) and token.isdigit() and int(token) < len(current):
            current=current[int(token)]
        else:
            return _MISSING
    return current


def _law_holds(actual, operator, expected):
    if operator == "present": return actual is not _MISSING
    if operator == "absent": return actual is _MISSING
    if actual is _MISSING: return False
    if operator == "eq": return actual == expected
    if operator == "ne": return actual != expected
    if operator == "contains":
        try: return expected in actual
        except TypeError: return False
    if operator == "count_gte":
        measured=actual if isinstance(actual,(int,float)) and not isinstance(actual,bool) else len(actual)
        return measured >= expected
    raise ValueError("unsupported Colosseum law operator: "+str(operator))


def colosseum_plugin_self_snapshot(payload, *, root, runtime_python=None):
    """Construct source-bound trial input for the installed PIE plugin.

    The snapshot emits only measured/source-current faces.  Missing faces are
    deliberately left absent so that the authoritative trial, not this
    contestant adapter, determines survivors and debts.
    """
    authority=copy.deepcopy(payload.get("authority") or {})
    contestant=copy.deepcopy(payload.get("contestant") or {})
    if authority and contestant:
        return {"port":"ColosseumIntake","authority":authority,"contestant":contestant,
            "snapshot_mode":"CALLER_BOUND_UNCHANGED"}

    compare_path=root/"PIE_v2.0/piles/compare_verify/PILE_SPEC_v0_3.json"
    eleven_path=root/"PIE_v2.0/piles/compare_verify/ELEVEN_PRESSURE_CHART_v0_1.json"
    adjacent_path=root/"PIE_v2.0/piles/compare_verify/ADJACENT_SPEC_PRESSURES_v0_1.json"
    for path in (compare_path,eleven_path,adjacent_path):
        if not path.is_file(): raise ValueError("self-snapshot authority source absent: "+str(path))
    compare=json.loads(compare_path.read_text(encoding="utf-8"))
    eleven=json.loads(eleven_path.read_text(encoding="utf-8"))
    adjacent=json.loads(adjacent_path.read_text(encoding="utf-8"))

    residents=copy.deepcopy(compare.get("residents") or [])
    residents += [{"id":row["id"],"relation":row.get("operator"),"scope":"eleven-coordinate mechanism",
        "independence_family":"construction_comparison_coordinate","aptitudo":row.get("function"),
        "valentia":"SOURCE_BOUND_MECHANISM_COORDINATE",
        "obligations":[row.get("function"),row.get("comparison_pressure")],
        "source_ids":["eleven-pressure-chart"]} for row in eleven.get("coordinates") or []]
    residents += copy.deepcopy(adjacent.get("residents") or [])
    resident_ids=[row["id"] for row in residents]
    if len(resident_ids) != len(set(resident_ids)):
        raise ValueError("self-snapshot authority has duplicate resident ids")
    hyperedges=copy.deepcopy(compare.get("hyperedges") or [])
    hyperedges += [{"id":"H_"+band["id"],"members":["C%02d_"%seat + next(
        row["id"].split("_",1)[1] for row in eleven["coordinates"] if row["seat"]==seat) for seat in band["seats"]],
        "joint_obligations":[band["role"]]} for band in eleven.get("bands") or []]
    hyperedges += copy.deepcopy(adjacent.get("hyperedges") or [])
    specification={"schema":"pie_plugin_precommissioning_trial_field_v0_1",
        "pile_id":"compare_verify_plugin_precommissioning_trial_field_v0_1",
        "unknown":compare.get("unknown"),"residents":residents,"hyperedges":hyperedges,
        "authority_sources":[compare.get("pile_id"),eleven.get("identity"),adjacent.get("pile_id")]}

    plugin_root=None
    for parent in Path(__file__).resolve().parents:
        if (parent/"BUNDLE_MANIFEST.json").is_file(): plugin_root=parent; break
    if plugin_root is None:
        plugin_root=root/"PIE_v2.0/Fin/codex_plugin_pie_host_v0_1"
    test_path=plugin_root/"tests/test_modular_cold_v0_1.py"
    manifest_path=plugin_root/"BUNDLE_MANIFEST.json"
    if not test_path.is_file(): raise ValueError("self-snapshot cold witness absent")
    data_root=Path(os.environ.get("PLUGIN_DATA") or root/"PIE_v2.0/runs/plugin_precommissioning_self_snapshot_v0_1")
    proof_dir=data_root/"precommissioning"
    proof_dir.mkdir(parents=True,exist_ok=True)
    probe_id=uuid.uuid4().hex
    proof_path=proof_dir/("modular-cold-proof-"+probe_id+".json")
    pilot_path=proof_dir/("modular-cold-pilot-"+probe_id+".json")
    existing_proof=os.environ.get("PIE_SELF_SNAPSHOT_PROOF_PATH")
    if existing_proof and Path(existing_proof).is_file():
        proof=json.loads(Path(existing_proof).read_text(encoding="utf-8"))
        proof["returncode"]=int(proof.get("returncode",0))
        proof["supplied_proof_source"]={"path":str(Path(existing_proof).resolve()),"sha256":file_digest(Path(existing_proof))}
    else:
        environment={**os.environ,"PIE_TEST_COLD_BACKEND":"1","PIE_MODULAR_PROOF_PATH":str(pilot_path),
            "PLUGIN_ROOT":str(plugin_root),"PLUGIN_DATA":str(data_root),"PYTHONUTF8":"1"}
        run=subprocess.run([str(runtime_python or sys.executable),str(test_path),"-v"],cwd=str(plugin_root),
            env=environment,capture_output=True,encoding="utf-8",timeout=240)
        proof={"schema":"pie-plugin-self-snapshot-probe-v0.1","returncode":run.returncode,
            "stdout":run.stdout[-12000:],"stderr":run.stderr[-12000:],"checks":{}}
        # The pilot may not emit a receipt when an early assertion fails. Never
        # reuse a prior invocation's checks or let it overwrite fresh process IO.
        if pilot_path.is_file():
            try:
                pilot=json.loads(pilot_path.read_text(encoding="utf-8"))
                if Path(pilot.get("plugin_root","")).resolve() == plugin_root.resolve():
                    proof["checks"]=copy.deepcopy(pilot.get("checks") or {})
                    proof["pilot_receipt"]=pilot
                    proof["pilot_source"]={"path":str(pilot_path.resolve()),"sha256":file_digest(pilot_path)}
                else:
                    proof["pilot_binding_error"]="pilot plugin root differs from the current contestant"
            except (OSError,ValueError,TypeError) as error:
                proof["pilot_binding_error"]=str(error)
        proof["pilot_emitted_this_run"]=pilot_path.is_file()
        proof["test_source"]={"path":str(test_path.resolve()),"sha256":file_digest(test_path)}
    proof["probe_id"]=probe_id
    checks=proof.get("checks") or {}
    supported=set()
    if proof["returncode"] == 0:
        if checks.get("fresh_compound_demand_recovers_colosseum"):
            supported.update({"R_relation_typing","C01_signed_admission","C03_candidate_field"})
        if checks.get("declared_operator_actual_return") and checks.get("changed_dependency_rejected"):
            supported.update({"P04_executable_binding_not_declaration","C05_materialized_face"})
        if checks.get("all_tool_pile_engine_update_forms") and checks.get("cold_three_step_execution_and_return"):
            supported.add("P05_intake_compiles_obligation")
        if checks.get("cold_three_step_execution_and_return") and checks.get("colosseum_two_step_actual_return"):
            supported.add("P07_composition_carries_typed_glue")
    havs_path=root/"PIE_v2.0/runs/analytical_virtual_system_compiler_v0_1/H_AVS_comparison_v0_1.json"
    if havs_path.is_file(): supported.add("R_havs_witness")

    # Bind derived support to actual content, not a neighboring proof label.
    proof["resident_faces"]={identity:{"resident_id":identity,
        "probe_returncode":proof["returncode"],
        "checks":sorted(name for name,value in checks.items() if value)}
        for identity in supported if identity != "R_havs_witness"}
    proof_path.write_text(json.dumps(proof,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    proof_ref={"source_id":"precommission-probe","path":str(proof_path.resolve()),"sha256":file_digest(proof_path)}
    manifest_ref={"source_id":"plugin-manifest","path":str(manifest_path.resolve()),"sha256":file_digest(manifest_path)} if manifest_path.is_file() else \
        {"source_id":"plugin-test-source","path":str(test_path.resolve()),"sha256":file_digest(test_path)}
    source_bindings=[proof_ref,manifest_ref]
    if havs_path.is_file(): source_bindings.append({"source_id":"havs-witness","path":str(havs_path.resolve()),"sha256":file_digest(havs_path)})
    faces=[]
    for identity in sorted(supported):
        source_id="havs-witness" if identity=="R_havs_witness" else "precommission-probe"
        faces.append({"id":"plugin-face::"+identity,"source_id":source_id,"source_face":identity,
            "statement":"current source-bound support readout; not proof of every resident obligation",
            "data_pointer":"" if identity == "R_havs_witness" else "/resident_faces/"+identity})
    bindings=[{"source_face":identity,"target_resident":identity} for identity in resident_ids]
    laws=[]
    for resident in residents:
        for index,obligation in enumerate(resident.get("obligations") or []):
            laws.append({"id":"L::"+resident["id"]+"::"+str(index),"resident_id":resident["id"],
                "pointer":"/exact_state/"+resident["id"]+"/claim_count","operator":"count_gte","expected":1,
                "predicate_scope":"SUPPORT_FACE_PRESENCE_ONLY",
                "referenced_obligation":obligation})
    authority={"specification":specification,
        "specification_sources":[
            {"source_id":"compare-verify-v0.3","path":str(compare_path.resolve()),"sha256":file_digest(compare_path)},
            {"source_id":"eleven-pressure-chart","path":str(eleven_path.resolve()),"sha256":file_digest(eleven_path)},
            {"source_id":"adjacent-pressure-chart","path":str(adjacent_path.resolve()),"sha256":file_digest(adjacent_path)}],
        "theory_zoo_bindings":bindings,"executable_laws":laws}
    contestant={"identity":"PIEPlugin.installed-self-snapshot","source_bindings":source_bindings,
        "translation":{"mode":"operation","query":"ColosseumTrial"},"faces":faces}
    return {"port":"ColosseumIntake","authority":authority,"contestant":contestant,
        "snapshot":{"probe":proof_ref,"supported_faces":sorted(supported),
                    "unwitnessed_faces":sorted(set(resident_ids)-supported)},
        "certificate_scope":"SOURCE_BOUND_SELF_SNAPSHOT_NOT_TRIAL_VERDICT"}


def colosseum_translate_admit(payload, *, root, runtime_python=None):
    """Translate and admit a source-bound contestant without transferring trial authority."""
    authority=copy.deepcopy(payload.get("authority") or {})
    contestant=copy.deepcopy(payload.get("contestant") or {})
    specification=authority.get("specification") or {}
    if not specification.get("pile_id"):
        raise ValueError("Colosseum authority requires a pile specification")
    residents=specification.get("residents") or []
    resident_ids=[row.get("id") for row in residents]
    if not resident_ids or None in resident_ids or len(resident_ids) != len(set(resident_ids)):
        raise ValueError("Colosseum authority has missing or duplicate resident ids")

    specification_sources=authority.get("specification_sources") or []
    contestant_sources=contestant.get("source_bindings") or []
    if not specification_sources or not contestant_sources:
        raise ValueError("Colosseum requires source-bound authority and contestant")
    for binding in [*specification_sources,*contestant_sources]:
        if not source_current(binding,root):
            raise ValueError("Colosseum source absent or stale: "+str(binding.get("path")))
    contestant_source_ids={row.get("source_id") for row in contestant_sources}
    if None in contestant_source_ids or len(contestant_source_ids) != len(contestant_sources):
        raise ValueError("contestant source ids are missing or duplicate")

    bindings=authority.get("theory_zoo_bindings") or []
    targets={}
    for binding in bindings:
        face, target=binding.get("source_face"),binding.get("target_resident")
        if not face or target not in resident_ids:
            raise ValueError("theory-zoo binding targets an unknown pile resident")
        targets.setdefault(face,[]).append(target)

    translation=contestant.get("translation") or {}
    mode=translation.get("mode")
    translator=load(resolve_path("PIE_v2.0/tools/run_pie_universal_translation_v0_1.py",root))
    registry=translator.load_registry()
    if mode == "operation":
        query=str(translation.get("query") or "").strip()
        if not query: raise ValueError("operation translation requires a query")
        receipt=translator.translate(registry,query,translation.get("source_domain"),translation.get("target_domain"))
    elif mode == "document":
        text=str(translation.get("text") or "")
        if not text: raise ValueError("document translation requires text")
        receipt=translator.tokenize_document(registry,text,translation.get("source_domain"),translation.get("target_domain"))
    else:
        raise ValueError("contestant translation mode must be operation or document")

    faces=contestant.get("faces") or []
    face_ids=[row.get("id") for row in faces]
    if None in face_ids or len(face_ids) != len(set(face_ids)):
        raise ValueError("contestant face ids are missing or duplicate")
    normalized=[]; quarantine=[]
    source_by_id={row["source_id"]:row for row in contestant_sources}
    source_documents={}
    for face in faces:
        if face.get("source_id") not in contestant_source_ids:
            quarantine.append(dict(face,reason="UNKNOWN_CONTESTANT_SOURCE")); continue
        mapped=targets.get(face.get("source_face"),[])
        if not mapped:
            quarantine.append(dict(face,reason="NO_THEORY_ZOO_BINDING")); continue
        source=source_by_id[face["source_id"]]
        pointer=face.get("data_pointer", "")
        if not isinstance(pointer,str) or (pointer and not pointer.startswith("/")):
            quarantine.append(dict(face,reason="INVALID_SOURCE_DATA_POINTER")); continue
        if face["source_id"] not in source_documents:
            try:
                source_documents[face["source_id"]]=json.loads(resolve_path(source["path"],root).read_text(encoding="utf-8"))
            except (OSError,ValueError,UnicodeError):
                quarantine.append(dict(face,reason="UNREADABLE_SOURCE_DATA")); continue
        actual_data=_json_pointer(source_documents[face["source_id"]],pointer)
        if actual_data is _MISSING:
            quarantine.append(dict(face,reason="MISSING_SOURCE_DATA_POINTER")); continue
        # JSON equality preserves bool/number distinctions (True != 1 here).
        if "data" in face and json.dumps(face["data"],sort_keys=True) != json.dumps(actual_data,sort_keys=True):
            quarantine.append(dict(face,reason="CLAIM_SOURCE_DATA_MISMATCH",
                required_relation="BIND_FACE_DATA_TO_EXACT_SOURCE_POINTER")); continue
        for resident_id in mapped:
            normalized.append({"claim_id":face["id"],"source_id":face["source_id"],
                "source_face":face.get("source_face"),"resident_id":resident_id,
                "statement":face.get("statement"),"data":copy.deepcopy(actual_data),
                "data_binding":{"source":copy.deepcopy(source),"pointer":pointer}})
    return {"port":"AdmittedContestant","admitted":True,"authority":authority,
        "contestant_identity":contestant.get("identity"),"contestant_sources":contestant_sources,
        "translation_receipt":receipt,"normalized_faces":normalized,"quarantine":quarantine,
        "certificate_scope":"TRANSLATED_AND_ADMITTED_NOT_TRIED_OR_GRADED"}


def colosseum_trial(payload, *, root, runtime_python=None):
    """Run the five ordered structural gates and return survivors plus explicit residue."""
    if payload.get("port") != "AdmittedContestant" or payload.get("admitted") is not True:
        raise ValueError("Colosseum trial requires an admitted contestant packet")
    authority=payload["authority"]; specification=authority["specification"]
    residents=specification.get("residents") or []
    resident_ids=[row["id"] for row in residents]
    normalized=payload.get("normalized_faces") or []
    by_resident={identity:[] for identity in resident_ids}
    for claim in normalized:
        by_resident[claim["resident_id"]].append(claim)
    exact_state={}
    for identity,claims in by_resident.items():
        distinct={json.dumps(claim.get("data"),sort_keys=True,separators=(",",":")) for claim in claims}
        exact_state[identity]={"status":"SUPPORTED" if claims else "ABSENT",
            "claim_count":len(claims),"claims":claims,"conflict":len(distinct)>1}

    state={"exact_state":exact_state,"translation_receipt":payload.get("translation_receipt"),
        "contestant":{"identity":payload.get("contestant_identity"),"sources":payload.get("contestant_sources")}}
    law_results=[]; failed_residents=set(); bound_obligations=set()
    for law in authority.get("executable_laws") or []:
        law_id,resident_id=law.get("id"),law.get("resident_id")
        if not law_id or resident_id not in exact_state:
            raise ValueError("Colosseum law is missing identity or targets an unknown resident")
        actual=_json_pointer(state,law.get("pointer",""))
        passed=_law_holds(actual,law.get("operator"),law.get("expected"))
        if not passed: failed_residents.add(resident_id)
        presence_only=(law.get("predicate_scope") == "SUPPORT_FACE_PRESENCE_ONLY" or
                       law.get("pointer","").endswith("/claim_count"))
        if law.get("obligation") is not None and not presence_only:
            bound_obligations.add((resident_id,law["obligation"]))
        law_results.append({"id":law_id,"resident_id":resident_id,"pointer":law.get("pointer",""),
            "operator":law.get("operator"),"expected":law.get("expected"),
            "obligation":law.get("obligation"),
            "referenced_obligation":law.get("referenced_obligation"),
            "predicate_scope":"SUPPORT_FACE_PRESENCE_ONLY" if presence_only else law.get("predicate_scope","SUPPLIED_EXECUTABLE_PREDICATE_NOT_SEMANTIC_ADEQUACY"),
            "actual":None if actual is _MISSING else actual,"actual_missing":actual is _MISSING,"passed":passed})

    survivors=[claim for claim in normalized if claim["resident_id"] not in failed_residents]
    failed_laws={identity:[row["id"] for row in law_results if row["resident_id"] == identity and not row["passed"]]
                 for identity in failed_residents}
    killed=[dict(claim,failed_laws=failed_laws[claim["resident_id"]])
            for claim in normalized if claim["resident_id"] in failed_residents]
    survivor_registry={identity:[claim for claim in survivors if claim["resident_id"] == identity]
                       for identity in resident_ids if any(claim["resident_id"] == identity for claim in survivors)}

    debts=[]
    for resident in residents:
        for obligation in resident.get("obligations") or []:
            if (resident["id"],obligation) not in bound_obligations:
                debts.append({"resident_id":resident["id"],"obligation":obligation,
                    "reason":"NO_EXECUTABLE_LAW_BINDING"})
    covered=set(survivor_registry)
    missing_residents=[identity for identity in resident_ids if identity not in covered]
    open_edges=[edge.get("id") for edge in specification.get("hyperedges") or []
                if not set(edge.get("members") or []).issubset(covered)]
    scratchpad=[]; result_hyperedges=[]; chart_values=[]; chart_axes=[]
    for resident in residents:
        identity=resident["id"]; exact=exact_state[identity]
        failed=failed_laws.get(identity,[])
        if not exact["claims"]: classification="SPECIFIED_SEAT_OPEN"; score=0.0
        elif exact["conflict"] or failed: classification="DISTORTED"; score=-1.0
        else: classification="MATCHED_AND_WITNESSED"; score=1.0
        item={"resident_id":identity,"classification":classification,"score":score,
            "claim_count":exact["claim_count"],"failed_laws":failed,
            "obligations":copy.deepcopy(resident.get("obligations") or [])}
        scratchpad.append(item); chart_values.append(score)
        chart_axes.append({"id":identity,"label":resident.get("aptitudo") or identity,
            "type":"Real","unit":"precommissioning support state",
            "value_convention":"1=matched_and_witnessed; 0=specified_seat_open; -1=distorted"})
        result_hyperedges.append({"id":"H_plugin_collision::"+identity,
            "members":[identity],"relation":"ACTUAL_PLUGIN_TO_AUTHORITATIVE_SPECIFICATION",
            "classification":classification,"evidence":copy.deepcopy(exact["claims"]),
            "failed_laws":failed})
    residue=list(payload.get("translation_receipt",{}).get("residue") or [])
    if payload.get("quarantine"): residue.append("contestant faces remain quarantined")
    if debts: residue.append("authoritative obligations lack executable law bindings")
    if not missing_residents and not open_edges and not failed_residents:
        verdict="RECOVERABLE_EXACT" if not residue else "RECOVERABLE_NARROW_EQUIVALENCE"
    elif survivors:
        verdict="RECOVERABILITY_OPEN"
    else:
        verdict="NO_SURVIVING_RECOVERY"
    return {"port":"ColosseumResult","trial_complete":True,
        "ordered_stages":["Separation","Normalization","Exact-state construction","Law trial","Recoverability exit"],
        "translation_receipt":payload.get("translation_receipt"),
        "stages":{"separation":{"quarantine":payload.get("quarantine") or []},
            "normalization":{"claims":normalized},"exact_state":exact_state,"law_trial":law_results,
            "recoverability_exit":{"verdict":verdict,"missing_residents":missing_residents,"open_hyperedges":open_edges}},
        "survivor_registry":survivor_registry,"quarantine":payload.get("quarantine") or [],
        "killed_alternatives":killed,"unresolved_debts":debts,"residue":residue,
        "comparison_scratchpad":scratchpad,"result_hyperedges":result_hyperedges,
        "authority_chart":{"axes":copy.deepcopy(chart_axes),"values":[1.0]*len(chart_axes),
            "gauge":"plugin_precommissioning_support_score",
            "invariant":"authority-owned resident order; 1 witnessed, 0 open, -1 distorted",
            "meaning":"Authoritative target face derived from required resident support; not an empirical measurement."},
        "comparison_chart":{"axes":chart_axes,"values":chart_values,
            "gauge":"plugin_precommissioning_support_score",
            "invariant":"authority-owned resident order; 1 witnessed, 0 open, -1 distorted",
            "meaning":"Actual plugin support face recovered by the completed Colosseum trial."},
        "recoverability":{"verdict":verdict,"missing_residents":missing_residents,"open_hyperedges":open_edges},
        "certificate_scope":"STRUCTURAL_PRECOMMISSIONING_NOT_WORLD_VALIDATION"}

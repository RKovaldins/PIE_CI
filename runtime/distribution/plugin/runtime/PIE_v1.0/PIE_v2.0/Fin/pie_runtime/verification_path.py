"""Callable verification: existing trial -> matched response -> located returns.

No patch execution or promotion occurs here. Reverification is the same path
with a source-bound prior VerificationResult, never a remembered score vector.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path

from .operation_adapters import (
    colosseum_plugin_self_snapshot, colosseum_translate_admit, colosseum_trial,
)
from .forcing_map import matched_chart_hessians
from .runtime_contracts import file_digest, json_pointer, resolve_path, source_current

RUNTIME_ROOT = Path(__file__).resolve().parents[3]
LOADED_RUNTIME_BINDING = {
    "pid": os.getpid(), "runtime_root": str(RUNTIME_ROOT),
    "plugin_root": str(RUNTIME_ROOT.parent.parent) if
        (RUNTIME_ROOT.parent.name == "runtime" and (RUNTIME_ROOT.parent.parent / "BUNDLE_MANIFEST.json").is_file()) else None,
    "startup_bundle_digest": os.environ.get("PIE_BUNDLE_DIGEST"),
    "backend_port": os.environ.get("PIE_ASSISTANT_PORT"),
    "verification_module_sha256": file_digest(Path(__file__)),
}


def _boundary_object(binding, root):
    source = binding.get("source") or {}
    if not source_current(source, root):
        raise ValueError("missing or stale boundary evidence")
    value = json.loads(resolve_path(source["path"], root).read_text(encoding="utf-8"))
    value = json_pointer(value, str(binding.get("pointer") or ""))
    if not isinstance(value, dict):
        raise ValueError("boundary evidence must select an object")
    return value


def certification_dependency_boundary(settings, *, root):
    """Close only the named object boundary, never a neighbouring build floor.

    References locate dependencies; recognised returned records establish their
    roles. This is bounded dependency/target checking, not proof that a plan or
    the scientific meaning of its evidence is adequate.
    """
    target = copy.deepcopy(settings.get("claim_target") or {"kind": "executing_runtime"})
    kind = target.get("kind", "executing_runtime")
    if kind not in {"artifact", "executing_runtime", "installed_plugin"}:
        raise ValueError("unsupported claim_target kind")
    observed = copy.deepcopy(LOADED_RUNTIME_BINDING)
    seats, checked = [], {}

    def seat(relation, detail):
        seats.append({"operational_role": "construction_obligation", "required_relation": relation, "detail": detail})

    dependencies = settings.get("certification_dependencies") or {}
    if not isinstance(dependencies, dict):
        raise ValueError("certification_dependencies must be an object")
    for role in ("pile", "plan", "build"):
        try:
            value = _boundary_object(dependencies.get(role) or {}, root)
            schema = value.get("schema", "")
            plan = value.get("plan") or value
            solution = value.get("plan_solution") or {}
            native_plan_checked = (plan.get("schema") == "pie_conjugate_update_plan_v0_1" and
                all(key in plan for key in ("plan_identity", "H", "J_H", "Sigma_isotropic", "Sigma_anisotropic", "lineage")) and
                solution.get("satisfiable") is True and
                (solution.get("values") or {}).get("plan_conjugacy_holds") is True and
                bool(plan.get("model_source_sha256")) and
                solution.get("model_source_sha256") == plan.get("model_source_sha256"))
            valid = {
                "pile": bool(value.get("pile_id") and isinstance(value.get("residents"), list) and isinstance(value.get("hyperedges"), list)),
                "plan": (schema == "pie-assisted-plan-v0.1" and isinstance(value.get("steps"), list) and bool(value.get("sources"))) or
                    native_plan_checked,
                "build": schema == "pie-plugin-executable-bundle-v0.1" or
                    (value.get("passed") is True and isinstance(value.get("actual_results"), list) and
                     value.get("executed_step_count", 0) > 0 and
                     len(value["actual_results"]) == value["executed_step_count"] and bool(value.get("contract_identity"))) or
                    (value.get("port") == "ConstructedPile" and value.get("pile_constructed") is True),
            }[role]
            if not valid:
                raise ValueError("reference is not a recognised " + role + " record")
            checked[role] = copy.deepcopy(dependencies[role])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            seat("BIND_ACTUAL_" + role.upper() + "_DEPENDENCY", str(exc))

    if kind == "executing_runtime":
        # A default self-trial says which runtime executed, not that an arbitrary
        # installed host or package has been updated.
        seat("BIND_CERTIFICATION_CLAIM_TARGET", "default self-trial is evidence about the executing runtime, not final installed/artifact acceptance")
    elif kind == "artifact":
        if not source_current(target.get("source") or {}, root):
            seat("BIND_CURRENT_ARTIFACT_TARGET", "claim_target.source is missing or stale")
    else:
        try:
            manifest = _boundary_object({"source": target.get("source") or {}}, root)
            plugin = Path(str(observed.get("plugin_root") or "")).resolve()
            actual_manifest = resolve_path(target["source"]["path"], root)
            if (actual_manifest != plugin / "BUNDLE_MANIFEST.json" or
                    RUNTIME_ROOT != plugin / "runtime/PIE_v1.0" or
                    manifest.get("schema") != "pie-plugin-executable-bundle-v0.1"):
                raise ValueError("built/tested copy does not identify this loaded installed runtime")
            if observed.get("startup_bundle_digest") != manifest.get("content_set_sha256"):
                raise ValueError("installed bytes differ from the startup identity; deploy/reload the successor")
            if observed["verification_module_sha256"] != file_digest(Path(__file__)):
                raise ValueError("verification source changed after module load; reload required")
            for member in manifest.get("files") or []:
                path = (plugin / member["path"]).resolve()
                if not path.is_relative_to(plugin) or not source_current({"path": str(path), "sha256": member["sha256"]}, plugin):
                    raise ValueError("installed bundle member differs from manifest: " + member["path"])
            if "build" in checked and checked["build"].get("source") != target.get("source"):
                raise ValueError("build dependency and installed target must bind the same bundle manifest")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            seat("DEPLOY_RELOAD_AND_OBSERVE_EXACT_TARGET", str(exc))

    # UPDATE may be a sequence of actual returns, or a witnessed no-change
    # decision. Reuse lawful predecessors; don't prescribe a new ritual cycle.
    updates = dependencies.get("updates") or []
    if not isinstance(updates, list):
        raise ValueError("certification_dependencies.updates must be an array")
    if not updates:
        seat("BIND_UPDATE_OR_VERIFIED_NO_CHANGE", "certification requires the applicable update boundary, not an uninstalled source patch")
    for binding in updates:
        try:
            update = _boundary_object(binding, root)
            if kind == "installed_plugin":
                if update.get("schema") != "pie-installed-update-receipt-v0.1":
                    raise ValueError("installed claim needs an actual deployment/reload receipt")
                if update.get("target") != target.get("source"):
                    raise ValueError("update receipt names a different target")
                probe = _boundary_object(update.get("post_reload_verification") or {}, root)
                if probe.get("port") != "VerificationResult" or probe.get("verification_complete") is not True:
                    raise ValueError("post-reload evidence is not an actual verification return")
                if probe.get("observed_runtime") != observed:
                    raise ValueError("post-reload return belongs to another runtime/process")
                if (probe.get("claim_target") or {}).get("source") != target.get("source"):
                    raise ValueError("post-reload verification names another installed target")
            elif update.get("port") == "VerificationResult":
                if update.get("verification_complete") is not True or update.get("update_demands"):
                    raise ValueError("no-change witness retains update demands")
                sources = update.get("contestant_sources") or []
                if target.get("source") not in sources:
                    raise ValueError("no-change witness is for another artifact")
            else:
                produced = update.get("produced_artifacts") or []
                if (update.get("passed") is not True or not update.get("contract_identity") or
                        not update.get("executed_step_count", 0) > 0 or target.get("source") not in produced):
                    raise ValueError("update return does not bind this actual successor artifact")
            checked.setdefault("updates", []).append(copy.deepcopy(binding))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            seat("RETURN_UPDATE_THEN_REVERIFY_SAME_TARGET", str(exc))
    return {"status": "DEPENDENCIES_BOUND" if not seats else "DEPENDENCY_CLOSURE_OPEN",
            "dependency_law": "pile -> plan -> build -> verify -> (update -> verify)* -> certify",
            "claim_target": target, "observed_runtime": observed, "checked_dependencies": checked,
            "open_seats": seats, "automatic_execution_authorized": False,
            "scope": "TYPED_DEPENDENCY_AND_TARGET_BINDING_NOT_SEMANTIC_ADEQUACY"}


def _apply_certification_boundary(result, settings, root):
    boundary = certification_dependency_boundary(settings, root=root)
    result.update(claim_target=boundary["claim_target"], observed_runtime=boundary["observed_runtime"], dependency_boundary=boundary)
    certificate = result["certificate"]
    certificate["predicate_verdict"] = certificate["verdict"]
    certificate["dependency_boundary"] = boundary
    if boundary["status"] != "DEPENDENCIES_BOUND":
        certificate["verdict"] = "SCOPED_CERTIFICATION_OPEN"
        result.setdefault("residue", []).extend(boundary["open_seats"])
    return result


def _record(payload, root):
    data = (json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    digest = hashlib.sha256(data).hexdigest()
    folder = Path(os.environ.get("PLUGIN_DATA") or root / "PIE_v2.0/runs/verification_path_v0_1") / "verification"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (digest + ".json")
    if path.exists() and path.read_bytes() != data:
        raise ValueError("verification content-address collision")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    return {"path": str(path.resolve()), "sha256": digest}


def _bound_transport_object(binding, root):
    source = binding.get("source") or {}
    if not source_current(source, root):
        raise ValueError("bound transport operand is not current")
    value = json.loads(resolve_path(source["path"], root).read_text(encoding="utf-8"))
    return json_pointer(value, str(binding.get("pointer") or ""))


def _current_response_face(prior, result, root):
    """Reject stale or malformed operands before matrix arithmetic, including null transport."""
    try:
        axes = result["hessian"]["axes"]
        size = len(axes)
        for value in (prior, result):
            if not all(source_current(x, root) for x in (value["parameters_source"], value["trial_source"], value["hessian"]["implementation"])):
                return False
            hessian = value["hessian"]
            if hessian.get("verdict") != "MATCHED_SOURCE_BOUND_HESSIANS" or hessian["axes"] != axes:
                return False
            matrix = hessian["delta_H"]
            if len(matrix) != size or any(len(row) != size for row in matrix):
                return False
            if any(type(x) not in (int, float) or not math.isfinite(x) for row in matrix for x in row):
                return False
        return True
    except (KeyError, TypeError, ValueError, OSError):
        return False


def _parent_transport(prior, authority, result, binding, root):
    """Admit only explicitly bound relocation of identical current operands."""
    try:
        transport = _bound_transport_object(binding, root)
        if transport.get("schema") != "pie-source-bound-comparison-transport-v0.1":
            raise ValueError("unsupported authority/action transport schema")
        old = prior.get("authority")
        if old is None:
            old = _bound_transport_object(binding.get("parent_authority") or {}, root)
        digest = hashlib.sha256(json.dumps(old, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if digest != prior["authority_digest"]:
            raise ValueError("parent authority does not match actual parent digest")
        moved = copy.deepcopy(old)
        sources = moved["specification_sources"]
        used = set()
        for edge in transport.get("authority_source_transports") or []:
            before, after = edge["before"], edge["after"]
            if edge.get("relation") != "EXACT_CURRENT_CONTENT" or before.get("sha256") != after.get("sha256"):
                raise ValueError("authority transport requires exact current content")
            if not all(source_current(x, root) for x in (before, after)):
                raise ValueError("stale authority transport operand")
            positions = [i for i, source in enumerate(sources) if source == before]
            if len(positions) != 1 or positions[0] in used:
                raise ValueError("authority transport is unused, duplicate or ambiguous")
            index = positions[0]
            if {k:v for k,v in before.items() if k != "path"} != {k:v for k,v in after.items() if k != "path"}:
                raise ValueError("authority transport changed source identity")
            sources[index] = copy.deepcopy(after)
            used.add(index)
        if moved != authority:
            raise ValueError("authority changed outside declared source relocations")
        if not all(source_current(x, root) for x in sources):
            raise ValueError("stale authority source")
        edge = transport.get("action_transport") or {}
        before, after = prior["hessian"]["implementation"], result["hessian"]["implementation"]
        if before != after:
            if edge.get("relation") != "EXACT_CURRENT_CONTENT" or edge.get("before") != before or edge.get("after") != after:
                raise ValueError("action relocation has no matching explicit transport")
        elif edge and (edge.get("before") != before or edge.get("after") != after or edge.get("relation") != "EXACT_CURRENT_CONTENT"):
            raise ValueError("action transport does not bind this comparison")
        if before["sha256"] != after["sha256"] or not all(source_current(x, root) for x in (before, after)):
            raise ValueError("action changed or is stale")
        for value in (prior, result):
            if not source_current(value["parameters_source"], root) or not source_current(value["trial_source"], root):
                raise ValueError("parameters or actual trial source is stale")
        if (prior["parameters_source"]["sha256"] != result["parameters_source"]["sha256"] or
                prior.get("parameters_pointer", "") != result["parameters_pointer"]):
            raise ValueError("action parameters or selected parameter face changed")
        for face in ("authority_chart", "comparison_chart"):
            if any(prior["trial"][face][k] != result["trial"][face][k] for k in ("axes", "gauge", "invariant")):
                raise ValueError("chart axes, gauge or invariant changed")
        size = len(result["hessian"]["axes"])
        for value in (prior, result):
            hessian = value["hessian"]
            if hessian.get("verdict") != "MATCHED_SOURCE_BOUND_HESSIANS" or hessian.get("axes") != result["hessian"]["axes"]:
                raise ValueError("parent has no matched Hessian on this face")
            matrix = hessian["delta_H"]
            if len(matrix) != size or any(len(row) != size for row in matrix):
                raise ValueError("Hessian response shape changed")
        if not _current_response_face(prior, result, root):
            raise ValueError("response operands are stale, malformed or nonfinite")
        return {"verdict": "EXACT_CURRENT_AUTHORITY_ACTION_TRANSPORT", "binding": copy.deepcopy(binding),
                "scope": "THIS_BOUND_PAIR_ONLY_NO_CHANGED_AUTHORITY_OR_ACTION"}
    except (KeyError, TypeError, ValueError, OSError) as error:
        return {"verdict": "TRANSPORT_NOT_ADMITTED", "operational_role": "construction_obligation",
                "required_relation": "DERIVE_CURRENT_AUTHORITY_ACTION_TRANSPORT", "reason": str(error),
                "binding": copy.deepcopy(binding)}


def verification_bind(payload, *, root, runtime_python=None):
    """Bind authority, actual contestant, action parameters and optional parent."""
    payload = copy.deepcopy(payload)
    if (payload.get('authority') or payload.get('contestant')) and (
            not payload.get('claim_target') or not payload.get('claim_scope')):
        raise ValueError('BIND_REQUESTED_VERIFICATION_TARGET: custom authority/contestant requires claim_target and claim_scope')
    target = payload.get('claim_target') or {}
    if target.get('kind') == 'artifact' and not source_current(target.get('source') or {}, root):
        raise ValueError('stale requested verification target')
    # Field-relative data bindings become absolute before execution. Code is
    # always resolved from this installed module's runtime, never field/data.
    for packet, key in ((payload.get("authority") or {}, "specification_sources"),
                        (payload.get("contestant") or {}, "source_bindings")):
        for binding in packet.get(key) or []:
            binding["path"] = str(resolve_path(binding["path"], root))
    if bool(payload.get("authority")) != bool(payload.get("contestant")):
        raise ValueError("bind both authority and contestant, or neither for plugin self-snapshot")
    parameters = payload.get("parameters_source") or {}
    if not source_current(parameters, root):
        raise ValueError("verification requires a current parameters_source")
    parameters["path"] = str(resolve_path(parameters["path"], root))
    parent = payload.get("parent_verification") or {}
    if parent:
        if not source_current(parent.get("source") or {}, root):
            raise ValueError("stale parent_verification source")
        parent["source"]["path"] = str(resolve_path(parent["source"]["path"], root))
        data = json.loads(resolve_path(parent["source"]["path"], root).read_text(encoding="utf-8"))
        prior = json_pointer(data, str(parent.get("pointer") or ""))
        if prior.get("port") != "VerificationResult":
            raise ValueError("parent_verification must select an actual VerificationResult")
    transport = payload.get("parent_transport") or {}
    if transport:
        if not parent:
            raise ValueError("parent_transport requires parent_verification")
        _bound_transport_object(transport, root)
        for binding in (transport, transport.get("parent_authority") or {}):
            if binding:
                source = binding["source"]
                source["path"] = str(resolve_path(source["path"], root))
    intake = colosseum_plugin_self_snapshot(payload, root=RUNTIME_ROOT, runtime_python=runtime_python)
    lock = _record({'authority': intake['authority'],
                    'contestant_sources': intake['contestant'].get('source_bindings') or [],
                    'claim_target': payload.get('claim_target'), 'claim_scope': payload.get('claim_scope')}, root)
    return {"port": "VerificationIntake", "intake": intake,
            "settings": dict({key: copy.deepcopy(payload.get(key)) for key in
                         ("parameters_source", "parameters_pointer", "parent_verification", "parent_transport", "claim_scope",
                          "claim_target", "certification_dependencies")}, target_lock=lock)}


def _check_target(payload, root):
    settings = payload['settings']
    binding = settings.get('target_lock')
    if not binding or not source_current(binding, root):
        raise ValueError('PRESERVE_PREPARED_VERIFICATION_TARGET: missing/stale target lock')
    locked = json.loads(resolve_path(binding['path'], root).read_text(encoding='utf-8'))
    state = payload.get('intake') or payload.get('admitted') or payload
    sources = (state.get('contestant') or {}).get('source_bindings') if 'intake' in payload else state.get('contestant_sources')
    for key, actual in (('authority', state.get('authority')), ('contestant_sources', sources or []),
                        ('claim_target', settings.get('claim_target')), ('claim_scope', settings.get('claim_scope'))):
        if locked.get(key) != actual:
            raise ValueError('PRESERVE_PREPARED_VERIFICATION_TARGET: changed ' + key)


def verification_admit(payload, *, root, runtime_python=None):
    if payload.get("port") != "VerificationIntake":
        raise ValueError("verification admission requires VerificationIntake")
    _check_target(payload, root)
    admitted = colosseum_translate_admit(payload["intake"], root=RUNTIME_ROOT, runtime_python=runtime_python)
    return {"port": "VerificationAdmitted", "admitted": admitted,
            "settings": payload["settings"]}


def verification_trial(payload, *, root, runtime_python=None):
    if payload.get("port") != "VerificationAdmitted":
        raise ValueError("verification trial requires VerificationAdmitted")
    _check_target(payload, root)
    result = colosseum_trial(payload["admitted"], root=RUNTIME_ROOT, runtime_python=runtime_python)
    return {"port": "VerificationTrial", "trial": result,
            "authority": payload["admitted"]["authority"],
            "contestant_sources": payload["admitted"].get("contestant_sources") or [],
            "settings": payload["settings"]}


def verification_compare(payload, *, root, runtime_python=None):
    """Carry actual trial charts through matched Hessians; join their semantic IDs."""
    if payload.get("port") != "VerificationTrial":
        raise ValueError("verification comparison requires VerificationTrial")
    _check_target(payload, root)
    trial, authority, settings = payload["trial"], payload["authority"], payload["settings"]
    trial_source = _record(trial, root)
    pair = {"charts": [{"source": trial_source, "pointer": "/" + face}
                       for face in ("authority_chart", "comparison_chart")],
            "parameters_source": settings["parameters_source"],
            "parameters_pointer": settings.get("parameters_pointer") or ""}
    hessian = matched_chart_hessians(pair, root=RUNTIME_ROOT)
    result = {"port": "VerificationResult", "verification_complete": True,
              "trial_source": trial_source, "trial": trial, "hessian": hessian,
              "parameters_source": settings["parameters_source"],
              "parameters_pointer": settings.get("parameters_pointer") or "",
              "authority_digest": hashlib.sha256(json.dumps(authority, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
              "authority": copy.deepcopy(authority),
              "contestant_sources": payload.get("contestant_sources") or [],
              "certificate_scope": "DECLARED_EXECUTABLE_PREDICATES_AND_SUPPORT_FACE_NOT_WORLD_OR_SEMANTIC_ADEQUACY"}
    if hessian.get("verdict") != "MATCHED_SOURCE_BOUND_HESSIANS":
        return _apply_certification_boundary(dict(result, update_demands=[], certificate={"verdict": "SCOPED_CERTIFICATION_OPEN"},
                    residue=[{"operational_role": "construction_obligation", "required_relation": "DERIVE_COMMON_FACE_TRANSPORT"}]), settings, root)
    axes = hessian["axes"]
    incidence = {axis["id"]: sum(abs(x) for x in row)
                 for axis, row in zip(axes, hessian["delta_H"])}
    semantics = {member: edge for edge in trial["result_hyperedges"] for member in edge["members"]}
    rows = {x["resident_id"]: x for x in trial["comparison_scratchpad"]}
    unknown = set(settings.get("claim_scope") or []) - set(rows)
    if unknown:
        raise ValueError("claim_scope has unknown resident IDs: " + repr(sorted(unknown)))
    scope = settings.get("claim_scope") or list(rows)
    demands = []
    for identity, row in rows.items():
        if row["classification"] == "MATCHED_AND_WITNESSED":
            continue
        demands.append({"resident_id": identity, "operational_role": "construction_obligation",
                        "required_relation": "RECOVER_SOURCE_SUPPORTED_REALIZATION_OR_DISCRIMINATING_WITNESS",
                        "semantic_hyperedge": semantics[identity], "obligations": row["obligations"],
                        "incident_authority_hyperedges": [copy.deepcopy(edge) for edge in authority["specification"].get("hyperedges", []) if identity in edge.get("members", [])],
                        "hessian_row_absolute_sum": incidence[identity],
                        "patch_authority": "NOT_GRANTED_BY_CURVATURE_OR_THIS_VERIFICATION"})
    result["result_hyperedges"] = trial["result_hyperedges"]
    result["update_demands"] = demands
    result["response_incidence"] = incidence
    laws = trial["stages"]["law_trial"]
    debts = [x for x in trial["unresolved_debts"] if x["resident_id"] in scope]
    failed = [x for x in laws if x["resident_id"] in scope and not x["passed"]]
    open_scope = [identity for identity in scope if rows[identity]["classification"] != "MATCHED_AND_WITNESSED"]
    result["certificate"] = {
        "verdict": "SCOPED_EXECUTABLE_PREDICATES_PASSED" if not (debts or failed or open_scope or trial["quarantine"]) else "SCOPED_CERTIFICATION_OPEN",
        "claim_scope": scope, "excluded_residents": [identity for identity in rows if identity not in scope],
        "law_results": [x for x in laws if x["resident_id"] in scope],
        "unbound_obligations": debts, "open_residents": open_scope,
        "semantic_adequacy": "NOT_INFERRED_FROM_LAW_BINDING_OR_CLAIM_COUNT",
        "exclusions": ["unmeasured obligations", "world/scientific validation", "core promotion", "automatic patch execution"],
        "authority_digest": result["authority_digest"], "trial_source": trial_source}
    result["residue"] = copy.deepcopy(trial["residue"])
    parent = settings.get("parent_verification") or {}
    if parent:
        if not source_current(parent["source"], root):
            raise ValueError("parent_verification changed during execution")
        data = json.loads(resolve_path(parent["source"]["path"], root).read_text(encoding="utf-8"))
        prior = json_pointer(data, str(parent.get("pointer") or ""))
        same = (prior["authority_digest"] == result["authority_digest"] and
                prior["parameters_source"]["sha256"] == result["parameters_source"]["sha256"] and
                prior.get("parameters_pointer", "") == result["parameters_pointer"] and
                prior["hessian"].get("implementation") == hessian.get("implementation") and
                all(prior["trial"]["comparison_chart"][k] == trial["comparison_chart"][k] for k in ("axes", "gauge", "invariant")) and
                prior["hessian"].get("verdict") == "MATCHED_SOURCE_BOUND_HESSIANS")
        same = same and _current_response_face(prior, result, root)
        transport = None
        if settings.get("parent_transport"):
            transport = _parent_transport(prior, authority, result, settings["parent_transport"], root)
            same = transport["verdict"] == "EXACT_CURRENT_AUTHORITY_ACTION_TRANSPORT"
        if same:
            delta = [[x-y for x,y in zip(ra, rb)] for ra,rb in zip(hessian["delta_H"], prior["hessian"]["delta_H"])]
            result["reverification"] = {"verdict": "MATCHED_PARENT_RESPONSE", "parent": parent,
                                        "delta_H_new_minus_parent": delta,
                                        "frobenius_change": sum(x*x for row in delta for x in row)**0.5}
            if transport:
                result["reverification"]["transport"] = transport
        else:
            result["reverification"] = {"verdict": "NEEDS_AUTHORITY_OR_ACTION_TRANSPORT", "parent": parent,
                                        "operational_role": "construction_obligation"}
            result["certificate"]["verdict"] = "SCOPED_CERTIFICATION_OPEN"
            result["residue"].append("parent and successor require explicit authority/action transport")
            if transport:
                result["reverification"]["transport"] = transport
                result["residue"].append(transport)
    return _apply_certification_boundary(result, settings, root)

"""Source-backed workflow joins. ENGINE carries evidence; it is not an executor.

These functions recover recorded relations and transport checked work, not
natural-language entailment or arbitrary program synthesis.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from .runtime_contracts import (content_digest, file_digest, json_pointer,
                                resolve_path, source_current, contract_residue, runtime_contract_packets)

RUNTIME_ROOT = Path(__file__).resolve().parents[3]


def project_work_cone(boundary, *, root, runtime_root=RUNTIME_ROOT, contracts=()):
    """Project exact incident sources, without widening the write aperture.

    Serena receives source/symbol coordinates; execution receives the existing
    boundary. A bundled source maps to the shared project only at equal bytes.
    No directory search, project switch or new Serena process is implied.
    """
    root, runtime_root = Path(root).resolve(), Path(runtime_root).resolve()
    targets, residue = [], []
    def add(binding, symbol=None, role="DECLARED_TARGET"):
        path = resolve_path(binding["path"], root)
        key = (str(path), symbol)
        if any((row["source"]["path"], row.get("symbol")) == key for row in targets):
            return
        if not path.is_file() or (binding.get("sha256") and not source_current(binding, root)):
            residue.append({"relation": "RECOVER_CURRENT_SOURCE", "source": dict(binding)})
            return
        source = {"path": str(path), "sha256": file_digest(path)}
        counterpart = path
        if not path.is_relative_to(root) and path.is_relative_to(runtime_root):
            counterpart = root / path.relative_to(runtime_root)
        mapped = (counterpart.is_relative_to(root) and counterpart.is_file()
                  and file_digest(counterpart) == source["sha256"])
        row = {"source": source, "role": role, "symbol": symbol,
               "mapping": "IDENTICAL_BYTES" if mapped else "NEEDS_SOURCE_TRANSPORT"}
        if mapped:
            relative = counterpart.relative_to(root).as_posix()
            row["serena_call"] = {"tool": "find_symbol" if symbol else "get_symbols_overview",
                "arguments": dict(relative_path=relative, **(
                    {"name_path_pattern": symbol.replace("::", "/").replace(".", "/"), "include_body": False}
                    if symbol else {}))} if counterpart.suffix == ".py" else {
                        "tool": "search_for_pattern", "arguments": {
                            "relative_path": relative, "substring_pattern": ".+", "max_answer_chars": 4000}}
        else:
            residue.append({"relation": "BIND_SERENA_PROJECT_COUNTERPART", "source": source})
        targets.append(row)
    for path in boundary.get("admitted_files") or []:
        add({"path": path})
    for packet in contracts:
        for step in (packet.get("mechanism") or {}).get("steps") or []:
            source = step.get("implementation")
            if isinstance(source, dict) and source.get("path"):
                add(source, step.get("symbol"), "EXECUTABLE_DEPENDENCY_NOT_EDIT_AUTHORITY")
    return {"schema": "pie-work-cone-v0.1", "cell_identity": boundary.get("active_cell_identity"),
        "scope": boundary.get("scope"), "source_aperture_id": boundary.get("projection_source_aperture_id"),
        "serena": {"endpoint": "http://127.0.0.1:9121/mcp", "project": "PIE_v1.0",
                   "connection": "EXISTING_SHARED_SINGLETON", "targets": targets},
        "executor": {"admitted_files": list(boundary.get("admitted_files") or []),
                     "declared_output_files": list(boundary.get("declared_output_files") or [])},
        "qwen": {"component_identities": [packet["identity"] for packet in contracts if packet.get("identity")],
                 "role": "ADMITTED_COMPONENT_COORDINATES_NOT_EXECUTION_AUTHORITY"},
        "verification": {"affected_interfaces": list(boundary.get("affected_interfaces") or [])},
        "residue": residue, "authority": "RETRIEVAL_PROJECTION_NOT_EXECUTION_OR_EDIT_ADMISSION"}


def construction_context(context, *, root):
    """Consume one explicitly selected checked proposal, not its label.

    The caller still binds the target intake and current execution authority.
    Existing forcing/constructor checks decide applicability; this is transport.
    """
    from .modular_operations import bind_generated_proposals
    source = context.get("construction_source")
    if not source:
        return dict(context)
    bindings, residue = bind_generated_proposals([{"proposal": {"construction_source": source}}], root=root)
    if residue or len(bindings) != 1:
        raise ValueError("NEEDS_CONSTRUCTION_BINDING: " + "; ".join(residue or ["select one current proposal"]))
    binding = bindings[0]
    if context.get("construction") and context["construction"] != binding["construction"]:
        raise ValueError("construction_source conflicts with supplied construction")
    # The downstream constructor requires an identity. Derive its missing
    # coordinate only after checking the bound proposal; never patch its source.
    # Existing source-bound aliases remain compatible, not proof of equality.
    if not binding["construction"].get("identity"):
        binding["construction"]["identity"] = _checked_construction_coordinate(binding)
    parts = {part["identity"]: part for part in runtime_contract_packets(context,root=root)}
    for part in binding["runtime_contracts"]:
        if part["identity"] in parts and parts[part["identity"]] != part:
            raise ValueError("construction_source conflicts with supplied component")
        parts[part["identity"]] = part
    return dict(context, construction=binding["construction"], runtime_contracts=list(parts.values()))


def _bound_object(binding, root):
    if not source_current(binding, root):
        raise ValueError("source absent/stale: " + str(binding.get("path")))
    path = resolve_path(binding["path"], root)
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("workflow source exceeds 16 MiB")
    value = json.loads(path.read_text(encoding="utf-8"))
    return json_pointer(value, binding.get("pointer", ""))


def check_evidence_manifest(payload, *, root, runtime_python=None):
    """Check a sealed exchange result without inventing executable ancestry.

    The native executor retains this readout; it does not acknowledge an old
    cell, complete a worker claim, or certify the assertions in the artifacts.
    v0.1's artifacts/parent seals are immutable, dependencies are live checks.
    Parent bytes are checked once, not their recursive dependency closure.
    """
    source = dict(payload["manifest_source"])
    manifest = _bound_object(source, root)
    if not isinstance(manifest, dict) or manifest.get("schema") != "pie-lane-exchange-v0.1":
        raise ValueError("bind a supported sealed exchange manifest")
    if not isinstance(manifest.get("artifacts"), list) or not manifest["artifacts"]:
        raise ValueError("evidence manifest needs actual artifact bindings")
    rows = []
    for group in ("artifacts", "parents", "dependencies"):
        members = manifest.get(group, [])
        if not isinstance(members, list) or len(members) > 1024:
            raise ValueError("invalid or oversized manifest binding group")
        for member in members:
            if not isinstance(member, dict):
                raise ValueError("invalid manifest binding")
            raw, expected = member.get("path"), member.get("sha256")
            if (not isinstance(raw, str) or not raw or not Path(raw).is_absolute()
                    or not isinstance(expected, str) or len(expected) != 64
                    or any(c not in "0123456789abcdef" for c in expected)):
                raise ValueError("v0.1 bindings require absolute paths and lowercase SHA-256")
            path = resolve_path(raw, root)
            try:
                with path.open("rb") as stream:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
            except OSError:
                actual = None
            current = actual == expected
            kind = "reference" if group == "dependencies" else "receipt"
            status = ("CURRENT" if current else "REVIEW_REQUIRED" if kind == "reference"
                      else "MISSING_RECEIPT" if actual is None else "WRONG_HASH")
            rows.append({"group": group, "binding_kind": kind, "path": raw,
                         "expected_sha256": expected, "actual_sha256": actual,
                         "role": member.get("role"), "status": status})
    failures = [row for row in rows if row["binding_kind"] == "receipt" and row["status"] != "CURRENT"]
    review = [row for row in rows if row["binding_kind"] == "reference" and row["status"] != "CURRENT"]
    return {"port": "EvidenceManifestReadout", "evidence_checked": True,
            "manifest_source": source, "checked_bindings": rows,
            "receipt_integrity": not failures, "live_references_current": not review,
            "verdict": "RECEIPT_INTEGRITY_OPEN" if failures else "REVIEW_REQUIRED" if review else "BYTE_BINDINGS_CURRENT",
            "parent_scope": "IMMEDIATE_PARENT_MANIFEST_BYTES_NOT_TRANSITIVE_CLOSURE",
            "execution_authorized": False, "historical_cell_acknowledged": False,
            "claim_completed": False, "promotion_requested": False,
            "certificate_scope": "EVIDENCE_BYTE_CHECK_NOT_SEMANTIC_OR_TASK_COMPLETION_CERTIFICATION"}


def recover_workflow_lineage(payload, *, root, runtime_python=None):
    """Recover exact pile hyperedges and selected declared component contracts."""
    pile_ref = dict(payload["pile_source"])
    pile = _bound_object(pile_ref, root)
    residents = {row["id"] for row in pile["residents"]}
    if not residents or len(residents) != len(pile["residents"]):
        raise ValueError("lineage requires distinct resident IDs")
    mappings = []
    for index, edge in enumerate(pile.get("hyperedges") or []):
        if len(edge.get("members") or []) < 2 or not set(edge["members"]) <= residents:
            raise ValueError("unbound pile relation")
        if not edge.get("joint_obligations"):
            raise ValueError("pile relation lacks joint obligations")
        mappings.append({"source": dict(pile_ref, pointer=pile_ref.get("pointer", "") + "/hyperedges/" + str(index)),
                         "relation": copy.deepcopy(edge),
                         "authority": "RECORDED_PILE_RELATION_NOT_SEMANTIC_ENTAILMENT"})
    if not mappings:
        raise ValueError("pile contains no recoverable joint relation")
    registry_ref = payload.get("registry_source") or {
        "path": str(RUNTIME_ROOT / "PIE_v2.0/Fin/spec/tool_operations_v0_1.json"),
        "sha256": file_digest(RUNTIME_ROOT / "PIE_v2.0/Fin/spec/tool_operations_v0_1.json")}
    registry = _bound_object(registry_ref, root)
    selected = list(payload.get("operation_ids") or [])
    if not selected or len(selected) != len(set(selected)) or len(selected) > 16:
        raise ValueError("select one to sixteen distinct declared operations")
    contracts = []
    for identity in selected:
        matches = [(i, row) for i, row in enumerate(registry["operations"]) if row["identity"] == identity]
        if len(matches) != 1:
            raise ValueError("operation not uniquely declared: " + str(identity))
        index, row = matches[0]
        steps, interfaces = row.get("components") or [], row.get("interfaces") or []
        if not steps or len(interfaces) != len(steps)-1:
            raise ValueError("operation lacks an executable component/interface declaration")
        implementations = []
        for component in steps:
            path = resolve_path(component["implementation"], RUNTIME_ROOT)
            if not path.is_file() or not path.is_relative_to(RUNTIME_ROOT):
                raise ValueError("component implementation missing/outside declared runtime")
            implementations.append({"path": str(path), "sha256": file_digest(path), "symbol": component["symbol"]})
        for i, edge in enumerate(interfaces):
            if edge["output_port"] != steps[i]["output_port"] or edge["input_port"] != steps[i+1]["input_port"]:
                raise ValueError("operation interface ports are not bound")
        contracts.append({"source": dict(registry_ref, pointer="/operations/"+str(index)),
                          "identity": identity, "components": copy.deepcopy(steps),
                          "interfaces": copy.deepcopy(interfaces), "implementations": implementations,
                          "authority": "DECLARED_COMPOSITION_NOT_CURRENT_APPLICABILITY_OR_EXECUTION"})
    return {"port": "WorkflowLineage", "lineage_recovered": True,
            "lineage": {"mappings": [json.dumps(x, sort_keys=True) for x in mappings],
                        "contracts": [json.dumps(x, sort_keys=True) for x in contracts],
                        "source_artifacts": [str(resolve_path(pile_ref["path"], root)), str(resolve_path(registry_ref["path"], root))]},
            "pile_source": pile_ref, "registry_source": registry_ref,
            "certificate_scope": "RECOVERED_RECORDED_RELATIONS_AND_DECLARATIONS_NOT_SEMANTIC_OR_EXECUTION_CERTIFICATION"}


def lineage_from_return(binding, *, root):
    """Load the actual RecoverWorkflowLineage output, rejecting changed sources."""
    value = _bound_object(binding, root)
    if value.get("port") != "WorkflowLineage" or value.get("lineage_recovered") is not True:
        raise ValueError("lineage_source must select an actual WorkflowLineage output")
    for row in value["lineage"]["mappings"]:
        item = json.loads(row)
        if _bound_object(item["source"], root) != item["relation"]:
            raise ValueError("recovered lineage relation changed")
    for row in value["lineage"]["contracts"]:
        item = json.loads(row)
        declared = _bound_object(item["source"], root)
        if any(declared.get(key, []) != item[key] for key in ("components", "interfaces")):
            raise ValueError("recovered declaration changed")
        for source in item["implementations"]:
            if not source_current(source, root):
                raise ValueError("recovered implementation changed")
    return copy.deepcopy(value["lineage"])


def bind_work_return(engine, binding, consequence, *, root, witness_root):
    """Attach a real executor return atomically; never execute/advance a stage."""
    if engine.get("status") != "RUNNING" or binding.get("stage") != engine.get("current_stage"):
        raise ValueError("work binding does not name the running ENGINE stage")
    work_id, operation = str(binding.get("work_identity") or ""), str(binding.get("operation") or "")
    if not work_id or not operation:
        raise ValueError("work identity and expected operation are required")
    source = consequence.get("execution_witness") or {}
    path = resolve_path(source.get("path", ""), root)
    if not path.is_relative_to(Path(witness_root).resolve() / "forcing-returns"):
        raise ValueError("work witness is not in this backend's forcing-return store")
    observed = _bound_object(source, root)
    if path.stem != content_digest(observed):
        raise ValueError("work witness content identity mismatch")
    if observed.get("passed") is not True or not observed.get("actual_results"):
        raise ValueError("work needs a passing actual executor return")
    for key in ("contract_identity", "request_digest", "observed_values", "produced_artifacts", "construction_source"):
        if observed.get(key) != consequence.get(key):
            raise ValueError("work consequence does not match witness: " + key)
    if binding.get("construction_source") and binding["construction_source"] != observed.get("construction_source"):
        raise ValueError("work return does not match the expected construction source")
    if not str(observed["contract_identity"]).startswith(operation + "::"):
        raise ValueError("work operation and executed contract differ")
    record = {"work_identity": work_id, "stage": binding["stage"], "operation": operation,
              "executor_kind": "SOURCE_CHECKED_RUNTIME_CONTRACT", "execution_witness": dict(source),
              "request_digest": observed["request_digest"], "contract_identity": observed["contract_identity"],
              "result_source": {"source": dict(source), "pointer": "/actual_results"},
              "evidence_kind": "ACTUAL_TOOL_RETURN_NOT_STAGE_PROSE", "passed": True}
    outputs = observed.get("produced_artifacts") or []
    if not all(isinstance(row, dict) and source_current(row, root) for row in outputs):
        raise ValueError("work produced artifact is absent/stale")
    record["produced_artifacts"] = copy.deepcopy(outputs)
    if observed.get("construction_source"):
        selected = construction_context({"construction_source": observed["construction_source"]}, root=root)
        if selected["construction"]["identity"] != observed["contract_identity"]:
            raise ValueError("work return is not the selected construction")
        record["construction_source"] = copy.deepcopy(observed["construction_source"])
    prior = (engine.get("work_returns") or {}).get(work_id)
    if prior and prior != record:
        raise ValueError("work identity already bound to a different consequence")
    engine.setdefault("work_returns", {})[work_id] = record
    return copy.deepcopy(record)


def materialize_generated_proposals(faces, *, admitted_sources, root, output_root, source_coordinates=None):
    """Lift ONLY explicitly admitted typed construction records, not ancestry.

    A decoded face may reference one admitted construction template via its
    trained continuation.target_path, or provide construction_source directly.
    The deterministic carrier supplies hashes and immutable output identities.
    Ordinary code/prose references remain advisory. Missing glue is not invented.
    """
    admitted = {str(resolve_path(s["path"], root)): s for s in admitted_sources if source_current(s, root)}
    outputs, residue = [], []
    for face in faces:
        proposal = face.get("proposal") or {}
        if proposal.get("construction_source"):
            outputs.append(copy.deepcopy(face))
            continue  # Existing strict consumer checks this already materialized form.
        continuation = proposal.get("continuation") or {}
        target = continuation.get("target_path")
        if not target:
            residue.append("NEEDS_CONSTRUCTION_SOURCE: decoded proposal has no source target")
            continue
        coordinate_bound = (source_coordinates or {}).get(str(target))
        path = resolve_path((coordinate_bound or {}).get("path", str(target)), root)
        bound = admitted.get(str(path))
        if coordinate_bound is not None and bound != coordinate_bound:
            bound = None  # A compact coordinate cannot introduce another source.
        if not bound:
            residue.append("NEEDS_CONSTRUCTION_ADMISSION: " + str(target))
            continue
        try:
            value = _bound_object(bound, root)
            if value.get("schema") != "pie-construction-proposal-v0.1":
                raise ValueError("ancestry reference is not a typed construction proposal")
            parts = []
            for part_ref in value["part_sources"]:
                part = _bound_object(part_ref, root)
                if contract_residue(part, root):
                    raise ValueError("construction part has unbound contract dependencies")
                parts.append(part)
            construction = copy.deepcopy(value["construction"])
            if not parts or construction["parts"] != [part["identity"] for part in parts]:
                raise ValueError("construction part order mismatch")
            steps = [s for p in parts for s in p["mechanism"]["steps"]]
            edges = construction.get("interfaces") or []
            if len(edges) != len(steps)-1:
                raise ValueError("missing witnessed construction glue")
            for i, edge in enumerate(edges):
                if (edge.get("from") != steps[i]["identity"] or edge.get("to") != steps[i+1]["identity"]
                        or edge.get("output_port") != steps[i]["output_port"]
                        or edge.get("input_port") != steps[i+1]["input_port"]
                        or not source_current(edge.get("witness") or {}, root)):
                    raise ValueError("unbound construction interface")
            construction["witnesses"] = [dict(bound), *construction.get("witnesses", [])]
            record = {"schema": value["schema"], "part_sources": copy.deepcopy(value["part_sources"]),
                      "construction": construction, "origin": {"admitted_source": dict(bound),
                      "decoded_face_digest": content_digest(face), "evidence_rank_delta": 0}}
            folder = Path(output_root)
            folder.mkdir(parents=True, exist_ok=True)
            encoded = (json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)+"\n").encode()
            target_file = folder / (content_digest(record)+".json")
            if target_file.exists() and target_file.read_bytes() != encoded:
                raise ValueError("construction content-address collision")
            if not target_file.exists():
                with target_file.open("xb") as stream:
                    stream.write(encoded)
            mapped = copy.deepcopy(face)
            mapped["proposal"]["construction_source"] = {"path": str(target_file.resolve()), "sha256": file_digest(target_file)}
            outputs.append(mapped)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            residue.append("NEEDS_CONSTRUCTION_BINDING: " + str(error))
    return outputs, residue


def _checked_construction_coordinate(binding):
    """Content coordinate of checked work, not its alias or witness location.

    Ordered part contracts and all other construction fields remain incident.
    Copying/renaming a proposal cannot change this coordinate by itself; changing
    the checked parts or glue does. Source bindings still carry its authority.
    """
    body = {key: value for key, value in binding["construction"].items()
            if key not in {"identity", "witnesses"}}
    return "pie-construction::" + content_digest({"construction": body,
        "ordered_part_digests": [content_digest(part) for part in binding["runtime_contracts"]]})


def propose_construction(payload, *, root, runtime_python=None, runtime_services=None):
    """Use the already resident pair, then materialize its admitted typed face.

    This produces proposals only. It does not certify an unknown mapping or
    execute the proposed construction. No new model instance is loaded.
    """
    from dataclasses import asdict
    from factorio_factory.guard_array import CellProblem
    from .modular_operations import bind_generated_proposals
    sources = payload.get("construction_sources") or []
    if not sources or len(sources) > 16:
        raise ValueError("bind one to sixteen current construction sources")
    for source in sources:
        if _bound_object(source, root).get("schema") != "pie-construction-proposal-v0.1":
            raise ValueError("generation requires admitted typed construction sources")
    signature = content_digest(sources)
    # Generated templates live outside the field, often behind long host paths
    # and two hashes. Copying these repeatedly exhausted the resident decode
    # budget. Coordinates are local to this current admitted source map only.
    coordinates = {"construction-source-"+str(i)+".json": s for i,s in enumerate(sources)}
    primary = next(iter(coordinates))
    cell = CellProblem(cell_id="construction-generation::"+signature[:24],
        pressure_id="construction-pressure::"+signature[:24], kind="PIE_DERIVATION_CONTINUATION",
        payload={"construction_reference_language":"pie-admitted-construction-reference-v0.1",
                 "current_artifact":{"source_ref":"CURRENT_ARTIFACT","path":primary},
                 "structural_context":{"witnessed_edges":[{"relation":"EXPLICIT_REFERENCE",
                    "source_ref":"CURRENT_ARTIFACT", "target_path":coordinate} for coordinate in coordinates]},
                 "reference_contract":"emit CURRENT_ARTIFACT plus an exact admitted target_path; deterministic construction binding resolves hashes after decoding",
                 "admitted_construction_sources":[dict(s, path=coordinate) for coordinate,s in coordinates.items()]},
        model_dimension=2, world_discriminable_keys=())
    services = runtime_services or {}
    generated = services["resident_qwen"].run(cell)
    faces = [asdict(face) for face in generated.get("faces", [])]
    # Q_sys supplies constraints; it is not promoted into an executable proposer.
    domain_faces = [face for face in faces if face.get("guard_role") == "Q_dom"]
    system_withheld = any(face.get("guard_role") == "Q_sys" and
        (face.get("proposal") or {}).get("constraint") == "WITHHOLD" for face in faces)
    if system_withheld:
        domain_faces = []
    materialized, residue = materialize_generated_proposals(domain_faces,
        admitted_sources=sources, root=root, output_root=Path(services["run_root"])/"construction-proposals",
        source_coordinates=coordinates)
    bindings, binding_residue = bind_generated_proposals(materialized, root=root)
    # These are alternative input bindings, not permission or automatic execution.
    execution_candidates = [{"construction_identity": binding["construction"].get("identity") or _checked_construction_coordinate(binding),
        "construction_coordinate": _checked_construction_coordinate(binding),
        "declared_identity": binding["construction"].get("identity"),
        "context": {"construction_source": binding["source"]},
        "requires": ["target intake", "current execution_authorized=true"],
        "role": "CHECKED_PROPOSAL_NOT_EXECUTED"} for binding in bindings]
    output_root = (Path(services["run_root"])/"construction-proposals").resolve()
    produced = [face["proposal"]["construction_source"] for face in materialized
        if resolve_path(face["proposal"]["construction_source"]["path"], root).parent == output_root]
    return {"port":"ConstructionProposals", "proposal_processed":True,
            "admitted_source_coordinates":coordinates,
            "qwen_faces_generated":bool(faces), "faces":faces, "materialized_faces":materialized,
            "construction_bindings":bindings, "construction_binding_count":len(bindings),
            "execution_candidates": execution_candidates, "produced_artifacts": produced,
            "emission_errors":generated.get("emission_errors") or [],
            "residue":[*generated.get("residue", []), *residue, *binding_residue,
                *(["rho_qsys_withheld_construction"] if system_withheld else [])],
            "evidence_rank_delta":0,"execution_authorized":False,
            "certificate_scope":"ACTUAL_GENERATION_AND_CHECKED_MATERIALIZATION_NOT_PROPOSED_CONSTRUCTION_EXECUTION"}

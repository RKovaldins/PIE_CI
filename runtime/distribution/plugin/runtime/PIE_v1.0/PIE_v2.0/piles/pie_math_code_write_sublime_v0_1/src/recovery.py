"""Source-bound recovery glue for generic raw prose and actual consequences.

No phrase matching, answer key or synthesized evidence. Generation uses the
already running resident service (or an explicitly supplied in-process slot).
Local recovery loads the actual PIE implementations and records their hashes.
The host binds input/source/receipt metadata; model semantics remain proposals.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import itertools
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


MODULES = {
    "semantic": "factorio_factory.semantic_packet",
    "understanding": "pie_runtime.recoverable_understanding",
    "discovery": "pie_runtime.research_discovery",
    "transport": "pie_runtime.readout_transport",
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def source(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical(value)
    if path.exists() and path.read_bytes() != data:
        raise FileExistsError("immutable evidence already exists: " + str(path))
    if not path.exists():
        path.write_bytes(data)
    return source(path)


class BackendClient:
    """The existing proxy's /status and /query protocol, without model startup.

    Native execution creates an owned cell just as the proxy does. This helper
    never closes another cell or starts/resumes an ENGINE. Callers must coordinate
    native calls; preparing/reading and actual execution stay separate.
    """
    def __init__(self, base_url=None, timeout=300.0):
        self.base_url = (base_url or os.environ.get("PIE_BACKEND_URL") or
                         "http://" + os.environ.get("PIE_ASSISTANT_HOST", "127.0.0.1") + ":" +
                         os.environ.get("PIE_ASSISTANT_PORT", "27632")).rstrip("/")
        url = urllib.parse.urlsplit(self.base_url)
        if url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("backend must be an explicitly selected local HTTP service")
        self.timeout = float(timeout)

    def request(self, method, path, payload=None):
        request = urllib.request.Request(self.base_url + path, method=method,
            data=None if payload is None else canonical(payload), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            body=error.read().decode("utf-8",errors="replace")
            raise RuntimeError("PIE backend returned "+str(error.code)+": "+body) from error

    def status(self):
        return self.request("GET", "/status")

    def execute(self, identity, schema, values, *, scope):
        return self.request("POST", "/query", {"question": identity, "scope": scope, "execute_tools": True,
            "context": {"compile_intake": True, "execution_authorized": True,
                        "intake": {"schema_id": schema, "values": values}}})


def runtime_root(root=None, backend_client=None):
    if root is not None:
        path = Path(root).resolve()
    elif os.environ.get("PIE_RUNTIME_ROOT"):
        path = Path(os.environ["PIE_RUNTIME_ROOT"]).resolve()
    else:
        status = (backend_client or BackendClient()).status()
        bindings = status.get("path_bindings") or {}
        bound = bindings.get("runtime_root") or bindings.get("pie_v1_root")
        if not bound:
            core = (status.get("system_reference") or {}).get("core") or {}
            bound = str(Path(core["path"]).parent.parent) if core.get("path") else None
        if not bound:
            raise ValueError("running backend exposes no actual runtime source root")
        path = Path(bound).resolve()
    if not (path / "PIE_v2.0/Fin/pie_runtime").is_dir():
        raise ValueError("runtime binding does not contain PIE native mechanisms")
    return path


def native_module(kind, *, root=None, backend_client=None):
    root = runtime_root(root, backend_client)
    fin = root / "PIE_v2.0/Fin"
    if str(fin) not in sys.path:
        sys.path.insert(0, str(fin))
    name = MODULES[kind]
    module = importlib.import_module(name)
    expected = fin / (name.replace(".", "/") + ".py")
    if Path(module.__file__).resolve() != expected.resolve():
        actual = source(module.__file__)
        declared = source(expected)
        if actual["sha256"] != declared["sha256"]:
            raise ValueError("native module was already imported from a different source version: " + name)
        # A local manuscript adapter may have imported the identical native
        # implementation first. Transport that source identity explicitly.
        actual["identical_source_transport"]={"declared_source":declared,"scope":"IDENTICAL_MODULE_BYTES; NO_RUNTIME_OR_OWNERSHIP_IDENTITY_ASSUMED"}
        return module, actual, root
    return module, source(expected), root


def _native_output(receipt, port):
    consequence = receipt.get("actual_consequence") or (receipt.get("routed_action") or {}).get("actual_consequence") or {}
    rows = consequence.get("actual_results")
    if isinstance(rows, list):
        hits = [row for row in rows if isinstance(row, dict) and row.get("port") == port]
        if len(hits) == 1:
            return hits[0]
    output = consequence.get("output")
    if isinstance(output, dict) and output.get("port") == port:
        return output
    # A proxy can aperture-limit inline output. Only its actual byte-bound
    # execution witness is read; model-generated paths never enter this route.
    witness = consequence.get("execution_witness")
    if isinstance(witness, dict) and witness.get("path") and witness.get("sha256"):
        if source(witness["path"])["sha256"] != witness["sha256"]:
            raise ValueError("native execution witness changed")
        whole = json.loads(Path(witness["path"]).read_text(encoding="utf-8-sig"))
        hits = [row for row in whole.get("actual_results", []) if isinstance(row, dict) and row.get("port") == port]
        if len(hits) == 1:
            return hits[0]
    return None


def _declared_worker_options(root):
    path = root / "PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
    registry = json.loads(path.read_text(encoding="utf-8-sig"))
    for operation in registry.get("operations", []):
        if operation.get("identity") == "SemanticPacketProposal":
            fields = (operation.get("intake") or {}).get("fields") or {}
            return fields.get("worker_options"), source(path)
    return None, source(path)


def propose(raw_text, purpose, out, *, role="generic", options=None,
            resident_slot=None, backend_client=None, root=None):
    """Automatically construct bindings from ordinary text and a receiving task.

    options may supply allowed_operations, required_channels, family, source_texts,
    previous_candidate/parent_candidate_digest, or worker_options. No expected
    answer or target category list is accepted. Rich worker options are passed
    only when currently declared, never silently downgraded to compact generation.
    """
    options = dict(options or {})
    allowed = {"allowed_operations", "required_channels", "family", "source_texts", "previous_candidate",
               "parent_candidate_digest", "worker_options", "task_id", "request_id"}
    if set(options) - allowed:
        raise ValueError("unknown generation inputs: " + ", ".join(sorted(set(options)-allowed)))
    if not isinstance(raw_text, str) or not raw_text.strip() or not isinstance(purpose, str) or not purpose.strip():
        raise ValueError("ordinary nonempty text and purpose required")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    task = {"task_id": options.get("task_id", "recovery::"+uuid.uuid4().hex), "role": role,
            "family": options.get("family", "generic_text_recovery"),
            "required_channels": options.get("required_channels", ["synthesis", "source_evidence"]),
            "allowed_operations": options.get("allowed_operations", []), "purpose": purpose}
    # JSON envelope makes source-pointer recovery executable, including raw TeX.
    input_ref = save(out / "INPUT.json", {"text": raw_text})
    sources = [dict(input_ref, source_id="input")]
    source_texts = [{"source_id": "input", "text": raw_text, "pointer": "/text"}]
    for index, row in enumerate(options.get("source_texts", [])):
        if not isinstance(row, dict) or set(row)-{"source_id", "text"} or not isinstance(row.get("text"), str):
            raise ValueError("additional admitted source text requires source_id and text only")
        source_id = row.get("source_id", "context_"+str(index))
        if source_id in {s["source_id"] for s in sources}:
            raise ValueError("source ids must be unique")
        ref = save(out / ("CONTEXT_"+str(index)+".json"), {"text": row["text"]})
        sources.append(dict(ref, source_id=source_id))
        source_texts.append({"source_id": source_id, "text": row["text"], "pointer": "/text"})
    packet = {"schema": "pie-semantic-generation-packet-v0.1", "packet_id": "packet::"+uuid.uuid4().hex,
              "task": task, "sources": sources, "source_text": source_texts}
    for key in ("previous_candidate", "parent_candidate_digest"):
        if key in options:
            packet[key] = options[key]
    packet_ref = save(out / "PACKET.json", packet)
    grant = {"generation_authorized": True, "packet_id": packet["packet_id"],
             "request_id": options.get("request_id", "user-authorized-generation::"+uuid.uuid4().hex)}
    values = {"packet_source": packet_ref, "authorization": grant}
    worker_options = options.get("worker_options")
    native_return, worker_return, provenance = None, None, {}
    try:
        if resident_slot is not None:
            native, module_ref, bound_root = native_module("semantic", root=root, backend_client=backend_client)
            worker = native.SemanticPacketWorker.from_resident_slot(resident_slot, **(worker_options or {}))
            worker_return = worker.generate(packet, authorization=grant)
            provenance.update(native_source=module_ref, route="EXISTING_IN_PROCESS_RESIDENT_SLOT")
        else:
            client = backend_client or BackendClient()
            bound_root = runtime_root(root, client)
            declaration, registry_ref = _declared_worker_options(bound_root)
            provenance.update(registry_source=registry_ref, route="EXISTING_RESIDENT_BACKEND")
            if worker_options:
                if declaration is None:
                    result = {"status": "NEEDS_BINDINGS", "missing": "native SemanticPacketProposal.worker_options declaration",
                              "requested_worker_options": worker_options, "packet_source": packet_ref,
                              "generation_invoked": False, "provenance": provenance}
                    save(out / "PROPOSAL.json", result)
                    return result
                values["worker_options"] = worker_options
            native_return = client.execute("SemanticPacketProposal", "pie.intake.semanticpacketproposal", values,
                                           scope="generic_semantic_"+digest(packet)[:24])
            save(out / "NATIVE_RETURN.json", native_return)
            actual = _native_output(native_return, "SemanticPacketProposalResult")
            if actual is None:
                result = {"status": "NEEDS_BINDINGS", "generation_invoked": None,
                          "missing": "SemanticPacketProposal returned no actual native worker result",
                          "native_return_source": source(out/"NATIVE_RETURN.json"), "packet_source": packet_ref}
                save(out / "PROPOSAL.json", result)
                return result
            worker_return = actual["worker_return"]
            provenance["native_produced_artifacts"] = actual.get("produced_artifacts", [])
        worker_ref = save(out / "RAW_WORKER_RETURN.json", worker_return)
        candidate = copy.deepcopy(worker_return.get("candidate"))
        candidate_ref = None
        if candidate is not None:
            # Only transport/provenance metadata are attached; generated channels,
            # claims, feedback and residue remain the model's actual bytes/data.
            receipt_id = "raw_generation_receipt"
            if receipt_id in {s.get("source_id") for s in candidate.get("sources", [])}:
                raise ValueError("model source id collides with reserved actual receipt binding")
            candidate.setdefault("sources", []).append(dict(worker_ref, source_id=receipt_id))
            candidate.setdefault("producer", {})["receipt_source_id"] = receipt_id
            candidate["producer"]["host_provenance_attachment"] = {"role": "RAW_RECEIPT_SOURCE_ONLY",
                    "original_candidate_sha256": digest(worker_return["candidate"])}
            candidate_ref = save(out / "CANDIDATE.json", candidate)
        result = {"schema": "generic-semantic-proposal-v0.1", "status": worker_return["status"],
                  "generation_invoked": worker_return["generation_invoked"], "candidate": candidate,
                  "candidate_source": candidate_ref, "raw_receipt_source": worker_ref, "packet_source": packet_ref,
                  "task": task, "provenance": provenance, "semantic_claims_verified": False,
                  "expected_answers_received": False}
    except Exception as error:
        result = {"schema": "generic-semantic-proposal-v0.1", "status": "GENERATION_OR_BINDING_ERROR",
                  "generation_invoked": worker_return.get("generation_invoked") if isinstance(worker_return, dict) else None,
                  "error": {"type": type(error).__name__, "message": str(error)}, "packet_source": packet_ref,
                  "provenance": provenance, "semantic_claims_verified": False}
    save(out / "PROPOSAL.json", result)
    return result


def receiver(raw_text, purpose, out, *, role="generic", options=None,
             resident_slot=None, backend_client=None, root=None):
    """Generate and recover a receiver-local proposal without expected labels."""
    result = propose(raw_text, purpose, out, role=role, options=options,
                     resident_slot=resident_slot, backend_client=backend_client, root=root)
    if result.get("candidate") is None:
        return result
    module, ref, _ = native_module("understanding", root=root, backend_client=backend_client)
    task = result["candidate"]["task"]
    boundary = {k: task[k] for k in ("task_id", "role", "family")}
    boundary["available_channels"] = list(result["candidate"]["channels"])
    recovered = module.recover_for_receiver(result["candidate"], boundary)
    joined = {"schema": "generic-receiver-recovery-v0.1", "proposal": result, "recovery": recovered,
              "receiver": boundary, "native_source": ref, "status": recovered["status"],
              "semantic_claims_verified": False, "interpretation_status": "MODEL_PROPOSAL_REQUIRING_EXECUTABLE_DISCRIMINATION"}
    save(Path(out)/"RECEIVER.json", joined)
    return joined


def research_discovery(case_source, out, *, root=None, backend_client=None, runtime_python=None):
    """Run actual existing four-stage abstraction/inversion/deletion/control path."""
    module, ref, bound_root = native_module("discovery", root=root, backend_client=backend_client)
    stages, value = [], {"case_source": case_source}
    for name in ("recover_discovery_input", "abstract_research_owner", "invert_research_owner", "discriminate_research_owner"):
        value = getattr(module, name)(value, root=bound_root, runtime_python=runtime_python)
        stages.append({"operation": name, "actual_output_sha256": digest(value)})
    result = {"native_source": ref, "stages": stages, "result": value,
              "scope": "ACTUAL_DECLARED_OWNER_FAMILY_NOT_ENGLISH_TRUTH"}
    save(out, result)
    return result


def readout_transport(case_source, out, *, root=None, backend_client=None):
    module, ref, bound_root = native_module("transport", root=root, backend_client=backend_client)
    result = module.readout_transport({"case_source": case_source}, root=bound_root)
    returned = {"native_source": ref, "actual_result": result}
    save(out, returned)
    return returned


def recover_categories(rows, out, *, observed_probes=None, root=None, backend_client=None, max_probes=12):
    """Recover finite operative classes and separating probes from actual returns.

    rows are {id, consequences:{probe_name:actual_json_value}, ancestry?:...}.
    No intended category/expected answer is an input. Native fibre witnesses are
    executed for every pair. Minimality is only over the supplied finite probe
    family; it grants no universal semantic equivalence or unseen consequence.
    """
    if not rows or len(rows) > 64 or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("bind 1..64 distinct actual consequence rows")
    probes = sorted(set.intersection(*(set(row["consequences"]) for row in rows)))
    if len(probes) > max_probes:
        raise ValueError("probe family exceeds explicit finite subset-search budget")
    module, ref, _ = native_module("understanding", root=root, backend_client=backend_client)
    # Only genuinely present channels enter comparisons. Missing is not a value.
    signatures = {row["id"]: [row["consequences"][p] for p in probes] for row in rows}
    groups = {}
    for row in rows:
        groups.setdefault(digest(signatures[row["id"]]), []).append(row["id"])
    selected = list(observed_probes or [])
    if any(p not in probes for p in selected):
        raise ValueError("selected probe was not actually executed for every candidate")
    pairs, separators = [], []
    for left, right in itertools.combinations(rows, 2):
        witness = module.audit_fibre(left["consequences"], right["consequences"],
            lambda value: [value[p] for p in selected], [lambda value, p=p: value[p] for p in probes])
        differing = [p for p in probes if canonical(left["consequences"][p]) != canonical(right["consequences"][p])]
        pairs.append({"left": left["id"], "right": right["id"], "native_readout": witness,
                      "actual_separators": differing})
        if differing:
            separators.append(set(differing))
    bases = []
    for size in range(len(probes)+1):
        for choice in itertools.combinations(probes, size):
            if any(set(base) <= set(choice) for base in bases):
                continue
            if all(set(choice)&witness for witness in separators):
                bases.append(list(choice))
    unresolved_pairs = [pair for pair in pairs if pair["actual_separators"] and not set(selected)&set(pair["actual_separators"])]
    gains = {p: sum(p in pair["actual_separators"] for pair in unresolved_pairs) for p in probes if p not in selected}
    max_gain = max(gains.values(), default=0)
    next_probes = sorted(p for p, gain in gains.items() if gain == max_gain and gain > 0)
    result = {"schema": "consequence-category-recovery-v0.1", "same_operation_classes": list(groups.values()),
              "real_separators": pairs, "ancestry_edges": [row.get("ancestry", []) for row in rows],
              "carried_residue": [{"kind": "FINITE_OBSERVATION_BOUNDARY", "description": "Unexecuted operations may separate every currently equivalent class."}],
              "minimal_separating_probe_sets": bases, "observed_probes": selected,
              "next_informative_probes": next_probes, "next_probe_pair_separation_gain": max_gain,
              "native_source": ref, "candidate_count": len(rows), "probe_count": len(probes),
              "scope": "ACTUAL_SUPPLIED_CONSEQUENCES; NO_PREASSIGNED_SEMANTIC_CATEGORIES",
              "semantic_owner_binding": "NEEDS_BINDINGS"}
    save(out, result)
    return result

from __future__ import annotations

"""Bounded PIE-v1 question routing with the resident Q_sys/Q_dom compute slot.

This is not a second warden and it is not a Factorio controller.  PIE v1 derives
one action class and one tool route from the current question.  The two Qwens
then emit non-authoritative faces for the same bounded development cell.  The
existing deterministic warden preserves the pair or carries its OR; no generated
face becomes evidence and no Factorio action is sent from this runtime.
"""

import hashlib
import importlib.util
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from factorio_factory.dual_qwen_lineage import (
    ActiveDualQwenPair,
    resolve_active_dual_qwen_pair,
)
from factorio_factory.guard_array import (
    CellProblem,
    GuardFace,
    GuardPairHarness,
    PreWorldDecision,
    digest,
)
from factorio_factory.guard_memory import GuardWorldLedger
from factorio_factory.qwen_guard import load_resident_qwen_pair

from .derivation_atlas import DerivationAtlasMonitor, PIEDerivationAtlas
from .runtime_contracts import normalized_identity, producer_outputs, content_digest, contract_residue, source_current, runtime_contract_packets
from .obligation_intake import compile_intake
from .modular_operations import execute_step, transport_cached, bind_generated_proposals
from .workflow_runtime import materialize_generated_proposals, project_work_cone, construction_context
from .forcing_map import configured_solver_python, construction_request, construct_composition, bind_constructed_contract, matched_chart_hessians, protected_projection_source, recover
from .lemma_cache import (
    HexDecLemmaCache,
    LemmaHit,
    compact_certified_route,
    obstruction_signature,
)


HERE = Path(__file__).resolve()
FIN_ROOT = HERE.parents[1]
V2_ROOT = FIN_ROOT.parent
RUNTIME_V1_ROOT = V2_ROOT.parent
FIELD_V1_ROOT = Path(os.environ.get('PIE_REPOSITORY_ROOT') or RUNTIME_V1_ROOT).resolve()
PIE_V1_ROOT = FIELD_V1_ROOT
DEFAULT_ACTIVE_MANIFEST = FIN_ROOT / "models" / "pie-development-dual-qwen-active.json"
DEFAULT_RUN_ROOT = FIN_ROOT / "runs" / "pie_development_assistant_v0_1"
DEFAULT_SORT_RECEIPT = (
    PIE_V1_ROOT / "runs" / "pie_repository_sort_v0_4"
    / "pie_repository_sort_receipt_v0_4.json"
)
MAX_QUESTION_BYTES = 16 * 1024
MAX_CONTEXT_BYTES = 32 * 1024
MAX_LIST_ITEMS = 24
MAX_TEXT_CHARS = 2048


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load PIE v1 module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _qwen_route_view(route: Mapping[str, Any]) -> dict[str, Any]:
    """Project a PIE proof body to the boundary a generator may inspect.

    The full routed receipt remains durable outside the model.  The Qwens see
    only the current obstruction, the seated action route, and the residue
    needed to propose the next face; they do not ingest the proof transcript.
    """
    translation = route.get("translation") or {}
    failure = route.get("failure") or {}
    pressure = failure.get("compiled_next_pressure") or {}
    witness = pressure.get("construction_witness") or {}
    tool_route = route.get("tool_route") or {}
    active = route.get("active_tool_return") or {}
    requested = [
        {
            "field_id": row.get("field_id"),
            "state": row.get("state"),
            "diagnostic": row.get("diagnostic"),
        }
        for row in (translation.get("requested_fields") or ())
        if row.get("diagnostic") != "SUFFICIENT"
    ][:12]
    return {
        "schema": route.get("schema"),
        "translation": {
            "verdict": translation.get("verdict"),
            "deepest_stage": translation.get("deepest_stage"),
            "unresolved_fields": requested,
            "residue": _bounded(translation.get("residue") or {}),
        },
        "failure": {
            "primary_obstruction": failure.get("primary_obstruction"),
            "next_action_class": failure.get("next_action_class"),
            "forced_roles": list(pressure.get("forced_roles") or ())[:8],
            "unclosed_residue": pressure.get("unclosed_residue"),
            "next_legality_pressure": pressure.get("next_legality_pressure"),
            "witness": {
                "route_id": witness.get("route_id"),
                "action_class": witness.get("action_class"),
                "realization_state": witness.get("realization_state"),
                "preserves_parent": witness.get("preserves_parent"),
            },
        },
        "tool_route": {
            "routed_surface": tool_route.get("routed_surface"),
            "verdict": tool_route.get("verdict"),
            "primitive": tool_route.get("primitive"),
            "executed_inline": tool_route.get("executed_inline"),
            "authoritative_scripts": list(tool_route.get("authoritative_scripts") or ())[:4],
            "carried_residue": list(tool_route.get("carried_residue") or ())[:8],
        },
        "active_tool_return": {
            "verdict": active.get("verdict"),
            "action_class": active.get("action_class"),
            "active_delta": active.get("active_delta"),
            "core_pull_up_verdict": active.get("core_pull_up_verdict"),
        },
    }


def _bounded(value: Any, *, depth: int = 0) -> Any:
    """Keep the active cell readable without returning complete tool transcripts."""
    if depth >= 7:
        return {"omitted": "depth_limit", "sha256": _sha(value)}
    if isinstance(value, Mapping):
        return {
            str(key): _bounded(item, depth=depth + 1)
            for key, item in list(value.items())[:MAX_LIST_ITEMS]
        }
    if isinstance(value, (list, tuple)):
        rows = [_bounded(item, depth=depth + 1) for item in value[:MAX_LIST_ITEMS]]
        if len(value) > MAX_LIST_ITEMS:
            rows.append({"omitted_items": len(value) - MAX_LIST_ITEMS, "sha256": _sha(value)})
        return rows
    if isinstance(value, str) and len(value) > MAX_TEXT_CHARS:
        return value[:MAX_TEXT_CHARS] + f"...<sha256:{hashlib.sha256(value.encode('utf-8')).hexdigest()}>"
    return value


def _validate_request(text: str, context: Mapping[str, Any]) -> None:
    if not text.strip():
        raise ValueError("development question is empty")
    if len(text.encode("utf-8")) > MAX_QUESTION_BYTES:
        raise ValueError(f"development question exceeds {MAX_QUESTION_BYTES} bytes")
    if len(_canonical(context).encode("utf-8")) > MAX_CONTEXT_BYTES:
        raise ValueError(f"development context exceeds {MAX_CONTEXT_BYTES} bytes")


class PIEV1QuestionRouter:
    """Use the seated v1 demand/action surfaces; never scan the repository."""

    def __init__(self, pie_root: Path = RUNTIME_V1_ROOT) -> None:
        self.pie_root = Path(pie_root).resolve(strict=True)
        orchestrator = self.pie_root / "orchestrator"
        self.translator = _load_module(
            orchestrator / "run_operational_demand_translation_v0_1.py",
            "pie_dev_runtime_translator_v0_1",
        )
        self.harness = _load_module(
            orchestrator / "run_honest_self_improvement_harness_v0_1.py",
            "pie_dev_runtime_harness_v0_1",
        )
        self.bridge = _load_module(
            orchestrator / "run_pie_actuation_bridge_v0_1.py",
            "pie_dev_runtime_actuation_v0_1",
        )
        self.active = _load_module(
            orchestrator / "pie_active_instantiation_common_v0_1.py",
            "pie_dev_runtime_active_v0_1",
        )
        self.request_aperture = _load_module(
            orchestrator / "run_pie_request_aperture_v0_1.py",
            "pie_dev_runtime_request_aperture_v0_1",
        )

    @staticmethod
    def _declared_inputs(context: Mapping[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for key, value in sorted(context.items()):
            rows.append({
                "input_id": f"development_context::{key}",
                "role": "evidence",
                "value": _bounded(value),
                "source": "caller_declared_context",
            })
        return rows

    @staticmethod
    def _active_summary(receipt: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if not receipt:
            return None
        return {
            "verdict": receipt.get("verdict"),
            "action_class": receipt.get("action_class"),
            "scripts_selected": [Path(str(row)).name for row in receipt.get("scripts_selected") or ()],
            "script_results": [
                {
                    "script": Path(str(row.get("script_path") or "")).name,
                    "return_code": row.get("return_code"),
                    "status": row.get("status"),
                    "named_outputs": [
                        {
                            "path": Path(str(item.get("path") or "")).name,
                            "verdict": item.get("verdict"),
                            "summary": item.get("summary"),
                        }
                        for item in (row.get("named_outputs") or ())[:4]
                    ],
                }
                for row in (receipt.get("script_results") or ())[:4]
            ],
            "active_delta": receipt.get("active_delta"),
            "core_pull_up_verdict": (
                (receipt.get("core_mechanism_pull_up_receipt") or {}).get("verdict")
            ),
        }

    def derive(
        self,
        question: str,
        context: Mapping[str, Any],
    ) -> dict[str, Any]:
        declared = self._declared_inputs(context)
        translation = self.translator.build_receipt(
            question,
            typed_declared_inputs=declared,
        )
        request_aperture = self.request_aperture.instantiate(question, translation)
        harness = self.harness.build_receipt(question, translation_receipt=translation)
        failure = harness.get("failure_reintegrate_receipt") or {}
        action_class = str(failure.get("next_action_class") or "")
        actuation = self.bridge.build_receipt(action_class, translation)
        return {
            "question": question,
            "translation": translation,
            "request_aperture": request_aperture,
            "failure": failure,
            "action_class": action_class,
            "actuation": actuation,
        }

    def execute(self, derived: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.active.run_follow_on(
            action_class=str(derived.get("action_class") or ""),
            actuation_receipt=derived.get("actuation") or {},
            translation_receipt=derived.get("translation") or {},
        )

    def render(
        self,
        derived: Mapping[str, Any],
        active_receipt: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        question = str(derived.get("question") or "")
        translation = derived.get("translation") or {}
        failure = derived.get("failure") or {}
        action_class = str(derived.get("action_class") or "")
        actuation = derived.get("actuation") or {}
        form = translation.get("translation_form") or {}
        requested_fields = [
            {
                "field_id": row.get("field_id"),
                "state": row.get("state"),
                "diagnostic": (row.get("realization_diagnostic") or {}).get("class"),
            }
            for row in (form.get("domain_fields") or ())
            if row.get("requested", True)
        ]
        execution = actuation.get("execution") or {}
        return {
            "schema": "pie-v1-bounded-development-route-v0.1",
            "question_sha256": hashlib.sha256(question.encode("utf-8")).hexdigest(),
            "translation": {
                "verdict": translation.get("verdict"),
                "deepest_stage": translation.get("deepest_stage"),
                "completion": form.get("completion"),
                "requested_fields": requested_fields[:MAX_LIST_ITEMS],
                "residue": (translation.get("residue_packet") or {}).get("indicators") or {},
            },
            "failure": {
                "primary_obstruction": failure.get("primary_obstruction"),
                "next_action_class": action_class,
                "compiled_next_pressure": _bounded(failure.get("compiled_next_pressure") or {}),
            },
            "tool_route": {
                "routed_surface": actuation.get("routed_surface"),
                "verdict": actuation.get("verdict"),
                "primitive": execution.get("primitive"),
                "executed_inline": execution.get("executed"),
                "authoritative_scripts": [
                    Path(str(row)).name for row in execution.get("authoritative_scripts") or ()
                ],
                "carried_residue": list(execution.get("carried_residue") or ())[:MAX_LIST_ITEMS],
            },
            "active_tool_return": self._active_summary(active_receipt),
        }

    def route(
        self,
        question: str,
        context: Mapping[str, Any],
        *,
        execute_tools: bool,
    ) -> dict[str, Any]:
        derived = self.derive(question, context)
        active_receipt = self.execute(derived) if execute_tools else None
        return self.render(derived, active_receipt)

    def dependency_paths(
        self,
        derived: Mapping[str, Any],
        active_receipt: Mapping[str, Any] | None,
    ) -> list[Path]:
        """Files whose change invalidates a cached route lemma."""
        values: list[str | Path] = []
        for module in (self.translator, self.harness, self.bridge, self.active):
            module_path = getattr(module, "__file__", None)
            if module_path:
                values.append(module_path)
        execution = (derived.get("actuation") or {}).get("execution") or {}
        values.extend(execution.get("authoritative_scripts") or ())
        if active_receipt:
            values.extend(active_receipt.get("scripts_selected") or ())
            values.extend(
                row.get("script_path")
                for row in (active_receipt.get("script_results") or ())
                if row.get("script_path")
            )
        return [Path(value).resolve() for value in values if value and Path(value).is_file()]


class DualQwenCPUSlot:
    """One resident generative slot; both faces remain non-authoritative."""

    def __init__(
        self,
        active_pair: ActiveDualQwenPair,
        *,
        run_root: Path,
        max_new_tokens: int = 768,
        temperature: float = 0.8,
    ) -> None:
        self.active_pair = active_pair
        self.q_sys, self.q_dom = load_resident_qwen_pair(
            base_model=active_pair.base_model,
            model_root=active_pair.model_root,
            training_root=active_pair.training_root,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            allow_unqualified=True,
        )
        self.memory = GuardWorldLedger(Path(run_root) / "qwen-cell-ledger.json")
        self.harness = GuardPairHarness(self.q_sys, self.q_dom, memory=self.memory)

    @staticmethod
    def _system_view(cell: CellProblem) -> CellProblem:
        if cell.kind == "PIE_DERIVATION_CONTINUATION":
            # This is the exact shared chart used by the role-separated atlas
            # SFT.  Role authority remains separated by the system prompt and
            # adapters; rewriting the payload here would make runtime OOD.
            return cell
        payload = cell.payload
        return CellProblem(
            cell_id=cell.cell_id,
            pressure_id=cell.pressure_id,
            kind=f"SYSTEM_FACET::{cell.kind}",
            payload={
                "scope": payload.get("scope"),
                "question": payload.get("question"),
                "pie_v1_route": payload.get("pie_v1_route"),
                "derivation_atlas": payload.get("derivation_atlas"),
                "authority": {
                    "generator_may_grade": False,
                    "generator_may_supply_evidence": False,
                    "generated_face_is_advisory": True,
                },
                "domain_context_sha256": _sha(payload.get("development_context") or {}),
            },
            model_dimension=cell.model_dimension,
            evidence=cell.evidence,
            gauge=cell.gauge,
            world_discriminable_keys=(),
        )

    @staticmethod
    def _domain_view(cell: CellProblem) -> CellProblem:
        return cell

    def run(self, cell: CellProblem) -> dict[str, Any]:
        bound = self.memory.bind(cell)
        faces: list[GuardFace] = []
        emission_errors: list[dict[str, Any]] = []
        for emitter, view in (
            (self.q_sys, self._system_view(bound)),
            (self.q_dom, self._domain_view(bound)),
        ):
            try:
                faces.append(GuardFace.from_mapping(emitter.emit(view)))
            except Exception as error:
                raw = str(getattr(emitter, "last_raw_decode", "") or "")
                emission_errors.append({
                    "guard_role": emitter.identity.role,
                    "error": type(error).__name__,
                    "message": str(error),
                    "raw_decode_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest() if raw else None,
                    "raw_decode_bytes": len(raw.encode("utf-8")),
                    # Full failure is retained in the transaction file.  The
                    # compact response strips this field so it cannot become a
                    # new context bomb for Codex.
                    "raw_decode": raw,
                })
        if emission_errors:
            return {
                "faces": tuple(faces),
                "decision": None,
                "emission_errors": emission_errors,
                "residue": [
                    f"rho_guard_emission::{row['guard_role']}::{row['error']}"
                    for row in emission_errors
                ],
            }
        pair = tuple(faces)
        decision = self.harness.warden.pre_world_cut(
            bound,
            pair,
            self.harness.identities,
            tau_paths={"g_R->g_W": "tau_R_to_W_v0_1", "g_G->g_W": "tau_G_to_W_v0_1"},
        )
        self.memory.record_open(decision)
        return {
            "faces": pair,
            "decision": decision,
            "emission_errors": [],
            "residue": list(decision.residue),
        }


class PIEDevelopmentAssistant:
    """Question-local PIE tool routing plus a persistent dual-Qwen CPU slot."""

    def __init__(
        self,
        *,
        active_manifest: Path = DEFAULT_ACTIVE_MANIFEST,
        run_root: Path = DEFAULT_RUN_ROOT,
        max_new_tokens: int = 768,
        temperature: float = 0.8,
        atlas_monitor_interval: float = 60.0,
        start_atlas_monitor: bool = True,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        report = progress or (lambda _stage: None)
        self.run_root = Path(run_root).resolve()
        self.run_root.mkdir(parents=True, exist_ok=True)
        report("LOADING_LEMMA_CACHE")
        self.lemma_cache = HexDecLemmaCache(self.run_root / "lemma-cache")
        core_path = RUNTIME_V1_ROOT / "core/TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW.txt"
        operator_path = RUNTIME_V1_ROOT / "operators/pie_main_operator_v1_17.py"
        self.system_reference = {
            "owner":"PIEplugin.BRAIN", "mode":"FROZEN_WITHIN_SERVICE_TRANSACTION",
            "core":{"path":str(core_path),"sha256":hashlib.sha256(core_path.read_bytes()).hexdigest()},
            "operators":{"path":str(operator_path),"sha256":hashlib.sha256(operator_path.read_bytes()).hexdigest()},
            "protected_model_source":protected_projection_source(),
            "coverage":["candidate_level_separation","description_execution_separation","returned_ancestry_before_enactment"],
        }
        _atomic_json(self.run_root / "system-reference" / (content_digest(self.system_reference)+".json"), self.system_reference)
        report("LOADING_DERIVATION_ATLAS")
        self.derivation_atlas = PIEDerivationAtlas(
            pie_root=PIE_V1_ROOT,
            atlas_root=self.run_root / "derivation-atlas",
            sort_receipt=DEFAULT_SORT_RECEIPT,
        )
        self.atlas_monitor = DerivationAtlasMonitor(
            self.derivation_atlas,
            interval_seconds=atlas_monitor_interval,
            # The on-disk atlas was loaded immediately above.  Do not block
            # service readiness on a redundant full scan of the same state.
            # The monitor begins delta detection after its normal interval.
            initial_delay_seconds=atlas_monitor_interval,
            on_delta=self._retain_atlas_delta,
        )
        report("VERIFYING_ACTIVE_QWEN_PAIR")
        self.active_pair = resolve_active_dual_qwen_pair(
            active_manifest,
            fin_root=FIN_ROOT,
        )
        report("LOADING_PIE_V1_ROUTER")
        self.router = PIEV1QuestionRouter()
        report("LOADING_DUAL_QWEN_CPU")
        self.cpu = DualQwenCPUSlot(
            self.active_pair,
            run_root=self.run_root,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
        )
        self._initialize_semantic_packets()
        if start_atlas_monitor:
            report("STARTING_DERIVATION_ATLAS_MONITOR")
            self.atlas_monitor.start()
        report("DEVELOPMENT_ASSISTANT_CONSTRUCTED")

    def _initialize_semantic_packets(self) -> None:
        """Attach bounded semantic work to the existing resident model lease."""
        import secrets
        import threading
        from factorio_factory.semantic_packet import SemanticPacketWorker

        self.semantic_packet_worker = SemanticPacketWorker.from_resident_slot(self.cpu)
        self._semantic_packet_lock = threading.RLock()
        self.packet_worker_token_file = self.run_root / "packet-worker-token"
        temporary = self.packet_worker_token_file.with_suffix(".pending")
        temporary.write_text(secrets.token_urlsafe(36) + "\n", encoding="utf-8")
        temporary.replace(self.packet_worker_token_file)

    def semantic_packet_status(self) -> dict[str, Any]:
        import factorio_factory.semantic_packet as implementation
        path = Path(implementation.__file__).resolve()
        return {
            "schema": "pie-semantic-packet-service-v0.1",
            "endpoint": "/packet-worker",
            "model_owner": "EXISTING_RESIDENT_PAIR",
            "shared_cell_effect": "NONE",
            "authority": "BOUNDED_ADVISORY_SYNTHESIS_ONLY",
            "token_file": str(self.packet_worker_token_file),
            "implementation": {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
        }

    def generate_semantic_packet(
        self, packet: dict[str, Any], authorization: dict[str, Any], *, worker_token: str
    ) -> dict[str, Any]:
        """Return an immutable worker receipt without opening a routed cell."""
        import hmac

        expected = self.packet_worker_token_file.read_text(encoding="utf-8").strip()
        if not worker_token or not hmac.compare_digest(str(worker_token), expected):
            raise PermissionError("A current owned packet-worker capability is required.")
        if not isinstance(packet, dict) or not isinstance(authorization, dict):
            raise ValueError("packet and authorization must be JSON objects")
        packet_id = packet.get("packet_id")
        request_id = authorization.get("request_id")
        if not isinstance(packet_id, str) or not packet_id or not isinstance(request_id, str) or not request_id:
            raise ValueError("packet_id and a current request_id are required")
        key = content_digest({"packet_id": packet_id, "request_id": request_id})
        request_digest = content_digest({"packet": packet, "authorization": authorization})
        receipt_path = self.run_root / "semantic-packet-returns" / (key + ".json")
        if not self._semantic_packet_lock.acquire(blocking=False):
            return {"status": "LEASE_BUSY", "candidate": None,
                    "residue": [{"kind": "worker_busy", "message": "A semantic job is already in flight."}],
                    "authority": "NO_WORLD_ACTION_AUTHORITY"}
        try:
            if receipt_path.exists():
                previous = json.loads(receipt_path.read_text(encoding="utf-8"))
                if previous.get("request_digest") != request_digest:
                    return {"status": "REFUSED", "candidate": None,
                            "residue": [{"kind": "request_conflict", "message": "This packet/request identity already binds different bytes."}],
                            "authority": "NO_WORLD_ACTION_AUTHORITY"}
                result = dict(previous["worker_return"])
                result["served_from_receipt"] = True
            else:
                result = self.semantic_packet_worker.generate(packet, authorization=authorization)
                if result.get("status") in {"LEASE_BUSY", "REFUSED"}:
                    # Admission did not generate a candidate. Retain this attempt,
                    # while allowing the same bound request to try once admitted.
                    import time
                    receipt_path = receipt_path.with_name(
                        receipt_path.stem + ".attempt-" + str(time.time_ns()) + ".json"
                    )
                _atomic_json(receipt_path, {
                    "schema": "pie-semantic-packet-worker-receipt-v0.1",
                    "request_digest": request_digest,
                    "packet_id": packet_id,
                    "request_id": request_id,
                    "worker_return": result,
                    "active_cell_mutation": "NOT_IN_THIS_EXECUTION_PATH",
                    "authority": "RAW_ADVISORY_WORKER_RESULT_NOT_WORLD_EXECUTION",
                })
            result["execution_witness"] = {
                "path": str(receipt_path),
                "sha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
                "pointer": "/worker_return",
            }
            return result
        finally:
            self._semantic_packet_lock.release()

    def _retain_atlas_delta(self, delta) -> dict:
        changed = list(delta.added + delta.modified + delta.deleted)
        invalidation = self.lemma_cache.invalidate_changed(changed, source_root=PIE_V1_ROOT)
        head = {"schema":"pie-runtime-affected-head-v0.1", "generated_at":delta.generated_at,
                "changed":changed, "affected":list(delta.affected), "cache":invalidation,
                "coordinate_changes":delta.coordinate_changes,
                "system_reference_digest":content_digest(getattr(self,"system_reference",{}))}
        _atomic_json(self.run_root / "affected-head.json", head)
        return head

    def status(self) -> dict[str, Any]:
        active_path = self.run_root / "active-cell.json"
        active_cell = None
        if active_path.is_file():
            try:
                active_cell = json.loads(active_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                active_cell = {"state": "UNREADABLE"}
        return {
            "schema": "pie-development-assistant-status-v0.1",
            "path_bindings": {"pie_v1_root": str(FIELD_V1_ROOT), "workspace_root": str(FIELD_V1_ROOT / "PIE_v2.0"), "runtime_root": str(RUNTIME_V1_ROOT), "run_root": str(self.run_root), "bundle_sha256": os.environ.get("PIE_BUNDLE_DIGEST")},
            "pid": os.getpid(),
            "state": "READY",
            "pie_core": "TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW",
            "legacy_router_core": "v0.34 inherited actuation; v0.36 task-relative recovery retained; v0.37 binds the existing finite projection constructor into the core owner",
            "recoverable_understanding": self.semantic_packet_status(),
            "system_reference": getattr(self,"system_reference",None),
            "qwen_generation": self.active_pair.generation_id,
            "active_manifest_sha256": self.active_pair.manifest_sha256,
            "roles": {
                role: {
                    "adapter_sha256": row["adapter_sha256"],
                    "training_manifest_sha256": row["training_manifest_sha256"],
                }
                for role, row in self.active_pair.role_artifacts.items()
            },
            "factorio_world_attached": False,
            "tool_policy": "one PIE-derived action class; only its seated route may execute",
            "lemma_cache": self.lemma_cache.status(),
            "derivation_atlas": self.derivation_atlas.status(),
            "derivation_atlas_monitor": self.atlas_monitor.status(),
            "active_cell": {
                "cell_id": active_cell.get("cell_id"),
                "state": active_cell.get("state"),
            } if active_cell else None,
        }

    def close(self) -> None:
        self.atlas_monitor.stop()

    @staticmethod
    def _declared_task_paths(context: Mapping[str, Any] | None) -> list[Path]:
        """Return caller-declared task artifacts, never route dependencies.

        Router implementation files invalidate cached lemmas.  They do not
        become authority for the development task.  The task boundary starts
        only from artifacts explicitly placed in the request.
        """
        declared = dict(context or {})
        values: list[Any] = []
        primary = declared.get("primary_artifact")
        if primary:
            values.append(primary)
        for key in ("changed_artifacts", "admitted_files"):
            rows = declared.get(key) or ()
            if isinstance(rows, (str, Path)):
                rows = (rows,)
            values.extend(rows)
        result: list[Path] = []
        for value in values:
            path = Path(str(value))
            if not path.is_absolute():
                path = PIE_V1_ROOT / path
            try:
                path = path.resolve()
                path.relative_to(PIE_V1_ROOT)
            except (OSError, ValueError):
                continue
            if (path.is_file() or not path.exists()) and path not in result:
                result.append(path)
        return result

    def _atlas_neighborhood(
        self,
        derived: Mapping[str, Any],
        active_receipt: Mapping[str, Any] | None,
        context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        dependencies = self._declared_task_paths(context)
        return self.derivation_atlas.neighborhood(
            dependencies,
            max_artifacts=6,
            max_coordinates=8,
            max_ancestry_per_artifact=2,
            max_references_per_artifact=2,
            max_residue_per_artifact=4,
            max_common_pairs=2,
            max_common_descendants=2,
            executable_only=True,
            include_coordinate_overlap=False,
        )

    @staticmethod
    def _cell_boundary(
        *,
        scope: str,
        route: Mapping[str, Any],
        atlas_neighborhood: Mapping[str, Any],
        declared_paths: Sequence[Path] = (),
        effect_declarations: Sequence[Mapping[str, Any]] = (),
        request_aperture: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        seeds = list(atlas_neighborhood.get("seed_paths") or ())
        artifacts = list(atlas_neighborhood.get("artifacts") or ())
        admitted: list[str] = []
        declared = []
        for path in declared_paths:
            try:
                declared.append(path.resolve().relative_to(PIE_V1_ROOT).as_posix())
            except (OSError, ValueError):
                continue
        for path in declared + seeds + [row.get("path") for row in artifacts if isinstance(row, Mapping)]:
            if path and path not in admitted:
                admitted.append(str(path))
            if len(admitted) >= 6:
                break

        admitted_set = set(admitted)
        interfaces: list[dict[str, str]] = []
        for row in artifacts:
            if not isinstance(row, Mapping):
                continue
            source = str(row.get("path") or "")
            if source not in admitted_set:
                continue
            for relation, key in (
                ("ANCESTRY_PARENT", "ancestry_parents"),
                ("EXPLICIT_REFERENCE", "references_out"),
            ):
                for target in row.get(key) or ():
                    edge = {"source": source, "relation": relation, "target": str(target)}
                    if edge not in interfaces:
                        interfaces.append(edge)
                    if len(interfaces) >= 12:
                        break
                if len(interfaces) >= 12:
                    break
            if len(interfaces) >= 12:
                break

        failure = route.get("failure") or {}
        cell_id = "pie-cell::" + _sha({
            "scope": scope,
            "obstruction": failure.get("primary_obstruction"),
            "action": failure.get("next_action_class"),
            "admitted": admitted,
        })[:24]
        outputs, effect_residue = producer_outputs(list(effect_declarations), PIE_V1_ROOT)
        request_aperture = dict(request_aperture or {})
        generated_cut = (((request_aperture.get("faces") or {}).get("describe_recover") or {}).get("generated_cut") or {})
        return {
            "active_cell_identity": cell_id,
            "scope": scope,
            "scope_authority": "CALLER_DECLARED_HOST_SCOPE",
            "admitted_files": admitted,
            "declared_output_files": outputs,
            "producer_effects": list(effect_declarations),
            "effect_residue": effect_residue,
            "affected_interfaces": interfaces,
            "projection_source_aperture_id": request_aperture.get("aperture_id"),
            "projection_source_cut_digest": _sha(generated_cut) if generated_cut else None,
            "projection_authority": "REQUEST_RELATIVE_CUT_PROJECTED_TO_HOST_BOUNDARY",
            "action_budget": 1,
            "file_budget": 6,
            "budget_authority": "CODEX_HOST_POLICY_NOT_PIE_INVARIANT",
        }

    def _route_only_receipt(
        self,
        *,
        question: str,
        scope: str,
        route: Mapping[str, Any],
        atlas_neighborhood: Mapping[str, Any],
        context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        boundary = self._cell_boundary(
            scope=scope,
            route=route,
            atlas_neighborhood=atlas_neighborhood,
            declared_paths=self._declared_task_paths(context),
            effect_declarations=(context or {}).get("producer_effects") or (),
            request_aperture=(context or {}).get("_pie_request_aperture") or (context or {}).get("request_aperture"),
        )
        boundary["work_cone"] = project_work_cone(boundary, root=PIE_V1_ROOT,
            runtime_root=V2_ROOT.parent, contracts=runtime_contract_packets(context or {}, root=PIE_V1_ROOT))
        receipt = {
            "schema": "pie-development-route-only-v0.1",
            "generated_at": _iso(),
            "transaction_id": "route_" + _sha({
                "question": question,
                "scope": scope,
                "boundary": boundary,
            })[:20],
            "cell_id": boundary["active_cell_identity"],
            "pie_v1": dict(route),
            "cell_boundary": boundary,
            "warden": {
                "verdict": "ROUTE_ONLY_NOT_WORLD_TESTED",
                "residue": [],
            },
            "authority": {
                "certificate_scope": "PIE_TOOL_ROUTE_ONLY",
                "world_action_authorized": False,
                "route_side_effects": "ACTIVE_CELL_STATE_ONLY",
                "host_policy_is_pie_invariant": False,
            },
            "lemma_cache": {
                "verdict": "NOT_CONSULTED_FOR_EDIT_AUTHORITY",
                "qwen_faces_generated": False,
                "tests_reexecuted": False,
            },
            "derivation_atlas": dict(atlas_neighborhood),
        }
        active = {
            "schema": "pie-active-development-cell-v0.1",
            "cell_id": boundary["active_cell_identity"],
            "state": "ACTIVE",
            "opened_at": receipt["generated_at"],
            "question_sha256": hashlib.sha256(question.encode("utf-8")).hexdigest(),
            "boundary": boundary,
            "route": {
                "active_obstruction": (route.get("failure") or {}).get("primary_obstruction"),
                "action_class": (route.get("failure") or {}).get("next_action_class"),
                "certificate_scope": "PIE_TOOL_ROUTE_ONLY",
            },
        }
        _atomic_json(self.run_root / "active-cell.json", active)
        return receipt

    @staticmethod
    def _result_passed(result: Any) -> bool:
        if isinstance(result, bool):
            return result
        if isinstance(result, Mapping):
            if result.get("success") is True or result.get("passed") is True:
                return True
            if result.get("success") is False or result.get("passed") is False:
                return False
            if "return_code" in result:
                return result.get("return_code") == 0
            token = str(
                result.get("verdict") or result.get("status") or result.get("result") or ""
            ).upper()
        else:
            token = str(result).upper()
        return token in {
            "PASS", "PASSED", "SUCCESS", "SUCCEEDED", "READY", "SEATED",
            "WORLD_CONFIRMED", "TESTS_PASSED",
        }

    def return_result(
        self,
        *,
        active_cell_identity: str,
        files_changed: Sequence[str],
        consequence: Any,
        unexpected_residue: Sequence[Any] = (),
    ) -> str:
        """Close one active cell.  A carried child is recorded, never run."""
        active_path = self.run_root / "active-cell.json"
        if not active_path.is_file():
            raise ValueError("no active PIE cell")
        active = json.loads(active_path.read_text(encoding="utf-8"))
        if active.get("state") != "ACTIVE":
            raise ValueError("PIE cell is not active")
        if str(active.get("cell_id")) != str(active_cell_identity):
            raise ValueError("active cell identity mismatch")

        boundary = active.get("boundary") or {}
        admitted = {normalized_identity(str(path), PIE_V1_ROOT) for path in boundary.get("admitted_files") or ()}
        outputs, effect_residue = producer_outputs(boundary.get("producer_effects") or [], PIE_V1_ROOT)
        normalized_changed = [normalized_identity(str(raw), PIE_V1_ROOT) for raw in files_changed]
        outside = sorted(set(normalized_changed).difference(admitted, outputs))
        residue = list(unexpected_residue or ())
        passed = self._result_passed(consequence)
        atlas_delta = self.derivation_atlas.refresh_changed(normalized_changed) \
            if hasattr(self, "derivation_atlas") and normalized_changed else None
        if atlas_delta is not None:
            self._retain_atlas_delta(atlas_delta)
        if not passed or outside or effect_residue:
            outcome = "REOPEN_CURRENT"
        elif residue:
            outcome = "CLOSE_AND_CARRY_CHILD"
        else:
            outcome = "CLOSE_CURRENT"

        returned_at = _iso()
        record = {
            "schema": "pie-development-cell-return-v0.1",
            "cell_id": active_cell_identity,
            "returned_at": returned_at,
            "files_changed": normalized_changed,
            "files_outside_boundary": outside,
            "producer_output_files": outputs,
            "effect_residue": effect_residue,
            "consequence": _bounded(consequence),
            "unexpected_residue": _bounded(residue),
            "atlas_delta": {
                "added": list(atlas_delta.added),
                "modified": list(atlas_delta.modified),
                "deleted": list(atlas_delta.deleted),
                "affected": list(atlas_delta.affected),
                "coordinate_changes": atlas_delta.coordinate_changes,
            } if atlas_delta is not None else None,
            "outcome": outcome,
        }
        reported = consequence.get("world_result", consequence) if isinstance(consequence, Mapping) else {}
        pending = active.get("pending_contract")
        witness = reported.get("execution_witness") if isinstance(reported, Mapping) else None
        if passed and not outside and pending and witness:
            if source_current(witness, PIE_V1_ROOT):
                observed = json.loads(Path(witness["path"]).read_text(encoding="utf-8"))
                observed_request = dict(active.get("forcing_request") or {}, observed_return=observed.get("observed_values") or {})
                checked_return = recover(observed_request,[pending],source_root=PIE_V1_ROOT,
                    runtime_python=configured_solver_python(V2_ROOT))
                record["forcing_return_check"] = {key:value for key,value in checked_return.items() if key not in {"system_model","domain_model_smt2"}}
                if (observed.get("contract_identity") == pending["identity"]
                        and observed.get("request_digest") == active.get("forcing_request_digest")
                        and observed.get("passed") is True
                        and checked_return.get("requested_goal_observed") is True
                        and pending["identity"] in checked_return.get("survivors",[])):
                    pending = dict(pending)
                    pending["dependencies"] = list(pending["dependencies"]) + [dict(witness)]
                    pending["last_execution_witness"] = dict(witness)
                    admitted_contract = self.lemma_cache.admit_contract(pending, source_root=PIE_V1_ROOT)
                    record["contract_certificate_sha256"] = admitted_contract.certificate_sha256
                    record["contract_certificate_scope"] = "SOURCE_BOUND_CONTRACT_NOT_EXECUTION"
                else:
                    outcome = record["outcome"] = "REOPEN_CURRENT"
            else:
                record["forcing_return_check"] = {"verdict":"STALE_EXECUTION_WITNESS"}
                outcome = record["outcome"] = "REOPEN_CURRENT"
        _atomic_json(
            self.run_root / "returns" / f"{active_cell_identity.replace(':', '_')}.json",
            record,
        )
        if outcome == "CLOSE_AND_CARRY_CHILD":
            child_id = "pie-child::" + _sha({
                "parent": active_cell_identity,
                "residue": residue,
                "returned_at": returned_at,
            })[:24]
            _atomic_json(self.run_root / "carried-children" / f"{child_id.replace(':', '_')}.json", {
                "schema": "pie-carried-child-v0.1",
                "child_id": child_id,
                "parent_cell_id": active_cell_identity,
                "state": "RECORDED_NOT_AUTHORIZED",
                "residue": _bounded(residue),
                "created_at": returned_at,
            })
        active["state"] = outcome
        active["returned_at"] = returned_at
        _atomic_json(active_path, active)
        return outcome

    def _continuation_payload(
        self,
        atlas_neighborhood: Mapping[str, Any],
        context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        seeds = list(atlas_neighborhood.get("seed_paths") or ())
        if not seeds:
            raise RuntimeError("PIE route has no artifact seated in the derivation atlas")
        declared_primary = (context or {}).get("primary_artifact")
        # An explicit primary is an authority-bearing request field, not a
        # consequence of queue/deduplication order.  Without it, the last
        # routed dependency remains the smallest question-relative source.
        source = str(declared_primary) if declared_primary else seeds[-1]
        payload = self.derivation_atlas.continuation_payload(source)
        payload["independent_witness_surface"] = "repository file bytes, tests, or runtime return"
        return payload

    def _lemma_hit_receipt(
        self,
        *,
        question: str,
        context: Mapping[str, Any],
        scope: str,
        route: Mapping[str, Any],
        hit: LemmaHit,
        atlas_neighborhood: Mapping[str, Any],
    ) -> dict[str, Any]:
        stable_cell_id = "pie-development::{}::{}".format(
            scope,
            (route.get("failure") or {}).get("next_action_class") or "unrouted",
        )
        pressure_id = "pressure::" + _sha({
            "question": question,
            "context": context,
            "route_signature": hit.signature_id,
        })[:24]
        cached_route = hit.certificate.get("certified_route") or {}
        # v0.1 artifacts briefly stored a larger route object.  Project those
        # through the same compact face rather than returning their proof body.
        if "failure" in cached_route or "tool_route" in cached_route:
            cached_route = compact_certified_route(cached_route)
        current_route = {
            "schema": route.get("schema"),
            "question_sha256": route.get("question_sha256"),
            "translation": route.get("translation"),
            "failure": {
                "primary_obstruction": (route.get("failure") or {}).get("primary_obstruction"),
                "next_action_class": (route.get("failure") or {}).get("next_action_class"),
            },
            "tool_route": route.get("tool_route"),
        }
        return {
            "schema": "pie-dual-qwen-development-cell-compact-v0.2",
            "generated_at": _iso(),
            "transaction_id": "lemma_" + _sha({
                "pressure": pressure_id,
                "certificate": hit.certificate_sha256,
            })[:20],
            "cell_id": stable_cell_id,
            "pressure_id": pressure_id,
            "pie_v1": current_route,
            "qwen_generation": self.active_pair.generation_id,
            "faces": [],
            "emission_errors": [],
            "warden": {
                "verdict": "NOT_REOPENED_PROOF_ERASED_ROUTE",
                "rank_h": None,
                "pair_rank_gain": None,
                "recovered_r": None,
                "separating_request": None,
                "residue": [],
            },
            "authority": {
                "generated_evidence_rank_delta": 0,
                "world_action_authorized": False,
                "factorio_attached": False,
                "certificate_scope": "PIE_TOOL_ROUTE_ONLY",
            },
            "lemma_cache": {
                "verdict": "LEMMA_CACHE_HIT",
                "signature_id": hit.signature_id,
                "certificate_sha256": hit.certificate_sha256,
                "certified_route": cached_route,
                "decoded_path": str(hit.decoded_path),
                "hex_path": str(hit.hex_path),
                "proof_receipt_opened": False,
                "qwen_faces_generated": False,
                "tests_reexecuted": False,
            },
            "derivation_atlas": dict(atlas_neighborhood),
        }

    def query(self, question, *, context=None, scope="factorio_mod_development", execute_tools=True):
        from .workflow_continuation import recover as recover_pending, retain, verification_selection
        context = dict(context or {})
        continuation = context.get('continuation') or {}
        if continuation.get('action') == 'recover':
            return {'construction_continuation': recover_pending(self.run_root, scope, continuation.get('identity')),
                    'authority': {'execution_authorized': False}}
        context, target_obligation = verification_selection(context, storage=self.run_root, scope=scope, root=PIE_V1_ROOT)
        if target_obligation:
            return {'intake': target_obligation, 'cell_boundary': {'scope': scope, 'admitted_files': []},
                    'next_action': {'tool': 'pie_prepare_request', 'arguments': {'question': question, 'scope': scope,
                        'context': context}}}
        selected = (context.get('intake') or {}).get('schema_id') == 'pie.intake.propose_construction'
        previous = recover_pending(self.run_root, scope)
        if continuation.get('action') == 'report_host_error':
            if previous.get('status') == 'ABSENT':
                raise ValueError('host error report requires an existing selected continuation')
            previous['failure'] = {'observed_by_pie': False, 'kind': 'CALLER_REPORTED_HOST_ERROR',
                                   'message': str(continuation.get('message') or '')}
            previous['status'] = 'INTERRUPTED'
            from .workflow_continuation import _write, cursor_path
            _write(cursor_path(self.run_root, scope), previous)
            return {'construction_continuation': previous}
        if selected:
            cursor = retain(self.run_root, scope, request=context, pending={'operation': 'ProposeConstruction'})
            if execute_tools and cursor.get('actual_return'):
                return {'construction_continuation': cursor,
                        'required_relation': 'RECOVER_EXISTING_RETURN_BEFORE_NEW_EXECUTION',
                        'execution_authorized': False}
        try:
            result = self._query(question, context=context, scope=scope, execute_tools=execute_tools)
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            if not selected:
                raise
            cursor = retain(self.run_root, scope, request=context, error=error)
            return {'construction_continuation': cursor, 'operational_role': 'construction_obligation'}
        actual = result.get('actual_consequence') or {}
        draft = next((item for item in actual.get('actual_results') or []
                      if isinstance(item, dict) and item.get('port') == 'AssistedPlanDraft'), None)
        pending = (draft or {}).get('packet', {}).get('comparison')
        if selected or (pending and pending.get('status') == 'NEEDS_BINDINGS'):
            cursor = retain(self.run_root, scope, request=context,
                pending=pending or result.get('intake') or result.get('next_action'), consequence=actual)
            result['construction_continuation'] = cursor
        return result

    def _query(
        self,
        question: str,
        *,
        context: Mapping[str, Any] | None = None,
        scope: str = "factorio_mod_development",
        execute_tools: bool = True,
    ) -> dict[str, Any]:
        context = dict(context or {})
        _validate_request(question, context)
        context = construction_context(context, root=PIE_V1_ROOT)
        if not isinstance(context.get("obligation"), Mapping) and (context.get("compile_intake") or "intake" in context):
            derived_intake = self.router.derive(question, context)
            context["_pie_operational_translation"] = derived_intake["translation"]
            context["_pie_request_aperture"] = derived_intake["request_aperture"]
            intake, compiled = compile_intake(question, context, scope,
                root=PIE_V1_ROOT, storage=self.run_root / "intake-inputs",
                admitted_paths=getattr(getattr(self,"derivation_atlas",None),"_manifest_records",{}))
            arguments = {"question": question, "scope": scope,
                         "context": {key:value for key,value in context.items()
                                     if key not in {"prepare_only", "compile_intake", "_pie_operational_translation", "_pie_request_aperture"}}}
            if compiled and compiled.get("gateway_action"):
                return {"schema":"pie-native-action-return-v0.1","intake":intake,
                        "next_action":compiled["gateway_action"],
                        "cell_boundary":{"scope":scope,"admitted_files":[],"affected_interfaces":[]},
                        "authority":{"certificate_scope":"NATIVE_ACTION_BINDING_NOT_EXECUTION"}}
            if intake.get("schema_id"):
                arguments["context"]["intake"] = dict(context.get("intake") or {}, schema_id=intake["schema_id"])
            next_action = {"tool": "pie_route_task" if compiled else "pie_prepare_request", "arguments": arguments}
            if intake.get("status") == "CAPABILITY_GAP": next_action = None
            if compiled is None or context.get("prepare_only"):
                return {"schema": "pie-intake-return-v0.1", "intake": intake, "next_action": next_action,
                        "cell_boundary": {"scope":scope, "admitted_files":[], "affected_interfaces":[]},
                        "authority": {"certificate_scope":"INPUT_COMPILATION_NOT_APPLICABILITY_OR_EXECUTION"}}
            if context.get("construction_source"):
                # Intake supplies the demand; the selected proposal supplies
                # its mechanism rather than being replaced by the default one.
                compiled.pop("construction", None)
                compiled = construction_context(compiled, root=PIE_V1_ROOT)
                compiled["obligation"]["alternative_ids"] = [compiled["construction"]["identity"]]
                compiled["obligation"]["coverage"] = {"complete": True,
                    "boundary": "only the explicitly selected source-bound construction",
                    "source": dict(context["construction_source"])}
            context = compiled
            receipt = self._forcing_receipt(question=question, context=context, scope=scope, execute_tools=execute_tools)
            receipt["intake"] = intake
            survivors = (receipt.get("forcing_recovery") or {}).get("survivors") or []
            if not receipt.get("actual_consequence") and survivors:
                if len(survivors) == 1 or context.get("selected_contract") in survivors:
                    receipt["next_action"] = {"tool":"pie_execute_contract", "arguments":arguments,
                        "requires":"context.execution_authorized=true for this current action"}
                else:
                    receipt["next_action"] = {"kind":"NEEDS_CONTRACT_SELECTION",
                        "form":{"required":["context.selected_contract"], "alternatives":survivors}}
            return receipt
        if isinstance(context.get("obligation"), Mapping):
            return self._forcing_receipt(question=question, context=context, scope=scope, execute_tools=execute_tools)
        derived = self.router.derive(question, context)
        route = self.router.render(derived)
        atlas_neighborhood = self._atlas_neighborhood(derived, None, context)
        if not execute_tools:
            return self._route_only_receipt(
                question=question,
                scope=scope,
                route=route,
                atlas_neighborhood=atlas_neighborhood,
                context=context,
            )
        signature = obstruction_signature(scope, route)
        lemma_hit = self.lemma_cache.lookup(signature)
        if lemma_hit is not None:
            return self._lemma_hit_receipt(
                question=question,
                context=context,
                scope=scope,
                route=route,
                hit=lemma_hit,
                atlas_neighborhood=atlas_neighborhood,
            )

        active_receipt = self.router.execute(derived) if execute_tools else None
        route = self.router.render(derived, active_receipt)
        atlas_neighborhood = self._atlas_neighborhood(derived, active_receipt, context)
        admitted_lemma = None
        if execute_tools:
            admitted_lemma = self.lemma_cache.admit(
                signature=signature,
                route=route,
                dependency_paths=self.router.dependency_paths(derived, active_receipt),
            )
        stable_cell_id = "pie-development::{}::{}".format(
            scope,
            route["failure"].get("next_action_class") or "unrouted",
        )
        pressure_id = "pressure::" + _sha({
            "question": question,
            "context": context,
            "route": route,
        })[:24]
        continuation_payload = self._continuation_payload(atlas_neighborhood, context)
        cell = CellProblem(
            cell_id="derivation::runtime::" + _sha({
                "stable_cell_id": stable_cell_id,
                "source": (continuation_payload.get("current_artifact") or {}).get("path"),
            })[:24],
            pressure_id=pressure_id,
            kind="PIE_DERIVATION_CONTINUATION",
            payload=continuation_payload,
            model_dimension=2,
            world_discriminable_keys=(),
        )
        cpu_result = self.cpu.run(cell)
        decision: PreWorldDecision | None = cpu_result["decision"]
        faces: Sequence[GuardFace] = cpu_result["faces"]
        source_path = str((continuation_payload.get("current_artifact") or {}).get("path") or "")
        atlas_face_resolution: list[dict[str, Any]] = []
        atlas_residue: list[str] = []
        for face in faces:
            emitted = face.emitted_face if isinstance(face.emitted_face, Mapping) else {}
            target_path = str(emitted.get("target_path") or "")
            relation = str(emitted.get("relation") or "")
            if not target_path or not relation:
                resolution = {
                    "guard_role": face.guard_role,
                    "status": "MALFORMED_CONTINUATION_FACE",
                    "source_path": source_path,
                    "target_path": target_path,
                    "relation": relation,
                    "witnessed": False,
                }
            else:
                resolution = {
                    "guard_role": face.guard_role,
                    **self.derivation_atlas.resolve_continuation(
                        source_path=source_path,
                        target_path=target_path,
                        relation=relation,
                    ),
                }
            atlas_face_resolution.append(resolution)
            if not resolution.get("witnessed"):
                atlas_residue.append(
                    f"rho_atlas_continuation::{face.guard_role}::{resolution['status']}"
                )
        if atlas_residue:
            cpu_result["residue"].extend(atlas_residue)
            if decision is not None:
                decision.residue.extend(atlas_residue)
                decision.separating_request = {
                    "kind": "ATLAS_CONTINUATION_SEPARATOR_REQUIRED",
                    "cell_id": cell.cell_id,
                    "failed_roles": [
                        row["guard_role"] for row in atlas_face_resolution
                        if not row.get("witnessed")
                    ],
                    "instruction": (
                        "regenerate against the bounded structural chart or obtain an exact "
                        "repository edge witness; generated paths do not create atlas rank"
                    ),
                }
        transaction_id = "devcell_" + digest({
            "cell": cell.cell_id,
            "pressure": cell.pressure_id,
            "faces": [row.face_id for row in faces],
            "emission_errors": cpu_result["emission_errors"],
        })[:20]
        receipt = {
            "schema": "pie-dual-qwen-development-cell-v0.1",
            "generated_at": _iso(),
            "transaction_id": transaction_id,
            "cell": asdict(cell),
            "pie_v1": route,
            "qwen_pair": {
                "generation": self.active_pair.generation_id,
                "active_manifest_sha256": self.active_pair.manifest_sha256,
                "faces": [asdict(row) for row in faces],
                "emission_errors": cpu_result["emission_errors"],
                "atlas_face_resolution": atlas_face_resolution,
            },
            "warden": {
                "verdict": decision.verdict if decision else "CARRIED_OR",
                "rank_h": decision.rank_h if decision else 0,
                "pair_rank_gain": decision.pair_rank_gain if decision else 0,
                "recovered_r": (
                    asdict(decision.recovered_r)
                    if decision and decision.recovered_r else None
                ),
                "separating_request": decision.separating_request if decision else {
                    "kind": "REGENERATE_MALFORMED_GUARD_FACE",
                    "failed_roles": [row["guard_role"] for row in cpu_result["emission_errors"]],
                },
                "residue": cpu_result["residue"],
            },
            "authority": {
                "generated_evidence_rank_delta": 0,
                "world_action_authorized": False,
                "factorio_attached": False,
            },
            "lemma_cache": {
                "verdict": (
                    "LEMMA_CACHE_MISS_ADMITTED"
                    if admitted_lemma else "LEMMA_CACHE_MISS_UNCERTIFIED"
                ),
                "signature_id": (
                    admitted_lemma.signature_id
                    if admitted_lemma else "lemma-key::" + _sha(signature)
                ),
                "certificate_sha256": (
                    admitted_lemma.certificate_sha256 if admitted_lemma else None
                ),
                "proof_receipt_opened": False,
                "qwen_faces_generated": True,
            },
            "derivation_atlas": atlas_neighborhood,
        }
        transaction_dir = self.run_root / "transactions"
        transaction_dir.mkdir(parents=True, exist_ok=True)
        full_path = transaction_dir / f"{transaction_id}.json"
        full_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        compact = self.compact_receipt(receipt)
        compact["receipt_path"] = str(full_path)
        latest = self.run_root / "latest.json"
        temporary = latest.with_suffix(".tmp")
        temporary.write_text(json.dumps(compact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(latest)
        return compact

    def _forcing_receipt(self, *, question: str, context: Mapping[str, Any], scope: str, execute_tools: bool) -> dict[str, Any]:
        request = dict(context["obligation"])
        if hasattr(self,"system_reference"):
            for row in (self.system_reference["core"],self.system_reference["operators"]):
                if not source_current(row,RUNTIME_V1_ROOT):
                    raise ValueError("frozen bundled system source changed; rebuild/install a successor plugin")
            request["candidate"] = request.get("candidate") or {"level":"process","route":"Sort_2","description_only":False,"enacts_change":False}
        if request.get("scope") != scope:
            raise ValueError("typed obligation scope must equal host scope")
        runtime = configured_solver_python(V2_ROOT)
        ids = list(request.get("alternative_ids") or self.lemma_cache.contract_ids(scope=scope))
        if len(ids) > 64:
            raise ValueError("declared alternative fiber exceeds 64; refine the aperture explicitly")
        candidates: dict[str, dict] = {}
        recovered_ids: list[str] = []
        cached = self.lemma_cache.lookup_contracts([str(identity) for identity in ids[:64]], source_root=PIE_V1_ROOT)
        for identity in ids[:64]:
            hit = cached.get(str(identity))
            if hit is not None:
                candidates[str(identity)] = dict(hit.certificate["packet"])
                recovered_ids.append(str(identity))
        for packet in runtime_contract_packets(context, root=PIE_V1_ROOT):
            if not contract_residue(packet, PIE_V1_ROOT):
                candidates[str(packet["identity"])] = dict(packet)
        parents = request.get("parents") or []
        locator = getattr(getattr(self, "derivation_atlas", None), "contract_candidates", None)
        located = locator([row["path"] for row in parents], goal=request["goal"]) if callable(locator) else {"packets": [], "neighborhood": {"seed_paths": [], "artifacts": []}}
        for packet in located["packets"]:
            if not contract_residue(packet, PIE_V1_ROOT):
                candidates.setdefault(packet["identity"], packet)
        if context.get("operation_declaration") or context.get("operation_declaration_source"):
            from .modular_operations import bound_operation_declaration
            bound_operation_declaration(context, root=PIE_V1_ROOT)
            related_ids = self.lemma_cache.related_contract_ids(parents)
            related = self.lemma_cache.lookup_contracts(related_ids, source_root=PIE_V1_ROOT)
            for identity in related_ids:
                hit = related.get(identity)
                if hit is None: continue
                transported = transport_cached(hit.certificate["packet"], request, context, root=PIE_V1_ROOT)
                if transported is not None:
                    candidates[transported["identity"]] = transported
                    recovered_ids.append(transported["identity"])
        generated = None
        construction = context.get("construction")
        if isinstance(construction, Mapping):
            if construction.get("identity") in candidates:
                candidates = {construction["identity"]: candidates[construction["identity"]]}
                construction_check = {"verdict": "CURRENT_COMPOSITION_RECOVERED", "constructor_skipped": True}
            else:
                parts = [candidates[identity] for identity in construction.get("parts") or [] if identity in candidates]
                generated, construction_check = construct_composition(request, dict(construction), parts,
                    root=RUNTIME_V1_ROOT, runtime_python=runtime)
                if generated is not None:
                    candidates = {generated["identity"]:generated}
        recovery = recover(request, list(candidates.values()), source_root=RUNTIME_V1_ROOT, runtime_python=runtime)
        survivors = recovery.get("survivors") or []
        selected = str(context.get("selected_contract") or (survivors[0] if len(survivors)==1 else ""))
        selected_packet = candidates.get(selected) if selected in survivors else None
        route = {"failure":{"primary_obstruction":recovery["verdict"],"next_action_class":"runtime_contract_recovery"},
            "tool_route":{"routed_surface":"KnownContract" if survivors else "LocatedConstructionGap",
                          "primitive":selected or None,"verdict":recovery["verdict"],
                          "carried_residue":recovery.get("residue") or []}}
        # Only exact declared artifacts are admitted; cached producers are not edit authority.
        receipt = self._route_only_receipt(question=question,scope=scope,route=route,
            atlas_neighborhood=located["neighborhood"],context=context)
        receipt["authority"]["certificate_scope"] = recovery.get("certificate_scope") or "CURRENT_APPLICABILITY_NOT_EXECUTION"
        model_root = self.run_root / "forcing-models" / scope
        head_path = model_root / "head.json"
        parent = json.loads(head_path.read_text(encoding="utf-8")) if head_path.is_file() else None
        model_record = {"owner":"PIEsolver.BRAIN", "parent":(parent or {}).get("digest"),
                       "request":request,"domain_model":recovery.pop("domain_model_smt2",None),
                       "system_model":recovery.pop("system_model",None),"recovery":recovery}
        model_digest = content_digest(model_record)
        _atomic_json(model_root / (model_digest + ".json"),model_record)
        _atomic_json(head_path,{"digest":model_digest,"parent":(parent or {}).get("digest"),"scope":scope})
        receipt["forcing_recovery"] = recovery
        receipt["contract_location"] = {"sources": [p["identity"] for p in located["packets"]],
            "authority": "LOCATION_NOT_APPLICABILITY", "cached_candidates": recovered_ids}
        if selected_packet:
            receipt["cell_boundary"]["work_cone"] = project_work_cone(receipt["cell_boundary"],
                root=PIE_V1_ROOT, runtime_root=V2_ROOT.parent, contracts=[selected_packet])
            receipt["composition"] = {"identity": selected_packet["identity"], "steps": [
                {key: step.get(key) for key in ("identity", "symbol", "implementation", "input_port", "output_port")}
                for step in selected_packet["mechanism"]["steps"]],
                "interfaces": selected_packet["mechanism"]["interfaces"],
                "authority": "CURRENT_CHECKED_CONTRACT_NOT_EXECUTION"}
        if isinstance(construction, Mapping):
            receipt["construction_check"] = construction_check
        receipt["forcing_recovery"]["domain_memory_head"] = model_digest
        receipt["lemma_cache"] = {"verdict":"FORCING_CACHE_HIT" if selected and selected in recovered_ids else "FORCING_CACHE_COLD",
                                  "qwen_faces_generated":False,"proof_receipt_opened":False,
                                  "execution_certified":False,"certificate_scope":receipt["authority"]["certificate_scope"]}
        if not survivors:
            receipt["construction_gap"] = construction_request(request,recovery)
            if recovery["verdict"] not in {"UNENCODED_OR_UNBOUND_DEMAND", "INCONSISTENT_PREMISES", "PROTECTED_CORE_CONFLICT", "UNKNOWN", "SOLVER_UNAVAILABLE"}:
                receipt["next_action"] = {"tool":"pie_derive_gap", "arguments":{
                    "question":question, "scope":scope,
                    "context": {key:value for key,value in context.items() if key not in {"prepare_only", "compile_intake"}}}}
                if context.get("derive_on_miss"):
                    receipt["derivation"] = self._derive_located_gap(question, request, receipt["construction_gap"])
                    proposed = receipt["derivation"].get("construction_bindings") or []
                    if len(proposed) == 1:
                        from .obligation_intake import persist
                        packets = runtime_contract_packets(context, root=PIE_V1_ROOT) + proposed[0]["runtime_contracts"]
                        next_context = dict(context, construction=proposed[0]["construction"], derive_on_miss=False)
                        next_context.pop("runtime_contracts", None)
                        next_context["runtime_contracts_source"] = persist({"schema":"pie-retained-runtime-contracts-v0.1",
                            "packets":packets}, self.run_root / "intake-inputs/contracts")
                        continued = self._forcing_receipt(question=question, context=next_context, scope=scope, execute_tools=execute_tools)
                        continued["derivation"] = receipt["derivation"]
                        return continued
                    receipt["next_action"] = {"kind":"NEEDS_CONSTRUCTION_BINDINGS",
                        "form":{"required":["retained component contracts", "source-witnessed ordered interfaces", "current constructor constraints"]},
                        "derivation_receipt":receipt["derivation"].get("receipt_source")}
        active_path = self.run_root / "active-cell.json"
        active = json.loads(active_path.read_text(encoding="utf-8"))
        active["pending_contract"] = selected_packet
        active["forcing_request_digest"] = content_digest(request)
        active["forcing_request"] = request
        active["domain_memory_head"] = model_digest
        _atomic_json(active_path,active)
        if execute_tools and selected_packet is not None:
            # Existing service methods are capability-bound to exact source/symbol.
            result = self._execute_contract(selected_packet,dict(context,obligation=request))
            from .workflow_continuation import bind_saved_plan_effects
            effect = bind_saved_plan_effects(selected_packet, result, root=PIE_V1_ROOT, storage=self.run_root)
            if effect:
                active['boundary'].setdefault('producer_effects', []).append(effect)
                active['boundary']['declared_output_files'], active['boundary']['effect_residue'] = producer_outputs(
                    active['boundary']['producer_effects'], PIE_V1_ROOT)
                _atomic_json(active_path, active)
                receipt['cell_boundary'].update({key: active['boundary'][key] for key in
                    ('producer_effects', 'declared_output_files', 'effect_residue')})
            if generated is not None:
                binding = bind_constructed_contract(generated, result, root=RUNTIME_V1_ROOT)
                receipt["construction_return"] = binding
                if binding.get("closure") != "CONSTRUCTION_WITNESS_BOUND":
                    result["passed"] = False
                    result["construction_residue"] = binding.get("carried_residue")
                else:
                    selected_packet["trace"]["ratio_bind"] = binding
                    active["pending_contract"] = selected_packet
                    _atomic_json(active_path, active)
            receipt["actual_consequence"] = result
        _atomic_json(self.run_root / "forcing-latest.json",receipt)
        return receipt

    def _derive_located_gap(self, question: str, request: Mapping[str, Any], gap: Mapping[str, Any]) -> dict:
        """Use the existing atlas/Qwen/warden continuation; proposals aren't facts."""
        record = {"schema":"pie-typed-gap-derivation-v0.1", "gap_digest":content_digest(gap),
                  "generated_evidence_rank_delta":0, "execution_authorized":False}
        knowledge = self.lemma_cache.recover_knowledge(kind="adapter_contract", details=True)
        record["recovery_knowledge_source"] = knowledge.get("manifest_source")
        try:
            parents = request.get("parents") or []
            if not parents or not source_current(parents[0], PIE_V1_ROOT):
                raise ValueError("located gap needs a current source-bound constructor parent")
            parent = parents[0]["path"]
            self.derivation_atlas.refresh_changed([parent])
            payload = self._continuation_payload({"seed_paths":[parent]}, {"primary_artifact":parent})
            payload["typed_demand"] = dict(request)
            payload["located_gap"] = dict(gap)
            # Reusable derivation constraints inform construction, never its
            # evidence rank or executable authority.
            payload["recovery_knowledge"] = knowledge
            cell = CellProblem(cell_id="typed-gap::"+content_digest(gap)[:24],
                pressure_id="pressure::"+content_digest(request)[:24],
                kind="PIE_DERIVATION_CONTINUATION", payload=payload, model_dimension=2,
                world_discriminable_keys=())
            result = self.cpu.run(cell)
            record.update(state="PROPOSED_NOT_CERTIFIED", qwen_faces_generated=True,
                faces=[asdict(face) for face in result["faces"]],
                residue=list(result.get("residue") or []),
                emission_errors=[{key:value for key,value in row.items() if key != "raw_decode"}
                                 for row in result.get("emission_errors") or []])
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            record.update(state="NEEDS_CONSTRUCTOR_BINDING", qwen_faces_generated=False, residue=[str(error)])
        path = self.run_root / "gap-derivations" / (content_digest(record)+".json")
        materialized, materialization_residue = materialize_generated_proposals(
            record.get("faces", []), admitted_sources=request.get("parents") or [],
            root=PIE_V1_ROOT, output_root=self.run_root / "construction-proposals")
        record["materialized_faces"] = materialized
        proposals, proposal_residue = bind_generated_proposals(materialized, root=PIE_V1_ROOT)
        record["construction_bindings"] = proposals
        record["residue"] = list(record.get("residue") or []) + materialization_residue + proposal_residue
        _atomic_json(path,record)
        return {key:value for key,value in record.items() if key != "faces"} | {
            "proposal_count":len(record.get("faces") or []),
            "receipt_source":{"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}}

    def _execute_contract(self, packet: Mapping[str, Any], context: Mapping[str, Any]) -> dict[str, Any]:
        # The before/after ancestry witness and each composed step share one
        # atlas transaction; a monitor delta must not enter between snapshots.
        with self.derivation_atlas._lock:
            return self._execute_contract_in_atlas_transaction(packet, context)

    def _execute_contract_in_atlas_transaction(self, packet: Mapping[str, Any], context: Mapping[str, Any]) -> dict[str, Any]:
        if not context.get("execution_authorized"):
            raise ValueError("contract execution requires explicit current authorization")
        actual = []
        input_paths = list(context.get("changed_artifacts") or [])
        history_before = dict(getattr(self.derivation_atlas, "_manifest_records", {}))
        for index, step in enumerate(packet["mechanism"]["steps"]):
            step_paths = input_paths
            step_context = context
            if index:
                edge = packet["mechanism"]["interfaces"][index - 1]
                binding = edge.get("runtime_binding") or {}
                pointer = binding.get("pointer")
                target = binding.get("target")
                if pointer is None or target not in {"changed_artifacts", "chart_pair", "input"}:
                    raise ValueError("missing executable intermediate-port transport")
                value = actual[-1]
                for part in str(pointer).strip("/").split("/") if pointer else []:
                    value = value[int(part)] if isinstance(value, (list, tuple)) else value[part]
                if target == "changed_artifacts":
                    if not isinstance(value, (list, tuple)) or not all(isinstance(path, str) for path in value):
                        raise ValueError("intermediate changed-artifact port is not a path list")
                    step_paths = [str(Path(path) if Path(path).is_absolute() else PIE_V1_ROOT / path) for path in value]
                elif target == "chart_pair":
                    if not isinstance(value, Mapping):
                        raise ValueError("intermediate chart port is not a chart pair")
                    step_context = dict(context, chart_pair=value)
                else:
                    if not isinstance(value, Mapping):
                        raise ValueError("intermediate packet is not an object")
                    step_context = dict(context, input=value)
            if step.get("invocation", {}).get("protocol") == "pie-packet-call-v0.1":
                payload = step_context.get("input", context.get("operation_values", {}))
                actual.append(execute_step(step, payload, root=PIE_V1_ROOT,
                    runtime_python=configured_solver_python(V2_ROOT),
                    services={"resident_qwen": self.cpu, "run_root": self.run_root}))
                continue
            if step["symbol"] == "finite_difference_hessian":
                expected = RUNTIME_V1_ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py"
                if Path(step["implementation"]["path"]).resolve() != expected.resolve() or not source_current(step["implementation"],RUNTIME_V1_ROOT):
                    raise ValueError("Hessian implementation is not current")
                actual.append(matched_chart_hessians(dict(step_context["chart_pair"]),root=RUNTIME_V1_ROOT))
                continue
            if step["symbol"] != "PIEDerivationAtlas.refresh_changed":
                raise ValueError("no seated capability binding for " + step["symbol"])
            expected = Path(__file__).with_name("derivation_atlas.py").resolve()
            implementation = step["implementation"]
            if Path(implementation["path"]).resolve() != expected or not source_current(implementation,RUNTIME_V1_ROOT):
                raise ValueError("atlas execution implementation is not current")
            dependency_by_path = {Path(row["path"]).resolve():row for row in packet["dependencies"]}
            bindings = [{"child":dependency_by_path[Path(path).resolve()], "parents":[dict(implementation)]}
                        for path in step_paths if Path(path).resolve() in dependency_by_path]
            bindings.extend(step_context.get("ancestry_bindings") or [])
            delta = self.derivation_atlas.refresh_changed(step_paths,construction_bindings=bindings)
            actual.append(asdict(delta))
        affected = {path for delta in actual for path in delta.get("affected",[])}
        unaffected = set(history_before).difference(affected)
        history_preserved = all(history_before[path] == self.derivation_atlas._manifest_records.get(path) for path in unaffected)
        consequence = {"contract_identity":packet["identity"],"request_digest":content_digest(context["obligation"]),
                       "input_paths":input_paths,"actual_results":actual,
                       "executed_step_count":len(actual),
                       "unaffected_history_preserved":history_preserved,"scope":"OBSERVED_CONTRACT_TOOL_RETURN"}
        produced = [source for result in actual for source in result.get("produced_artifacts") or []]
        if not all(isinstance(source, dict) and source_current(source, PIE_V1_ROOT) for source in produced):
            raise ValueError("executor produced artifact is absent/stale")
        consequence["produced_artifacts"] = produced
        if context.get("construction_source"):
            consequence["construction_source"] = dict(context["construction_source"])
        values = {}
        for name, binding in (packet.get("readout") or {}).items():
            value = consequence
            for part in str(binding["pointer"]).strip("/").split("/"):
                value = value[int(part)] if isinstance(value,(list,tuple)) else value[part]
            values[name] = len(value) if binding.get("measure") == "length" else value
        consequence["observed_values"] = values
        request = dict(context["obligation"], observed_return=values)
        checked = recover(request,[dict(packet)],source_root=PIE_V1_ROOT,runtime_python=configured_solver_python(V2_ROOT))
        consequence["passed"] = bool(checked.get("requested_goal_observed") and packet["identity"] in checked.get("survivors",[]))
        consequence["readout_verdict"] = checked["verdict"]
        path = self.run_root / "forcing-returns" / (content_digest(consequence) + ".json")
        _atomic_json(path,consequence)
        return consequence | {"execution_witness":{"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}}

    @staticmethod
    def compact_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
        faces = (receipt.get("qwen_pair") or {}).get("faces") or []
        compact_faces = []
        for face in faces:
            provenance = face.get("decode_provenance") or {}
            compact_faces.append({
                "guard_role": face.get("guard_role"),
                "face_id": face.get("face_id"),
                "gauge": face.get("gauge"),
                "hypothesis": face.get("hypothesis"),
                "proposal": _bounded(face.get("proposal") or {}),
                "predicted_world": face.get("predicted_world"),
                "internal_face": _bounded(face.get("internal_face")),
                "emitted_face": _bounded(face.get("emitted_face")),
                "residue": list(face.get("residue") or ())[:MAX_LIST_ITEMS],
                "claimed_evidence_quarantined": bool(face.get("claimed_evidence")),
                "decode": {
                    "raw_decode_sha256": provenance.get("raw_decode_sha256"),
                    "input_token_count": provenance.get("input_token_count"),
                    "generated_token_count": len(provenance.get("generated_token_ids") or ()),
                    "sequence_log_probability": provenance.get("sequence_log_probability"),
                    "syntax_recovery": provenance.get("syntax_recovery"),
                },
            })
        return {
            "schema": "pie-dual-qwen-development-cell-compact-v0.2",
            "generated_at": receipt.get("generated_at"),
            "transaction_id": receipt.get("transaction_id"),
            "cell_id": (receipt.get("cell") or {}).get("cell_id"),
            "pressure_id": (receipt.get("cell") or {}).get("pressure_id"),
            "pie_v1": receipt.get("pie_v1"),
            "qwen_generation": (receipt.get("qwen_pair") or {}).get("generation"),
            "faces": compact_faces,
            "atlas_face_resolution": (
                receipt.get("qwen_pair") or {}
            ).get("atlas_face_resolution") or [],
            "emission_errors": [
                {key: value for key, value in row.items() if key != "raw_decode"}
                for row in ((receipt.get("qwen_pair") or {}).get("emission_errors") or [])
            ],
            "warden": receipt.get("warden"),
            "authority": receipt.get("authority"),
            "lemma_cache": receipt.get("lemma_cache"),
            "derivation_atlas": receipt.get("derivation_atlas"),
        }

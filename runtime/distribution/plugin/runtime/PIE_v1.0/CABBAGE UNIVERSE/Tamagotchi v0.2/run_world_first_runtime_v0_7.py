from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

EXPERIMENT_ROOT = Path(__file__).resolve().parent
PIE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN_ROOT = EXPERIMENT_ROOT / "runs"
TRANSLATOR_PATH = PIE_ROOT / "orchestrator" / "run_operational_demand_translation_v0_1.py"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"
PIE_V2_BRIDGE_PATH = PIE_ROOT / "PIE_v2.0" / "tools" / "run_runtime_construction_audit_bridge_v0_1.py"

CONSTANT_ALIASES = (
    ("alpha_inv", ("alpha_inv", "alpha inverse", "inverse fine structure", "fine-structure", "fine structure", "480pi/11", "480π/11")),
    ("alpha_s", ("alpha_s", "strong coupling")),
    ("sin2_thetaW", ("sin2_thetaw", "theta_w", "theta w", "weak angle", "weinberg angle")),
    ("proton_electron_ratio", ("proton electron ratio", "proton/electron", "p/e", "m_p/m_e")),
    ("z0_ohm", ("z0", "z_0", "vacuum impedance", "120pi", "120π")),
    ("Lambda_obs_m_minus2", ("lambda_obs", "observed vacuum", "vacuum curvature", "cosmological constant")),
)

REPLAY_ALIASES = (
    ("full_cross_observer_label_blind_recovery", ("full recovery", "solved board", "best board")),
    ("false_closure", ("false closure",)),
    ("sparse_residue", ("sparse residue",)),
    ("missing_translation", ("missing translation",)),
    ("wrong_but_legal_wire", ("wrong but legal",)),
    ("alias_carry", ("alias carry",)),
)

WORLD_PRESETS = (
    ("crystal-garden", ("crystal garden", "crystalline world")),
    ("plasma-bloom", ("plasma bloom", "plasma world")),
    ("cold-quiet", ("cold empty", "cold quiet")),
    ("quantum-tide", ("quantum fluid", "quantum tide")),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def payload_hash(payload: Any) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def normalized_snapshot(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    source = copy.deepcopy(dict(snapshot or {}))
    return {
        "mode": clean(source.get("mode")) or "world",
        "world": source.get("world") or {},
        "circuit": source.get("circuit") or {},
        "constants": source.get("constants") or {},
    }


def structural_diff(before: Any, after: Any, path: str = "") -> list[dict[str, Any]]:
    if isinstance(before, Mapping) and isinstance(after, Mapping):
        rows: list[dict[str, Any]] = []
        for key in sorted(set(before) | set(after)):
            child = f"{path}.{key}" if path else str(key)
            if key not in before:
                rows.append({"path": child, "before": None, "after": after[key], "change": "added"})
            elif key not in after:
                rows.append({"path": child, "before": before[key], "after": None, "change": "removed"})
            else:
                rows.extend(structural_diff(before[key], after[key], child))
        return rows
    if isinstance(before, list) and isinstance(after, list):
        if before == after:
            return []
        return [{"path": path or "$", "before": before, "after": after, "change": "changed"}]
    if before == after:
        return []
    return [{"path": path or "$", "before": before, "after": after, "change": "changed"}]


def contains_any(text: str, options: tuple[str, ...] | list[str]) -> bool:
    return any(option in text for option in options)


def first_alias(text: str, registry: tuple[tuple[str, tuple[str, ...]], ...]) -> str | None:
    for identifier, aliases in registry:
        if contains_any(text, aliases):
            return identifier
    return None


def action_key(action: Mapping[str, Any]) -> str:
    return canonical_json(action)


FILLED_SEAT_STATES = {"SEATED", "EXTERNALLY_SEATED"}
MISSING_SEAT_STATES = {"REQUIRED_UNSEATED", "UNSEATED", "MISSING"}
UNDER_SPECIFIED_SEAT_STATES = {
    "PARTIAL_REQUIRES_CONFIRMATION",
    "PLAN_PRESENT",
    "NEEDS_INSTANTIATION",
    "UNDER_SPECIFIED",
}
MISBOUND_SEAT_STATES = {
    "MISBOUND",
    "BOUND_WRONG_DOMAIN",
    "INCOMPATIBLE_BINDING",
    "STALE_BINDING",
}


def translation_fields(translation: Mapping[str, Any]) -> list[dict[str, Any]]:
    pie_translation = translation.get("pie_translation") or {}
    form = pie_translation.get("translation_form") or {}
    fields = [dict(row) for row in form.get("domain_fields") or [] if isinstance(row, Mapping)]
    for card_key in ("invariant_cards", "pressure_cards", "control_cards", "common_cause_cards"):
        for card in form.get(card_key) or []:
            if not isinstance(card, Mapping):
                continue
            fields.extend(dict(row) for row in card.get("fields") or [] if isinstance(row, Mapping))
    return fields


class WorldFirstRuntime:
    def __init__(self, run_root: Path | None = None) -> None:
        self.run_root = Path(run_root or DEFAULT_RUN_ROOT)
        self.campaign_root = self.run_root / "campaigns"
        self.translator = None
        if TRANSLATOR_PATH.exists():
            try:
                self.translator = load_module(TRANSLATOR_PATH, "tamagotchi_v07_translation")
            except Exception:
                self.translator = None
        # PIE_v2 operator (conjugate operational lanes) — the seated brain, guarded
        self.operator_cls = None
        if OPERATOR_PATH.exists():
            try:
                opmod = load_module(OPERATOR_PATH, "tamagotchi_v07_pie_operator")
                self.operator_cls = (
                    getattr(opmod, "PIEMainOperatorV22", None)
                    or getattr(opmod, "PIEMainOperatorV21", None)
                )
            except Exception:
                self.operator_cls = None
        self.pie_v2_bridge = None
        if PIE_V2_BRIDGE_PATH.exists():
            try:
                self.pie_v2_bridge = load_module(PIE_V2_BRIDGE_PATH, "tamagotchi_v07_pie_v2_bridge")
            except Exception:
                self.pie_v2_bridge = None

    def translate(self, text: str) -> dict[str, Any]:
        fallback = {
            "schema": "tamagotchi-world-first-translation-v0.1",
            "source_text": clean(text),
            "source_hash": payload_hash(clean(text)),
            "verdict": "LOCAL_TYPED_TRANSLATION",
        }
        if self.translator is None:
            return fallback
        try:
            receipt = self.translator.build_receipt(text)
            return {
                "schema": "tamagotchi-world-first-translation-v0.1",
                "source_text": clean(text),
                "source_hash": payload_hash(clean(text)),
                "verdict": "PIE_TRANSLATION_IMPORTED",
                "pie_translation": receipt,
            }
        except Exception as exc:
            fallback["translation_residue"] = [f"pie_translator_unavailable:{type(exc).__name__}"]
            return fallback

    def classify_realization(self, translation: Mapping[str, Any]) -> dict[str, Any]:
        fields = [row for row in translation_fields(translation) if row.get("requested", True)]
        obligations: list[dict[str, Any]] = []
        dispositions: list[str] = []

        for field in fields:
            state = clean(field.get("state")).upper() or "UNCLASSIFIED"
            if state in FILLED_SEAT_STATES:
                continue

            field_id = clean(field.get("field_id") or field.get("seat_id")) or "unnamed_role"
            structural_prefill = field.get("structural_prefill")
            prefill = structural_prefill if isinstance(structural_prefill, Mapping) else {}
            missing_components = [
                key
                for key in ("response", "accountable_authority", "provenance", "effective_date_or_version")
                if field.get(key) in (None, "", [], {}) and prefill.get(key) in (None, "", [], {})
            ]

            if state in UNDER_SPECIFIED_SEAT_STATES:
                diagnostic_class = "UNDER_SPECIFIED"
                disposition = "REFINE"
                forced_delta = {
                    "preserve_existing_seat": True,
                    "supply_missing_components": missing_components,
                }
            elif state in MISBOUND_SEAT_STATES:
                diagnostic_class = "MISBOUND"
                disposition = "REBIND"
                forced_delta = {
                    "preserve_existing_seat": True,
                    "rebind_for_stage": clean(field.get("required_by_stage")),
                }
            elif state in MISSING_SEAT_STATES:
                diagnostic_class = "MISSING"
                disposition = "ADD"
                forced_delta = {
                    "preserve_existing_seat": False,
                    "derive_or_supply_role": field_id,
                    "new_operator_class_required": "UNDETERMINED_UNTIL_UPSTREAM_MECHANISM_SEARCH",
                }
            else:
                diagnostic_class = "UNCLASSIFIED"
                disposition = "CARRY_EXACT_STATE"
                forced_delta = {
                    "preserve_existing_seat": bool(structural_prefill),
                    "exact_state_carried": state,
                }

            obligation = {
                "field_id": field_id,
                "seat_id": clean(field.get("seat_id")) or None,
                "required_by_stage": clean(field.get("required_by_stage")) or None,
                "source_state": state,
                "diagnostic_class": diagnostic_class,
                "disposition": disposition,
                "structural_prefill_present": bool(structural_prefill),
                "forced_delta": forced_delta,
            }
            obligations.append(obligation)
            if disposition not in dispositions:
                dispositions.append(disposition)

        classes = list(dict.fromkeys(row["diagnostic_class"] for row in obligations))
        if not fields:
            realization_state = "NO_TYPED_SEAT_DATA"
            dispositions = ["CARRY_TRANSLATION_RESIDUE"]
        elif not obligations:
            realization_state = "SEAT_SUFFICIENT"
            dispositions = ["USE"]
        elif len(classes) == 1:
            realization_state = classes[0]
        else:
            realization_state = "MIXED_REALIZATION_OBLIGATIONS"

        return {
            "schema": "tamagotchi-realization-audit-v0.1",
            "realization_state": realization_state,
            "dispositions": dispositions,
            "obligations": obligations,
            "obligation_count": len(obligations),
            "inquiry_state": "OPEN_CARRIED" if obligations else "OPEN_NO_REALIZATION_OBLIGATION",
            "inquiry_terminal": False,
            "terminality_rule": "only CLOSURE_OBTAINED with zero residue and zero obligations may terminate the inquiry",
        }

    def campaign_path(self, campaign_id: str) -> Path:
        return self.campaign_root / campaign_id / "campaign_state_v0_1.json"

    def event_path(self, campaign_id: str, step_id: str, phase: str) -> Path:
        return self.campaign_root / campaign_id / "events" / f"{step_id}_{phase}_v0_1.json"

    def witness_path(self, campaign_id: str, witness_id: str) -> Path:
        return self.campaign_root / campaign_id / "witnesses" / f"{witness_id}.json"

    def load_campaign(self, campaign_id: str) -> dict[str, Any]:
        path = self.campaign_path(campaign_id)
        if not path.exists():
            raise FileNotFoundError(f"Unknown campaign: {campaign_id}")
        return read_json(path)

    def save_campaign(self, campaign: dict[str, Any]) -> None:
        campaign["updated_at"] = utc_now()
        write_json(self.campaign_path(campaign["campaign_id"]), campaign)

    def active_residue(self, campaign: Mapping[str, Any]) -> list[dict[str, Any]]:
        latest: dict[str, dict[str, Any]] = {}
        for event in campaign.get("residue_events") or []:
            key = clean(event.get("residue_key"))
            if key:
                latest[key] = dict(event)
        active: list[dict[str, Any]] = []
        for key, event in latest.items():
            if clean(event.get("status")) not in {"OPEN_CARRIED", "NO_OBSERVED_CHANGE"}:
                continue
            residue = dict(event.get("residue") or {})
            residue["residue_key"] = key
            residue["source_event_id"] = event.get("event_id")
            active.append(residue)
        return active

    def append_residue_event(
        self,
        campaign: dict[str, Any],
        *,
        residue_key: str,
        status: str,
        step_id: str,
        phase: str,
        residue: Mapping[str, Any] | None = None,
        witness_id: str | None = None,
    ) -> dict[str, Any]:
        prior = [
            event
            for event in campaign.get("residue_events") or []
            if clean(event.get("residue_key")) == clean(residue_key)
        ]
        event = {
            "event_id": f"rho_event_{len(campaign.get('residue_events') or []) + 1:04d}",
            "residue_key": clean(residue_key),
            "status": clean(status),
            "step_id": clean(step_id),
            "phase": clean(phase),
            "witness_id": clean(witness_id) or None,
            "parent_event_id": clean(prior[-1].get("event_id")) if prior else None,
            "recorded_at": utc_now(),
            "residue": dict(residue or {}),
        }
        campaign.setdefault("residue_events", []).append(event)
        return event

    def new_campaign(self, root_question: str, snapshot: dict[str, Any]) -> dict[str, Any]:
        seed = {"root_question": clean(root_question), "started_at": utc_now(), "nonce": len(list(self.campaign_root.glob("*"))) if self.campaign_root.exists() else 0}
        campaign_id = f"campaign_{payload_hash(seed)[:16]}"
        campaign = {
            "schema": "tamagotchi-world-first-campaign-v0.1",
            "campaign_id": campaign_id,
            "root_question": clean(root_question),
            "started_at": seed["started_at"],
            "updated_at": seed["started_at"],
            "status": "ACTIVE",
            "revision": 0,
            "step_count": 0,
            "current_world_hash": payload_hash(snapshot),
            "last_witness_id": None,
            "pending_step": None,
            "steps": [],
            "carried_diagnostics": [],
            "residue_events": [],
            "world_perturbations": [],
            "world_hessian_collisions": [],
        }
        self.save_campaign(campaign)
        return campaign

    def derive_action(
        self,
        text: str,
        snapshot: dict[str, Any],
        translation: dict[str, Any],
        realization_audit: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        lowered = clean(text).lower()
        actions: list[dict[str, Any]] = []
        reasons: list[str] = []

        def add(action_type: str, reason: str, **extra: Any) -> None:
            actions.append({"type": action_type, "reason": reason, **extra})

        constant_id = first_alias(lowered, CONSTANT_ALIASES)
        replay_id = first_alias(lowered, REPLAY_ALIASES)
        preset_id = first_alias(lowered, WORLD_PRESETS)

        explicit_world = contains_any(lowered, ("open world", "show world", "world nursery", "switch to world"))
        explicit_circuit = contains_any(lowered, ("open evidence", "show evidence", "evidence puzzle", "switch to circuit", "open circuit"))
        explicit_constants = contains_any(lowered, ("open constants", "show constants", "constants puzzle", "switch to constants"))

        if constant_id or explicit_constants:
            add("set_mode", "constants domain admitted by translated demand", mode="constants")
            reasons.append("constants_lane")
        elif replay_id or explicit_circuit or contains_any(lowered, ("wire", "circuit board", "signal path")):
            add("set_mode", "evidence domain admitted by translated demand", mode="circuit")
            reasons.append("evidence_lane")
        elif preset_id or explicit_world:
            add("set_mode", "world domain admitted by translated demand", mode="world")
            reasons.append("world_lane")

        if constant_id:
            add("select_constant", f"translated demand implicates {constant_id}", constant_id=constant_id)
            if contains_any(lowered, ("compare", "versus", " vs ", "differ", "disagree", "residual", "same object", "two route", "two value")):
                add("compare_routes", "translated demand asks for a relational constant read")
            elif contains_any(lowered, ("break the route", "stress the route", "drop one step", "flip normalization")):
                add("stress_route", "translated demand explicitly requests route perturbation")
            elif contains_any(lowered, ("run the route", "pulse the route", "check the route")):
                add("run_route", "translated demand explicitly requests route execution")

        if replay_id:
            add("load_replay", f"translated demand names replay {replay_id}", replay_id=replay_id)
        if contains_any(lowered, ("run board", "check board", "test board", "run evidence")):
            add("run_board", "translated demand requests evidence execution")
        if contains_any(lowered, ("find critical wires", "next wires", "inspect wires")):
            add("find_critical_wires", "translated demand requests a separating intervention")
        if contains_any(lowered, ("reset board", "clear board")):
            add("reset_board", "translated demand requests board reset")

        if preset_id and constant_id is None:
            add("seed_world", f"translated demand names world seed {preset_id}", preset_id=preset_id)
        if contains_any(lowered, ("pause world",)):
            add("set_world_running", "translated demand requests world pause", desired=False)
        if contains_any(lowered, ("resume world", "run world", "start world")):
            add("set_world_running", "translated demand requests world execution", desired=True)
        if contains_any(lowered, ("wound world", "break world", "add wound")):
            add("wound_world", "translated demand requests a world perturbation")
        if contains_any(lowered, ("heal world", "repair world", "mend world")):
            add("heal_world", "translated demand requests world repair")
        if contains_any(lowered, ("load best world", "load solved board", "load clean route", "optimized solution")):
            add("apply_optimized", "translated demand requests the seated optimized face")
        if contains_any(lowered, ("load carried world", "load residue board", "load carried route", "carry residue")):
            add("apply_carried_residue", "translated demand requests the residue-carrying face")

        deduped: list[dict[str, Any]] = []
        seen: set[str] = set()
        for action in actions:
            key = action_key(action)
            if key not in seen:
                seen.add(key)
                deduped.append(action)

        return {
            "schema": "tamagotchi-deterministic-action-derivation-v0.1",
            "translation_hash": payload_hash(translation),
            "semantic_lane": reasons[0] if reasons else clean(snapshot.get("mode")) or "world_lane",
            "actions": deduped,
            "operator_obligations": list((realization_audit or {}).get("obligations") or []),
            "realization_state": clean((realization_audit or {}).get("realization_state")) or "NO_TYPED_SEAT_DATA",
            "inquiry_state": clean((realization_audit or {}).get("inquiry_state")) or "OPEN_CARRIED",
            "verdict": "ACTION_PLAN_DERIVED" if deduped else "DIAGNOSTIC_ONLY_NO_SURFACE_ACTION",
        }

    # ---- PIE_v2 brain: Construct (x) LaneCompare (x) Audit (x) Residue -------
    def _lane_binding(self) -> dict[str, Any]:
        """Seat the conjugate operational lanes from the PIE_v2 operator."""
        if self.operator_cls is None:
            return {"seated": False, "reason": "pie_v2_operator_unavailable"}
        try:
            lanes = self.operator_cls.conjugate_operational_lanes(11)
            return {
                "seated": True,
                "operator": self.operator_cls.__name__,
                "core_version": getattr(self.operator_cls, "core_version", None),
                "carrier": lanes.carrier,
                "beta": lanes.beta,
                "lane_a": {"rank": lanes.lane_a.rank, "selected": lanes.lane_a.selected,
                           "interface": lanes.lane_a.interface, "reservoir": lanes.lane_a.reservoir},
                "lane_b": {"rank": lanes.lane_b.rank, "selected": lanes.lane_b.selected,
                           "interface": lanes.lane_b.interface, "reservoir": lanes.lane_b.reservoir},
                "shared_interface": lanes.lane_a.interface == lanes.lane_b.interface,
                "compare_face": "I_thetaW lane-invariant (beta-only); Lambda-bearing readouts split",
            }
        except Exception as exc:
            return {"seated": False, "reason": f"lane_bind_error:{type(exc).__name__}"}

    def _type_closure(self, realization_audit: Mapping[str, Any] | None,
                      derivation: Mapping[str, Any]) -> dict[str, Any]:
        """Map the realization audit to a typed step closure {check, tilde, open}."""
        state = clean((realization_audit or {}).get("realization_state")) or "NO_TYPED_SEAT_DATA"
        n_ob = int((realization_audit or {}).get("obligation_count") or 0)
        n_act = len((derivation or {}).get("actions") or [])
        if state == "SEAT_SUFFICIENT" and n_ob == 0:
            mark, verdict = "check", ("STEP_CLOSURE_OBTAINED" if n_act else "SEAT_SUFFICIENT_NO_SURFACE_ACTION")
        elif state in ("UNDER_SPECIFIED", "MISBOUND", "MIXED_REALIZATION_OBLIGATIONS"):
            mark, verdict = "tilde", "ACCEPTED_WITH_RESIDUE"
        elif state == "MISSING":
            mark, verdict = "open", "OPEN_CARRIED"
        else:
            mark, verdict = "open", "OPEN_NO_TYPED_SEAT"
        return {
            "mark": mark, "verdict": verdict,
            "realization_state": state, "obligation_count": n_ob, "surface_action_count": n_act,
            "terminality_rule": "only a check STEP_CLOSURE_OBTAINED (SEAT_SUFFICIENT, zero obligations) "
                                "types a closed step; the inquiry itself never terminates on a chat turn",
        }

    def _residue_key(self, residue: Mapping[str, Any]) -> str:
        if self.pie_v2_bridge is not None:
            return self.pie_v2_bridge.residue_key(residue)
        identity = {
            "field_id": residue.get("field_id"),
            "diagnostic_class": residue.get("diagnostic_class"),
            "disposition": residue.get("disposition"),
            "translation_residue": residue.get("translation_residue"),
        }
        return f"rho_{payload_hash(identity)[:16]}"

    def _carry_residue(
        self,
        realization_audit: Mapping[str, Any] | None,
        translation: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        residue: list[dict[str, Any]] = []
        for obligation in (realization_audit or {}).get("obligations") or []:
            row = {
                "field_id": obligation.get("field_id"),
                "diagnostic_class": obligation.get("diagnostic_class"),
                "disposition": obligation.get("disposition"),
                "status": "OPEN_CARRIED",
            }
            row["residue_key"] = self._residue_key(row)
            residue.append(row)
        for translation_residue in (translation or {}).get("translation_residue") or []:
            row = {
                "translation_residue": translation_residue,
                "status": "OPEN_CARRIED",
            }
            row["residue_key"] = self._residue_key(row)
            residue.append(row)
        return residue

    def pie_v2_brain(
        self,
        text: str,
        snapshot: dict[str, Any],
        translation: dict[str, Any],
        realization_audit: Mapping[str, Any] | None = None,
        prior_residue: list[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Run a typed PIE v2 construction/audit cycle before surface execution."""
        explicit_derivation = self.derive_action(text, snapshot, translation, realization_audit)
        lane_binding = self._lane_binding()
        residue = self._carry_residue(realization_audit, translation)
        prior_residue = list(prior_residue or [])

        if self.pie_v2_bridge is not None and lane_binding.get("seated"):
            cycle = self.pie_v2_bridge.compile_runtime_successor(
                explicit_actions=explicit_derivation.get("actions") or [],
                snapshot=snapshot,
                current_residue=residue,
                prior_residue=prior_residue,
                lane_binding=lane_binding,
            )
        else:
            cycle = {
                "schema": "pie_v2_runtime_construction_audit_bridge_v0_1",
                "status": "BRIDGE_UNAVAILABLE_EXPLICIT_PLAN_PRESERVED",
                "operator_cycle": ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"],
                "collision": {
                    "status": "NOT_RUN",
                    "same_successor": False,
                    "world_hessian_status": "NOT_RUN",
                },
                "pullback": {
                    "successor": None,
                    "source_residue_keys": [],
                    "prior_residue_changed_selection": False,
                },
                "bounded_active_influence": {
                    "selection_changed": False,
                    "prior_residue_causal": False,
                },
                "actions": explicit_derivation.get("actions") or [],
            }

        derivation = dict(explicit_derivation)
        derivation["actions"] = [dict(action) for action in cycle.get("actions") or []]
        derivation["explicit_actions"] = explicit_derivation.get("actions") or []
        derivation["pie_v2_cycle"] = cycle
        derivation["verdict"] = (
            "ACTION_PLAN_DERIVED"
            if derivation["actions"]
            else "DIAGNOSTIC_ONLY_NO_SURFACE_ACTION"
        )
        closure = self._type_closure(realization_audit, derivation)

        return {
            "schema": "tamagotchi-pie-v2-brain-v0.2",
            "brain": "PIE_v2::GenerateSeparator->SortIdentify->PullbackInstantiate",
            "translation_hash": payload_hash(translation),
            "semantic_lane": derivation.get("semantic_lane"),
            "actions": derivation.get("actions", []),
            "explicit_actions": derivation.get("explicit_actions", []),
            "operator_binding": lane_binding,
            "pie_v2_cycle": cycle,
            "typed_closure": closure,
            "carried_residue": residue,
            "prior_residue": prior_residue,
            "carried_residue_count": len(residue),
            "operator_obligations": derivation.get("operator_obligations", []),
            "realization_state": derivation.get("realization_state"),
            "inquiry_state": derivation.get("inquiry_state"),
            "inquiry_terminal": False,
            "verdict": closure["verdict"],
        }
    def begin_question(self, text: str, snapshot: Mapping[str, Any] | None = None, campaign_id: str | None = None, new_campaign: bool = False) -> dict[str, Any]:
        question = clean(text)
        if not question:
            raise ValueError("Question text is required")
        world_before = normalized_snapshot(snapshot)
        if new_campaign or not campaign_id:
            campaign = self.new_campaign(question, world_before)
        else:
            campaign = self.load_campaign(campaign_id)
            if campaign.get("pending_step"):
                raise RuntimeError(f"Campaign {campaign_id} already has an unobserved step")

        before_hash = payload_hash(world_before)
        expected_hash = clean(campaign.get("current_world_hash"))
        continuity_ok = before_hash == expected_hash
        prior_witness_id = clean(campaign.get("last_witness_id")) or None
        if prior_witness_id:
            witness_path = self.witness_path(campaign["campaign_id"], prior_witness_id)
            if witness_path.exists():
                witness = read_json(witness_path)
                witness["carried_into_next_step"] = continuity_ok
                witness["carry_checked_at"] = utc_now()
                write_json(witness_path, witness)

        step_number = int(campaign.get("step_count", 0)) + 1
        step_id = f"step_{step_number:04d}"
        prior_residue = self.active_residue(campaign)
        translation = self.translate(question)
        realization_audit = self.classify_realization(translation)
        derivation = self.pie_v2_brain(
            question,
            world_before,
            translation,
            realization_audit,
            prior_residue,
        )
        residue_begin_events = [
            self.append_residue_event(
                campaign,
                residue_key=residue["residue_key"],
                status="OPEN_CARRIED",
                step_id=step_id,
                phase="begin",
                residue=residue,
            )
            for residue in derivation.get("carried_residue") or []
        ]
        brain_path = self.event_path(campaign["campaign_id"], step_id, "pie_v2_brain")
        write_json(brain_path, derivation)

        begin_receipt = {
            "schema": "tamagotchi-world-first-begin-receipt-v0.2",
            "generated_at": utc_now(),
            "campaign_id": campaign["campaign_id"],
            "step_id": step_id,
            "root_question": campaign["root_question"],
            "current_input": question,
            "world_before": world_before,
            "world_before_hash": before_hash,
            "expected_world_hash": expected_hash,
            "continuity_ok": continuity_ok,
            "prior_witness_id": prior_witness_id,
            "prior_residue": prior_residue,
            "translation": translation,
            "realization_audit": realization_audit,
            "action_derivation": derivation,
            "action_plan": derivation["actions"],
            "pie_v2_brain_receipt_path": str(brain_path),
            "residue_begin_events": residue_begin_events,
            "diagnostic_pre": {
                "classification": "WORLD_CONTINUITY_CONFIRMED" if continuity_ok else "WORLD_CONTINUITY_BREAK",
                "continuity_ok": continuity_ok,
                "root_question_bound": True,
                "surface_action_count": len(derivation["actions"]),
                "realization_state": realization_audit["realization_state"],
                "dispositions": realization_audit["dispositions"],
                "obligation_count": realization_audit["obligation_count"],
                "prior_residue_count": len(prior_residue),
                "pie_v2_cycle_status": clean((derivation.get("pie_v2_cycle") or {}).get("status")),
                "inquiry_state": realization_audit["inquiry_state"],
                "inquiry_terminal": False,
            },
        }
        begin_path = self.event_path(campaign["campaign_id"], step_id, "begin")
        write_json(begin_path, begin_receipt)
        campaign["revision"] = int(campaign.get("revision", 0)) + 1
        campaign["pending_step"] = {
            "step_id": step_id,
            "begin_receipt_path": str(begin_path),
            "pie_v2_brain_receipt_path": str(brain_path),
            "world_before_hash": before_hash,
        }
        campaign["carried_diagnostics"].append(begin_receipt["diagnostic_pre"])
        self.save_campaign(campaign)
        return {
            "schema": "tamagotchi-world-first-begin-response-v0.2",
            "campaign_id": campaign["campaign_id"],
            "step_id": step_id,
            "root_question": campaign["root_question"],
            "action_plan": derivation["actions"],
            "realization_audit": realization_audit,
            "typed_closure": derivation.get("typed_closure"),
            "operator_binding": derivation.get("operator_binding"),
            "pie_v2_cycle": derivation.get("pie_v2_cycle"),
            "carried_residue": derivation.get("carried_residue"),
            "prior_residue": prior_residue,
            "brain": derivation.get("brain"),
            "diagnostic_pre": begin_receipt["diagnostic_pre"],
            "brain_receipt_path": str(brain_path),
            "receipt_path": str(begin_path),
        }
    def observe_step(self, campaign_id: str, step_id: str, snapshot_after: Mapping[str, Any] | None = None, action_reads: list[str] | None = None) -> dict[str, Any]:
        campaign = self.load_campaign(campaign_id)
        pending = campaign.get("pending_step") or {}
        if clean(pending.get("step_id")) != clean(step_id):
            raise RuntimeError(f"Step {step_id} is not pending for campaign {campaign_id}")
        begin_receipt = read_json(Path(pending["begin_receipt_path"]))
        world_before = begin_receipt["world_before"]
        world_after = normalized_snapshot(snapshot_after)
        before_hash = payload_hash(world_before)
        after_hash = payload_hash(world_after)
        delta = structural_diff(world_before, world_after)
        action_plan = begin_receipt.get("action_plan") or []
        continuity_ok = bool(begin_receipt.get("continuity_ok"))
        realization_audit = begin_receipt.get("realization_audit") or self.classify_realization(begin_receipt.get("translation") or {})
        brain = begin_receipt.get("action_derivation") or {}
        pie_v2_cycle = brain.get("pie_v2_cycle") or {}
        source_residue_keys = list((pie_v2_cycle.get("pullback") or {}).get("source_residue_keys") or [])
        world_perturbation = {
            "schema": "pie_v2_executed_world_perturbation_v0_1",
            "status": "PIE_V2_WORLD_PERTURBATION_BRIDGE_UNAVAILABLE",
            "valid": False,
        }
        world_hessian_collision = {
            "schema": "pie_v2_executed_world_secant_collision_v0_1",
            "status": "PENDING_EXECUTED_MATCHED_PERTURBATIONS",
            "physical_hessian_status": "OPEN_REPEATABILITY_AND_LOCAL_LIMIT_REQUIRED",
        }
        world_hessian_receipt_path = None
        if self.pie_v2_bridge is not None:
            world_perturbation = self.pie_v2_bridge.compile_executed_world_perturbation(
                world_before=world_before,
                world_after=world_after,
                action_plan=action_plan,
                action_reads=list(action_reads or []),
                lane_binding=self._lane_binding(),
                step_id=step_id,
            )
            if world_perturbation.get("valid"):
                campaign.setdefault("world_perturbations", []).append(world_perturbation)
            world_hessian_collision = self.pie_v2_bridge.collide_executed_world_perturbations(
                campaign.get("world_perturbations") or []
            )
            if world_hessian_collision.get("status") == "EXECUTED_BIDIRECTIONAL_SECANT_COLLISION":
                world_hessian_receipt = {
                    **world_hessian_collision,
                    "generated_at": utc_now(),
                    "campaign_id": campaign_id,
                    "step_id": step_id,
                    "root_question": campaign["root_question"],
                    "perturbation_count": len(campaign.get("world_perturbations") or []),
                }
                world_hessian_path = self.event_path(campaign_id, step_id, "world_hessian")
                write_json(world_hessian_path, world_hessian_receipt)
                world_hessian_receipt_path = str(world_hessian_path)
                campaign.setdefault("world_hessian_collisions", []).append({
                    "step_id": step_id,
                    "status": world_hessian_collision["status"],
                    "classification": world_hessian_collision["classification"],
                    "receipt_path": world_hessian_receipt_path,
                })

        if not continuity_ok:
            classification = "WORLD_CONTINUITY_BREAK"
        elif action_plan and delta:
            classification = "BOUND_SURFACE_WITNESS"
        elif action_plan:
            classification = "PROPOSED_OPERATION_NO_OBSERVED_SURFACE_CHANGE"
        else:
            classification = "DIAGNOSTIC_ONLY_WORLD_LEDGER_MUTATION"

        if not continuity_ok:
            transition_status = "TRANSITION_REJECTED"
        elif action_plan and delta:
            transition_status = "TRANSITION_ADMISSIBLE"
        elif action_plan:
            transition_status = "RUN_COMPLETED"
        else:
            transition_status = "SCHEMA_VALID"
        inquiry_state = clean(realization_audit.get("inquiry_state")) or "OPEN_CARRIED"

        witness_id = f"witness_{payload_hash({'campaign': campaign_id, 'step': step_id, 'after': after_hash})[:16]}"
        residue_observation_status = (
            "WITNESSED_PROGRESS"
            if continuity_ok and bool(delta) and source_residue_keys
            else "NO_OBSERVED_CHANGE"
            if source_residue_keys
            else "NO_PIE_V2_RESIDUE_ACTION"
        )
        residue_observation_events = [
            self.append_residue_event(
                campaign,
                residue_key=residue_key,
                status=residue_observation_status,
                step_id=step_id,
                phase="observe",
                witness_id=witness_id,
            )
            for residue_key in source_residue_keys
        ]
        collision_status = clean(world_hessian_collision.get("status"))
        pie_v2_observation = {
            "schema": "tamagotchi-pie-v2-observation-v0.2",
            "plan_collision_status": clean((pie_v2_cycle.get("collision") or {}).get("status")),
            "source_residue_keys": source_residue_keys,
            "residue_transition_status": residue_observation_status,
            "residue_events": residue_observation_events,
            "surface_state_changed": bool(delta),
            "world_perturbation": world_perturbation,
            "world_hessian_collision": world_hessian_collision,
            "world_hessian_receipt_path": world_hessian_receipt_path,
            "world_hessian_status": (
                "EXECUTED_BIDIRECTIONAL_SECANT_COLLISION"
                if collision_status == "EXECUTED_BIDIRECTIONAL_SECANT_COLLISION"
                else "PENDING_OPPOSITE_WORLD_PERTURBATION"
                if world_perturbation.get("valid")
                else "EXECUTED_SUCCESSOR_WITNESSED_SINGLE_WORLD"
                if residue_observation_status == "WITNESSED_PROGRESS"
                else "PENDING_EXECUTED_MATCHED_PERTURBATIONS"
            ),
            "physical_hessian_status": clean(world_hessian_collision.get("physical_hessian_status")),
        }
        witness = {
            "schema": "tamagotchi-bound-world-witness-v0.1",
            "witness_id": witness_id,
            "campaign_id": campaign_id,
            "step_id": step_id,
            "root_question": campaign["root_question"],
            "created_at": utc_now(),
            "classification": classification,
            "transition_status": transition_status,
            "inquiry_state": inquiry_state,
            "inquiry_terminal": False,
            "realization_audit": realization_audit,
            "action_plan": action_plan,
            "action_reads": list(action_reads or []),
            "world_before_hash": before_hash,
            "world_after_hash": after_hash,
            "world_before": world_before,
            "world_after": world_after,
            "delta": delta,
            "bound_to_campaign": True,
            "surface_state_changed": bool(delta),
            "carried_into_next_step": None,
            "causal_audit": "PENDING_COUNTERFACTUAL" if delta else "NO_SURFACE_COUNTERFACTUAL_AVAILABLE",
            "pie_v2_observation": pie_v2_observation,
        }
        witness_path = self.witness_path(campaign_id, witness_id)
        write_json(witness_path, witness)

        changed_paths = [row["path"] for row in delta]
        operation_names = [clean(row.get("type")) for row in action_plan]
        diagnostic_output = (
            f"{transition_status} | {classification} | inquiry {inquiry_state} | "
            f"realization {realization_audit.get('realization_state')} | campaign {campaign_id} | "
            f"root question: {campaign['root_question']} | step {step_id} | "
            f"operations: {', '.join(operation_names) or 'none'} | "
            f"changed: {', '.join(changed_paths) or 'runtime ledger only'}"
        )
        observe_receipt = {
            "schema": "tamagotchi-world-first-observe-receipt-v0.1",
            "generated_at": utc_now(),
            "campaign_id": campaign_id,
            "step_id": step_id,
            "root_question": campaign["root_question"],
            "classification": classification,
            "transition_status": transition_status,
            "inquiry_state": inquiry_state,
            "inquiry_terminal": False,
            "realization_audit": realization_audit,
            "world_before_hash": before_hash,
            "world_after_hash": after_hash,
            "delta": delta,
            "witness_id": witness_id,
            "witness_path": str(witness_path),
            "diagnostic_output": diagnostic_output,
            "pie_v2_observation": pie_v2_observation,
            "stop_condition": "LOCAL_DIAGNOSTIC_EMITTED",
            "closure_status": "NOT_EVALUATED",
        }
        observe_path = self.event_path(campaign_id, step_id, "observe")
        write_json(observe_path, observe_receipt)
        campaign["step_count"] = int(campaign.get("step_count", 0)) + 1
        campaign["current_world_hash"] = after_hash
        campaign["last_witness_id"] = witness_id
        campaign["pending_step"] = None
        campaign["steps"].append({
            "step_id": step_id,
            "input": begin_receipt["current_input"],
            "classification": classification,
            "transition_status": transition_status,
            "inquiry_state": inquiry_state,
            "witness_id": witness_id,
            "begin_receipt_path": begin_receipt.get("receipt_path", str(self.event_path(campaign_id, step_id, "begin"))),
            "observe_receipt_path": str(observe_path),
        })
        campaign["carried_diagnostics"].append({
            "classification": classification,
            "transition_status": transition_status,
            "inquiry_state": inquiry_state,
            "realization_state": realization_audit.get("realization_state"),
            "witness_id": witness_id,
        })
        self.save_campaign(campaign)
        return {
            "schema": "tamagotchi-world-first-observe-response-v0.1",
            "campaign_id": campaign_id,
            "step_id": step_id,
            "root_question": campaign["root_question"],
            "classification": classification,
            "transition_status": transition_status,
            "inquiry_state": inquiry_state,
            "inquiry_terminal": False,
            "realization_audit": realization_audit,
            "diagnostic_output": diagnostic_output,
            "delta": delta,
            "witness_id": witness_id,
            "witness_path": str(witness_path),
            "pie_v2_observation": pie_v2_observation,
            "receipt_path": str(observe_path),
        }

    def audit_witness(self, campaign_id: str, witness_id: str, with_witness: Mapping[str, Any], without_witness: Mapping[str, Any]) -> dict[str, Any]:
        witness_path = self.witness_path(campaign_id, witness_id)
        witness = read_json(witness_path)
        with_state = normalized_snapshot(with_witness)
        without_state = normalized_snapshot(without_witness)
        with_hash = payload_hash(with_state)
        without_hash = payload_hash(without_state)
        counterfactual_difference = with_hash != without_hash
        presence_recovers_child = with_hash == witness["world_after_hash"]
        deletion_recovers_parent = without_hash == witness["world_before_hash"]
        verdict = "CAUSAL_WITNESS_CONFIRMED" if counterfactual_difference and presence_recovers_child and deletion_recovers_parent else "CAUSAL_WITNESS_NOT_CONFIRMED"
        claim_status = "CLAIM_WITNESSED" if verdict == "CAUSAL_WITNESS_CONFIRMED" else "CLAIM_NOT_WITNESSED"
        audit = {
            "schema": "tamagotchi-causal-witness-audit-v0.1",
            "generated_at": utc_now(),
            "campaign_id": campaign_id,
            "witness_id": witness_id,
            "counterfactual_difference": counterfactual_difference,
            "presence_recovers_child": presence_recovers_child,
            "deletion_recovers_parent": deletion_recovers_parent,
            "verdict": verdict,
            "claim_status": claim_status,
            "inquiry_terminal": False,
            "closure_status": "NOT_EVALUATED",
        }
        audit_path = self.campaign_root / campaign_id / "audits" / f"{witness_id}_CAUSAL_AUDIT_v0_1.json"
        write_json(audit_path, audit)
        witness["causal_audit"] = verdict
        witness["causal_audit_path"] = str(audit_path)
        write_json(witness_path, witness)
        audit["receipt_path"] = str(audit_path)
        return audit


RUNTIME = WorldFirstRuntime()


def begin_question(text: str, snapshot: Mapping[str, Any] | None = None, campaign_id: str | None = None, new_campaign: bool = False) -> dict[str, Any]:
    return RUNTIME.begin_question(text, snapshot, campaign_id, new_campaign)


def observe_step(campaign_id: str, step_id: str, snapshot_after: Mapping[str, Any] | None = None, action_reads: list[str] | None = None) -> dict[str, Any]:
    return RUNTIME.observe_step(campaign_id, step_id, snapshot_after, action_reads)


def audit_witness(campaign_id: str, witness_id: str, with_witness: Mapping[str, Any], without_witness: Mapping[str, Any]) -> dict[str, Any]:
    return RUNTIME.audit_witness(campaign_id, witness_id, with_witness, without_witness)

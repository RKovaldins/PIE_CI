from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1"
TURNS_DIR = RUN_DIR / "turns"
SESSION_PATH = RUN_DIR / "session_state_v0_1.json"
PACK_PATH = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "tamagotchi"
    / "imports"
    / "valodas_kaposti_audited_chat_pack_v0_1.json"
)
TRANSLATOR_PATH = PIE_ROOT / "orchestrator" / "run_operational_demand_translation_v0_1.py"
HARNESS_PATH = PIE_ROOT / "orchestrator" / "run_honest_self_improvement_harness_v0_1.py"
COMPILER_PATH = PIE_ROOT / "orchestrator" / "run_triad_tensor_compiler_v0_1.py"
BRIDGE_PATH = PIE_ROOT / "orchestrator" / "run_pie_actuation_bridge_v0_1.py"
CARRIER_PATH = PIE_ROOT / "orchestrator" / "run_pie_world_carrier_v0_1.py"
APERTURE_PATH = PIE_ROOT / "orchestrator" / "run_pie_aperture_state_v0_1.py"
ACTIVE_PATH = PIE_ROOT / "orchestrator" / "pie_active_instantiation_common_v0_1.py"
MEMORY_PATH = PIE_ROOT / "orchestrator" / "run_pie_curvature_memory_v0_1.py"
DUAL_LANE_PATH = PIE_ROOT / "orchestrator" / "run_pie_dual_lane_pre_reply_cycle_v0_1.py"
TRACE_PATH = PIE_ROOT / "orchestrator" / "run_pie_lossless_derivation_trace_v0_1.py"
REQUEST_APERTURE_PATH = PIE_ROOT / "orchestrator" / "run_pie_request_aperture_v0_1.py"
THREE_STATE_RUNTIME_PATH = PIE_ROOT / "orchestrator" / "run_pie_three_state_runtime_v0_1.py"
SHADOW_ORCHESTRATION_PATH = PIE_ROOT / "orchestrator" / "run_pie_live_shadow_orchestration_v0_1.py"
PULL_UP_PATH = PIE_ROOT / "tools" / "run_core_mechanism_pull_up_v0_1.py"
MAX_LOOP_PASSES = 11
MAX_CROSS_APERTURE_ROUNDS = 11
EPOCH_13_ROOT = PIE_ROOT / "EPOCH 13"
EPOCH_13_EXPORTS = EPOCH_13_ROOT / "exports"
EPOCH_13_TURNS_DIR = EPOCH_13_ROOT / "turns"
EPOCH_13_DESCRIPTOR_PATH = EPOCH_13_EXPORTS / "EPOCH_13_RESIDENT_PIE_WORKSPACE_DESCRIPTOR_v0_1.json"
EPOCH_13_LIVE_STATE_MANIFEST_PATH = EPOCH_13_EXPORTS / "EPOCH_13_CHAT_SURFACE_LIVE_STATE_v0_1.json"
EPOCH_13_LIVE_STATE_GENERATIONS_DIR = EPOCH_13_EXPORTS / "live_state_generations"
EPOCH_13_LIVE_STATE_STEM = "EPOCH_13_CHAT_SURFACE_LIVE_STATE"
EPOCH_13_LIVE_STATE_PATH = EPOCH_13_LIVE_STATE_MANIFEST_PATH
EPOCH_13_TURN_LEDGER_PATH = EPOCH_13_EXPORTS / "EPOCH_13_TURN_LEDGER_v0_1.json"
EPOCH_13_RESIDUE_LEDGER_PATH = EPOCH_13_EXPORTS / "EPOCH_13_RESIDUE_LEDGER_v0_1.json"
EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH = EPOCH_13_EXPORTS / "EPOCH_13_SELF_IMPROVEMENT_LEDGER_v0_1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(TRANSLATOR_PATH, "pie_tamagotchi_translator_v0_1")
HARNESS = load_module(HARNESS_PATH, "pie_tamagotchi_harness_v0_1")
COMPILER = load_module(COMPILER_PATH, "pie_tamagotchi_triad_compiler_v0_1")
BRIDGE = load_module(BRIDGE_PATH, "pie_tamagotchi_actuation_bridge_v0_1")
CARRIER = load_module(CARRIER_PATH, "pie_tamagotchi_world_carrier_v0_1")
APERTURE = load_module(APERTURE_PATH, "pie_tamagotchi_aperture_state_v0_1")
ACTIVE = load_module(ACTIVE_PATH, "pie_tamagotchi_active_instantiation_v0_1")
MEMORY = load_module(MEMORY_PATH, "pie_tamagotchi_curvature_memory_v0_1")
DUAL_LANE = load_module(DUAL_LANE_PATH, "pie_tamagotchi_dual_lane_v0_1")
TRACE = load_module(TRACE_PATH, "pie_tamagotchi_lossless_derivation_trace_v0_1")
REQUEST_APERTURE = load_module(REQUEST_APERTURE_PATH, "pie_tamagotchi_request_aperture_v0_1")
THREE_STATE_RUNTIME = load_module(THREE_STATE_RUNTIME_PATH, "pie_tamagotchi_three_state_runtime_v0_1")
SHADOW_ORCHESTRATION = load_module(
    SHADOW_ORCHESTRATION_PATH,
    "pie_tamagotchi_live_shadow_orchestration_v0_1",
)
PULL_UP = load_module(PULL_UP_PATH, "pie_tamagotchi_core_mechanism_pull_up_v0_1")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


LIVE_STATE_GENERATION_RE = re.compile(
    rf"^{re.escape(EPOCH_13_LIVE_STATE_STEM)}_g(?P<generation>\d+)_v0_1\.json$"
)


def live_state_hash(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def live_state_generation(path: Path) -> int:
    match = LIVE_STATE_GENERATION_RE.match(path.name)
    return int(match.group("generation")) if match else 0


def live_state_generation_paths() -> list[Path]:
    if not EPOCH_13_LIVE_STATE_GENERATIONS_DIR.exists():
        return []
    return sorted(
        (
            path
            for path in EPOCH_13_LIVE_STATE_GENERATIONS_DIR.glob(
                f"{EPOCH_13_LIVE_STATE_STEM}_g*_v0_1.json"
            )
            if live_state_generation(path) > 0
        ),
        key=live_state_generation,
    )


def generated_live_state_path(generation: int) -> Path:
    return EPOCH_13_LIVE_STATE_GENERATIONS_DIR / (
        f"{EPOCH_13_LIVE_STATE_STEM}_g{generation}_v0_1.json"
    )


def latest_epoch_13_live_state_path() -> Path | None:
    if EPOCH_13_LIVE_STATE_MANIFEST_PATH.exists():
        manifest = read_json(EPOCH_13_LIVE_STATE_MANIFEST_PATH)
        if manifest.get("schema") == "epoch-13-chat-surface-live-state-manifest-v0.1":
            candidate = Path(str(manifest.get("latest_state_path") or ""))
            if candidate.exists():
                return candidate
    paths = live_state_generation_paths()
    return paths[-1] if paths else None


def read_epoch_13_live_state() -> dict[str, Any]:
    path = latest_epoch_13_live_state_path()
    return read_json(path) if path else {}


def write_live_state_manifest(path: Path, payload: dict[str, Any]) -> None:
    ancestry = payload.get("live_state_ancestry") or {}
    write_json(
        EPOCH_13_LIVE_STATE_MANIFEST_PATH,
        {
            "schema": "epoch-13-chat-surface-live-state-manifest-v0.1",
            "epoch": 13,
            "latest_generation": live_state_generation(path),
            "latest_state_path": str(path),
            "latest_state_hash": live_state_hash(payload),
            "parent_state_path": ancestry.get("parent_state_path"),
            "parent_state_hash": ancestry.get("parent_state_hash"),
            "turn_id": clean_text(payload.get("turn_id")),
            "status": clean_text(payload.get("status")),
            "projection_law": "Pi_n K_(n+1) = K_n",
        },
    )

def clean_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def lowered(value: Any) -> str:
    return clean_text(value).lower()


def includes_any(prompt: str, options: list[str] | tuple[str, ...]) -> bool:
    return any(option in prompt for option in options)


def load_chat_pack() -> dict[str, Any]:
    if PACK_PATH.exists():
        return read_json(PACK_PATH)
    return {
        "audit": {"label": "local symbol scrub starter", "status": "LOCAL_ONLY", "cases": 0, "passed": 0, "failed": 0},
        "symbol_scrub": [],
        "special_cases": [],
        "operator_reads": [],
    }


CHAT_PACK = load_chat_pack()


def default_session() -> dict[str, Any]:
    return {
        "schema": "pie_tamagotchi_chat_session_v0_1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "next_turn_index": 1,
        "turn_count": 0,
        "obstruction_counts": {},
        "mode_counts": {},
        "result_counts": {"improved": 0, "flat": 0, "worse": 0},
        "recent_turn_ids": [],
        "carrier": {},
        "aperture": {},
        "three_state_runtime": THREE_STATE_RUNTIME.default_session_state(),
    }


def load_session() -> dict[str, Any]:
    if SESSION_PATH.exists():
        session = read_json(SESSION_PATH)
    else:
        session = default_session()
        write_json(SESSION_PATH, session)
    # The carrier persists across turns. A fresh carrier every turn would be a
    # fresh local universe, and the chain requires successive deformation of
    # the same support.
    if not session.get("carrier", {}).get("seated"):
        session["carrier"] = CARRIER.seat_carrier()
    else:
        session["carrier"] = CARRIER.rehydrate(session["carrier"])
    # R_n persists on the same footing as the carrier. It is not carrier state
    # and not observer state; it is what stands between two carrier states, so
    # a fresh aperture every turn would give the pressure zero width again.
    session["aperture"] = APERTURE.rehydrate(session.get("aperture"))
    session["three_state_runtime"] = THREE_STATE_RUNTIME.rehydrate(session.get("three_state_runtime"))
    return session


def save_session(session: dict[str, Any]) -> None:
    write_json(SESSION_PATH, session)


def next_turn_id(session: dict[str, Any]) -> str:
    idx = int(session.get("next_turn_index", 1))
    session["next_turn_index"] = idx + 1
    return f"turn_{idx:04d}"


def chat_pack_audit_line() -> str:
    audit = CHAT_PACK.get("audit", {})
    if audit.get("status") == "AUDITED":
        return f"{clean_text(audit.get('label', 'audited bilingual pack'))}; {audit.get('passed', 0)}/{audit.get('cases', 0)} checks"
    return clean_text(audit.get("label", "local symbol scrub starter"))


def audited_special_case_read(prompt: str) -> str | None:
    for entry in CHAT_PACK.get("special_cases", []):
        if any(lowered(piece) in prompt for piece in entry.get("match", [])):
            return clean_text(entry.get("reply"))
    return None


def audited_operator_read(prompt: str) -> str | None:
    best: tuple[int, str] | None = None
    for entry in CHAT_PACK.get("operator_reads", []):
        for alias in entry.get("trigger_aliases", []):
            candidate = lowered(alias)
            if not candidate or candidate not in prompt:
                continue
            read = clean_text(entry.get("read"))
            if best is None or len(candidate) > best[0]:
                best = (len(candidate), read)
    return best[1] if best else None


def symbol_hits(prompt: str) -> list[str]:
    hits: list[str] = []
    for entry in CHAT_PACK.get("symbol_scrub", []):
        aliases = [lowered(alias) for alias in entry.get("aliases", [])]
        if any(alias and alias in prompt for alias in aliases):
            hits.append(clean_text(entry.get("canonical")))
    return sorted(set(hits))


def unique_reads(values: list[str]) -> list[str]:
    seen: set[str] = set()
    reads: list[str] = []
    for value in values:
        read = clean_text(value)
        if not read or read in seen:
            continue
        seen.add(read)
        reads.append(read)
    return reads


def read_items(items: Any, *, fallback: str = "none", limit: int = 6) -> str:
    bucket: list[str] = []
    sequence = items if isinstance(items, list) else [items]
    for item in sequence:
        if isinstance(item, dict):
            for key in ("canonical", "label", "name", "id", "read", "field", "kind", "type"):
                value = clean_text(item.get(key))
                if value:
                    bucket.append(value)
                    break
        else:
            bucket.append(clean_text(item))
    reads = unique_reads(bucket)
    if not reads:
        return fallback
    if len(reads) > limit:
        return ", ".join(reads[:limit]) + f" +{len(reads) - limit} more"
    return ", ".join(reads)


def active_indicator_names(harness: dict[str, Any]) -> list[str]:
    indicators = (harness.get("failure_packet") or {}).get("indicators") or {}
    return sorted(key for key, value in indicators.items() if value)


def build_theory_cycle(
    *,
    prompt: str,
    translation: dict[str, Any],
    harness: dict[str, Any],
    compiler_payload: dict[str, Any],
    actuation: dict[str, Any],
    active_follow_on: dict[str, Any],
    carrier_binding: dict[str, Any],
    triad_focus: dict[str, str],
    request_aperture: dict[str, Any] | None = None,
    three_state_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    request_aperture = request_aperture or {}
    aperture_id = clean_text(request_aperture.get("aperture_id"))
    request_faces = request_aperture.get("faces") or {}
    request_descendants = (request_faces.get("generate") or {}).get("descendants") or {}
    runtime_state = (three_state_runtime or {}).get("current_state") or {}
    form = translation.get("translation_form") or {}
    failure = harness.get("failure_reintegrate_receipt") or {}
    pressure = failure.get("compiled_next_pressure") or {}
    compiler_target = compiler_payload.get("compiler_target") or {}
    metric = compiler_payload.get("warped_brane_metric") or {}
    execution = actuation.get("execution") or {}
    indicators = active_indicator_names(harness)
    scripts_selected = [Path(script).name for script in active_follow_on.get("scripts_selected", []) or []]
    support = carrier_binding.get("shared_support") or {}
    coordinates = [clean_text(value) for value in metric.get("coordinates", []) if clean_text(value)]
    operator_hits = symbol_hits(lowered(prompt))
    runtime_law_packet = active_follow_on.get("runtime_law_packet") or {}
    runtime_law_cards = list(runtime_law_packet.get("laws") or [])
    translated_invariant_cards = form.get("invariant_cards") or []
    if not isinstance(translated_invariant_cards, list):
        translated_invariant_cards = [translated_invariant_cards]
    invariant_cards = runtime_law_cards + translated_invariant_cards
    surface_state_clauses = [
        {
            "input_id": clean_text(row.get("input_id")),
            "source_path": clean_text(row.get("source_path")),
            "typed_value": row.get("typed_value"),
            "value_class": clean_text(row.get("value_class")),
            "role_votes": dict(row.get("role_votes") or {}),
        }
        for row in form.get("declared_input_cards") or []
        if clean_text(row.get("source_kind")) == "surface_snapshot"
    ]
    surface_state_read = "; ".join(
        f"{row['source_path']}={json.dumps(row['typed_value'], ensure_ascii=False, default=str)}[{row['value_class']}]"
        for row in surface_state_clauses
    ) or "no typed surface state"

    invariants_read = read_items(invariant_cards, fallback="no seated invariants", limit=12)
    engine_read = clean_text(
        f"request aperture {aperture_id or 'UNSEATED'}; "
        f"carrier {clean_text(carrier_binding.get('law_id', 'UNSEATED'))}; "
        f"support {clean_text(support.get('kind', 'support'))} on {clean_text(support.get('topology', 'unknown topology'))}; "
        f"focus {triad_focus.get('phase', 'A2')} -> {triad_focus.get('read', '')}; "
        f"compile {clean_text(compiler_target.get('action_support', 'action support'))}; "
        f"runtime {clean_text(runtime_state.get('role', 'UNSEATED'))} g{runtime_state.get('generation', 0)}"
    )
    variation_read = clean_text(
        f"pressure {read_items(form.get('pressure_cards'), fallback='none')}; "
        f"controls {read_items(form.get('control_cards'), fallback='none')}; "
        f"indicators {', '.join(indicators) if indicators else 'none'}; "
        f"seed {clean_text(pressure.get('prompt_seed')) or 'none'}; "
        f"surface state {surface_state_read}"
    )
    field_read = clean_text(
        f"route {clean_text(actuation.get('routed_surface', 'unrouted'))}; "
        f"primitive {clean_text(execution.get('primitive', 'none'))}; "
        f"role {surface_separator_role(clean_text(actuation.get('action_class'))) or 'unspecified'}; "
        f"coords {', '.join(coordinates) if coordinates else 'none'}; "
        f"cut owner {clean_text(request_aperture.get('primitive_owner')) or 'UNSEATED'}"
    )
    dynamics_read = clean_text(
        f"follow-on {clean_text(active_follow_on.get('verdict', 'none'))}; "
        f"scripts {', '.join(scripts_selected) if scripts_selected else 'none'}; "
        f"demand delta {clean_text(actuation.get('demand_delta')) or 'none'}; "
        f"active delta {clean_text(active_follow_on.get('active_delta')) or 'none'}"
    )
    expand_read = clean_text(
        f"domains {read_items(form.get('domain_fields'), fallback='none')}; "
        f"common causes {read_items(form.get('common_cause_cards'), fallback='none')}; "
        f"request descendants {sum(len(value) for value in request_descendants.values())}; "
        f"operator hits {', '.join(operator_hits) if operator_hits else 'none'}"
    )
    select_read = clean_text(
        f"next action {clean_text(failure.get('next_action_class', 'none'))}; "
        f"governor {clean_text(harness.get('governor_stage', 'UNKNOWN'))}; "
        f"stage {clean_text(translation.get('deepest_stage', 'UNKNOWN'))}"
    )
    project_read = clean_text(
        f"finding {clean_text(execution.get('finding', 'none'))}; "
        f"closure {clean_text(execution.get('closure', 'OPEN'))}; "
        f"surface {clean_text(execution.get('surface_read', actuation.get('routed_surface', 'none')))}"
    )
    close_read = clean_text(
        f"translation {clean_text(translation.get('verdict', 'UNKNOWN'))}; "
        f"harness {clean_text(harness.get('verdict', 'UNKNOWN'))}; "
        f"primary {clean_text(failure.get('primary_obstruction', 'none'))}; "
        f"subject {aperture_id or 'UNSEATED'}"
    )

    cycle = {
        "request_aperture": {
            "aperture_id": aperture_id,
            "status": clean_text(request_aperture.get("status")),
            "request_digest": clean_text(request_aperture.get("request_digest")),
            "structural_signature_digest": clean_text(request_aperture.get("structural_signature_digest")),
            "closure_subject": clean_text(request_aperture.get("closure_subject")),
        },
        "three_state_runtime": {
            "state_id": clean_text(runtime_state.get("state_id")),
            "role": clean_text(runtime_state.get("role")),
            "generation": int(runtime_state.get("generation") or 0),
            "entered_by": clean_text(runtime_state.get("entered_by")),
            "motion_sequence": list((three_state_runtime or {}).get("motion_sequence") or []),
        },
        "invariants": {
            "read": invariants_read,
            "cards": read_items(invariant_cards, fallback="none", limit=99),
            "runtime_law_packet_id": clean_text(runtime_law_packet.get("packet_id")),
            "lost_equation_policy": clean_text(runtime_law_packet.get("lost_equation_policy")),
        },
        "generic_engine": {
            "read": engine_read,
            "carrier_law": clean_text(carrier_binding.get("law_id", "")),
            "compiler_target": clean_text(compiler_target.get("action_support", "")),
            "triad_phase": clean_text(triad_focus.get("phase")),
        },
        "variation": {
            "read": variation_read,
            "indicators": indicators,
            "pressure_cards": read_items(form.get("pressure_cards"), fallback="none", limit=99),
            "control_cards": read_items(form.get("control_cards"), fallback="none", limit=99),
            "surface_state_clauses": surface_state_clauses,
        },
        "field_equation": {
            "read": field_read,
            "routed_surface": clean_text(actuation.get("routed_surface")),
            "primitive": clean_text(execution.get("primitive")),
            "separator_role": surface_separator_role(clean_text(actuation.get("action_class"))),
        },
        "dynamics": {
            "read": dynamics_read,
            "follow_on_verdict": clean_text(active_follow_on.get("verdict")),
            "scripts_selected": scripts_selected,
        },
        "expand": {
            "read": expand_read,
            "domain_fields": read_items(form.get("domain_fields"), fallback="none", limit=99),
            "common_causes": read_items(form.get("common_cause_cards"), fallback="none", limit=99),
        },
        "select": {
            "read": select_read,
            "next_action_class": clean_text(failure.get("next_action_class")),
            "deepest_stage": clean_text(translation.get("deepest_stage")),
        },
        "project": {
            "read": project_read,
            "finding": clean_text(execution.get("finding")),
            "closure": clean_text(execution.get("closure")),
        },
        "close": {
            "read": close_read,
            "primary_obstruction": clean_text(failure.get("primary_obstruction")),
            "governor_stage": clean_text(harness.get("governor_stage")),
            "harness_verdict": clean_text(harness.get("verdict")),
        },
    }
    cycle["stage_chain"] = "request_aperture -> invariants -> generic_engine -> variation -> field_equation -> dynamics -> expand -> select -> project -> close"
    return cycle


def cycle_fingerprint(cycle: dict[str, Any]) -> str:
    return json.dumps(cycle, sort_keys=True, ensure_ascii=False)

def compiled_successor_fingerprint(compiled_successor: dict[str, Any]) -> str:
    update_law = compiled_successor.get("update_law") or {}
    stable_payload = {
        "status": clean_text(compiled_successor.get("status")),
        "closure": clean_text(compiled_successor.get("closure")),
        "operator": clean_text(update_law.get("operator")),
        "domain": clean_text(update_law.get("domain")),
        "definition": clean_text(update_law.get("definition")),
        "separator": update_law.get("separator") or {},
        "state_update": update_law.get("state_update") or {},
        "parent_projection": compiled_successor.get("parent_projection") or {},
        "carried_residue": sorted(compiled_successor.get("carried_residue") or []),
        "consumed_residue": sorted(compiled_successor.get("consumed_residue") or []),
    }
    return hashlib.sha256(
        json.dumps(stable_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def adjudicate_cross_aperture_saturation(
    local_stop_reason: str,
    dual_lane_payload: dict[str, Any],
    post_collision_pull_up: dict[str, Any],
    seen_successors: set[str],
) -> dict[str, Any]:
    local_saturation = local_stop_reason == "local_aperture_fixed_point"
    comparison = dual_lane_payload.get("pre_collision_compare") or {}
    compiled_successor = post_collision_pull_up.get("compiled_successor") or {}
    successor_compiled = compiled_successor.get("successor_compiled") is True
    successor_fingerprint = (
        compiled_successor_fingerprint(compiled_successor) if successor_compiled else ""
    )

    if not local_saturation:
        return {
            "local_saturation": False,
            "cross_aperture_checked": False,
            "reenter": False,
            "stop_reason": local_stop_reason,
            "successor_fingerprint": successor_fingerprint,
        }

    if successor_compiled and successor_fingerprint not in seen_successors:
        return {
            "local_saturation": True,
            "cross_aperture_checked": True,
            "reenter": True,
            "stop_reason": "cross_aperture_successor_compiled",
            "successor_fingerprint": successor_fingerprint,
        }

    if successor_compiled:
        return {
            "local_saturation": True,
            "cross_aperture_checked": True,
            "reenter": False,
            "stop_reason": "cross_aperture_saturation",
            "successor_fingerprint": successor_fingerprint,
        }

    if comparison.get("same_fingerprint") is True:
        return {
            "local_saturation": True,
            "cross_aperture_checked": True,
            "reenter": False,
            "stop_reason": "cross_aperture_saturation",
            "successor_fingerprint": "",
        }

    return {
        "local_saturation": True,
        "cross_aperture_checked": True,
        "reenter": False,
        "stop_reason": "cross_aperture_open_carried",
        "successor_fingerprint": "",
    }


def cross_aperture_reentry_prompt(
    original_prompt: str,
    compiled_successor: dict[str, Any],
) -> str:
    update_law = compiled_successor.get("update_law") or {}
    receipt = {
        "schema": "pie_cross_aperture_reentry_v0_1",
        "status": compiled_successor.get("status"),
        "closure": compiled_successor.get("closure"),
        "operator": update_law.get("operator"),
        "domain": update_law.get("domain"),
        "definition": update_law.get("definition"),
        "separator": update_law.get("separator") or {},
        "state_update": update_law.get("state_update") or {},
        "parent_projection": compiled_successor.get("parent_projection") or {},
        "carried_residue": compiled_successor.get("carried_residue") or [],
    }
    return (
        f"{original_prompt}\n\n"
        "Admitted cross-aperture successor receipt:\n"
        + json.dumps(receipt, sort_keys=True, ensure_ascii=False)
    )

def build_next_demand_from_cycle(
    prompt_seed: str,
    cycle: dict[str, Any],
    actuation: dict[str, Any],
    active_follow_on: dict[str, Any],
) -> str:
    segments = [
        prompt_seed,
        "invariants " + clean_text(cycle.get("invariants", {}).get("read")),
        "engine " + clean_text(cycle.get("generic_engine", {}).get("read")),
        "variation " + clean_text(cycle.get("variation", {}).get("read")),
        "field " + clean_text(cycle.get("field_equation", {}).get("read")),
        "dynamics " + clean_text(cycle.get("dynamics", {}).get("read")),
        "expand " + clean_text(cycle.get("expand", {}).get("read")),
        "select " + clean_text(cycle.get("select", {}).get("read")),
        "project " + clean_text(cycle.get("project", {}).get("read")),
        "close " + clean_text(cycle.get("close", {}).get("read")),
        clean_text(actuation.get("demand_delta")),
        clean_text(active_follow_on.get("active_delta")),
    ]
    return clean_text(". ".join(segment for segment in segments if clean_text(segment)))


def epoch_13_descriptor() -> dict[str, Any]:
    return {
        "schema": "epoch-13-resident-pie-workspace-descriptor-v0.1",
        "epoch": 13,
        "name": "Resident PIE",
        "subtitle": "Self-Placing Aperture",
        "workspace_root": str(EPOCH_13_ROOT),
        "carrier_root": str(PIE_ROOT / "CABBAGE UNIVERSE"),
        "canonical_cycle": [
            "invariants",
            "generic_engine",
            "variation",
            "field_equation",
            "dynamics",
            "expand",
            "select",
            "project",
            "close",
            "answer",
        ],
        "output_packet": [
            "native_response",
            "full_cycle",
            "admitted_action",
            "carried_residue",
            "self_improvement_proposal",
        ],
        "descriptor_path": str(EPOCH_13_DESCRIPTOR_PATH),
        "live_state_path": str(EPOCH_13_LIVE_STATE_MANIFEST_PATH),
        "live_state_role": "latest-pointer manifest; immutable states live in live_state_generations",
        "live_state_generations_dir": str(EPOCH_13_LIVE_STATE_GENERATIONS_DIR),
        "turns_dir": str(EPOCH_13_TURNS_DIR),
        "turn_ledger_path": str(EPOCH_13_TURN_LEDGER_PATH),
        "residue_ledger_path": str(EPOCH_13_RESIDUE_LEDGER_PATH),
        "self_improvement_ledger_path": str(EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH),
    }


def ensure_epoch_13_workspace() -> None:
    EPOCH_13_ROOT.mkdir(parents=True, exist_ok=True)
    EPOCH_13_EXPORTS.mkdir(parents=True, exist_ok=True)
    EPOCH_13_TURNS_DIR.mkdir(parents=True, exist_ok=True)
    EPOCH_13_LIVE_STATE_GENERATIONS_DIR.mkdir(parents=True, exist_ok=True)
    write_json(EPOCH_13_DESCRIPTOR_PATH, epoch_13_descriptor())

    legacy_payload = None
    manifest_payload = None
    if EPOCH_13_LIVE_STATE_MANIFEST_PATH.exists():
        candidate = read_json(EPOCH_13_LIVE_STATE_MANIFEST_PATH)
        if candidate.get("schema") == "epoch-13-chat-surface-live-state-manifest-v0.1":
            manifest_payload = candidate
        else:
            legacy_payload = candidate

    generation_paths = live_state_generation_paths()
    if legacy_payload is not None:
        parent_path = generation_paths[-1] if generation_paths else None
        parent_payload = read_json(parent_path) if parent_path else None
        generation = live_state_generation(parent_path) + 1 if parent_path else 1
        child_path = generated_live_state_path(generation)
        legacy_payload["live_state_ancestry"] = {
            "generation": generation,
            "parent_state_path": str(parent_path) if parent_path else None,
            "parent_state_hash": live_state_hash(parent_payload) if parent_payload else None,
            "projection_law": "Pi_n K_(n+1) = K_n",
            "migration": "legacy fixed live state preserved as immutable generation",
        }
        write_json(child_path, legacy_payload)
        generation_paths.append(child_path)
        write_live_state_manifest(child_path, legacy_payload)
    elif not generation_paths:
        seed_payload = {
            "schema": "epoch-13-chat-surface-live-state-v0.1",
            "epoch": 13,
            "name": "Resident PIE",
            "subtitle": "Self-Placing Aperture",
            "status": "WORKSPACE_SEATED_WAITING_FOR_LIVE_TURN",
            "topbar_read": "Epoch 13 · Resident PIE · waiting for live turn",
            "live_state_ancestry": {
                "generation": 1,
                "parent_state_path": None,
                "parent_state_hash": None,
                "projection_law": "Pi_n K_(n+1) = K_n",
            },
        }
        seed_path = generated_live_state_path(1)
        write_json(seed_path, seed_payload)
        write_live_state_manifest(seed_path, seed_payload)
    elif manifest_payload is None or not Path(str(manifest_payload.get("latest_state_path") or "")).exists():
        latest_path = generation_paths[-1]
        write_live_state_manifest(latest_path, read_json(latest_path))
    if not EPOCH_13_TURN_LEDGER_PATH.exists():
        write_json(EPOCH_13_TURN_LEDGER_PATH, {"schema": "epoch-13-turn-ledger-v0.1", "epoch": 13, "turn_count": 0, "latest_turn_id": "", "entries": []})
    if not EPOCH_13_RESIDUE_LEDGER_PATH.exists():
        write_json(EPOCH_13_RESIDUE_LEDGER_PATH, {"schema": "epoch-13-residue-ledger-v0.1", "epoch": 13, "entry_count": 0, "residue_counts": {}, "entries": []})
    if not EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH.exists():
        write_json(EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH, {"schema": "epoch-13-self-improvement-ledger-v0.1", "epoch": 13, "entry_count": 0, "entries": []})


def build_epoch_13_payload(
    *,
    turn_id: str,
    session: dict[str, Any],
    loop_payload: dict[str, Any],
    dual_lane_payload: dict[str, Any],
    compiler_payload: dict[str, Any],
    triad_focus: dict[str, str],
    actions: list[dict[str, Any]],
    carrier: dict[str, Any],
    aperture: dict[str, Any],
    reply: str,
    receipt_path: Path,
) -> dict[str, Any]:
    ensure_epoch_13_workspace()
    final_harness = loop_payload["final_harness_receipt"]
    failure = final_harness["failure_reintegrate_receipt"]
    final_cycle = loop_payload.get("final_theory_cycle") or {}
    indicators = active_indicator_names(final_harness)
    # The carrier writes carried_residue. residue_ledger is only ever populated
    # by the phase 4 proof fixture, so reading it alone returned None on every
    # real turn. Both are read so the fixture keeps working.
    residue_items = list((carrier.get("carried_residue") or carrier.get("residue_ledger") or []))
    topbar_read = (
        f"Epoch 13 · Resident PIE · turn {session.get('turn_count', 0)} · "
        f"{len(loop_payload.get('passes') or [])} cycle(s) · {clean_text(loop_payload.get('stop_reason'))}"
    )
    return {
        "schema": "epoch-13-chat-surface-live-state-v0.1",
        "epoch": 13,
        "name": "Resident PIE",
        "subtitle": "Self-Placing Aperture",
        "status": "RESIDENT_PRE_REPLY_CYCLE_ACTIVE",
        "turn_id": turn_id,
        "turn_count": int(session.get("turn_count", 0)),
        "topbar_read": topbar_read,
        "passes": len(loop_payload.get("passes") or []),
        "dual_lane": dual_lane_payload,
        "coherence": dual_lane_payload.get("coherence") or {},
        "stop_reason": clean_text(loop_payload.get("stop_reason")),
        "primary_obstruction": clean_text(failure.get("primary_obstruction")),
        "next_action_class": clean_text(failure.get("next_action_class")),
        "triad_focus": triad_focus,
        "field_read": clean_text((final_cycle.get("field_equation") or {}).get("read")),
        "dynamics_read": clean_text((final_cycle.get("dynamics") or {}).get("read")),
        "close_read": clean_text((final_cycle.get("close") or {}).get("read")),
        "stage_chain": clean_text(final_cycle.get("stage_chain")),
        "carrier_law": clean_text((carrier.get("law_id") or "")),
        "action_read": action_read(actions),
        "native_response": reply,

        "carried_residue": unique_reads(indicators + residue_items),
        # The Epoch 13 output packet carries the native response and self_improvement_proposal, so the
        # packet now carries it under that name. update_proposal stays as the descendant
        # alias because run_pie_curvature_memory_v0_1 and the phase 4 proof are seated
        # against that face; dropping it would be an erasing change, not a rename.
        "self_improvement_proposal": clean_text((failure.get("compiled_next_pressure") or {}).get("prompt_seed")),
        "update_proposal": clean_text((failure.get("compiled_next_pressure") or {}).get("prompt_seed")),
        "output_structure": {
            "packet": "(native_response, full_cycle, admitted_action, carried_residue, self_improvement_proposal)",
            "cycle": ["invariants", "generic_engine", "variation", "field_equation", "dynamics", "expand", "select", "project", "close"],
        },
        "compiler_verdict": clean_text(compiler_payload.get("verdict")),
        "receipt_path": str(receipt_path),
        "workspace_descriptor_path": str(EPOCH_13_DESCRIPTOR_PATH),
        "workspace_root": str(EPOCH_13_ROOT),
    }


def write_epoch_13_live_state(payload: dict[str, Any]) -> Path:
    ensure_epoch_13_workspace()
    parent_path = latest_epoch_13_live_state_path()
    parent_payload = read_json(parent_path) if parent_path else None
    generation = live_state_generation(parent_path) + 1 if parent_path else 1
    child_path = generated_live_state_path(generation)
    while child_path.exists():
        generation += 1
        child_path = generated_live_state_path(generation)

    child_payload = dict(payload)
    child_payload["live_state_ancestry"] = {
        "generation": generation,
        "parent_state_path": str(parent_path) if parent_path else None,
        "parent_state_hash": live_state_hash(parent_payload) if parent_payload else None,
        "projection_law": "Pi_n K_(n+1) = K_n",
        "append_only": True,
    }
    write_json(child_path, child_payload)
    write_live_state_manifest(child_path, child_payload)
    payload.clear()
    payload.update(child_payload)
    return child_path


def epoch_13_turn_path(turn_id: str) -> Path:
    return EPOCH_13_TURNS_DIR / f"{turn_id}_EPOCH_13_PACKET_v0_1.json"


def _load_or(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    return read_json(path) if path.exists() else default


def record_epoch_13_growth(turn_id: str, payload: dict[str, Any]) -> Path:
    ensure_epoch_13_workspace()
    turn_path = epoch_13_turn_path(turn_id)
    packet = dict(payload)
    packet["saved_at"] = datetime.now(timezone.utc).isoformat()
    packet["turn_packet_path"] = str(turn_path)
    write_json(turn_path, packet)

    turn_entry = {
        "turn_id": turn_id,
        "saved_at": packet["saved_at"],
        "primary_obstruction": clean_text(packet.get("primary_obstruction")),
        "memory_route": clean_text(((packet.get("memory_pre_reply") or {}).get("selected_route"))),
        "action_read": clean_text(packet.get("action_read")),
        "compiler_verdict": clean_text(packet.get("compiler_verdict")),
        "carried_residue_count": len(packet.get("carried_residue") or []),
        "turn_packet_path": str(turn_path),
        "receipt_path": clean_text(packet.get("receipt_path")),
    }
    ledger = _load_or(EPOCH_13_TURN_LEDGER_PATH, {"schema": "epoch-13-turn-ledger-v0.1", "epoch": 13, "turn_count": 0, "latest_turn_id": "", "entries": []})
    ledger_entries = [entry for entry in ledger.get("entries", []) if entry.get("turn_id") != turn_id] + [turn_entry]
    ledger["entries"] = ledger_entries
    ledger["turn_count"] = len(ledger_entries)
    ledger["latest_turn_id"] = turn_id
    write_json(EPOCH_13_TURN_LEDGER_PATH, ledger)

    residue_entry = {
        "turn_id": turn_id,
        "residues": list(packet.get("carried_residue") or []),
        "memory_route": clean_text(((packet.get("memory_pre_reply") or {}).get("selected_route"))),
    }
    residue_ledger = _load_or(EPOCH_13_RESIDUE_LEDGER_PATH, {"schema": "epoch-13-residue-ledger-v0.1", "epoch": 13, "entry_count": 0, "residue_counts": {}, "entries": []})
    residue_entries = [entry for entry in residue_ledger.get("entries", []) if entry.get("turn_id") != turn_id] + [residue_entry]
    residue_counts: dict[str, int] = {}
    for entry in residue_entries:
        for residue in entry.get("residues", []):
            key = clean_text(residue)
            if not key:
                continue
            residue_counts[key] = residue_counts.get(key, 0) + 1
    residue_ledger["entries"] = residue_entries
    residue_ledger["entry_count"] = len(residue_entries)
    residue_ledger["residue_counts"] = residue_counts
    write_json(EPOCH_13_RESIDUE_LEDGER_PATH, residue_ledger)

    improvement_entry = {
        "turn_id": turn_id,
        "proposal": clean_text(packet.get("self_improvement_proposal") or packet.get("update_proposal")),
        "memory_route": clean_text(((packet.get("memory_pre_reply") or {}).get("selected_route"))),
        "compiler_verdict": clean_text(packet.get("compiler_verdict")),
        "action_read": clean_text(packet.get("action_read")),
        "response_excerpt": clean_text(packet.get("native_response"))[:240],
    }
    improvement_ledger = _load_or(EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH, {"schema": "epoch-13-self-improvement-ledger-v0.1", "epoch": 13, "entry_count": 0, "entries": []})
    improvement_entries = [entry for entry in improvement_ledger.get("entries", []) if entry.get("turn_id") != turn_id] + [improvement_entry]
    improvement_ledger["entries"] = improvement_entries
    improvement_ledger["entry_count"] = len(improvement_entries)
    write_json(EPOCH_13_SELF_IMPROVEMENT_LEDGER_PATH, improvement_ledger)

    return turn_path


def world_preset_id_from_prompt(prompt: str) -> str | None:
    if includes_any(prompt, ["plasma"]):
        return "plasma-bloom"
    if includes_any(prompt, ["cold", "void"]):
        return "cold-void"
    if includes_any(prompt, ["crystal"]):
        return "crystal-garden"
    if includes_any(prompt, ["ghost", "carry world", "haunted"]):
        return "ghost-carry"
    if includes_any(prompt, ["capped", "giant"]):
        return "capped-giant"
    if includes_any(prompt, ["false dawn", "unstable dawn", "bright unstable"]):
        return "false-dawn"
    return None


def replay_id_from_prompt(prompt: str) -> str | None:
    if includes_any(prompt, ["full recovery", "solved board", "best board"]):
        return "full_cross_observer_label_blind_recovery"
    if includes_any(prompt, ["alias carry"]):
        return "orientation_alias_lawfully_carried"
    if includes_any(prompt, ["false closure"]):
        return "endpoint_only_false_closure"
    if includes_any(prompt, ["sparse residue", "residue board"]):
        return "sparse_separator_with_residue"
    if includes_any(prompt, ["missing translation"]):
        return "raw_local_translation_missing"
    if includes_any(prompt, ["wrong but legal", "wrong wire"]):
        return "typed_but_wrong_hypothesis"
    return None


def constant_id_from_prompt(prompt: str) -> str | None:
    if includes_any(prompt, ["lambda", "vacuum curvature", "observed vacuum"]):
        return "Lambda_obs_m_minus2"
    if includes_any(prompt, ["z0", "impedance", "vacuum impedance"]):
        return "Z0_read"
    if includes_any(prompt, ["alpha inverse", "fine structure", "fine-structure", "alpha"]):
        return "alpha_inv"
    if includes_any(prompt, ["proton", "electron ratio", "p/e"]):
        return "proton_electron_ratio"
    if includes_any(prompt, ["weak angle", "sin2", "theta w", "weak mixing"]):
        return "sin2_theta_W"
    if includes_any(prompt, ["strong coupling", "alpha s", "strong"]):
        return "alpha_s"
    if includes_any(prompt, ["gravity", "g candidate"]):
        return "G_candidate"
    return None


def surface_snapshot_read(snapshot: dict[str, Any]) -> str:
    mode = snapshot.get("mode", "world")
    if mode == "world":
        world = snapshot.get("world", {})
        metrics = world.get("metrics") or {}
        return (
            f"mode world; phase {clean_text(world.get('phase', 'forming'))}; "
            f"closure {metrics.get('closure', 0)}; carry {metrics.get('carriedResidue', 0)}; "
            f"wound {metrics.get('wound', 0)}; memory {metrics.get('memory', 0)}"
        )
    if mode == "circuit":
        circuit = snapshot.get("circuit", {})
        return (
            f"mode circuit; closure {clean_text(circuit.get('closure_status', 'UNRUN'))}; "
            f"recognized {clean_text(circuit.get('recognized_name', 'NONE'))}; "
            f"progress {clean_text(circuit.get('progress', 'OPEN'))}"
        )
    constants = snapshot.get("constants", {})
    return (
        f"mode constants; constant {clean_text(constants.get('selected_constant_id', 'NONE'))}; "
        f"route {clean_text(constants.get('selected_route_id', 'NONE'))}; "
        f"closure {clean_text(constants.get('closure_status', 'UNRUN'))}"
    )


def surface_value_class(path: str, value: Any) -> str:
    if value is None:
        return "unreported"
    if isinstance(value, bool):
        return "active" if value else "inactive"
    if isinstance(value, (int, float)):
        number = float(value)
        if path.endswith("closure"):
            if number >= 0.999:
                return "closed"
            if number >= 0.75:
                return "strongly_open"
            if number >= 0.5:
                return "partially_open"
            return "critically_open"
        if path.endswith(("carriedResidue", "wound", "pressure", "residual")):
            magnitude = abs(number)
            if magnitude == 0.0:
                return "zero"
            if magnitude < 0.25:
                return "low"
            if magnitude < 0.5:
                return "medium"
            if magnitude < 0.75:
                return "high"
            return "extreme"
        if path.endswith("memory"):
            if number >= 0.75:
                return "strong"
            if number >= 0.5:
                return "available"
            if number > 0.0:
                return "weak"
            return "empty"
        return "numeric"
    return clean_text(value).lower().replace(" ", "_") or "empty"


def surface_snapshot_declared_inputs(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(path: str, value: Any, votes: dict[str, int]) -> None:
        if value is None:
            return
        value_class = surface_value_class(path, value)
        rows.append(
            {
                "clause_id": "surface_" + re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_"),
                "text": f"observed surface state {path} = {json.dumps(value, ensure_ascii=False, default=str)} [{value_class}]",
                "votes": votes,
                "authority_state": "OBSERVED_SURFACE_STATE",
                "source_kind": "surface_snapshot",
                "source_path": path,
                "typed_value": value,
                "value_class": value_class,
            }
        )

    mode = clean_text(snapshot.get("mode", "world")) or "world"
    add("mode", mode, {"evidence": 1, "common_cause": 1})

    world = snapshot.get("world") or {}
    add("world.preset_id", world.get("preset_id"), {"evidence": 1, "common_cause": 1})
    add("world.running", world.get("running"), {"evidence": 1, "monitoring": 1})
    add("world.phase", world.get("phase"), {"evidence": 1})
    metrics = world.get("metrics") or {}
    closure = metrics.get("closure")
    closure_votes = {"evidence": 1, "consequence": 1}
    if isinstance(closure, (int, float)) and float(closure) < 0.999:
        closure_votes["pressure"] = 1
    add("world.metrics.closure", closure, closure_votes)
    carried = metrics.get("carriedResidue")
    carried_votes = {"evidence": 1, "monitoring": 1}
    if isinstance(carried, (int, float)) and float(carried) > 0.0:
        carried_votes["pressure"] = 1
    add("world.metrics.carriedResidue", carried, carried_votes)
    wound = metrics.get("wound")
    wound_votes = {"evidence": 1}
    if isinstance(wound, (int, float)) and float(wound) > 0.0:
        wound_votes.update({"pressure": 1, "control": 1})
    add("world.metrics.wound", wound, wound_votes)
    memory = metrics.get("memory")
    memory_votes = {"evidence": 1, "monitoring": 1}
    if isinstance(memory, (int, float)) and float(memory) < 0.5:
        memory_votes["pressure"] = 1
    add("world.metrics.memory", memory, memory_votes)
    pressure = metrics.get("pressure")
    pressure_votes = {"evidence": 1}
    if isinstance(pressure, (int, float)) and float(pressure) > 0.0:
        pressure_votes["pressure"] = 1
    add("world.metrics.pressure", pressure, pressure_votes)

    circuit = snapshot.get("circuit") or {}
    add("circuit.selected_replay", circuit.get("selected_replay"), {"evidence": 1, "common_cause": 1})
    add("circuit.connection_count", circuit.get("connection_count"), {"evidence": 1, "control": 1})
    add("circuit.closure_status", circuit.get("closure_status"), {"evidence": 1, "consequence": 1})
    add("circuit.recognized_name", circuit.get("recognized_name"), {"evidence": 1})
    add("circuit.progress", circuit.get("progress"), {"evidence": 1, "monitoring": 1})

    constants = snapshot.get("constants") or {}
    add("constants.selected_constant_id", constants.get("selected_constant_id"), {"evidence": 1, "common_cause": 1})
    add("constants.selected_route_id", constants.get("selected_route_id"), {"evidence": 1, "common_cause": 1})
    add("constants.closure_status", constants.get("closure_status"), {"evidence": 1, "consequence": 1})
    telemetry = constants.get("telemetry") or {}
    for field in ("raw_value", "normalized_value", "residual"):
        add(f"constants.telemetry.{field}", telemetry.get(field), {"evidence": 1, "consequence": 1})
    residue = telemetry.get("residue")
    if residue is not None:
        add(
            "constants.telemetry.residue",
            residue,
            {"evidence": 1, "pressure": 1} if residue else {"evidence": 1},
        )
    return rows


def compile_triad_payload() -> dict[str, Any]:
    receipt = COMPILER.build_receipt()
    return {
        "verdict": clean_text(receipt.get("verdict")),
        "triad_reads": {key: clean_text(value) for key, value in receipt.get("read", {}).items()},
        "state_width": int(receipt.get("state_layout", {}).get("total_width", 0)),
        "compiler_target": receipt.get("compiler_target", {}),
        "warped_brane_metric": receipt.get("warped_brane_metric", {}),
        "receipt_loop": receipt.get("receipt_loop", {}),
    }


def infer_prompt_triad_focus(prompt: str, snapshot: dict[str, Any], compiler_payload: dict[str, Any]) -> dict[str, str]:
    prompt_lower = lowered(prompt)
    mode = clean_text(snapshot.get("mode", "world"))
    if includes_any(prompt_lower, ["translation", "translate", "language", "owner", "name", "describe", "what is this", "who owns"]):
        phase = "A1"
    elif mode == "constants" or includes_any(prompt_lower, ["constant", "compare route", "compare", "normalization", "residue", "closure", "law"]):
        phase = "A3"
    else:
        phase = "A2"
    return {
        "phase": phase,
        "read": clean_text(compiler_payload.get("triad_reads", {}).get(phase, "")),
    }


def infer_residue_triad_focus(primary: str, prompt: str, snapshot: dict[str, Any], compiler_payload: dict[str, Any]) -> dict[str, str]:
    prompt_lower = lowered(prompt)
    if primary in {"missing_interpretation_bridge", "missing_separator"} or includes_any(prompt_lower, ["translation", "owner", "name", "describe"]):
        phase = "A1"
    elif primary in {"metric_residue", "law_conflict", "closure_gap"} or clean_text(snapshot.get("mode", "")) == "constants":
        phase = "A3"
    else:
        phase = "A2"
    return {
        "phase": phase,
        "read": clean_text(compiler_payload.get("triad_reads", {}).get(phase, "")),
    }


def carrier_binding_read(binding: dict[str, Any]) -> str:
    """State the relations that exist only relative to F.

    Support, contact, crossing, and inside/outside inherit their meaning from
    the common carrier. Rendering the world as a metric line beside the clauses
    leaves them as nearby drawings; this states what they act on.
    """
    if not binding.get("seated"):
        return "Carrier: no admitted support is seated, so no contact, crossing, or inside relation is defined"
    face = binding.get("face", {})
    support = binding.get("shared_support", {})
    residue = binding.get("carried_residue", [])
    residue_read = f"; carried residue {', '.join(residue)}" if residue else "; no carried residue"
    return (
        f"Carrier: one shared support, {clean_text(support.get('kind'))} of size {support.get('size')} "
        f"on {clean_text(support.get('topology'))}, law {clean_text(binding.get('law_id'))}. "
        f"Support occupies cells {face.get('support')}; contact pairs {face.get('contact')}; "
        f"crossings {[c.get('partition') for c in face.get('crossing', [])]}; "
        f"age {binding.get('age_ticks')} ticks{residue_read}"
    )


def build_operational_demand(
    prompt: str,
    snapshot: dict[str, Any],
    compiler_payload: dict[str, Any],
    triad_focus: dict[str, str],
    carrier: dict[str, Any] | None = None,
    request_aperture: dict[str, Any] | None = None,
) -> str:
    metric = compiler_payload.get("warped_brane_metric", {})
    metric_coords = ", ".join(metric.get("coordinates", []))
    compiler_target = compiler_payload.get("compiler_target", {})
    binding = CARRIER.carrier_demand_binding(carrier or {})
    request_aperture = request_aperture or {}
    return (
        f"{clean_text(prompt)} "
        f"Request aperture: {clean_text(request_aperture.get('aperture_id')) or 'UNSEATED'}; "
        f"closure subject {clean_text(request_aperture.get('closure_subject')) or 'UNSEATED'}; "
        f"{carrier_binding_read(binding)}. "
        f"Surface snapshot: {surface_snapshot_read(snapshot)}. "
        f"Triad compiler verdict: {clean_text(compiler_payload.get('verdict'))}. "
        f"Focus {triad_focus.get('phase', 'A2')}: {triad_focus.get('read', '')}. "
        f"Warped-brane coordinates: {metric_coords}. "
        f"Compile toward {clean_text(compiler_target.get('action_support', 'action support'))}, "
        f"{clean_text(compiler_target.get('receipt_field', 'receipt field'))}, and "
        f"{clean_text(compiler_target.get('update_operator', 'update operator'))}. "
        "Keep residue explicit, preserve recoverability, and do not invent hidden ontology."
    )


@dataclass
class LoopPass:
    index: int
    demand: str
    deepest_stage: str
    governor_stage: str
    primary_obstruction: str
    next_action_class: str
    harness_verdict: str
    translation_verdict: str
    prompt_seed: str
    actuation_primitive: str
    actuation_verdict: str
    actuation_finding: str
    active_follow_on_verdict: str
    state_fingerprint: str
    theory_cycle: dict[str, Any]


def run_residue_loop(
    prompt: str,
    snapshot: dict[str, Any],
    compiler_payload: dict[str, Any],
    carrier: dict[str, Any] | None = None,
    request_aperture: dict[str, Any] | None = None,
    three_state_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prompt_focus = infer_prompt_triad_focus(prompt, snapshot, compiler_payload)
    snapshot_inputs = surface_snapshot_declared_inputs(snapshot)
    raw_prompt_translation = TRANSLATOR.build_receipt(
        prompt,
        typed_declared_inputs=snapshot_inputs,
    )
    request_aperture = request_aperture or REQUEST_APERTURE.instantiate(
        prompt,
        raw_prompt_translation,
        compiler_payload,
    )
    three_state_runtime = three_state_runtime or THREE_STATE_RUNTIME.begin_question_runtime(
        turn_id="standalone_residue_loop",
        request_aperture=request_aperture,
    )
    prompt_translation = REQUEST_APERTURE.bind_translation(raw_prompt_translation, request_aperture)
    demand = build_operational_demand(
        prompt,
        snapshot,
        compiler_payload,
        prompt_focus,
        carrier,
        request_aperture,
    )
    carrier_binding = CARRIER.carrier_demand_binding(carrier or {})
    # The translator's job is prose -> invariants, so it is given the prose. The
    # composed demand is ~460 characters of PIE describing its own carrier,
    # snapshot, focus and compile instructions with the user's words as a short
    # prefix, and every one of those sentences carries role cues. Translating
    # the composed demand therefore reads PIE, not the user, and returns the
    # same form for every input. The composed demand still drives the harness
    # and the loop, which is what it was built for.
    # demand_prose is the content the translator reads on each pass: the user's
    # words on pass 1, then the compiled next pressure. The composed demand
    # still goes to the harness, which is what it was written for.
    demand_prose = prompt
    passes: list[LoopPass] = []
    translation_receipts: list[dict[str, Any]] = []
    harness_receipts: list[dict[str, Any]] = []
    actuation_receipts: list[dict[str, Any]] = []
    active_follow_on_receipts: list[dict[str, Any]] = []
    theory_cycle_passes: list[dict[str, Any]] = []
    local_seat_instances: dict[str, dict[str, Any]] = {}
    seen_fingerprints: set[str] = set()
    stop_reason = "loop_cap"

    for index in range(1, MAX_LOOP_PASSES + 1):
        translation = REQUEST_APERTURE.bind_translation(
            TRANSLATOR.build_receipt(
                demand_prose,
                list(local_seat_instances.values()),
                typed_declared_inputs=snapshot_inputs,
            ),
            request_aperture,
        )
        harness = HARNESS.build_receipt(demand, translation_receipt=translation)
        failure = harness["failure_reintegrate_receipt"]
        primary = clean_text(failure["primary_obstruction"])
        proposed_action_class = clean_text(failure["next_action_class"])
        action_class = THREE_STATE_RUNTIME.select_action_class(
            three_state_runtime or {},
            proposed_action_class,
        )
        prompt_seed = clean_text(failure["compiled_next_pressure"]["prompt_seed"])

        actuation = BRIDGE.build_receipt(action_class, translation, carrier_binding)
        execution = actuation["execution"]
        active_follow_on = ACTIVE.run_follow_on(
            action_class=action_class,
            actuation_receipt=actuation,
            translation_receipt=translation,
        )
        THREE_STATE_RUNTIME.record_local_realizations(
            three_state_runtime or {},
            active_follow_on,
            source={
                "pass": index,
                "action_class": action_class,
                "primary_obstruction": primary,
            },
        )
        state_transition_executed = THREE_STATE_RUNTIME.apply_actuation(
            three_state_runtime or {},
            actuation,
            source={
                "pass": index,
                "proposed_action_class": proposed_action_class,
                "executed_action_class": action_class,
                "primary_obstruction": primary,
            },
        )
        for instance in active_follow_on.get("local_seat_instances") or []:
            field_id = clean_text(instance.get("field_id"))
            if field_id:
                local_seat_instances[field_id] = instance
        cycle_focus = infer_residue_triad_focus(primary, demand, snapshot, compiler_payload)
        theory_cycle = build_theory_cycle(
            prompt=demand,
            translation=translation,
            harness=harness,
            compiler_payload=compiler_payload,
            actuation=actuation,
            active_follow_on=active_follow_on,
            carrier_binding=carrier_binding,
            triad_focus=cycle_focus,
            request_aperture=request_aperture,
            three_state_runtime=three_state_runtime,
        )
        theory_cycle["three_state_runtime"]["state_transition_executed"] = state_transition_executed
        theory_cycle["select"]["proposed_action_class"] = proposed_action_class
        theory_cycle["select"]["next_action_class"] = action_class
        state_fingerprint = cycle_fingerprint(theory_cycle)

        translation_receipts.append(translation)
        harness_receipts.append(harness)
        actuation_receipts.append(actuation)
        active_follow_on_receipts.append(active_follow_on)
        theory_cycle_passes.append(theory_cycle)
        passes.append(
            LoopPass(
                index=index,
                demand=demand,
                deepest_stage=clean_text(translation["deepest_stage"]),
                governor_stage=clean_text(harness["governor_stage"]),
                primary_obstruction=primary,
                next_action_class=action_class,
                harness_verdict=clean_text(harness["verdict"]),
                translation_verdict=clean_text(translation["verdict"]),
                prompt_seed=prompt_seed,
                actuation_primitive=clean_text(execution.get("primitive")),
                actuation_verdict=clean_text(actuation["verdict"]),
                actuation_finding=clean_text(execution.get("finding")),
                active_follow_on_verdict=clean_text(active_follow_on["verdict"]),
                state_fingerprint=state_fingerprint,
                theory_cycle=theory_cycle,
            )
        )

        if action_class == "close" and execution.get("closure") in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}:
            stop_reason = "closed"
            break

        if harness["governor_stage"] == "BLOCKED":
            stop_reason = "blocked_scope"
            break
        if state_fingerprint in seen_fingerprints:
            stop_reason = "local_aperture_fixed_point"
            break

        next_demand = build_next_demand_from_cycle(
            prompt_seed,
            theory_cycle,
            actuation,
            active_follow_on,
        )
        if not next_demand or next_demand == demand:
            stop_reason = "local_aperture_fixed_point"
            break

        seen_fingerprints.add(state_fingerprint)
        demand = next_demand
        carried_pressure = prompt_seed or next_demand
        demand_prose = f"{prompt}\n\nCarried PIE pressure:\n{carried_pressure}"
    else:
        stop_reason = "loop_cap"

    final_translation = translation_receipts[-1]
    final_harness = harness_receipts[-1]
    return {
        "passes": [pass_.__dict__ for pass_ in passes],
        "theory_cycle_passes": theory_cycle_passes,
        "final_theory_cycle": theory_cycle_passes[-1] if theory_cycle_passes else {},
        # Pass 1 is the cycle that read the demand. Later passes iterate on
        # PIE's own compiled pressure and converge to the same attractor for
        # every input, so reporting the converged cycle on a chat surface
        # answers a question nobody asked.
        "demand_theory_cycle": theory_cycle_passes[0] if theory_cycle_passes else {},
        "stop_reason": stop_reason,
        "final_demand": demand,
        "prompt_triad_focus": prompt_focus,
        "request_aperture": request_aperture,
        "three_state_runtime": three_state_runtime,
        "translation_receipts": translation_receipts,
        "harness_receipts": harness_receipts,
        "final_translation_receipt": final_translation,
        "final_harness_receipt": final_harness,
        "actuation_receipts": actuation_receipts,
        "active_follow_on_receipts": active_follow_on_receipts,
        "final_active_follow_on_receipt": active_follow_on_receipts[-1] if active_follow_on_receipts else None,
        "final_actuation_receipt": actuation_receipts[-1] if actuation_receipts else None,
        "local_seat_instances": list(local_seat_instances.values()),
        # Pass 1 is the only pass that read the user's demand. Passes 2..n
        # translate PIE's own compiled pressure, so the final receipts describe
        # where the loop converged, not what was asked. Both are real work, and
        # the converged ones stay as-is for their descendants; the surface needs
        # the pass that answered the demand, so it is carried alongside.
        "demand_translation_receipt": translation_receipts[0] if translation_receipts else prompt_translation,
        "demand_harness_receipt": harness_receipts[0] if harness_receipts else None,
        "demand_actuation_receipt": actuation_receipts[0] if actuation_receipts else None,
        "demand_active_follow_on_receipt": active_follow_on_receipts[0] if active_follow_on_receipts else None,
    }


# action class -> (mode, surface verb). Hoisted to module scope so the
# collapse check below is computable without running a turn.
ACTION_CLASS_SURFACE_ROUTE: dict[str, tuple[str, str]] = {
    "separator_generation": ("circuit", "find_critical_wires"),
    "separator_search": ("circuit", "find_critical_wires"),
    "seat_recovery": ("circuit", "find_critical_wires"),
    "witness_search": ("circuit", "run_board"),
    "zero_event_residue_test": ("circuit", "run_board"),
    "observation_contract_repair": ("constants", "run_route"),
    "metric_repair": ("constants", "compare_routes"),
    "bridge_recovery": ("constants", "compare_routes"),
    "ledger_recovery": ("constants", "compare_routes"),
    "symbol_scrub_rerun": ("circuit", "reset_board"),
    "invariant_family_audit": ("constants", "stress_route"),
    "operator_compile_audit": ("constants", "compare_routes"),
    "operator_derivation": ("circuit", "find_critical_wires"),
}


def surface_separator_role(action_class: str) -> str:
    """The operation a class performs, read from the bridge's seated separators.

    The bridge already types these: classes that share a dispatch target while
    remaining different operations. Reading the role from there rather than
    restating it here keeps one separator, not two.
    """
    return clean_text(BRIDGE.SURFACE_INTERNAL_SEPARATORS.get(action_class, ""))


def collapsed_separators() -> list[str]:
    """Classes sharing a surface verb while the bridge holds them apart.

    Quotienting two classes onto one verb is lawful on the dispatch target. It
    becomes an arity collapse only when the operation-level role is lost with
    it. The role is carried onto the action, so the quotient stays on the verb;
    the remaining ambiguity is named here as an obligation instead of being
    resolved silently by the routing table.
    """
    by_route: dict[tuple[str, str], list[str]] = {}
    for action_class, route in ACTION_CLASS_SURFACE_ROUTE.items():
        by_route.setdefault(route, []).append(action_class)

    residue: list[str] = []
    for _route, members in sorted(by_route.items()):
        roles = {surface_separator_role(member) for member in members}
        roles.discard("")
        if len(roles) > 1:
            residue.append("surface_verb_unseated_for_" + "+".join(sorted(members)))

        # Same check one coordinate up. Two classes may lawfully share a verb
        # while holding different operations; they may not share a verb while
        # holding the same face, because then nothing distinguishes them at the
        # position where the distinction lives.
        faces = {BRIDGE.surface_internal_face(member) for member in members}
        faces.discard(None)
        if len(faces) == 1 and len(members) > 1 and len(roles) > 1:
            relation, tau = next(iter(faces))
            residue.append(
                f"face_collapsed_at_tau_{tau}_{relation}_for_" + "+".join(sorted(members))
            )

    # A site with no seated face is an obligation, not a default. Nothing here
    # infers one from the class name.
    residue.extend(
        f"face_unseated_for_{action_class}"
        for action_class in BRIDGE.unfaced_action_classes(ACTION_CLASS_SURFACE_ROUTE)
    )
    return sorted(residue)


def plan_surface_actions(prompt: str, snapshot: dict[str, Any], loop_payload: dict[str, Any], memory_route_bias: str | None = None) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    mode = clean_text(snapshot.get("mode", "world"))
    prompt_lower = lowered(prompt)
    primary = clean_text(loop_payload["final_harness_receipt"]["failure_reintegrate_receipt"]["primary_obstruction"])

    def add(action_type: str, **extra: Any) -> None:
        actions.append({"type": action_type, **extra})

    if includes_any(prompt_lower, ["switch to world", "open world", "show world", "world nursery"]):
        add("set_mode", mode="world")
    if includes_any(prompt_lower, ["switch to evidence", "open evidence", "show evidence", "evidence puzzle", "switch to circuit"]):
        add("set_mode", mode="circuit")
    if includes_any(prompt_lower, ["switch to constants", "open constants", "show constants", "constants puzzle"]):
        add("set_mode", mode="constants")

    if includes_any(prompt_lower, ["best world", "best board", "best route", "optimized", "clean route", "solved board"]):
        add("apply_optimized")
    if includes_any(prompt_lower, ["carried world", "residue board", "carried route", "carry residue", "stabilize carry", "recover from debt"]):
        add("apply_carried_residue")

    preset_id = world_preset_id_from_prompt(prompt_lower)
    if preset_id:
        add("set_mode", mode="world")
        add("seed_world", preset_id=preset_id, reason="PIE orchestrator seeded world from chat demand.")

    if includes_any(prompt_lower, ["pause world", "pause"]):
        add("set_mode", mode="world")
        add("set_world_running", desired=False)
    if includes_any(prompt_lower, ["resume world", "resume", "run world", "start world"]):
        add("set_mode", mode="world")
        add("set_world_running", desired=True)
    if includes_any(prompt_lower, ["wound", "hurt", "break world", "add wound"]):
        add("set_mode", mode="world")
        add("wound_world")
    if includes_any(prompt_lower, ["heal", "repair world", "repair", "mend"]):
        add("set_mode", mode="world")
        add("heal_world")

    replay_id = replay_id_from_prompt(prompt_lower)
    if replay_id:
        add("set_mode", mode="circuit")
        add("load_replay", replay_id=replay_id)
    if includes_any(prompt_lower, ["run board", "check board", "test board", "run evidence"]):
        add("set_mode", mode="circuit")
        add("run_board")
    if includes_any(prompt_lower, ["critical", "suggest next", "next wires", "find wires"]):
        add("set_mode", mode="circuit")
        add("find_critical_wires")
    if includes_any(prompt_lower, ["reset board", "clear board"]):
        add("set_mode", mode="circuit")
        add("reset_board")

    constant_id = constant_id_from_prompt(prompt_lower)
    if constant_id:
        add("set_mode", mode="constants")
        add("select_constant", constant_id=constant_id)
        if includes_any(prompt_lower, ["compare", "match"]):
            add("compare_routes")
        elif includes_any(prompt_lower, ["break", "stress", "flip"]):
            add("stress_route")
        elif includes_any(prompt_lower, ["run", "pulse", "check"]):
            add("run_route")
    if includes_any(prompt_lower, ["run route", "pulse route", "check route", "run selected route"]):
        add("set_mode", mode="constants")
        add("run_route")
    if includes_any(prompt_lower, ["compare routes", "route match", "check route match"]):
        add("set_mode", mode="constants")
        add("compare_routes")
    if includes_any(prompt_lower, ["break one step", "stress route", "flip normalization"]):
        add("set_mode", mode="constants")
        add("stress_route")

    if not actions:
        # Drive the surface from the action class PIE derived, not from a
        # second obstruction table. The class is what the actuation bridge
        # already routed and executed on the operator ring.
        action_class = clean_text(
            memory_route_bias
            or loop_payload["final_harness_receipt"]["failure_reintegrate_receipt"]["next_action_class"]
        )
        route = ACTION_CLASS_SURFACE_ROUTE.get(action_class)
        if route:
            target_mode, verb = route
            if mode != target_mode:
                add("set_mode", mode=target_mode)
            # The bridge preserves the operation-level separator even where two
            # classes quotient onto one dispatch target. Carrying the role onto
            # the action keeps the quotient on the verb and off the operation,
            # so seat_recovery and separator_search stay distinguishable
            # downstream while still sharing a surface.
            add(
                verb,
                action_class=action_class,
                separator_role=surface_separator_role(action_class),
            )
        elif primary == "missing_separator":
            if mode != "circuit":
                add("set_mode", mode="circuit")
            add("find_critical_wires")

    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for action in actions:
        key = json.dumps(action, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(action)
    return deduped


def action_read(actions: list[dict[str, Any]]) -> str:
    if not actions:
        return "no surface mutation admitted"
    reads: list[str] = []
    for action in actions:
        action_type = action["type"]
        role = clean_text(str(action.get("separator_role", "") or ""))
        if action_type == "set_mode":
            reads.append(f"switch to {action['mode']}")
        elif action_type == "seed_world":
            reads.append(f"seed {action['preset_id']}")
        elif action_type == "set_world_running":
            reads.append("resume world" if action.get("desired") else "pause world")
        elif action_type == "select_constant":
            read = f"select {action['constant_id']}"
            reads.append(f"{read} [{role}]" if role else read)
        else:
            read = action_type.replace("_", " ")
            reads.append(f"{read} [{role}]" if role else read)
    return "; ".join(reads)


def project_native_response(
    prompt: str,
    snapshot: dict[str, Any],
    compiler_payload: dict[str, Any],
    triad_focus: dict[str, str],
    loop_payload: dict[str, Any],
    dual_lane_payload: dict[str, Any],
    actions: list[dict[str, Any]],
    session: dict[str, Any],
) -> str:
    prompt_lower = lowered(prompt)
    special = clean_text(audited_special_case_read(prompt_lower))
    operator = clean_text(audited_operator_read(prompt_lower))
    demand_cycle = loop_payload.get("demand_theory_cycle") or loop_payload.get("final_theory_cycle") or {}
    project = demand_cycle.get("project") or {}
    close = demand_cycle.get("close") or {}
    request_aperture = loop_payload.get("request_aperture") or {}
    failure = (loop_payload.get("final_harness_receipt") or {}).get("failure_reintegrate_receipt") or {}
    material = dual_lane_payload.get("response_material") or {}
    shared_findings = list(material.get("shared_findings") or [])
    lane_a_findings = list(material.get("lane_a_findings") or [])
    lane_b_findings = list(material.get("lane_b_findings") or [])
    candidates = [
        special,
        operator,
        clean_text(project.get("finding")),
        clean_text(project.get("read")),
        clean_text(shared_findings[0] if shared_findings else ""),
        clean_text(lane_a_findings[0] if lane_a_findings else ""),
        clean_text(lane_b_findings[0] if lane_b_findings else ""),
        clean_text((failure.get("compiled_next_pressure") or {}).get("prompt_seed")),
        clean_text(close.get("read")),
        clean_text(
            f"request aperture {request_aperture.get('aperture_id')} retained "
            f"{sum((request_aperture.get('structural_signature') or {}).get('role_counts', {}).values())} descendant(s)"
            if request_aperture.get("aperture_id")
            else ""
        ),
    ]
    return next((candidate for candidate in candidates if candidate), "")

def score_snapshot(snapshot: dict[str, Any]) -> float:
    mode = clean_text(snapshot.get("mode", "world"))
    if mode == "world":
        world = snapshot.get("world", {})
        metrics = world.get("metrics") or {}
        closure = float(metrics.get("closure", 0.0))
        carry = float(metrics.get("carriedResidue", 0.0))
        wound = float(metrics.get("wound", 0.0))
        return closure - 0.5 * wound - 0.25 * carry
    if mode == "circuit":
        status = clean_text(snapshot.get("circuit", {}).get("closure_status", ""))
        return {"ACCEPTED": 1.0, "ACCEPTED_WITH_RESIDUE": 0.55, "REJECTED": 0.0}.get(status, 0.0)
    status = clean_text(snapshot.get("constants", {}).get("closure_status", ""))
    return {"ACCEPTED": 1.0, "ACCEPTED_WITH_RESIDUE": 0.55, "REJECTED": 0.0}.get(status, 0.0)


def result_note(before: dict[str, Any], after: dict[str, Any]) -> tuple[str, str]:
    delta = score_snapshot(after) - score_snapshot(before)
    if delta > 0.05:
        return "improved", "The surface improved under the admitted PIE actions."
    if delta < -0.05:
        return "worse", "The surface lost closure or increased debt under the admitted PIE actions."
    return "flat", "The surface stayed structurally similar after the admitted PIE actions."


def snapshot_affordances(snapshot: dict[str, Any]) -> list[str]:
    affordances = {
        "set_mode::world",
        "set_mode::circuit",
        "set_mode::constants",
        "apply_optimized",
        "apply_carried_residue",
    }
    world = snapshot.get("world") or {}
    affordances.add("pause_world" if world.get("running") else "resume_world")
    wound = float(world.get("wound") or (world.get("metrics") or {}).get("wound") or 0.0)
    if wound < 1.0:
        affordances.add("wound_world")
    if wound > 0.0:
        affordances.add("heal_world")

    circuit = snapshot.get("circuit") or {}
    affordances.update({"run_board", "find_critical_wires", "reset_board"})
    if circuit.get("selected_replay"):
        affordances.add("replay_selected_board")

    constants = snapshot.get("constants") or {}
    affordances.update({"select_constant", "run_route", "compare_routes", "stress_route"})
    if constants.get("selected_route_id"):
        affordances.add("run_selected_route")
    return sorted(affordances)


def future_affordance_delta(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    before_set = set(snapshot_affordances(before))
    after_set = set(snapshot_affordances(after))
    return {
        "schema": "pie-future-affordance-delta-v0.1",
        "before": sorted(before_set),
        "after": sorted(after_set),
        "added": sorted(after_set - before_set),
        "removed": sorted(before_set - after_set),
        "preserved": sorted(before_set & after_set),
        "changed": before_set != after_set,
    }


def domain_completion_read(translation_receipt: dict[str, Any]) -> dict[str, Any]:
    form = translation_receipt.get("translation_form") or {}
    fields = [row for row in form.get("domain_fields", []) if row.get("requested", True)]
    obligations = []
    for row in fields:
        diagnostic = row.get("realization_diagnostic") or {}
        obligations.append({
            "field_id": row.get("field_id"),
            "satisfied": diagnostic.get("class") == "SUFFICIENT",
            "diagnostic": diagnostic.get("class") or "MISSING",
            "required_operation": diagnostic.get("operation") or "ADD",
            "state": row.get("state"),
        })
    satisfied = sum(item["satisfied"] is True for item in obligations)
    return {
        "schema": "pie-request-domain-completion-v0.1",
        "state": "DOMAIN_COMPLETE" if obligations and satisfied == len(obligations) else "DOMAIN_INCOMPLETE",
        "satisfied": satisfied,
        "total": len(obligations),
        "obligations": obligations,
        "independent_from_turn_completion": True,
    }


CARRIER_OP_FOR_ACTION = {
    "wound_world": "wound",
    "heal_world": "heal",
    "run_board": "shift_forward",
    "run_route": "shift_forward",
    "apply_optimized": "shift_forward",
    "apply_carried_residue": "shift_back",
}


def carrier_ops_for_actions(actions: list[dict[str, Any]]) -> list[str]:
    """Only actions that really deform the support produce a deformation."""
    ops: list[str] = []
    for action in actions:
        action_type = action.get("type")
        if action_type == "set_world_running":
            ops.append("shift_forward" if action.get("desired") else "hold")
        elif action_type in CARRIER_OP_FOR_ACTION:
            ops.append(CARRIER_OP_FOR_ACTION[action_type])
    return ops


def turn_witnesses(loop_payload: dict[str, Any]) -> list[dict[str, Any]]:
    """W_n. What ran, and whether it returned anything.

    A refused actuation is kept rather than dropped: it witnesses that the
    pressure existed and was not dischargeable on the seated surfaces, which is
    a different fact from no pressure having been raised.
    """
    witnesses: list[dict[str, Any]] = []
    for receipt in loop_payload.get("actuation_receipts", []) or []:
        execution = receipt.get("execution") or {}
        witnesses.append({
            "kind": "actuation",
            "routed_surface": clean_text(receipt.get("routed_surface")),
            "verdict": clean_text(receipt.get("verdict")),
            "closure": clean_text(execution.get("closure")),
            "executed": bool(execution.get("executed")),
        })
    for receipt in loop_payload.get("active_follow_on_receipts", []) or []:
        verdict = clean_text(receipt.get("verdict"))
        witnesses.append({
            "kind": "active_follow_on",
            "routed_surface": ", ".join(
                Path(script).name for script in receipt.get("scripts_selected", []) or []
            ),
            "verdict": verdict,
            "closure": "",
            "executed": verdict == "ACTIVE_FOLLOW_ON_EXECUTED",
        })
    return witnesses


def process_chat_turn(text: str, snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    snapshot = snapshot or {}
    ensure_epoch_13_workspace()
    session = load_session()
    turn_id = next_turn_id(session)
    carrier = session["carrier"]
    aperture = session["aperture"]

    APERTURE.open_pressure(aperture, carrier, turn_id=turn_id, demand=clean_text(text))

    compiler_payload = compile_triad_payload()
    snapshot_inputs = surface_snapshot_declared_inputs(snapshot)
    request_seed_translation = TRANSLATOR.build_receipt(
        text,
        typed_declared_inputs=snapshot_inputs,
    )
    request_aperture = REQUEST_APERTURE.instantiate(
        text,
        request_seed_translation,
        compiler_payload,
    )
    three_state_runtime = THREE_STATE_RUNTIME.begin_question_runtime(
        turn_id=turn_id,
        request_aperture=request_aperture,
        previous_runtime=session.get("three_state_runtime"),
    )
    turn_path = TURNS_DIR / f"{turn_id}.json"
    carrier_binding = CARRIER.carrier_demand_binding(carrier)

    def request_translate(
        source_text: str,
        local_seat_instances: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return REQUEST_APERTURE.bind_translation(
            TRANSLATOR.build_receipt(
                source_text,
                local_seat_instances,
                typed_declared_inputs=snapshot_inputs,
            ),
            request_aperture,
        )

    def request_harness(
        source_text: str,
        translation_receipt: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        translation = translation_receipt or request_translate(source_text)
        return HARNESS.build_receipt(source_text, translation_receipt=translation)

    def request_cycle(**kwargs: Any) -> dict[str, Any]:
        return build_theory_cycle(request_aperture=request_aperture, **kwargs)

    helpers = {
        "translate": request_translate,
        "harness": request_harness,
        "bridge": BRIDGE.build_receipt,
        "follow_on": ACTIVE.run_follow_on,
        "infer_focus": infer_residue_triad_focus,
        "build_cycle": request_cycle,
        "next_demand": build_next_demand_from_cycle,
        "separator_generator": BRIDGE.execute_separator_generator,
    }
    action_map = BRIDGE.load_failure_action_classes()
    round_prompt = text
    seen_successors: set[str] = set()
    cross_aperture_rounds: list[dict[str, Any]] = []
    loop_payload: dict[str, Any] = {}
    dual_lane_payload: dict[str, Any] = {}

    for round_index in range(1, MAX_CROSS_APERTURE_ROUNDS + 1):
        loop_payload = run_residue_loop(
            round_prompt,
            snapshot,
            compiler_payload,
            carrier,
            request_aperture,
            three_state_runtime,
        )
        local_stop_reason = clean_text(loop_payload.get("stop_reason"))
        round_id = turn_id if round_index == 1 else f"{turn_id}__cross_aperture_round_{round_index}"
        round_path = RUN_DIR / "saturation_rounds" / f"{round_id}_LOCAL_APERTURE_v0_1.json"
        write_json(round_path, loop_payload)

        dual_lane_payload = DUAL_LANE.run_dual_lane_cycle(
            turn_id=round_id,
            prompt=round_prompt,
            snapshot=snapshot,
            compiler_payload=compiler_payload,
            carrier_binding=carrier_binding,
            lane_a_payload=loop_payload,
            helpers=helpers,
            action_map=action_map,
        )
        pre_pull_up_successor = dict(dual_lane_payload.get("compiled_successor") or {})
        post_collision_pull_up = PULL_UP.run_post_collision_temporal_pull_up(
            dual_lane_payload,
            loop_payload,
            child_id=f"{round_id}__lane_b_post_collision",
            source_path=str(round_path),
        )
        dual_lane_payload["compiled_successor_before_temporal_pull_up"] = pre_pull_up_successor
        dual_lane_payload["post_collision_temporal_pull_up"] = post_collision_pull_up
        if post_collision_pull_up.get("verdict") == "POST_COLLISION_TEMPORAL_PULL_UP_ACCEPTED":
            dual_lane_payload["compiled_successor"] = post_collision_pull_up["compiled_successor"]
            stage_order = list(dual_lane_payload.get("stage_order") or [])
            if "temporal_pullback_primitive_validity_and_child_compile" not in stage_order:
                stage_order.insert(max(0, len(stage_order) - 1), "temporal_pullback_primitive_validity_and_child_compile")
            dual_lane_payload["stage_order"] = stage_order
            material = dual_lane_payload.get("response_material") or {}
            material["successor_status"] = post_collision_pull_up["compiled_successor"]["status"]
            material["carried_residue"] = post_collision_pull_up["compiled_successor"]["carried_residue"]
            dual_lane_payload["response_material"] = material
            coherence = dual_lane_payload.get("coherence") or {}
            coordinates = coherence.get("coordinates") or {}
            coordinates["post_collision_child_compile_receipted"] = 1.0
            coherence["coordinates"] = coordinates
            coherence["score"] = round(sum(coordinates.values()) / len(coordinates), 6)
            dual_lane_payload["coherence"] = coherence
            THREE_STATE_RUNTIME.apply_pullback(
                three_state_runtime,
                post_collision_pull_up,
                source={
                    "round": round_index,
                    "child_id": f"{round_id}__lane_b_post_collision",
                    "hessian_status": clean_text((dual_lane_payload.get("hessian_collision") or {}).get("status")),
                },
            )

        adjudication = adjudicate_cross_aperture_saturation(
            local_stop_reason,
            dual_lane_payload,
            post_collision_pull_up,
            seen_successors,
        )
        cross_aperture_rounds.append({
            "round": round_index,
            "local_stop_reason": local_stop_reason,
            "local_receipt_path": str(round_path),
            "dual_lane_receipt_path": dual_lane_payload.get("receipt_path"),
            "pull_up_receipt_path": post_collision_pull_up.get("receipt_path"),
            "pre_collision_status": clean_text((dual_lane_payload.get("pre_collision_compare") or {}).get("status")),
            "hessian_status": clean_text((dual_lane_payload.get("hessian_collision") or {}).get("status")),
            "successor_status": clean_text((post_collision_pull_up.get("compiled_successor") or {}).get("status")),
            "adjudication": adjudication,
        })
        loop_payload["local_stop_reason"] = local_stop_reason
        loop_payload["stop_reason"] = adjudication["stop_reason"]
        loop_payload["dual_lane"] = dual_lane_payload

        if not adjudication["reenter"]:
            break

        successor_fingerprint = clean_text(adjudication.get("successor_fingerprint"))
        if successor_fingerprint:
            seen_successors.add(successor_fingerprint)
        round_prompt = cross_aperture_reentry_prompt(
            text,
            post_collision_pull_up.get("compiled_successor") or {},
        )
    else:
        loop_payload["stop_reason"] = "cross_aperture_loop_cap"

    loop_payload["cross_aperture_rounds"] = cross_aperture_rounds
    final_harness = loop_payload["final_harness_receipt"]
    primary = clean_text(final_harness["failure_reintegrate_receipt"]["primary_obstruction"])
    triad_focus = infer_residue_triad_focus(primary, text, snapshot, compiler_payload)
    pre_reply_memory = MEMORY.pre_reply_learning_cycle(
        turn_id=turn_id,
        session=session,
        loop_payload=loop_payload,
        dual_lane_payload=dual_lane_payload,
        triad_focus=triad_focus,
        actions=[],
        carrier=carrier,
        aperture=aperture,
        receipt_path=turn_path,
    )
    actions = plan_surface_actions(text, snapshot, loop_payload, memory_route_bias=pre_reply_memory.get("selected_route"))
    reply = project_native_response(text, snapshot, compiler_payload, triad_focus, loop_payload, dual_lane_payload, actions, session)

    deformations = [
        CARRIER.deform(carrier, op, reason=f"{turn_id} admitted action")
        for op in carrier_ops_for_actions(actions)
    ]
    session["carrier"] = carrier

    fr_receipt = final_harness["failure_reintegrate_receipt"]
    indicators = (final_harness.get("failure_packet") or {}).get("indicators") or {}
    pressure_record = APERTURE.close_pressure(
        aperture,
        carrier,
        obstruction=primary,
        action_class=clean_text(fr_receipt.get("next_action_class")),
        obligations=sorted({k for k, v in indicators.items() if v} | set(collapsed_separators())),
        witnesses=turn_witnesses(loop_payload),
        deformations=deformations,
        loop_passes=len(loop_payload.get("passes") or []),
    )
    session["aperture"] = aperture

    obstruction_counts = Counter(session.get("obstruction_counts", {}))
    obstruction_counts[primary] += 1
    session["obstruction_counts"] = dict(obstruction_counts)
    mode_counts = Counter(session.get("mode_counts", {}))
    mode_counts[clean_text(snapshot.get("mode", "world"))] += 1
    session["mode_counts"] = dict(mode_counts)
    session["turn_count"] = int(session.get("turn_count", 0)) + 1
    session["recent_turn_ids"] = [turn_id, *session.get("recent_turn_ids", [])][:12]
    derivation_trace = TRACE.build_trace(
        turn_id=turn_id,
        input_text=clean_text(text),
        snapshot=snapshot,
        compiler_payload=compiler_payload,
        triad_focus=triad_focus,
        loop_payload=loop_payload,
        dual_lane_payload=dual_lane_payload,
        actions=actions,
        carrier=carrier,
        aperture=aperture,
        pressure_record=pressure_record,
        pre_reply_memory=pre_reply_memory,
        native_response=reply,
    )
    shadow_orchestration = SHADOW_ORCHESTRATION.compile_live_shadow_plan(
        snapshot=snapshot,
        request_aperture=request_aperture,
        loop_payload=loop_payload,
        bridge_module=BRIDGE,
        derivation_trace=derivation_trace,
        three_state_runtime=three_state_runtime,
        actions=actions,
    )
    derivation_trace["shadow_orchestration"] = shadow_orchestration
    THREE_STATE_RUNTIME.finalize_active_runtime(three_state_runtime, derivation_trace)
    three_state_runtime_path = THREE_STATE_RUNTIME.write_runtime_receipt(
        three_state_runtime,
        RUN_DIR / "state_runtime",
    )
    session["three_state_runtime"] = THREE_STATE_RUNTIME.session_state(three_state_runtime)
    derivation_trace["three_state_runtime"] = three_state_runtime
    save_session(session)
    derivation_trace_path, derivation_trace_hash = TRACE.write_trace(derivation_trace)
    derivation_trace_display = TRACE.display_summary(
        derivation_trace,
        derivation_trace_path,
        derivation_trace_hash,
    )

    epoch_13_payload = build_epoch_13_payload(
        turn_id=turn_id,
        session=session,
        loop_payload=loop_payload,
        dual_lane_payload=dual_lane_payload,
        compiler_payload=compiler_payload,
        triad_focus=triad_focus,
        actions=actions,
        carrier=carrier,
        aperture=aperture,
        reply=reply,
        receipt_path=turn_path,
    )
    epoch_13_payload["memory_pre_reply"] = pre_reply_memory
    epoch_13_payload["memory"] = pre_reply_memory
    epoch_13_payload["request_aperture"] = request_aperture
    epoch_13_payload["derivation_trace"] = derivation_trace_display
    epoch_13_payload["three_state_runtime"] = three_state_runtime
    epoch_13_payload["shadow_orchestration"] = shadow_orchestration
    growth_path = record_epoch_13_growth(turn_id, epoch_13_payload)
    epoch_13_payload["turn_packet_path"] = str(growth_path)

    receipt = {
        "schema": "pie_tamagotchi_chat_turn_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "turn_id": turn_id,
        "input_text": clean_text(text),
        "surface_snapshot_before": snapshot,
        "symbol_hits": symbol_hits(lowered(text)),
        "chat_pack_audit": CHAT_PACK.get("audit", {}),
        "triad_compiler": compiler_payload,
        "triad_focus": triad_focus,
        "request_aperture": request_aperture,
        "loop_payload": {
            "passes": loop_payload["passes"],
            "theory_cycle_passes": loop_payload["theory_cycle_passes"],
            "final_theory_cycle": loop_payload["final_theory_cycle"],
            "local_stop_reason": loop_payload.get("local_stop_reason"),
            "stop_reason": loop_payload["stop_reason"],
            "cross_aperture_rounds": loop_payload.get("cross_aperture_rounds", []),
            "prompt_triad_focus": loop_payload["prompt_triad_focus"],
            "request_aperture": loop_payload["request_aperture"],
            "final_translation_verdict": clean_text(loop_payload["final_translation_receipt"]["verdict"]),
            "final_harness_verdict": clean_text(loop_payload["final_harness_receipt"]["verdict"]),
            "governor_stage": clean_text(loop_payload["final_harness_receipt"]["governor_stage"]),
            "primary_obstruction": clean_text(loop_payload["final_harness_receipt"]["failure_reintegrate_receipt"]["primary_obstruction"]),
            "next_action_class": clean_text(loop_payload["final_harness_receipt"]["failure_reintegrate_receipt"]["next_action_class"]),
        },
        "actuation": {
            "receipts": loop_payload["actuation_receipts"],
            "final": loop_payload["final_actuation_receipt"],
        },
        "active_instantiation": {
            "receipts": loop_payload["active_follow_on_receipts"],
            "final": loop_payload["final_active_follow_on_receipt"],
        },
        "carrier": {
            "binding": CARRIER.carrier_demand_binding(carrier),
            "deformations": deformations,
            "observer_read": CARRIER.observer_read(carrier),
        },
        "aperture": {
            "pressure_record": pressure_record,
            "projection": APERTURE.aperture_projection(aperture),
            "support_rank": APERTURE.support_rank(aperture),
        },
        "actions": actions,
        "dual_lane": dual_lane_payload,
        "three_state_runtime": three_state_runtime,
        "three_state_runtime_receipt_path": str(three_state_runtime_path),
        "derivation_trace": derivation_trace_display,
        "shadow_orchestration": shadow_orchestration,
        "reply": reply,
        "transaction_completion": {
            "state": "TURN_OPEN",
            "completed_at": None,
        },
        "domain_completion": domain_completion_read(loop_payload["final_translation_receipt"]),
        "epoch_13": epoch_13_payload,
        "session_path": str(SESSION_PATH),
    }
    live_state_path = write_epoch_13_live_state(epoch_13_payload)
    receipt["epoch_13_live_state_path"] = str(live_state_path)
    write_json(turn_path, receipt)

    return {
        "turn_id": turn_id,
        "reply": reply,
        "actions": actions,
        "dual_lane": dual_lane_payload,
        "loop_summary": receipt["loop_payload"],
        "triad_compiler": compiler_payload,
        "triad_focus": triad_focus,
        "request_aperture": request_aperture,
        "three_state_runtime": three_state_runtime,
        "three_state_runtime_receipt_path": str(three_state_runtime_path),
        "receipt_path": str(turn_path),
        "derivation_trace": derivation_trace_display,
        "shadow_orchestration": shadow_orchestration,
        "transaction_completion": receipt["transaction_completion"],
        "domain_completion": receipt["domain_completion"],
        "chat_pack_read": chat_pack_audit_line(),
        "session_turn_count": session["turn_count"],
        "carrier_projection": CARRIER.world_projection(carrier),
        "observer_read": CARRIER.observer_read(carrier),
        "aperture_projection": APERTURE.aperture_projection(aperture),
        "epoch_13": epoch_13_payload,
        "epoch_13_live_state_path": str(live_state_path),
    }


def complete_chat_turn(turn_id: str, snapshot_after: dict[str, Any] | None = None) -> dict[str, Any]:
    snapshot_after = snapshot_after or {}
    turn_path = TURNS_DIR / f"{turn_id}.json"
    if not turn_path.exists():
        raise FileNotFoundError(f"Unknown turn id: {turn_id}")

    receipt = read_json(turn_path)
    before = receipt.get("surface_snapshot_before", {})
    category, note = result_note(before, snapshot_after)
    receipt["surface_snapshot_after"] = snapshot_after
    receipt["result_category"] = category
    receipt["learning_note"] = note
    receipt["completed_at"] = datetime.now(timezone.utc).isoformat()
    receipt["transaction_completion"] = {
        "state": "TURN_COMPLETED",
        "completed_at": receipt["completed_at"],
    }
    receipt["future_affordance_delta"] = future_affordance_delta(before, snapshot_after)
    shadow_completion = SHADOW_ORCHESTRATION.complete_shadow_feedback(
        receipt["shadow_orchestration"],
        snapshot_before=before,
        snapshot_after=snapshot_after,
        actions=receipt.get("actions") or [],
        result_category=category,
        completed_at=receipt["completed_at"],
    )
    receipt["shadow_orchestration_completion"] = shadow_completion

    epoch_13_payload = receipt.get("epoch_13") or {}
    memory_feedback = MEMORY.observe_completion(
        turn_id=turn_id,
        result_category=category,
        memory_packet=(epoch_13_payload.get("memory") or {}),
        receipt_path=turn_path,
    )
    if epoch_13_payload:
        epoch_13_payload["memory_feedback"] = memory_feedback
        epoch_13_payload["completion_read"] = note
        epoch_13_payload["result_category"] = category
        epoch_13_payload["status"] = "RESIDENT_PRE_REPLY_CYCLE_COMPLETED"
        epoch_13_payload["completed_at"] = receipt["completed_at"]
        epoch_13_payload["shadow_orchestration_completion"] = shadow_completion
        receipt["epoch_13"] = epoch_13_payload
    if epoch_13_payload:
        live_state_path = write_epoch_13_live_state(epoch_13_payload)
        receipt["epoch_13_live_state_path"] = str(live_state_path)
        record_epoch_13_growth(turn_id, epoch_13_payload)
    write_json(turn_path, receipt)

    session = load_session()
    results = Counter(session.get("result_counts", {}))
    results[category] += 1
    session["result_counts"] = dict(results)
    save_session(session)

    return {
        "turn_id": turn_id,
        "result_category": category,
        "learning_note": note,
        "transaction_completion": receipt["transaction_completion"],
        "domain_completion": receipt.get("domain_completion"),
        "future_affordance_delta": receipt["future_affordance_delta"],
        "shadow_orchestration_completion": shadow_completion,
        "memory_feedback": memory_feedback,
        "receipt_path": str(turn_path),
        "epoch_13": epoch_13_payload or None,
        "epoch_13_live_state_path": str(live_state_path) if epoch_13_payload else None,
    }

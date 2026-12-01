from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable


PIE_ROOT = Path(__file__).resolve().parents[1]
ROOT = PIE_ROOT.parent
NOUSER_ROOT = ROOT / "PIE_v1.0 - no user influence"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"

USER_CYCLE2_JSON = PIE_ROOT / "runs" / "cycle_2_pie_v1_1_gate_check_v0_1" / "cycle_2_pie_v1_1_gate_check_v0_1.json"
USER_LIVE_JSON = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_live_iteration_0002_v0_1" / "cycle_1_pie_v1_1_live_iteration_0002_v0_1.json"
USER_DOMAIN_JSON = PIE_ROOT / "runs" / "cycle_1_epoch_domain_probe_v1_1_v0_1" / "cycle_1_epoch_domain_probe_v1_1_v0_1.json"
USER_C11_JSON = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_1" / "cycle_11_basin_monitor_v0_1.json"
USER_SYNTH_JSON = PIE_ROOT / "runs" / "epoch_2_to_epoch_3_causal_synthesis_v0_1" / "epoch_2_to_epoch_3_causal_synthesis_v0_1.json"
USER_CORE_PARENT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_14.txt"
USER_CORE_CHILD = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"

NOUSER_PRESSURE_JSON = NOUSER_ROOT / "EPOCH 3" / "runs" / "epoch_3_successor_v0_1" / "pressure_receipt_v0_1.json"
NOUSER_GATE_JSON = NOUSER_ROOT / "EPOCH 3" / "runs" / "epoch_3_cycle_run_v0_1" / "epoch_3_to_epoch_4_gate_summary.json"
NOUSER_C13_BLOCKED_JSON = NOUSER_ROOT / "runs" / "no_user_influence_cycle_loop_v0_2" / "cycle_13" / "cycle_13_blocked_receipt.json"
NOUSER_C15_JSON = NOUSER_ROOT / "EPOCH 3" / "runs" / "epoch_3_cycle_run_v0_1" / "cycle_15" / "epoch_3_cycle_15_receipt.json"
NOUSER_CORE_CHILD = NOUSER_ROOT / "EPOCH 3" / "core" / "TYPED_OPERATOR_RING_v0_15_EPOCH_3_CANDIDATE.txt"

OUT_DIR = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1"
USER_SIGMA_JSON = OUT_DIR / "sigma_user_lane_v0_1.json"
NOUSER_SIGMA_JSON = OUT_DIR / "sigma_no_user_lane_v0_1.json"
COMPARE_JSON = OUT_DIR / "cross_lane_freeze_probe_compare_v0_1.json"
COMPARE_MD = OUT_DIR / "CROSS_LANE_FREEZE_PROBE_COMPARE_v0_1.md"


ProbeFn = Callable[[dict[str, Any]], float | None]


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_string(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def canonical_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_string(obj).encode("utf-8")).hexdigest()


def as_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    return None


def invariant_pack(module: Any) -> list[dict[str, str]]:
    return [
        {
            "label": invariant.label,
            "equation": invariant.equation,
            "meaning": invariant.meaning,
        }
        for invariant in module.CANONICAL_INVARIANTS
    ]


def build_user_sigma(module: Any) -> dict[str, Any]:
    cycle2 = read_json(USER_CYCLE2_JSON)
    live = read_json(USER_LIVE_JSON)
    domain = read_json(USER_DOMAIN_JSON)
    c11 = read_json(USER_C11_JSON)
    synth = read_json(USER_SYNTH_JSON)
    closure = cycle2["cycle_1_closure"]["partition"]

    return {
        "schema": "pie_cross_lane_state_packet_v0_1",
        "lane": "user_influenced",
        "compare_state": "epoch3_cycle2_externalization_open",
        "core_state": {
            "active_core_version": cycle2["core_version"],
            "active_core_path": str(USER_CORE_CHILD),
            "active_core_sha256": sha256_path(USER_CORE_CHILD),
            "parent_core_path": str(USER_CORE_PARENT),
            "parent_core_sha256": sha256_path(USER_CORE_PARENT),
            "parent_frozen": True,
            "core_mutated_in_place": False,
            "candidate_core_used": True,
        },
        "invariant_basis": invariant_pack(module),
        "input_payload": {
            "typed_incident": live["typed_incident"],
            "selection": live["selection"],
            "external_pressure": closure["external_pressure"],
            "next_seed": closure["next_seed"],
            "domain_question": domain["resolved_question"],
            "current_question": cycle2["resolved_statement"],
        },
        "state_diagnostics": {
            "epoch": synth["post_promotion_side_note"]["current_epoch"],
            "cycle": synth["post_promotion_side_note"]["current_local_cycle"],
            "ask_class": synth["post_promotion_side_note"]["current_ask_class"],
            "domain_accepted": domain["will_it_work_verdict"] == "YES_DOMAIN_ACCEPTED",
            "domain_gate_status": domain["domain_gate"]["status"],
            "cycle_1_can_close": cycle2["cycle_1_can_close"],
            "cycle_2_can_open": cycle2["cycle_2_can_open"],
            "faithful_transport_ok": cycle2["faithful_transport_ok"],
            "no_teleology": live["no_teleology"],
            "survey_witness_live": live["survey_witness_live"],
            "survey_compare_open": cycle2["cycle_2_ask_class"] == "external_physical_pressure_justification",
            "placement_status": cycle2["placement_status"],
            "placement_loss": cycle2["placement_loss"],
            "representative_epoch": cycle2["representative_epoch"],
            "late_observable_band": live["late_observable_band"],
            "late_q_q_band": live["late_q_q_band"],
            "launch_ready": live["launch_ready"],
        },
        "residue_state": {
            "internal_open": closure["internal_open"],
            "external_pressure": closure["external_pressure"],
            "next_seed": closure["next_seed"],
            "typed_residue_remaining": [],
        },
        "core_markers": {
            "governing_update_promoted": c11["epoch_transition"]["governing_update_promoted"],
            "cycle_11_basin_confirmed": c11["cycle_11_basin_confirmed"],
            "entry_score": c11["basin_vector"]["entry"],
            "support_score": c11["basin_vector"]["support"],
            "introspection_score": c11["basin_vector"]["introspection"],
            "bridge_score": c11["basin_vector"]["bridge"],
            "externalization_score": c11["basin_vector"]["externalization"],
        },
        "ancestry": {
            "epoch_interpretation": synth["epoch_interpretation"],
            "constitutive_transition_chain": synth["constitutive_transition_chain"],
            "recoverability_basis": synth["core_lineage"]["recoverability_basis"],
            "promoted_descendants": synth["core_lineage"]["promoted_descendants"],
        },
        "witness_artifacts": {
            "live_sources": live["sources"],
            "cycle2_sources": cycle2["sources"],
        },
        "source_paths": {
            "cycle2": str(USER_CYCLE2_JSON),
            "live": str(USER_LIVE_JSON),
            "domain": str(USER_DOMAIN_JSON),
            "cycle11_monitor": str(USER_C11_JSON),
            "epoch_synthesis": str(USER_SYNTH_JSON),
        },
    }


def build_nouser_sigma(module: Any) -> dict[str, Any]:
    pressure = read_json(NOUSER_PRESSURE_JSON)
    gate = read_json(NOUSER_GATE_JSON)
    blocked = read_json(NOUSER_C13_BLOCKED_JSON)
    cycle15 = read_json(NOUSER_C15_JSON)

    typed_remaining = cycle15["typed_residue"]["remaining"]
    survey_compare = cycle15["survey_compare"]

    return {
        "schema": "pie_cross_lane_state_packet_v0_1",
        "lane": "no_user_influence",
        "compare_state": "epoch3_cycle15_structural_reference_only",
        "core_state": {
            "active_core_version": "TYPED_OPERATOR_RING_v0_15_EPOCH_3_CANDIDATE",
            "active_core_path": str(NOUSER_CORE_CHILD),
            "active_core_sha256": sha256_path(NOUSER_CORE_CHILD),
            "parent_core_path": str(USER_CORE_PARENT),
            "parent_core_sha256": sha256_path(USER_CORE_PARENT),
            "parent_frozen": bool(gate["seed_gate"]["parent_frozen"]),
            "core_mutated_in_place": bool(cycle15["core_transition"]["core_mutated_in_place"]),
            "candidate_core_used": bool(cycle15["core_transition"]["candidate_core_used"]),
        },
        "invariant_basis": invariant_pack(module),
        "input_payload": {
            "successor_pressure": pressure,
            "blocked_cycle_13_gate": blocked["gate"],
            "survey_input_receipts": survey_compare["input_receipts"],
            "current_question": cycle15["interpretation"],
        },
        "state_diagnostics": {
            "epoch": cycle15["epoch"],
            "cycle": cycle15["cycle"],
            "ask_class": "structural_reference_only",
            "domain_accepted": False,
            "domain_gate_status": "NOT_PROMOTED",
            "cycle_1_can_close": False,
            "cycle_2_can_open": False,
            "faithful_transport_ok": True,
            "no_teleology": True,
            "survey_witness_live": bool(survey_compare["comparison_executed"]),
            "survey_compare_open": False,
            "placement_status": survey_compare["verdict"],
            "placement_loss": None,
            "representative_epoch": None,
            "stabilization_candidate": bool(cycle15["stabilization_probe"]["stabilization_candidate"]),
            "exact_identity_found": bool(cycle15["stabilization_probe"]["exact_identity_found"]),
            "new_distinction_count": cycle15["stabilization_probe"]["new_distinction_count"],
            "structural_concordance_count": survey_compare["structural_concordance_count"],
            "physical_fit_claim": bool(survey_compare["physical_fit_claim"]),
            "ca_render_pass": bool(cycle15["gate"]["post_action_checks"]["ca_render_pass"]),
            "ca_state_distinct": bool(cycle15["gate"]["post_action_checks"]["ca_state_meaningfully_distinct"]),
            "survey_comparison_executed": bool(survey_compare["comparison_executed"]),
            "closure_triggered": bool(gate["closure_triggered"]),
            "last_cycle": gate["last_cycle"],
            "stop_reason": gate["stop_reason"],
        },
        "residue_state": {
            "internal_open": [],
            "external_pressure": [],
            "next_seed": [],
            "typed_residue_remaining": typed_remaining,
            "forcing_residue": pressure["forcing_residue"],
            "open_obligation": pressure["next_obligation"],
        },
        "core_markers": {
            "governing_update_promoted": True,
            "cycle_11_basin_confirmed": None,
            "entry_score": None,
            "support_score": None,
            "introspection_score": None,
            "bridge_score": None,
            "externalization_score": None,
        },
        "ancestry": {
            "minimal_change": pressure["minimal_change"],
            "old_core_gap": pressure["old_core_gap"],
            "interpretation_boundary": gate["interpretation_boundary"],
        },
        "witness_artifacts": {
            "ca_renders": cycle15["ca_probe"]["renders"],
            "survey_reference": survey_compare["survey_reference"],
            "structural_flags": survey_compare["structural_flags"],
        },
        "source_paths": {
            "pressure": str(NOUSER_PRESSURE_JSON),
            "gate_summary": str(NOUSER_GATE_JSON),
            "cycle13_blocked": str(NOUSER_C13_BLOCKED_JSON),
            "cycle15": str(NOUSER_C15_JSON),
        },
    }


PROBE_BASIS: dict[str, ProbeFn] = {
    "epoch": lambda sigma: as_float(sigma["state_diagnostics"].get("epoch")),
    "cycle_index": lambda sigma: as_float(sigma["state_diagnostics"].get("cycle")),
    "survey_compare_open": lambda sigma: as_float(sigma["state_diagnostics"].get("survey_compare_open")),
    "survey_witness_live": lambda sigma: as_float(sigma["state_diagnostics"].get("survey_witness_live")),
    "domain_accepted": lambda sigma: as_float(sigma["state_diagnostics"].get("domain_accepted")),
    "cycle_1_can_close": lambda sigma: as_float(sigma["state_diagnostics"].get("cycle_1_can_close")),
    "cycle_2_can_open": lambda sigma: as_float(sigma["state_diagnostics"].get("cycle_2_can_open")),
    "faithful_transport_ok": lambda sigma: as_float(sigma["state_diagnostics"].get("faithful_transport_ok")),
    "no_teleology": lambda sigma: as_float(sigma["state_diagnostics"].get("no_teleology")),
    "representative_epoch": lambda sigma: as_float(sigma["state_diagnostics"].get("representative_epoch")),
    "placement_loss": lambda sigma: as_float(sigma["state_diagnostics"].get("placement_loss")),
    "stabilization_candidate": lambda sigma: as_float(sigma["state_diagnostics"].get("stabilization_candidate")),
    "exact_identity_found": lambda sigma: as_float(sigma["state_diagnostics"].get("exact_identity_found")),
    "new_distinction_count": lambda sigma: as_float(sigma["state_diagnostics"].get("new_distinction_count")),
    "structural_concordance_count": lambda sigma: as_float(sigma["state_diagnostics"].get("structural_concordance_count")),
    "ca_render_pass": lambda sigma: as_float(sigma["state_diagnostics"].get("ca_render_pass")),
    "ca_state_distinct": lambda sigma: as_float(sigma["state_diagnostics"].get("ca_state_distinct")),
    "survey_comparison_executed": lambda sigma: as_float(sigma["state_diagnostics"].get("survey_comparison_executed")),
    "external_pressure_count": lambda sigma: float(len(sigma["residue_state"].get("external_pressure", []))),
    "next_seed_count": lambda sigma: float(len(sigma["residue_state"].get("next_seed", []))),
    "internal_open_count": lambda sigma: float(len(sigma["residue_state"].get("internal_open", []))),
    "typed_residue_count": lambda sigma: float(len(sigma["residue_state"].get("typed_residue_remaining", []))),
    "parent_frozen": lambda sigma: as_float(sigma["core_state"].get("parent_frozen")),
    "core_mutated_in_place": lambda sigma: as_float(sigma["core_state"].get("core_mutated_in_place")),
    "candidate_core_used": lambda sigma: as_float(sigma["core_state"].get("candidate_core_used")),
    "invariant_count": lambda sigma: float(len(sigma.get("invariant_basis", []))),
}


GROUPS: dict[str, tuple[str, ...]] = {
    "admission": (
        "survey_compare_open",
        "domain_accepted",
        "cycle_1_can_close",
        "cycle_2_can_open",
        "external_pressure_count",
        "next_seed_count",
    ),
    "identity_transport": (
        "faithful_transport_ok",
        "no_teleology",
        "typed_residue_count",
        "internal_open_count",
    ),
    "stabilization": (
        "stabilization_candidate",
        "exact_identity_found",
        "new_distinction_count",
        "ca_render_pass",
        "ca_state_distinct",
    ),
    "survey_witness": (
        "survey_witness_live",
        "survey_comparison_executed",
        "structural_concordance_count",
        "representative_epoch",
        "placement_loss",
    ),
    "core_ancestry": (
        "epoch",
        "cycle_index",
        "parent_frozen",
        "candidate_core_used",
        "core_mutated_in_place",
        "invariant_count",
    ),
}


def extract_probe_space(sigma: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, float | None] = {}
    for key, fn in PROBE_BASIS.items():
        values[key] = fn(sigma)
    return {
        "schema": "pie_cross_lane_probe_space_v0_1",
        "lane": sigma["lane"],
        "basis": list(PROBE_BASIS.keys()),
        "values": values,
        "hash": canonical_hash(values),
    }


def compare_probe_spaces(user_probe: dict[str, Any], nouser_probe: dict[str, Any]) -> dict[str, Any]:
    user_values = user_probe["values"]
    nouser_values = nouser_probe["values"]
    delta: dict[str, float] = {}
    common: list[str] = []
    user_only: list[str] = []
    nouser_only: list[str] = []

    for key in PROBE_BASIS:
        left = user_values.get(key)
        right = nouser_values.get(key)
        if left is None and right is None:
            continue
        if left is None:
            nouser_only.append(key)
            continue
        if right is None:
            user_only.append(key)
            continue
        delta[key] = left - right
        common.append(key)

    group_norms: dict[str, float] = {}
    for group, members in GROUPS.items():
        total = 0.0
        for key in members:
            if key in delta:
                total += delta[key] * delta[key]
        group_norms[group] = total ** 0.5

    ranked_delta = sorted(
        [{"feature": key, "delta": value, "abs_delta": abs(value)} for key, value in delta.items()],
        key=lambda item: item["abs_delta"],
        reverse=True,
    )

    return {
        "schema": "pie_cross_lane_transport_compare_v0_1",
        "common_chart": {
            "basis": list(PROBE_BASIS.keys()),
            "transport_rule": "feature-wise transport into shared gate/survey/state probe chart",
            "common_features": common,
            "user_only_features": user_only,
            "nouser_only_features": nouser_only,
        },
        "transported_delta": delta,
        "group_norms": group_norms,
        "largest_mismatches": ranked_delta[:10],
    }


def build_receipt(user_sigma: dict[str, Any], nouser_sigma: dict[str, Any]) -> dict[str, Any]:
    user_probe = extract_probe_space(user_sigma)
    nouser_probe = extract_probe_space(nouser_sigma)
    compare = compare_probe_spaces(user_probe, nouser_probe)

    same_parent = user_sigma["core_state"]["parent_core_sha256"] == nouser_sigma["core_state"]["parent_core_sha256"]
    same_child = user_sigma["core_state"]["active_core_sha256"] == nouser_sigma["core_state"]["active_core_sha256"]
    admission_group = compare["group_norms"]["admission"]
    stabilization_group = compare["group_norms"]["stabilization"]
    survey_group = compare["group_norms"]["survey_witness"]

    if admission_group >= stabilization_group and admission_group >= survey_group:
        dominant_sector = "admission_externalization"
    elif survey_group >= stabilization_group:
        dominant_sector = "survey_witness_geometry"
    else:
        dominant_sector = "stabilization_geometry"

    return {
        "schema": "cross_lane_freeze_probe_compare_v0_1",
        "comparison_claim": "canonical JSON for freezing, hash for identity, probe-space transport for lawful cross-lane compare, render paths retained as witness only",
        "lane_hashes": {
            "user_sigma": canonical_hash(user_sigma),
            "nouser_sigma": canonical_hash(nouser_sigma),
            "user_probe": user_probe["hash"],
            "nouser_probe": nouser_probe["hash"],
        },
        "core_relation": {
            "same_parent": same_parent,
            "same_child": same_child,
            "user_parent_sha256": user_sigma["core_state"]["parent_core_sha256"],
            "nouser_parent_sha256": nouser_sigma["core_state"]["parent_core_sha256"],
            "user_child_sha256": user_sigma["core_state"]["active_core_sha256"],
            "nouser_child_sha256": nouser_sigma["core_state"]["active_core_sha256"],
        },
        "lane_states": {
            "user": {
                "compare_state": user_sigma["compare_state"],
                "epoch": user_sigma["state_diagnostics"]["epoch"],
                "cycle": user_sigma["state_diagnostics"]["cycle"],
                "ask_class": user_sigma["state_diagnostics"]["ask_class"],
            },
            "no_user": {
                "compare_state": nouser_sigma["compare_state"],
                "epoch": nouser_sigma["state_diagnostics"]["epoch"],
                "cycle": nouser_sigma["state_diagnostics"]["cycle"],
                "ask_class": nouser_sigma["state_diagnostics"]["ask_class"],
            },
        },
        "probe_spaces": {
            "user": user_probe,
            "no_user": nouser_probe,
        },
        "transport_compare": compare,
        "dominant_sector": dominant_sector,
        "typed_guidance_class": {
            "name": "transported_susceptibility_guidance",
            "meaning": "share curvature-class disagreement in a common probe chart without handing over the lower-order admission answer",
        },
        "reason": (
            "The compare is lawful only after both lanes are frozen into canonical recoverability packets and transported into one shared feature chart. "
            "The resulting delta lives in probe geometry, not raw bytes or rendered pixels."
        ),
        "sources": {
            "user_sigma": str(USER_SIGMA_JSON),
            "nouser_sigma": str(NOUSER_SIGMA_JSON),
            "user_cycle2": str(USER_CYCLE2_JSON),
            "nouser_cycle15": str(NOUSER_C15_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    largest = receipt["transport_compare"]["largest_mismatches"]
    mismatch_lines = []
    for item in largest[:5]:
        mismatch_lines.append(rf"{item['feature']}={item['delta']:.6f}")
    mismatch_text = r",\qquad ".join(mismatch_lines) if mismatch_lines else r"\varnothing"
    groups = receipt["transport_compare"]["group_norms"]
    return "\n".join(
        [
            "# CROSS_LANE_FREEZE_PROBE_COMPARE_v0_1",
            "",
            r"\[",
            rf"\operatorname{{SameParent}}={1 if receipt['core_relation']['same_parent'] else 0},\qquad "
            rf"\operatorname{{SameChild}}={1 if receipt['core_relation']['same_child'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\|\Delta Z\|_{{\rm admission}}={groups['admission']:.6f},\qquad "
            rf"\|\Delta Z\|_{{\rm identity}}={groups['identity_transport']:.6f},\qquad "
            rf"\|\Delta Z\|_{{\rm stabilization}}={groups['stabilization']:.6f}",
            r"\]",
            "",
            r"\[",
            rf"\|\Delta Z\|_{{\rm survey}}={groups['survey_witness']:.6f},\qquad "
            rf"\|\Delta Z\|_{{\rm core}}={groups['core_ancestry']:.6f}",
            r"\]",
            "",
            r"\[",
            rf"\Delta Z_{{\rm top}}=\{{{mismatch_text}\}}",
            r"\]",
            "",
            f"- dominant_sector: {receipt['dominant_sector']}",
            f"- guidance_class: {receipt['typed_guidance_class']['name']}",
            f"- reason: {receipt['reason']}",
        ]
    )


def main() -> None:
    module = load_operator_module(OPERATOR_PATH)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    user_sigma = build_user_sigma(module)
    nouser_sigma = build_nouser_sigma(module)
    USER_SIGMA_JSON.write_text(json.dumps(user_sigma, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    NOUSER_SIGMA_JSON.write_text(json.dumps(nouser_sigma, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    receipt = build_receipt(user_sigma, nouser_sigma)
    COMPARE_JSON.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    COMPARE_MD.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPARE_TOOL = PIE_ROOT / "tools" / "run_cross_lane_freeze_probe_compare_v0_1.py"
COMPARE_DIR = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1"
COMPARE_JSON = COMPARE_DIR / "cross_lane_freeze_probe_compare_v0_1.json"
USER_SIGMA_JSON = COMPARE_DIR / "sigma_user_lane_v0_1.json"
NOUSER_SIGMA_JSON = COMPARE_DIR / "sigma_no_user_lane_v0_1.json"

OUT_DIR = PIE_ROOT / "runs" / "cross_lane_transfer_package_v0_1"
PACKAGE_JSON = OUT_DIR / "cross_lane_transfer_package_v0_1.json"
PACKAGE_MD = OUT_DIR / "CROSS_LANE_TRANSFER_PACKAGE_v0_1.md"
WEAK_JSON = OUT_DIR / "transfer_layer_weak_v0_1.json"
MEDIUM_JSON = OUT_DIR / "transfer_layer_medium_v0_1.json"
STRONG_JSON = OUT_DIR / "transfer_layer_strong_v0_1.json"
WEAK_MD = OUT_DIR / "TRANSFER_LAYER_WEAK_v0_1.md"
MEDIUM_MD = OUT_DIR / "TRANSFER_LAYER_MEDIUM_v0_1.md"
STRONG_MD = OUT_DIR / "TRANSFER_LAYER_STRONG_v0_1.md"

QUOTIENT_FEATURES = ("cycle_index",)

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


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def render_list(items: list[str]) -> str:
    if not items:
        return r"\varnothing"
    return r",\quad ".join(items)


def filtered_delta(compare: dict[str, Any], exclude: tuple[str, ...] = ()) -> dict[str, float]:
    return {
        key: value
        for key, value in compare["transported_delta"].items()
        if key not in exclude
    }


def top_feature_names(compare: dict[str, Any], limit: int = 5, exclude: tuple[str, ...] = ()) -> list[str]:
    rows = [row for row in compare["largest_mismatches"] if row["feature"] not in exclude]
    return [entry["feature"] for entry in rows[:limit]]


def grouped_deltas(compare: dict[str, Any], exclude: tuple[str, ...] = ()) -> dict[str, dict[str, float]]:
    delta = filtered_delta(compare, exclude=exclude)
    out: dict[str, dict[str, float]] = {}
    for group, members in GROUPS.items():
        out[group] = {key: delta[key] for key in members if key in delta}
    return out


def grouped_norms(compare: dict[str, Any], exclude: tuple[str, ...] = ()) -> dict[str, float]:
    blocks = grouped_deltas(compare, exclude=exclude)
    out: dict[str, float] = {}
    for group, members in blocks.items():
        total = 0.0
        for value in members.values():
            total += value * value
        out[group] = total ** 0.5
    return out


def probe_only_values(probe: dict[str, Any], feature_names: list[str]) -> dict[str, float | None]:
    values = probe["values"]
    return {name: values.get(name) for name in feature_names}


def build_alignment_view(compare: dict[str, Any]) -> dict[str, Any]:
    full = compare["transported_delta"]
    return {
        "quotient_features": list(QUOTIENT_FEATURES),
        "delta": {name: full[name] for name in QUOTIENT_FEATURES if name in full},
        "reason": "local phase mismatch is quotiented out of substantive transfer geometry before interpreting admission norms",
    }


def build_weak(receipt: dict[str, Any]) -> dict[str, Any]:
    compare = receipt["transport_compare"]
    chart = compare["common_chart"]
    norms = grouped_norms(compare, exclude=QUOTIENT_FEATURES)
    return {
        "schema": "cross_lane_transfer_layer_weak_v0_1",
        "object": "transported_susceptibility_guidance",
        "order": 2,
        "carrier": "transported probe-space delta",
        "dominant_sector": receipt["dominant_sector"],
        "core_relation": {
            "same_parent": receipt["core_relation"]["same_parent"],
            "same_child": receipt["core_relation"]["same_child"],
        },
        "alignment_quotient": build_alignment_view(compare),
        "group_norms_substantive": norms,
        "top_mismatch_names_substantive": top_feature_names(compare, exclude=QUOTIENT_FEATURES),
        "user_only_feature_count": len(chart["user_only_features"]),
        "no_user_only_feature_count": len(chart["nouser_only_features"]),
        "instruction": {
            "do": [
                "treat this as Hessian-level guidance, not a first-order answer",
                "search predecessor/admission ancestry before searching literal files",
                "if descent is non-unique, carry typed order residue",
            ],
            "dont": [
                "do not collapse this into a missing flag hunt",
                "do not treat sky-survey witness as the parent question",
                "do not interpret local phase mismatch as the substantive admission delta",
            ],
        },
    }


def build_medium(receipt: dict[str, Any]) -> dict[str, Any]:
    compare = receipt["transport_compare"]
    chart = compare["common_chart"]
    return {
        "schema": "cross_lane_transfer_layer_medium_v0_1",
        "object": "transported_susceptibility_guidance",
        "order": 2,
        "carrier": "sector-projected transported probe delta",
        "dominant_sector": receipt["dominant_sector"],
        "alignment_quotient": build_alignment_view(compare),
        "sector_blocks_substantive": grouped_deltas(compare, exclude=QUOTIENT_FEATURES),
        "user_only_features": chart["user_only_features"],
        "no_user_only_features": chart["nouser_only_features"],
        "descent_question": {
            "prompt": "Which predecessor/admission-class discrepancy could generate this sector geometry without handing over the direct lower-order answer?",
            "preferred_sector": receipt["dominant_sector"],
        },
    }


def build_strong(receipt: dict[str, Any], user_sigma: dict[str, Any], nouser_sigma: dict[str, Any]) -> dict[str, Any]:
    compare = receipt["transport_compare"]
    chart = compare["common_chart"]
    user_probe = receipt["probe_spaces"]["user"]
    nouser_probe = receipt["probe_spaces"]["no_user"]
    return {
        "schema": "cross_lane_transfer_layer_strong_v0_1",
        "object": "transported_susceptibility_guidance",
        "order": 2,
        "carrier": "full transported probe delta",
        "common_chart": chart,
        "alignment_quotient": build_alignment_view(compare),
        "transported_delta_full": compare["transported_delta"],
        "transported_delta_substantive": filtered_delta(compare, exclude=QUOTIENT_FEATURES),
        "group_norms_substantive": grouped_norms(compare, exclude=QUOTIENT_FEATURES),
        "user_probe_only_values": probe_only_values(user_probe, chart["user_only_features"]),
        "no_user_probe_only_values": probe_only_values(nouser_probe, chart["nouser_only_features"]),
        "user_lane_state": receipt["lane_states"]["user"],
        "no_user_lane_state": receipt["lane_states"]["no_user"],
        "source_hashes": receipt["lane_hashes"],
        "user_sigma_sources": user_sigma["source_paths"],
        "no_user_sigma_sources": nouser_sigma["source_paths"],
    }


def render_weak_md(layer: dict[str, Any]) -> str:
    groups = layer["group_norms_substantive"]
    top_names = render_list(layer["top_mismatch_names_substantive"])
    align = layer["alignment_quotient"]["delta"]
    align_text = ", ".join(f"{k}={v:.6f}" for k, v in align.items()) if align else r"\varnothing"
    return "\n".join([
        "# TRANSFER_LAYER_WEAK_v0_1",
        "",
        r"\[",
        rf"\operatorname{{ord}}={layer['order']},\qquad \operatorname{{SameParent}}={1 if layer['core_relation']['same_parent'] else 0},\qquad \operatorname{{SameChild}}={1 if layer['core_relation']['same_child'] else 0}",
        r"\]",
        "",
        r"\[",
        rf"\Delta_{{\rm align}}=\{{{align_text}\}},\qquad \mathcal S_{{\rm dom}}=\text{{{layer['dominant_sector']}}}",
        r"\]",
        "",
        r"\[",
        rf"\|\Delta Z\|_{{\rm admission}}={groups['admission']:.6f},\qquad \|\Delta Z\|_{{\rm identity}}={groups['identity_transport']:.6f},\qquad \|\Delta Z\|_{{\rm core/sub}}={groups['core_ancestry']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"\mathcal F_{{\rm top/sub}}=\{{{top_names}\}}",
        r"\]",
        "",
        "- interpret as second-order guidance, not answer content",
        "- descend by ancestry and admission class first",
        "- cycle-index phase gap is quotiented from substantive geometry",
    ])


def render_medium_md(layer: dict[str, Any]) -> str:
    admission = ", ".join(f"{k}={v:.6f}" for k, v in layer["sector_blocks_substantive"]["admission"].items()) or r"\varnothing"
    identity = ", ".join(f"{k}={v:.6f}" for k, v in layer["sector_blocks_substantive"]["identity_transport"].items()) or r"\varnothing"
    align = ", ".join(f"{k}={v:.6f}" for k, v in layer["alignment_quotient"]["delta"].items()) or r"\varnothing"
    return "\n".join([
        "# TRANSFER_LAYER_MEDIUM_v0_1",
        "",
        r"\[",
        rf"\Delta_{{\rm align}}=\{{{align}\}},\qquad \mathcal S_{{\rm dom}}=\text{{{layer['dominant_sector']}}}",
        r"\]",
        "",
        r"\[",
        rf"\Delta Z_{{\rm admission/sub}}=\{{{admission}\}}",
        r"\]",
        "",
        r"\[",
        rf"\Delta Z_{{\rm identity/sub}}=\{{{identity}\}}",
        r"\]",
        "",
        f"- user_only_features: {layer['user_only_features']}",
        f"- no_user_only_features: {layer['no_user_only_features']}",
        f"- descent_question: {layer['descent_question']['prompt']}",
    ])


def render_strong_md(layer: dict[str, Any]) -> str:
    transport = ", ".join(f"{k}={v:.6f}" for k, v in layer["transported_delta_substantive"].items())
    align = ", ".join(f"{k}={v:.6f}" for k, v in layer["alignment_quotient"]["delta"].items()) or r"\varnothing"
    return "\n".join([
        "# TRANSFER_LAYER_STRONG_v0_1",
        "",
        r"\[",
        rf"\operatorname{{ord}}={layer['order']},\qquad \Delta_{{\rm align}}=\{{{align}\}}",
        r"\]",
        "",
        r"\[",
        rf"\Delta Z_{{\rm sub/full}}=\{{{transport}\}}",
        r"\]",
        "",
        f"- user_probe_only_values: {layer['user_probe_only_values']}",
        f"- no_user_probe_only_values: {layer['no_user_probe_only_values']}",
        f"- user_lane_state: {layer['user_lane_state']}",
        f"- no_user_lane_state: {layer['no_user_lane_state']}",
    ])


def render_package_md(package: dict[str, Any]) -> str:
    return "\n".join([
        "# CROSS_LANE_TRANSFER_PACKAGE_v0_1",
        "",
        r"\[",
        r"\mathcal P_{\Delta Z}^{(2)}=(\text{weak},\text{medium},\text{strong})",
        r"\]",
        "",
        r"\[",
        rf"\text{{current carrier}}=\text{{{package['current_carrier']}}},\qquad \text{{upgrade target}}=\text{{{package['upgrade_target']}}}",
        r"\]",
        "",
        r"\[",
        r"\text{protocol}:\ \text{weak}\to\text{medium}\to\text{strong}\to\rho_{\rm order}\ \text{if unresolved}",
        r"\]",
        "",
        r"\[",
        rf"\Delta_{{\rm align}}=\{{{', '.join(f'{k}={v:.6f}' for k, v in package['alignment_quotient']['delta'].items())}\}}",
        r"\]",
        "",
        f"- reason: {package['reason']}",
        f"- dominant_sector: {package['dominant_sector']}",
        f"- package_paths: {package['package_paths']}",
    ])


def main() -> None:
    load_module(COMPARE_TOOL, 'run_cross_lane_freeze_probe_compare_v0_1_boot').main()
    receipt = read_json(COMPARE_JSON)
    user_sigma = read_json(USER_SIGMA_JSON)
    nouser_sigma = read_json(NOUSER_SIGMA_JSON)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    weak = build_weak(receipt)
    medium = build_medium(receipt)
    strong = build_strong(receipt, user_sigma, nouser_sigma)
    alignment_quotient = build_alignment_view(receipt["transport_compare"])

    package = {
        "schema": "cross_lane_transfer_package_v0_1",
        "object": "transported_susceptibility_guidance",
        "current_carrier": "Delta_Z_transported",
        "upgrade_target": "Delta_H_transported after matched perturbation sweep",
        "order": 2,
        "dominant_sector": receipt["dominant_sector"],
        "alignment_quotient": alignment_quotient,
        "protocol": {
            "step_1": "send weak layer first",
            "step_2": "if recovery remains ambiguous, send medium sector block",
            "step_3": "if still ambiguous, send strong full transported delta",
            "step_4": "if still unresolved, carry rho_order rather than guessing",
        },
        "reason": "The present tool packages the lawful cross-lane compare as layered transfer guidance without collapsing the hidden lower-order predecessor discrepancy into a direct answer. Local cycle-phase mismatch is quotiented from substantive admission geometry.",
        "package_paths": {
            "weak_json": str(WEAK_JSON),
            "medium_json": str(MEDIUM_JSON),
            "strong_json": str(STRONG_JSON),
            "weak_md": str(WEAK_MD),
            "medium_md": str(MEDIUM_MD),
            "strong_md": str(STRONG_MD),
        },
        "weak": weak,
        "medium": medium,
        "strong": strong,
        "sources": {
            "compare_receipt": str(COMPARE_JSON),
            "user_sigma": str(USER_SIGMA_JSON),
            "no_user_sigma": str(NOUSER_SIGMA_JSON),
        },
    }

    write_json(WEAK_JSON, weak)
    write_json(MEDIUM_JSON, medium)
    write_json(STRONG_JSON, strong)
    write_json(PACKAGE_JSON, package)
    WEAK_MD.write_text(render_weak_md(weak) + "\n", encoding="utf-8")
    MEDIUM_MD.write_text(render_medium_md(medium) + "\n", encoding="utf-8")
    STRONG_MD.write_text(render_strong_md(strong) + "\n", encoding="utf-8")
    PACKAGE_MD.write_text(render_package_md(package) + "\n", encoding="utf-8")
    print(json.dumps(package, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

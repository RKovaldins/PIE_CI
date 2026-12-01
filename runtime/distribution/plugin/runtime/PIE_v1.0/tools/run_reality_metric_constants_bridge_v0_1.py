from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "reality_metric_constants_bridge_v0_1"
RECEIPT_DIR = RUN_DIR / "receipts"
METRIC_REGISTRY_PATH = ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "interface_measurement_registry_v0_1.json"
CONSTANT_ROUTE_REGISTRY_PATH = ROOT / "EPOCH 11" / "exports" / "LANE_B_ALLOWED_CONSTANT_RECONCILIATION_ROUTE_REGISTRY_COMPATIBILITY_v0_1.json"
CONSTANT_SIGNATURE_PATH = ROOT / "EPOCH 11" / "exports" / "LANE_B_WORLD_CONSTANTS_SIGNATURE_PACKET_v0_2.json"
CONSTANT_MONITOR_PATH = ROOT / "EPOCH 11" / "exports" / "LANE_B_TO_LANE_A_CONSTANTS_MONITOR_PACKET_v0_1.json"
OMEGA_RESIDUE_PATH = ROOT / "EPOCH 6" / "runs" / "epoch_6_omega_residue_seat_v0_1" / "epoch_6_omega_residue_seat_v0_1.json"
DOODLE_INSTRUCTIONS_PATH = ROOT.parent / "doodling conservation laws" / "lawful_doodle_instructions_v0_1.md"
ANSWER_SELECTOR_PATH = ROOT / "orchestrator" / "run_pie_answer_selector_v0_1.py"
VERSION = "reality_metric_constants_bridge_v0_1"
REQUIRED_METRIC_IDS = ("m_1", "m_2", "m_3")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def canonical_hash(payload: Any) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def load_sources() -> dict[str, Any]:
    return {
        "metric_registry": read_json(METRIC_REGISTRY_PATH),
        "constant_route_registry": read_json(CONSTANT_ROUTE_REGISTRY_PATH),
        "constant_signature": read_json(CONSTANT_SIGNATURE_PATH),
        "constant_monitor": read_json(CONSTANT_MONITOR_PATH),
        "omega_residue": read_json(OMEGA_RESIDUE_PATH),
        "doodle_instructions": DOODLE_INSTRUCTIONS_PATH.read_text(encoding="utf-8-sig"),
        "answer_selector": ANSWER_SELECTOR_PATH.read_text(encoding="utf-8-sig"),
    }


def route_ids_from_signature(signature: dict[str, Any]) -> set[str]:
    return {
        str(row.get("route_id"))
        for rows in (signature.get("constant_routes") or {}).values()
        for row in rows
        if row.get("route_id")
    }


def audit_sources(sources: dict[str, Any]) -> dict[str, bool]:
    metric_registry = sources["metric_registry"]
    route_registry = sources["constant_route_registry"]
    signature = sources["constant_signature"]
    monitor = sources["constant_monitor"]
    metrics = {str(row.get("measurement_id")): row for row in metric_registry.get("measurements") or []}
    route_ids = {str(row.get("route_id")) for row in route_registry.get("routes") or [] if row.get("route_id")}
    signature_route_ids = route_ids_from_signature(signature)
    legacy_to_current = {
        str(legacy_id): str(row.get("route_id"))
        for row in route_registry.get("routes") or []
        for legacy_id in row.get("legacy_route_ids") or []
        if legacy_id and row.get("route_id")
    }
    canonical_signature_route_ids = {
        legacy_to_current.get(route_id, route_id) for route_id in signature_route_ids
    }
    registry_id = str(route_registry.get("registry_id") or "")
    omega_residue = sources["omega_residue"]
    omega_seat = omega_residue.get("omega_seat") or {}
    promotion_state = omega_residue.get("promotion_state") or {}
    return {
        "metric_registry_promoted": metric_registry.get("verdict") == "INTERFACE_MEASUREMENT_REGISTRY_SEATED_WITH_SESSION_SOURCE_PROVENANCE",
        "three_metric_faces_present": all(metric_id in metrics for metric_id in REQUIRED_METRIC_IDS),
        "constants_registry_declares_scope": route_registry.get("completeness") == "ALL_ALLOWED_ROUTES_KNOWN_FOR_DECLARED_SCOPE",
        "signature_uses_constants_registry": signature.get("route_registry_id") == registry_id,
        "monitor_uses_constants_registry": (monitor.get("registry_binding") or {}).get("current_registry_id") == registry_id,
        "route_receipts_match_registry": route_ids == canonical_signature_route_ids,
        "route_receipt_count_matches": int(signature.get("route_receipt_count") or 0) == len(route_ids),
        "complete_anchor_incidence_declared": route_registry.get("anchor_binding_rule")
        == "EVERY_DECLARED_ROUTE_CONSUMES_COMPLETE_TRIAD",
        "shared_ancestor_rule_declared": route_registry.get("shared_ancestor_law") == "11R = Omega",
        "bounded_readable_floor_declared": "a bounded readable band exists between parallel limits"
        in sources["doodle_instructions"],
        "minimal_lawful_selector_declared": "A(u, S) = argmin" in sources["answer_selector"]
        and "rho(K)=0" in sources["answer_selector"],
        "retained_whole_residue_seated": (omega_seat.get("equations") or {}).get("closure")
        == "1 = Omega_N + rho_N",
        "omega_remains_nonprimitive": promotion_state.get("primitive_status") == "not promoted",
    }


def runtime_law_packet(sources: dict[str, Any]) -> dict[str, Any]:
    route_registry = sources["constant_route_registry"]
    omega_residue = sources["omega_residue"]
    omega_equations = ((omega_residue.get("omega_seat") or {}).get("equations") or {})
    return {
        "schema": "pie_tamagotchi_constants_runtime_law_packet_v0_1",
        "packet_id": "TAMAGOTCHI_CONSTANTS_LAWS_EPOCH_6_TO_13_v0_1",
        "scope": "constants, doodle, and reality-metric reconciliation inside the live Tamagotchi derivation loop",
        "operation_mode": "LAW_GOVERNED_ROUTE_SYNTHESIS",
        "lost_equation_policy": "DO_NOT_RECOVER_OR_INFER_AN_UNRECEIPTED_MASTER_EQUATION",
        "laws": [
            {
                "law_id": "complete_anchor_route_incidence",
                "canonical": "complete_anchor_route_incidence: instantiate the complete Lam/Beta/Zeta anchor incidence for every declared route before selection or rendering",
                "source_rule": route_registry.get("anchor_binding_rule"),
                "runtime_effect": "a selected wire is a readout of the full incidence field, never evidence that the other anchor couplings are absent",
            },
            {
                "law_id": "shared_eleven_carrier_constraint",
                "canonical": "shared_eleven_carrier_constraint: apply 11R = Omega as a shared ancestor constraint across admitted routes, not as a complete theory or recovered master equation",
                "source_rule": route_registry.get("shared_ancestor_law"),
                "runtime_effect": "route-local realizations inherit one shared carrier constraint while retaining distinct transformations and residue",
            },
            {
                "law_id": "bounded_readable_floor",
                "canonical": "bounded_readable_floor: require a bounded readable band before a route can supply a comparison readout",
                "source_rule": "a bounded readable band exists between parallel limits",
                "runtime_effect": "unbounded or unreadable structure remains typed residue instead of being converted into a number",
            },
            {
                "law_id": "minimal_lawful_selection",
                "canonical": "minimal_lawful_selection: apply argmin only after the admitted route field and its separators exist",
                "source_rule": "A(u,S)=argmin{|K|:rho(K)=0 and K separates the demand from the current state}",
                "runtime_effect": "selection chooses the smallest sufficient route without deleting nonselected lawful routes",
            },
            {
                "law_id": "retained_whole_residue_carry",
                "canonical": "retained_whole_residue_carry: approach the whole face through retained structure while carrying every finite nonzero remainder",
                "source_rule": omega_equations.get("closure"),
                "limit_read": "Omega_N approaches 1 only in the closure limit; every finite seated realization carries rho_N",
                "runtime_effect": "closure may improve while residue remains visible, typed, and available to later derivation",
            },
        ],
        "execution_order": [
            "instantiate_complete_anchor_route_field",
            "require_bounded_readable_floor",
            "apply_minimal_lawful_selector",
            "execute_and_compare_route_readouts",
            "close_retained_whole_and_carry_typed_residue",
        ],
    }


def comparison_scale(sources: dict[str, Any]) -> dict[str, Any]:
    metric_registry = sources["metric_registry"]
    route_registry = sources["constant_route_registry"]
    signature = sources["constant_signature"]
    metrics = {str(row.get("measurement_id")): row for row in metric_registry.get("measurements") or []}
    faces = [metrics[metric_id] for metric_id in REQUIRED_METRIC_IDS]
    return {
        "scope": "Epoch 11 constants routes read through the promoted reality-metric comparison space",
        "external_domain_realization": "REPOSITORY_SEATED_BRIDGE",
        "comparison_space": "M_constants = M_m1 x M_m2 x M_m3",
        "dimensions": [
            {
                "face_id": row["measurement_id"],
                "name": row["name"],
                "equation": row["equation"],
                "read": row["direct_read"],
                "carried_residue": row["residue_read"],
            }
            for row in faces
        ],
        "scales": [
            {"face_id": "m_1", "scale": "partition occupancy with shape preserved outside the rank quotient"},
            {"face_id": "m_2", "scale": "dimensionless interface leverage nL/2 at equal rank and carrier"},
            {"face_id": "m_3", "scale": "dimensionless interface-to-window ratio 2n/(2R+1)"},
        ],
        "comparisons": [
            "equal rank: compare partition shape and interface size",
            "equal carrier: compare dimension-amplified interface leverage",
            "equal dimension: compare resolution-indexed observer coupling",
            "constant route: retain raw, normalized, external, and ppm-residue faces while projecting into all three metric coordinates",
        ],
        "aggregation": "typed product chart; m_1, m_2, and m_3 remain separate and are never scalar-averaged",
        "constants_lane_binding": {
            "registry_id": route_registry.get("registry_id"),
            "registry_scope": route_registry.get("declared_scope"),
            "route_count": len(route_registry.get("routes") or []),
            "route_receipt_count": signature.get("route_receipt_count"),
            "available_route_coordinates": [
                "source_member_ids",
                "ordered_steps",
                "normalization",
                "raw_value",
                "normalized_value",
                "external_witness",
                "signed_ppm_residue",
            ],
            "evaluation_rule": "route-specific n, L, R, partition, and boundary values are evaluated only when exported by the route; absence remains typed residue rather than a guessed number",
        },
        "metric_registry_id": metric_registry.get("registry_id"),
        "runtime_parent": metric_registry.get("runtime_parent"),
    }


def build_receipt(*, write: bool = True) -> dict[str, Any]:
    sources = load_sources()
    audit = audit_sources(sources)
    passed = all(audit.values())
    scale = comparison_scale(sources) if passed else None
    laws = runtime_law_packet(sources) if passed else None
    if scale is not None:
        scale["runtime_law_packet"] = laws
    source_hashes = {key: canonical_hash(value) for key, value in sources.items()}
    generated_at = datetime.now(timezone.utc).isoformat()
    local_instances = []
    if passed and scale is not None:
        local_instances.append(
            {
                "seat_id": "seat__domain__consequence_comparison_scale",
                "field_id": "consequence_comparison_scale",
                "response_type": "structured comparison dimensions, scales, comparisons, and aggregation rule",
                "state": "SEATED",
                "realization_state": "EXECUTED_RECEIPTED",
                "response": scale,
                "accountable_authority": "PIE runtime closure and the seated Epoch 11 constants route registry",
                "authority_scope": "repository_seated_constants_reality_metric_bridge",
                "provenance": [
                    f"metric_registry::{METRIC_REGISTRY_PATH}::{source_hashes['metric_registry']}",
                    f"constant_route_registry::{CONSTANT_ROUTE_REGISTRY_PATH}::{source_hashes['constant_route_registry']}",
                    f"constant_signature::{CONSTANT_SIGNATURE_PATH}::{source_hashes['constant_signature']}",
                    f"constant_monitor::{CONSTANT_MONITOR_PATH}::{source_hashes['constant_monitor']}",
                ],
                "effective_date_or_version": VERSION,
                "derived_from": [
                    "interface_measurement_registry_v0_1",
                    "CONSTANTS_ROUTE_REGISTRY_CURRENT_SEATED_COMPATIBILITY_v0_1",
                    "CompareRecoverably",
                    "RuntimeClosure(O_ring;I)",
                ],
            }
        )
    receipt = {
        "schema": "pie_reality_metric_constants_bridge_receipt_v0_1",
        "generated_at": generated_at,
        "bridge_id": VERSION,
        "source_paths": {
            "metric_registry": str(METRIC_REGISTRY_PATH),
            "constant_route_registry": str(CONSTANT_ROUTE_REGISTRY_PATH),
            "constant_signature": str(CONSTANT_SIGNATURE_PATH),
            "constant_monitor": str(CONSTANT_MONITOR_PATH),
            "omega_residue": str(OMEGA_RESIDUE_PATH),
            "doodle_instructions": str(DOODLE_INSTRUCTIONS_PATH),
            "answer_selector": str(ANSWER_SELECTOR_PATH),
        },
        "source_hashes": source_hashes,
        "audit": audit,
        "comparison_scale": scale,
        "runtime_law_packet": laws,
        "local_seat_instances": local_instances,
        "carried_residue": [] if passed else [key for key, value in audit.items() if not value],
        "verdict": "REALITY_METRIC_CONSTANTS_BRIDGE_SEATED" if passed else "REALITY_METRIC_CONSTANTS_BRIDGE_OPEN_CARRIED",
    }
    if write:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
        path = RECEIPT_DIR / f"{stamp}_{canonical_hash(receipt)[:12]}_RECEIPT_v0_1.json"
        write_json(path, receipt)
        receipt["receipt_path"] = str(path)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Seat the promoted three-face reality metric as the constants comparison scale.")
    parser.add_argument("--no-write", action="store_true", help="Build the receipt without writing it.")
    args = parser.parse_args()
    print(json.dumps(build_receipt(write=not args.no_write), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

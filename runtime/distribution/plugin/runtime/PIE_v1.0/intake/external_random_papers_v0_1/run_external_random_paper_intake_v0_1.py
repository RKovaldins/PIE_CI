from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN_DIR = ROOT / "runs" / "external_random_paper_intake_v0_1"
SOURCE_PATH = HERE / "source_papers_v0_1.json"
ATLAS_PROFILE_DIR = ROOT / "runs" / "epoch_5_staged_theory_atlas_v0_8" / "profiles"
WARPED_BRANE_PROFILE_PATH = ATLAS_PROFILE_DIR / "P_warped_brane_sms_profile_v0_2.json"
LOCAL_SORTER_PATH = (
    ROOT
    / "tools"
    / "provenance"
    / "pie_repository_sort_lineage_v0_1"
    / "run_pie_repository_sort_v0_4.py"
)
BOX_NAME = "random_shit_box"

BASIS = [
    "projection_bridge",
    "constraint_admissibility",
    "readout_surface",
    "carry_residue",
    "quotient_label_control",
    "boundary_preservation",
    "exact_recovery_bridge",
    "ancestry_preservation",
]

COORDINATE_PATHS = {
    "projection_bridge": ("Pi_k.projection_route", "Pi_k.measurement_route"),
    "constraint_admissibility": (
        "C_k.closure_rule",
        "C_k.admissibility_rule",
        "C_k.selection_rule",
    ),
    "readout_surface": (
        "Pi_k.readout_route",
        "O_k.structural_observables",
        "O_k.empirical_observables",
        "O_k.surrogate_observables",
    ),
    "carry_residue": (
        "rho_k.residue_rule",
        "rho_k.mismatch_rule",
        "rho_k.unresolved_structure_rule",
        "I_k.import_residue",
    ),
    "quotient_label_control": (
        "G_k.symmetries",
        "G_k.gauge_freedoms",
        "G_k.quotient_structure",
        "lambda_k.scope_label",
        "lambda_k.story_label",
    ),
    "boundary_preservation": (
        "B_k.validity_domain",
        "B_k.limits",
        "B_k.boundary_conditions",
        "B_k.low_energy_recovery",
    ),
    "exact_recovery_bridge": (
        "I_k.recovery_map",
        "W_k.agreement_witnesses",
    ),
    "ancestry_preservation": (
        "Prov_k.ancestry_notes",
        "W_k.scope_witnesses",
        "W_k.agreement_witnesses",
    ),
}


def stable_json(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(stable_json(data), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def flatten_strings(value: Any) -> list[str]:
    if isinstance(value, list):
        out: list[str] = []
        for item in value:
            out.extend(flatten_strings(item))
        return out
    if isinstance(value, str):
        return [value]
    return []


def get_path_values(data: dict[str, Any], dotted: str) -> list[str]:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict):
            return []
        node = node.get(part)
    return flatten_strings(node)


def unique_token_count(items: list[str]) -> int:
    tokens: set[str] = set()
    for item in items:
        for token in re.findall(r"[A-Za-z0-9_+\-]+", item.lower()):
            tokens.add(token)
    return len(tokens)


def raw_score(clause_count: int, route_depth: int, token_count: int) -> float:
    return round(0.6 * clause_count + 0.7 * route_depth + 0.1 * token_count, 6)


def paper_label_scope(paper: dict[str, Any]) -> tuple[str, str]:
    domain = paper["domain"].lower()
    if "cond-mat" in domain:
        return "projected_surface_phase", "imported"
    if "ecology" in domain or "bio-ph" in domain:
        return "multilayer_system", "imported"
    if "q-bio" in domain:
        return "partial_reconstructor", "imported"
    return "sequence_transducer", "imported"


def build_packet(paper: dict[str, Any]) -> dict[str, Any]:
    scope_label, story_label = paper_label_scope(paper)
    title = paper["title"]
    packet = {
        "schema": "pie_external_paper_packet_v0_1",
        "theory_id": paper["paper_id"],
        "label": title,
        "family": BOX_NAME,
        "D_k": {
            "declared_scope": paper["abstract_summary"],
            "regime": "external_intake_translation",
            "scale": paper["domain"],
            "domain_exclusions": [
                "source abstract is translated into PIE role-space rather than copied as full ontology"
            ],
        },
        "A_k": {
            "primitive_assumptions": paper["projection_hints"][:1] + paper["quotient_hints"][:1],
            "starting_objects": [
                title,
                paper["abstract_summary"],
            ],
            "admitted_defaults_forbidden": True,
        },
        "L_k": {
            "core_law_statements": paper["projection_hints"],
            "action_or_update_law": paper["recovery_hints"],
            "operator_family": paper["projection_hints"] + paper["boundary_hints"][:1],
        },
        "X_k": {
            "state_objects": [title, f"{paper['domain']} observable regime"],
            "state_space": paper["projection_hints"] + paper["readout_hints"][:1],
            "degrees_of_freedom": paper["quotient_hints"][:1] + paper["residue_hints"][:1],
        },
        "Pi_k": {
            "projection_route": paper["projection_hints"],
            "measurement_route": paper["recovery_hints"][:1],
            "readout_route": paper["readout_hints"],
        },
        "O_k": {
            "structural_observables": paper["readout_hints"][:1],
            "empirical_observables": paper["readout_hints"][1:] or paper["readout_hints"][:1],
            "surrogate_observables": paper["boundary_hints"][:1],
        },
        "G_k": {
            "symmetries": paper["quotient_hints"][:1],
            "gauge_freedoms": paper["quotient_hints"][1:] or paper["quotient_hints"][:1],
            "quotient_structure": [f"{title} readable face is not identical to hidden owner mechanism"],
        },
        "U_k": {
            "unit_system": "dimensionless intake compare conventions",
            "dimension_conventions": [],
            "normalization_conventions": [],
            "coordinate_conventions": [f"{paper['domain']} translated into warped-brane shared coordinate basis"],
        },
        "B_k": {
            "validity_domain": paper["boundary_hints"],
            "limits": paper["residue_hints"][:1],
            "low_energy_recovery": paper["recovery_hints"][:1],
            "boundary_conditions": paper["boundary_hints"] + paper["projection_hints"][:1],
        },
        "C_k": {
            "closure_rule": [paper["residue_hints"][0]],
            "admissibility_rule": [paper["projection_hints"][0]],
            "selection_rule": [paper["recovery_hints"][0]],
        },
        "rho_k": {
            "residue_rule": paper["residue_hints"][:1],
            "mismatch_rule": paper["residue_hints"][1:] or paper["residue_hints"][:1],
            "unresolved_structure_rule": paper["residue_hints"] + paper["boundary_hints"][:1],
        },
        "W_k": {
            "agreement_witnesses": paper["projection_hints"][:1] + paper["recovery_hints"][:1],
            "split_witnesses": paper["residue_hints"][:1],
            "noncomparability_witnesses": paper["boundary_hints"][:1],
            "scope_witnesses": paper["ancestry_hints"][:1],
        },
        "Prov_k": {
            "source_receipts": [paper["source_url"]],
            "transformation_receipts": [paper["abstract_summary"]],
            "ancestry_notes": paper["ancestry_hints"],
        },
        "lambda_k": {
            "scope_label": scope_label,
            "recurrence_label": "quotient_only",
            "interior_name": "unassigned",
            "story_label": story_label,
        },
        "I_k": {
            "partial_embedding": "iota_ext : P_ext -> X_common",
            "common_space_image": ["warped-brane shared coordinate basis"],
            "import_residue": paper["residue_hints"][:1],
            "recovery_map": paper["recovery_hints"],
            "provenance_receipt": [paper["source_url"]],
            "recoverability_contract": "R_ext(iota_ext(P_ext), rho_iota_ext) ~= P_ext",
        },
    }
    return packet


def build_profile(packet: dict[str, Any]) -> dict[str, Any]:
    probes = []
    raw_vector = []
    for coordinate in BASIS:
        paths = COORDINATE_PATHS[coordinate]
        items: list[str] = []
        for dotted in paths:
            items.extend(get_path_values(packet, dotted))
        clause_count = len(items)
        route_depth = len(paths)
        token_count = unique_token_count(items)
        raw = raw_score(clause_count, route_depth, token_count)
        raw_vector.append(raw)
        probes.append(
            {
                "coordinate": coordinate,
                "paths": list(paths),
                "items": items,
                "clause_count": float(clause_count),
                "route_depth": float(route_depth),
                "unique_token_count": float(token_count),
                "raw_response": raw,
            }
        )
    scale = max(raw_vector) or 1.0
    normalized = [round(value / scale, 12) for value in raw_vector]
    return {
        "schema": "external_random_paper_profile_v0_1",
        "theory_id": packet["theory_id"],
        "label": packet["label"],
        "shared_coordinate_basis": BASIS,
        "raw_response_vector": raw_vector,
        "normalized_response_vector": normalized,
        "probes": probes,
        "compare_mode": "external_intake_translation",
        "fiber_compare": {"is_fibered": False},
    }


def hessian_signature(vector: list[float]) -> list[float]:
    n = len(vector)
    out: list[float] = []
    for i in range(n):
        left = vector[i - 1] if i > 0 else vector[i]
        center = vector[i]
        right = vector[i + 1] if i < n - 1 else vector[i]
        out.append(round(left - 2.0 * center + right, 12))
    return out


def l2_norm(values: list[float]) -> float:
    return math.sqrt(sum(v * v for v in values))


def same_same_score(left: list[float], right: list[float]) -> float:
    delta = sum(abs(a - b) for a, b in zip(left, right)) / len(left)
    return round(max(0.0, 1.0 - delta), 12)


def hessian_gap(left: list[float], right: list[float]) -> float:
    return round(l2_norm([a - b for a, b in zip(left, right)]), 12)


def load_zoo_profiles() -> list[dict[str, Any]]:
    profiles = []
    for path in sorted(ATLAS_PROFILE_DIR.glob("*.json")):
        data = read_json(path)
        profiles.append(
            {
                "theory_id": data["theory_id"],
                "label": data["label"],
                "path": str(path),
                "vector": data["normalized_response_vector"],
                "hessian": hessian_signature(data["normalized_response_vector"]),
            }
        )
    return profiles


def warped_metric_weights() -> list[float]:
    profile = read_json(WARPED_BRANE_PROFILE_PATH)
    return profile["normalized_response_vector"]


def weighted_distance(left: list[float], right: list[float], weights: list[float]) -> float:
    total = 0.0
    for a, b, w in zip(left, right, weights):
        total += w * (a - b) ** 2
    return math.sqrt(total)


def combined_compare_distance(
    left_vec: list[float],
    left_h: list[float],
    right_vec: list[float],
    right_h: list[float],
    weights: list[float],
) -> dict[str, float]:
    metric = weighted_distance(left_vec, right_vec, weights)
    hgap = l2_norm([a - b for a, b in zip(left_h, right_h)])
    combined = metric + 0.35 * hgap
    return {
        "warped_metric_distance": round(metric, 12),
        "hessian_gap": round(hgap, 12),
        "combined_distance": round(combined, 12),
    }


def build_local_same_same(profiles: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for left, right in combinations(profiles, 2):
        left_h = hessian_signature(left["normalized_response_vector"])
        right_h = hessian_signature(right["normalized_response_vector"])
        rows.append(
            {
                "left_id": left["theory_id"],
                "right_id": right["theory_id"],
                "s_same": same_same_score(left["normalized_response_vector"], right["normalized_response_vector"]),
                "hessian_gap": hessian_gap(left_h, right_h),
            }
        )
    return {"schema": "external_random_paper_same_same_v0_1", "pairs": rows}


class DSU:
    def __init__(self, items: list[str]) -> None:
        self.parent = {item: item for item in items}

    def find(self, item: str) -> str:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, left: str, right: str) -> None:
        a = self.find(left)
        b = self.find(right)
        if a != b:
            self.parent[b] = a


def build_sorted_clusters(profiles: list[dict[str, Any]], same_same: dict[str, Any]) -> dict[str, Any]:
    dsu = DSU([profile["theory_id"] for profile in profiles])
    for pair in same_same["pairs"]:
        if pair["s_same"] >= 0.78 or pair["hessian_gap"] <= 0.32:
            dsu.union(pair["left_id"], pair["right_id"])
    clusters: dict[str, list[str]] = defaultdict(list)
    for profile in profiles:
        clusters[dsu.find(profile["theory_id"])].append(profile["theory_id"])
    ordered = []
    for index, members in enumerate(sorted(clusters.values(), key=lambda items: (-len(items), items))):
        ordered.append(
            {
                "cluster_id": f"EXT_CLUSTER_{index + 1:02d}",
                "members": sorted(members),
                "member_count": len(members),
            }
        )
    return {"schema": "external_random_paper_sorted_clusters_v0_1", "clusters": ordered}


def run_local_sorter() -> dict[str, Any]:
    out_dir = RUN_DIR / "sorted" / "sort_receipt_v0_4"
    local_policy = RUN_DIR / "PIE_REPOSITORY_SORT_POLICY_v0_1.json"
    local_bindings = RUN_DIR / "PIE_ACTIVE_ROOT_BINDINGS_v0_1.json"
    source_policy = LOCAL_SORTER_PATH.with_name("PIE_REPOSITORY_SORT_POLICY_v0_1.json")
    source_bindings = LOCAL_SORTER_PATH.with_name("PIE_ACTIVE_ROOT_BINDINGS_v0_1.json")
    if not local_policy.exists():
        local_policy.write_text(source_policy.read_text(encoding="utf-8"), encoding="utf-8")
    if not local_bindings.exists():
        local_bindings.write_text(source_bindings.read_text(encoding="utf-8"), encoding="utf-8")
    cmd = [
        sys.executable,
        str(LOCAL_SORTER_PATH),
        "--root",
        str(RUN_DIR),
        "--policy",
        str(local_policy),
        "--bindings",
        str(local_bindings),
        "--out",
        str(out_dir),
    ]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    return read_json(out_dir / "pie_repository_sort_receipt_v0_4.json")


def build_compare_report(
    profiles: list[dict[str, Any]],
    clusters: dict[str, Any],
    zoo_profiles: list[dict[str, Any]],
) -> dict[str, Any]:
    weights = warped_metric_weights()
    per_paper = {}
    for profile in profiles:
        vec = profile["normalized_response_vector"]
        hvec = hessian_signature(vec)
        ranked = []
        for zoo in zoo_profiles:
            dist = combined_compare_distance(vec, hvec, zoo["vector"], zoo["hessian"], weights)
            ranked.append(
                {
                    "theory_id": zoo["theory_id"],
                    "label": zoo["label"],
                    "path": zoo["path"],
                    **dist,
                }
            )
        ranked.sort(key=lambda item: (item["combined_distance"], item["warped_metric_distance"]))
        per_paper[profile["theory_id"]] = {
            "top_matches": ranked[:5],
            "warped_brane_affinity": ranked[0]["combined_distance"],
        }

    cluster_rows = []
    for cluster in clusters["clusters"]:
        members = cluster["members"]
        scores: dict[str, float] = defaultdict(float)
        hits: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for member in members:
            for match in per_paper[member]["top_matches"]:
                scores[match["theory_id"]] += match["combined_distance"]
                hits[match["theory_id"]].append(match)
        ancestor = min(scores.items(), key=lambda item: item[1])[0]
        exemplar = hits[ancestor][0]
        cluster_rows.append(
            {
                "cluster_id": cluster["cluster_id"],
                "members": members,
                "ancestor_theory_id": ancestor,
                "ancestor_label": exemplar["label"],
                "average_combined_distance": round(scores[ancestor] / len(members), 12),
                "member_derivatives": {
                    member: [match["theory_id"] for match in per_paper[member]["top_matches"][:3]]
                    for member in members
                },
            }
        )
    return {
        "schema": "external_random_paper_warped_brane_compare_v0_1",
        "warped_metric_anchor": "P_warped_brane_sms",
        "compare_basis": BASIS,
        "metric_weights": weights,
        "per_paper": per_paper,
        "cluster_ancestors": cluster_rows,
    }


def build_random_box_promotion_rule(same_same: dict[str, Any], compare: dict[str, Any]) -> dict[str, Any]:
    pairs = same_same.get("pairs", [])
    min_same_same = min((pair["s_same"] for pair in pairs), default=0.0)
    max_hessian_gap = max((pair["hessian_gap"] for pair in pairs), default=float("inf"))
    cluster_rows = compare.get("cluster_ancestors", [])
    avg_cluster_distance = cluster_rows[0]["average_combined_distance"] if cluster_rows else float("inf")
    top1 = []
    for payload in compare.get("per_paper", {}).values():
        matches = payload.get("top_matches", [])
        if matches:
            top1.append(matches[0]["theory_id"])
    counts: dict[str, int] = defaultdict(int)
    for theory_id in top1:
        counts[theory_id] += 1
    top1_consensus_id = max(counts.items(), key=lambda item: item[1])[0] if counts else None
    top1_consensus_ratio = (counts[top1_consensus_id] / len(top1)) if top1_consensus_id and top1 else 0.0
    cluster_ancestor_id = cluster_rows[0]["ancestor_theory_id"] if cluster_rows else None
    owner_alignment = bool(top1_consensus_id and cluster_ancestor_id and top1_consensus_id == cluster_ancestor_id)
    recurrence_survives = False
    promote = (
        len(compare.get("per_paper", {})) >= 3
        and min_same_same >= 0.94
        and max_hessian_gap <= 0.20
        and avg_cluster_distance <= 0.20
        and top1_consensus_ratio >= 0.75
        and owner_alignment
        and recurrence_survives
    )
    return {
        "schema": "random_shit_box_promotion_rule_v0_1",
        "seat_name": BOX_NAME,
        "seat_role": "staging_basin_for_disconnected_external_intake",
        "promotion_equation": "Promote_box(B)=1 iff n>=3 and min_same_same>=0.94 and max_hessian_gap<=0.20 and avg_cluster_distance<=0.20 and top1_consensus_ratio>=0.75 and owner_alignment=1 and recurrence_survives=1",
        "thresholds": {
            "min_member_count": 3,
            "min_same_same": 0.94,
            "max_hessian_gap": 0.20,
            "max_avg_cluster_distance": 0.20,
            "min_top1_consensus_ratio": 0.75,
            "require_owner_alignment": True,
            "require_independent_recurrence": True,
        },
        "measured": {
            "member_count": len(compare.get("per_paper", {})),
            "min_same_same": round(min_same_same, 12),
            "max_hessian_gap": round(max_hessian_gap, 12) if max_hessian_gap != float("inf") else None,
            "avg_cluster_distance": round(avg_cluster_distance, 12) if avg_cluster_distance != float("inf") else None,
            "top1_consensus_id": top1_consensus_id,
            "top1_consensus_ratio": round(top1_consensus_ratio, 12),
            "cluster_ancestor_id": cluster_ancestor_id,
            "owner_alignment": owner_alignment,
            "recurrence_survives": recurrence_survives,
        },
        "status": "PROMOTE_TO_REAL_FAMILY" if promote else "CARRY_IN_RANDOM_SHIT_BOX",
        "missing_gates": [
            gate
            for gate, ok in [
                ("pairwise_hessian_too_wide", max_hessian_gap <= 0.20),
                ("owner_alignment_missing", owner_alignment),
                ("independent_recurrence_missing", recurrence_survives),
            ]
            if not ok
        ],
    }


def markdown_report(
    sources: list[dict[str, Any]],
    clusters: dict[str, Any],
    compare: dict[str, Any],
    sorter: dict[str, Any],
    promotion: dict[str, Any],
) -> str:
    lines = [
        "# External random paper intake v0.1",
        "",
        "## Route",
        "",
        "pull -> translate -> same-same -> hessian -> sort -> compare -> seat",
        "",
        "## Sources",
        "",
    ]
    for paper in sources:
        lines.append(f"- {paper['paper_id']} | {paper['title']} | {paper['domain']} | {paper['source_url']}")
    lines.extend(["", "## Sorted clusters", ""])
    for cluster in clusters["clusters"]:
        lines.append(f"- {cluster['cluster_id']} | members = {', '.join(cluster['members'])}")
    lines.extend(["", "## Ancestors", ""])
    for row in compare["cluster_ancestors"]:
        lines.append(
            f"- {row['cluster_id']} -> {row['ancestor_theory_id']} ({row['ancestor_label']}) | avg combined distance = {row['average_combined_distance']}"
        )
    lines.extend(["", "## Derivatives", ""])
    for paper_id, payload in compare["per_paper"].items():
        top = payload["top_matches"][:3]
        pretty = ", ".join(match["theory_id"] for match in top)
        lines.append(f"- {paper_id} -> {pretty}")
    lines.extend(
        [
            "",
            "## Random shit box promotion rule",
            "",
            f"- seat_name = {promotion['seat_name']}",
            f"- status = {promotion['status']}",
            f"- top1_consensus_id = {promotion['measured']['top1_consensus_id']}",
            f"- cluster_ancestor_id = {promotion['measured']['cluster_ancestor_id']}",
            f"- min_same_same = {promotion['measured']['min_same_same']}",
            f"- max_hessian_gap = {promotion['measured']['max_hessian_gap']}",
            f"- avg_cluster_distance = {promotion['measured']['avg_cluster_distance']}",
            f"- missing_gates = {', '.join(promotion['missing_gates']) if promotion['missing_gates'] else 'none'}",
            "",
            "## Local sort seat",
            "",
            f"- hessian_tagged_count = {sorter['summary']['hessian_tagged_count']}",
            f"- hessian_ready_count = {sorter['summary']['hessian_ready_count']}",
            f"- hessian_collision_pair_count = {sorter['summary']['hessian_collision_pair_count']}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    source_payload = read_json(SOURCE_PATH)
    papers = source_payload["papers"]

    translated_packets = []
    profiles = []
    hessian_rows = []
    for paper in papers:
        packet = build_packet(paper)
        profile = build_profile(packet)
        translated_packets.append(packet)
        profiles.append(profile)
        hessian_rows.append(
            {
                "theory_id": packet["theory_id"],
                "label": packet["label"],
                "hessian_signature": hessian_signature(profile["normalized_response_vector"]),
            }
        )

        write_json(RUN_DIR / "translated_packets" / f"{packet['theory_id']}_packet_v0_1.json", packet)
        write_json(RUN_DIR / "profiles" / f"{packet['theory_id']}_profile_v0_1.json", profile)
        write_json(
            RUN_DIR / "atlas_hessian_profiles" / f"{packet['theory_id']}_theory_hessian_v0_1.json",
            {
                "schema": "external_random_paper_theory_hessian_v0_1",
                "theory_id": packet["theory_id"],
                "label": packet["label"],
                "basis": BASIS,
                "normalized_response_vector": profile["normalized_response_vector"],
                "hessian_signature": hessian_signature(profile["normalized_response_vector"]),
            },
        )

    same_same = build_local_same_same(profiles)
    write_json(RUN_DIR / "same_same" / "external_random_paper_same_same_matrix_v0_1.json", same_same)

    hessian_payload = {
        "schema": "external_random_paper_hessian_signatures_v0_1",
        "basis": BASIS,
        "rows": hessian_rows,
    }
    write_json(RUN_DIR / "hessian" / "external_random_paper_hessian_signatures_v0_1.json", hessian_payload)

    sorter_receipt = run_local_sorter()

    clusters = build_sorted_clusters(profiles, same_same)
    write_json(RUN_DIR / "sorted" / "external_random_paper_clusters_v0_1.json", clusters)

    zoo_profiles = load_zoo_profiles()
    compare_payload = build_compare_report(profiles, clusters, zoo_profiles)
    promotion_payload = build_random_box_promotion_rule(same_same, compare_payload)
    write_json(RUN_DIR / "compare" / "external_random_paper_warped_brane_compare_v0_1.json", compare_payload)
    write_json(RUN_DIR / "seat" / "RANDOM_SHIT_BOX_PROMOTION_RULE_v0_1.json", promotion_payload)

    seat_payload = {
        "schema": "external_random_paper_intake_receipt_v0_1",
        "status": "SEATED",
        "seat_name": BOX_NAME,
        "seat_role": "staging_basin_for_disconnected_external_intake",
        "source_count": len(papers),
        "cluster_count": len(clusters["clusters"]),
        "warped_metric_anchor": "P_warped_brane_sms",
        "top_cluster_ancestors": compare_payload["cluster_ancestors"],
        "sort_summary": sorter_receipt["summary"],
        "promotion_rule_path": str(RUN_DIR / "seat" / "RANDOM_SHIT_BOX_PROMOTION_RULE_v0_1.json"),
        "promotion_status": promotion_payload["status"],
        "sequence": [
            "pull",
            "translate",
            "same_same",
            "hessian",
            "sort",
            "compare",
            "seat",
        ],
    }
    write_json(RUN_DIR / "seat" / "EXTERNAL_RANDOM_PAPER_INTAKE_RECEIPT_v0_1.json", seat_payload)
    write_text(
        RUN_DIR / "seat" / "EXTERNAL_RANDOM_PAPER_INTAKE_REPORT_v0_1.md",
        markdown_report(papers, clusters, compare_payload, sorter_receipt, promotion_payload),
    )

    print(
        stable_json(
            {
                "status": seat_payload["status"],
                "source_count": seat_payload["source_count"],
                "cluster_count": seat_payload["cluster_count"],
                "top_cluster_ancestors": seat_payload["top_cluster_ancestors"],
                "promotion_status": seat_payload["promotion_status"],
            }
        ),
        end="",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())






from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "separator_generation_kernel_v0_1"
DEMO_INPUT = RUN_DIR / "demo_separator_generation_input_v0_1.json"
DEMO_OUTPUT = RUN_DIR / "demo_separator_generation_receipt_v0_1.json"
OPERATOR_PATH = ROOT / "operators" / "pie_main_operator_v1_9.py"

_SPEC = importlib.util.spec_from_file_location(OPERATOR_PATH.stem, OPERATOR_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
_OPERATOR_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _OPERATOR_MODULE
_SPEC.loader.exec_module(_OPERATOR_MODULE)
OPERATOR = _OPERATOR_MODULE.PIEMainOperatorV19


WITNESS_PROBES: dict[str, Any] = {
    "authority_state": lambda read: clean(read.get("authority_state")),
    "vote_count": lambda read: len(read.get("role_votes", {})),
    "vote_weight": lambda read: tuple(sorted(read.get("role_votes", {}).items())),
    "value_class": lambda read: clean(read.get("value_class")),
}

PROBE_OPERATOR = {
    "authority_state": "SeparateByAuthorityState",
    "vote_count": "SeparateByVoteCount",
    "vote_weight": "SeparateByVoteWeight",
    "value_class": "SeparateByValueClass",
}


@dataclass(frozen=True)
class SeparatorCandidate:
    operator: str
    witness: str
    key_size: int
    rho_zero: bool
    partitions_survivors: bool


def clean(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def candidate_reads(translation_receipt: dict[str, Any]) -> list[dict[str, Any]]:
    form = translation_receipt.get("translation_form") or {}
    return list(form.get("declared_input_cards") or [])


def unseated_fields(translation_receipt: dict[str, Any]) -> list[str]:
    form = translation_receipt.get("translation_form") or {}
    return [
        clean(row.get("field_id"))
        for row in form.get("domain_fields", [])
        if row.get("state") not in {"SEATED", "EXTERNALLY_SEATED"}
    ]


def vote_signature(read: dict[str, Any]) -> tuple[str, ...]:
    return tuple(sorted((read.get("role_votes") or {})))


def same_same_survivors(reads: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for index, left in enumerate(reads):
        for right in reads[index + 1 :]:
            if vote_signature(left) == vote_signature(right):
                pairs.append((left, right))
    return pairs


def separator_candidates(left: dict[str, Any], right: dict[str, Any]) -> list[SeparatorCandidate]:
    candidates: list[SeparatorCandidate] = []
    for witness, probe in WITNESS_PROBES.items():
        if probe(left) != probe(right):
            candidates.append(
                SeparatorCandidate(
                    operator=PROBE_OPERATOR[witness],
                    witness=witness,
                    key_size=1,
                    rho_zero=True,
                    partitions_survivors=True,
                )
            )
    return candidates


def primitive_separator_owner_packet() -> dict[str, Any]:
    family_map = {family.name: family for family in OPERATOR.canonical_primitive_families()}
    compare_family = family_map["P_compare"]
    path = OPERATOR.path_from_family(
        compare_family,
        "separator_target",
        target_role="derive the operator that partitions surviving classes",
        admissible_domain="same-same survivor set under active quotient with admitted witness probes",
        recovery_contract="recover a minimal admitted separator-producing operator and then partition surviving classes on the descendant surface",
        minimality_read="prefer the least admitted separating operator over semantic surplus or owner-changing scaffold",
        descendants=compare_family.descendants + (
            "separator_operator",
            "survivor_partition",
            "separating_witness",
        ),
        notes=("Sigma_star is the Y=separator face of the seated primitive generator.",),
    )
    evaluation = OPERATOR.evaluate_primitive_path(path)
    packet = OPERATOR.primitive_recovery_owner_packet(path, evaluation)
    packet["alias_read"] = "Sigma_star = P|_{Y=separator}"
    packet["surface_owner"] = "PrimitiveGenerator"
    packet["local_kernel"] = "separator_generation_kernel"
    return packet


def generate_separator_kernel(translation_receipt: dict[str, Any], action_class: str = "separator_generation") -> dict[str, Any]:
    reads = candidate_reads(translation_receipt)
    missing = unseated_fields(translation_receipt)
    survivors = same_same_survivors(reads)
    owner_packet = primitive_separator_owner_packet()

    if not reads:
        return {
            "primitive": "primitive_generator_separator_path",
            "kernel_name": "separator_generation_kernel",
            "executed": False,
            "finding": "no admitted descendant clauses were available, so no separator kernel could be generated",
            "selected_operator": "",
            "separator_role": "partition surviving classes",
            "primitive_owner_packet": owner_packet,
            "closure": "OPEN_CARRIED",
            "carried_residue": ["no_admitted_clause_to_generate_separator"] + [f"{name}_unseated" for name in missing[:3]],
        }

    if not survivors:
        return {
            "primitive": "primitive_generator_separator_path",
            "kernel_name": "separator_generation_kernel",
            "executed": True,
            "finding": "all admitted descendants already separate under the current read, so no parent separator generator is owed on this face",
            "selected_operator": "",
            "separator_role": "partition surviving classes",
            "primitive_owner_packet": owner_packet,
            "closure": "ACCEPTED_WITH_RESIDUE" if missing else "ACCEPTED",
            "carried_residue": [f"{name}_unseated" for name in missing[:4]],
        }

    left, right = survivors[0]
    names = [clean(left.get("input_id")), clean(right.get("input_id"))]
    candidates = separator_candidates(left, right)
    if not candidates:
        return {
            "primitive": "primitive_generator_separator_path",
            "kernel_name": "separator_generation_kernel",
            "executed": True,
            "finding": f"survivors {names[0]} and {names[1]} remain same-same under every seated witness, so the primitive generator still carries an open separator obligation rather than a guessable split",
            "selected_operator": "",
            "separator_role": "partition surviving classes",
            "primitive_owner_packet": owner_packet,
            "survivor_pair": names,
            "candidate_count": 0,
            "closure": "OPEN_CARRIED",
            "carried_residue": [f"separator_generation_kernel_open_between_{names[0]}_and_{names[1]}"] + [f"{name}_unseated" for name in missing[:2]],
        }

    selected = min(candidates, key=lambda candidate: (candidate.key_size, candidate.operator, candidate.witness))
    return {
        "primitive": "primitive_generator_separator_path",
        "kernel_name": "separator_generation_kernel",
        "executed": True,
        "finding": f"generated {selected.operator} from witness {selected.witness} to separate {names[0]} from {names[1]} with minimal admitted key size {selected.key_size}",
        "selected_operator": selected.operator,
        "separator_role": "partition surviving classes",
        "primitive_owner_packet": owner_packet,
        "descendant_surface": "separator_search",
        "survivor_pair": names,
        "candidate_count": len(candidates),
        "candidate_witnesses": [candidate.witness for candidate in candidates],
        "key_size": selected.key_size,
        "rho_zero": selected.rho_zero,
        "partitions_survivors": selected.partitions_survivors,
        "closure": "ACCEPTED_WITH_RESIDUE",
        "carried_residue": [f"separator_operator_{selected.operator}_seated_for_{names[0]}_{names[1]}"] + [f"{name}_unseated" for name in missing[:2]],
    }


def demo_input() -> dict[str, Any]:
    return {
        "translation_form": {
            "declared_input_cards": [
                {"input_id": "left_clause", "authority_state": "candidate", "role_votes": {"carrier": 1, "distinction": 1}},
                {"input_id": "right_clause", "authority_state": "witness", "role_votes": {"carrier": 1, "distinction": 1}},
            ],
            "domain_fields": [
                {"field_id": "separator_generation_kernel", "state": "SEATED"},
            ],
        }
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Derive the least admitted separator-producing operator for a same-same survivor pair through the primitive generator seat.")
    parser.add_argument("--input", help="translation receipt or separator-generation input json")
    parser.add_argument("--output", help="receipt json path")
    parser.add_argument("--demo", action="store_true", help="run the demo input")
    args = parser.parse_args()

    if args.demo:
        packet = demo_input()
        write_json(DEMO_INPUT, packet)
    elif args.input:
        packet = read_json(Path(args.input))
    else:
        parser.error("use --demo or --input")

    receipt = generate_separator_kernel(packet)
    out = Path(args.output) if args.output else DEMO_OUTPUT
    write_json(out, receipt)
    print(json.dumps({
        "primitive": receipt.get("primitive"),
        "kernel_name": receipt.get("kernel_name"),
        "executed": receipt.get("executed"),
        "selected_operator": receipt.get("selected_operator"),
        "closure": receipt.get("closure"),
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()

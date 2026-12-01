from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_4.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PrimitiveFamily = _BASE.PrimitiveFamily
PIEMainOperatorV14 = _BASE.PIEMainOperatorV14


@dataclass(frozen=True)
class PrimitiveCandidate:
    name: str
    base_family: str
    variant: str
    target_role: str
    preserved_criterion: str
    allowed_variation: tuple[str, ...]
    exclusion_boundary: str
    recovery_contract: str
    minimality_read: str
    descendants: tuple[str, ...]
    absolute_primitive_denied: bool = True
    turtle_stable: bool = True
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PrimitiveEvaluation:
    name: str
    base_family: str
    variant: str
    primitive_admissible: bool
    target_typed: bool
    recovery_typed: bool
    boundary_typed: bool
    turtle_stable: bool
    scaffold_burden: int
    scores: dict[str, float]
    gate_failures: tuple[str, ...]
    derived_read: str


class PIEMainOperatorV16(PIEMainOperatorV14):
    core_version = "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE"
    legacy_core_version = PIEMainOperatorV14.core_version

    _TARGETLESS_TOKENS = ("everything", "all targets", "universal", "absolute bottom", "one true primitive")
    _GENERIC_BOUNDARY_TOKENS = ("none", "anything", "everything", "all admitted")

    @classmethod
    def candidate_from_family(
        cls,
        family: PrimitiveFamily,
        variant: str = "canonical",
        *,
        target_role: str | None = None,
        preserved_criterion: str | None = None,
        allowed_variation: Sequence[str] | None = None,
        exclusion_boundary: str | None = None,
        recovery_contract: str | None = None,
        minimality_read: str | None = None,
        descendants: Sequence[str] | None = None,
        absolute_primitive_denied: bool | None = None,
        turtle_stable: bool | None = None,
        notes: Sequence[str] | None = None,
    ) -> PrimitiveCandidate:
        return PrimitiveCandidate(
            name=f"{family.name}__{variant}",
            base_family=family.name,
            variant=variant,
            target_role=target_role if target_role is not None else family.target_role,
            preserved_criterion=preserved_criterion if preserved_criterion is not None else family.preserved_criterion,
            allowed_variation=tuple(allowed_variation if allowed_variation is not None else family.allowed_variation),
            exclusion_boundary=exclusion_boundary if exclusion_boundary is not None else family.exclusion_boundary,
            recovery_contract=recovery_contract if recovery_contract is not None else family.recovery_contract,
            minimality_read=minimality_read if minimality_read is not None else family.minimality_read,
            descendants=tuple(descendants if descendants is not None else family.descendants),
            absolute_primitive_denied=absolute_primitive_denied if absolute_primitive_denied is not None else family.absolute_primitive_denied,
            turtle_stable=turtle_stable if turtle_stable is not None else family.turtle_stable,
            notes=tuple(notes or ()),
        )

    @classmethod
    def generate_primitive_candidates(cls) -> tuple[PrimitiveCandidate, ...]:
        bank: list[PrimitiveCandidate] = []
        families = cls.canonical_primitive_families()
        for family in families:
            bank.append(cls.candidate_from_family(family, "canonical"))
            bank.append(
                cls.candidate_from_family(
                    family,
                    "bloated",
                    allowed_variation=family.allowed_variation + (
                        "semantic label policy",
                        "global ontology hints",
                        "untyped cross-domain extras",
                    ),
                    descendants=family.descendants + ("global_owner_hint", "untyped_sidecar"),
                    notes=("adds scaffold without recovering a larger forced descendant family",),
                )
            )
            bank.append(
                cls.candidate_from_family(
                    family,
                    "boundaryless",
                    exclusion_boundary="",
                    notes=("drops exclusion boundary and therefore stops discriminating",),
                )
            )
            bank.append(
                cls.candidate_from_family(
                    family,
                    "recoveryless",
                    recovery_contract="",
                    notes=("claims primitive status without a descendant replay contract",),
                )
            )
            bank.append(
                cls.candidate_from_family(
                    family,
                    "targetless",
                    target_role="everything that explains everything",
                    absolute_primitive_denied=False,
                    notes=("tries to become a throne primitive instead of a target-indexed cut",),
                )
            )

        family_map = {family.name: family for family in families}
        compare = family_map["P_compare"]
        higher = family_map["P_higher_order"]
        bank.append(
            cls.candidate_from_family(
                compare,
                "overcollapsed_with_higher_order",
                target_role="read unlike states and immediately curve their admissible response in one step",
                descendants=compare.descendants + higher.descendants,
                allowed_variation=compare.allowed_variation + higher.allowed_variation,
                exclusion_boundary="",
                minimality_read="mixed compare and higher-order seats with no lawful boundary between admission and susceptibility",
                notes=("collapses a parent-like primitive family and its local child target into one overreach object",),
            )
        )
        return tuple(bank)

    @classmethod
    def _target_typed(cls, target_role: str) -> bool:
        lower = target_role.strip().lower()
        return bool(lower) and not any(token in lower for token in cls._TARGETLESS_TOKENS)

    @classmethod
    def _boundary_typed(cls, exclusion_boundary: str) -> bool:
        lower = exclusion_boundary.strip().lower()
        return bool(lower) and not any(token == lower for token in cls._GENERIC_BOUNDARY_TOKENS)

    @staticmethod
    def _recovery_typed(recovery_contract: str, descendants: Sequence[str]) -> bool:
        return bool(recovery_contract.strip()) and len(descendants) > 0

    @classmethod
    def evaluate_primitive_candidate(cls, candidate: PrimitiveCandidate) -> PrimitiveEvaluation:
        canonical_map = {family.name: family for family in cls.canonical_primitive_families()}
        canonical = canonical_map[candidate.base_family]
        canonical_descendants = set(canonical.descendants)
        overlap_count = len(canonical_descendants.intersection(candidate.descendants))
        baseline_descendant_count = max(1, len(canonical.descendants))
        baseline_burden = max(1, len(canonical.allowed_variation) + len(canonical.descendants))

        target_typed = cls._target_typed(candidate.target_role)
        recovery_typed = cls._recovery_typed(candidate.recovery_contract, candidate.descendants)
        boundary_typed = cls._boundary_typed(candidate.exclusion_boundary)
        turtle_stable = candidate.turtle_stable and bool(candidate.preserved_criterion.strip())
        scaffold_burden = len(candidate.allowed_variation) + len(candidate.descendants)

        coverage_score = min(1.0, overlap_count / baseline_descendant_count)
        sufficiency = min(
            1.0,
            0.45 * float(target_typed)
            + 0.25 * float(bool(candidate.preserved_criterion.strip()))
            + 0.30 * coverage_score,
        )
        recoverability = min(
            1.0,
            0.55 * float(recovery_typed)
            + 0.45 * coverage_score,
        )
        turtle_score = 1.0 if turtle_stable else 0.0
        boundary_score = 1.0 if boundary_typed else 0.0
        minimality = min(1.0, baseline_burden / scaffold_burden)
        target_specificity = 1.0 if target_typed else 0.0
        composite = (
            sufficiency
            + recoverability
            + turtle_score
            + boundary_score
            + minimality
            + target_specificity
        ) / 6.0

        gate_failures: list[str] = []
        if not candidate.absolute_primitive_denied:
            gate_failures.append("absolute primitive denied = 0")
        if not target_typed:
            gate_failures.append("target role untyped")
        if not recovery_typed:
            gate_failures.append("recovery contract missing")
        if not boundary_typed:
            gate_failures.append("boundary missing")
        if not turtle_stable:
            gate_failures.append("turtle stability missing")
        if not candidate.minimality_read.strip():
            gate_failures.append("minimality read missing")

        primitive_admissible = len(gate_failures) == 0
        derived_read = (
            "candidate remains a lawful primitive family cut"
            if primitive_admissible
            else "candidate demotes because one or more primitive-family gates fail"
        )

        return PrimitiveEvaluation(
            name=candidate.name,
            base_family=candidate.base_family,
            variant=candidate.variant,
            primitive_admissible=primitive_admissible,
            target_typed=target_typed,
            recovery_typed=recovery_typed,
            boundary_typed=boundary_typed,
            turtle_stable=turtle_stable,
            scaffold_burden=scaffold_burden,
            scores={
                "sufficiency": round(sufficiency, 6),
                "recoverability": round(recoverability, 6),
                "turtle_stability": round(turtle_score, 6),
                "boundary": round(boundary_score, 6),
                "minimality": round(minimality, 6),
                "target_specificity": round(target_specificity, 6),
                "coverage": round(coverage_score, 6),
                "composite": round(composite, 6),
            },
            gate_failures=tuple(gate_failures),
            derived_read=derived_read,
        )

    @staticmethod
    def strictly_better(left: PrimitiveEvaluation, right: PrimitiveEvaluation) -> bool:
        if left.base_family != right.base_family:
            return False
        left_vector = (
            float(left.primitive_admissible),
            left.scores["recoverability"],
            left.scores["boundary"],
            left.scores["turtle_stability"],
            left.scores["minimality"],
            left.scores["sufficiency"],
            left.scores["target_specificity"],
        )
        right_vector = (
            float(right.primitive_admissible),
            right.scores["recoverability"],
            right.scores["boundary"],
            right.scores["turtle_stability"],
            right.scores["minimality"],
            right.scores["sufficiency"],
            right.scores["target_specificity"],
        )
        return all(l >= r for l, r in zip(left_vector, right_vector)) and any(
            l > r for l, r in zip(left_vector, right_vector)
        )

    @classmethod
    def derive_better_primitive_law(
        cls,
        evaluations: Iterable[PrimitiveEvaluation],
    ) -> dict[str, str]:
        admissible = [evaluation for evaluation in evaluations if evaluation.primitive_admissible]
        best = max(admissible, key=lambda item: item.scores["composite"])
        return {
            "law": "a better primitive recovers the same target descendant family with less scaffold burden, a sharper boundary, and no loss of turtle stability",
            "formal": "C_1 \\succ_Y C_2 iff Recov_Y(C_1,D_Y) \\ge Recov_Y(C_2,D_Y), Boundary_Y(C_1) \\ge Boundary_Y(C_2), TurtleStable_Y(C_1) \\ge TurtleStable_Y(C_2), Minimality_Y(C_1) \\ge Minimality_Y(C_2), with at least one strict improvement and no target-role collapse",
            "best_candidate": best.name,
            "best_target": best.base_family,
        }

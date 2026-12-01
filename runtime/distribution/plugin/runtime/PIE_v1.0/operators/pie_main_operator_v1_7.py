from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_6.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PrimitiveFamily = _BASE.PrimitiveFamily
PIEMainOperatorV16 = _BASE.PIEMainOperatorV16


@dataclass(frozen=True)
class PrimitiveRecoveryPath:
    name: str
    base_family: str
    variant: str
    target_role: str
    preserved_criterion: str
    admissible_domain: str
    allowed_variation: tuple[str, ...]
    recovery_contract: str
    minimality_read: str
    descendants: tuple[str, ...]
    turtle_stable: bool = True
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PrimitivePathEvaluation:
    name: str
    base_family: str
    variant: str
    path_admissible: bool
    role_scope_typed: bool
    domain_typed: bool
    recovery_typed: bool
    turtle_stable: bool
    scaffold_burden: int
    scores: dict[str, float]
    positive_gaps: tuple[str, ...]
    derived_read: str


class PIEMainOperatorV17(PIEMainOperatorV16):
    core_version = "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE"
    legacy_core_version = PIEMainOperatorV16.core_version
    runtime_typing_version = "EPOCH_10_RUNTIME_CLOSURE_TOPOLOGY_v0_1"

    _TARGETLESS_TOKENS = ("everything", "all targets", "universal", "absolute bottom", "one true primitive")

    @staticmethod
    def runtime_closure_typing() -> dict[str, str]:
        return {
            "operator_algebra": "local lawful transformations",
            "invariants": "legality pressure selecting admissible routes",
            "runtime_closure": "F = RuntimeClosure(O_ring; I) ~= C o R o S o G",
            "primitive_constructor": "P = R|primitive ~= Path_O_ring|primitive-family recovery",
            "primitive_family_relation": "P_Y in Im(P) subseteq Im(R)",
            "direct_read": (
                "The floor is runtime closure topology over the existing ring; "
                "primitive-family machinery is one restricted recovery path inside that loop."
            ),
        }

    @staticmethod
    def _admissible_domain_for_family(family_name: str) -> str:
        domain_map = {
            "P_control_shell": (
                "typed pressure states with seated resolution-direction distinction and positive dispatch availability"
            ),
            "P_compare": (
                "admitted unlike-state pairs with lawful embedding, transport, and readable chart"
            ),
            "P_higher_order": (
                "admitted readable states with lawful perturbation structure"
            ),
            "P_external_witness": (
                "states with active external witness pressure where constructive authority remains local"
            ),
            "P_owner_vocabulary": (
                "co-owned descendant clusters with persistent common-parent pressure"
            ),
            "P_local_cut": (
                "target-indexed recovery problems with local sufficiency, recoverability, turtle stability, boundary, and minimality"
            ),
        }
        return domain_map[family_name]

    @classmethod
    def path_from_family(
        cls,
        family: PrimitiveFamily,
        variant: str = "canonical",
        *,
        target_role: str | None = None,
        preserved_criterion: str | None = None,
        admissible_domain: str | None = None,
        allowed_variation: Sequence[str] | None = None,
        recovery_contract: str | None = None,
        minimality_read: str | None = None,
        descendants: Sequence[str] | None = None,
        turtle_stable: bool | None = None,
        notes: Sequence[str] | None = None,
    ) -> PrimitiveRecoveryPath:
        return PrimitiveRecoveryPath(
            name=f"{family.name}__{variant}",
            base_family=family.name,
            variant=variant,
            target_role=target_role if target_role is not None else family.target_role,
            preserved_criterion=preserved_criterion if preserved_criterion is not None else family.preserved_criterion,
            admissible_domain=admissible_domain if admissible_domain is not None else cls._admissible_domain_for_family(family.name),
            allowed_variation=tuple(allowed_variation if allowed_variation is not None else family.allowed_variation),
            recovery_contract=recovery_contract if recovery_contract is not None else family.recovery_contract,
            minimality_read=minimality_read if minimality_read is not None else family.minimality_read,
            descendants=tuple(descendants if descendants is not None else family.descendants),
            turtle_stable=turtle_stable if turtle_stable is not None else family.turtle_stable,
            notes=tuple(notes or ()),
        )

    @classmethod
    def generate_primitive_paths(cls) -> tuple[PrimitiveRecoveryPath, ...]:
        bank: list[PrimitiveRecoveryPath] = []
        families = cls.canonical_primitive_families()
        for family in families:
            bank.append(cls.path_from_family(family, "canonical"))
            bank.append(
                cls.path_from_family(
                    family,
                    "overscaffolded",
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
                cls.path_from_family(
                    family,
                    "underdomained",
                    admissible_domain="",
                    notes=("fails to type the positive domain on which the path exists",),
                )
            )
            bank.append(
                cls.path_from_family(
                    family,
                    "recovery_gap",
                    recovery_contract="",
                    notes=("names a role but does not type the descendant replay contract",),
                )
            )
            bank.append(
                cls.path_from_family(
                    family,
                    "throne_collapse",
                    target_role="everything that explains everything",
                    notes=("tries to replace target-indexed recovery with an unbounded throne role",),
                )
            )

        family_map = {family.name: family for family in families}
        compare = family_map["P_compare"]
        higher = family_map["P_higher_order"]
        bank.append(
            cls.path_from_family(
                compare,
                "parent_child_collapse",
                target_role="read unlike states and immediately curve their admissible response in one step",
                admissible_domain="admitted readable states with compare and susceptibility fused into one unresolved seat",
                descendants=compare.descendants + higher.descendants,
                allowed_variation=compare.allowed_variation + higher.allowed_variation,
                minimality_read="mixed compare and higher-order seats without a lawful parent-child boundary",
                notes=("collapses admission and higher-order read into one unresolved path",),
            )
        )
        return tuple(bank)

    @classmethod
    def _role_scope_typed(cls, target_role: str) -> bool:
        lower = target_role.strip().lower()
        return bool(lower) and not any(token in lower for token in cls._TARGETLESS_TOKENS)

    @staticmethod
    def _domain_typed(admissible_domain: str) -> bool:
        return bool(admissible_domain.strip())

    @staticmethod
    def _recovery_typed(recovery_contract: str, descendants: Sequence[str]) -> bool:
        return bool(recovery_contract.strip()) and len(descendants) > 0

    @staticmethod
    def _coverage_score(descendants: Sequence[str], canonical_descendants: Sequence[str]) -> float:
        canonical_set = set(canonical_descendants)
        overlap = len(canonical_set.intersection(descendants))
        return min(1.0, overlap / max(1, len(canonical_descendants)))

    @classmethod
    def evaluate_primitive_path(cls, path: PrimitiveRecoveryPath) -> PrimitivePathEvaluation:
        canonical_map = {family.name: family for family in cls.canonical_primitive_families()}
        canonical = canonical_map[path.base_family]
        baseline_burden = max(1, len(canonical.allowed_variation) + len(canonical.descendants))

        role_scope_typed = cls._role_scope_typed(path.target_role)
        domain_typed = cls._domain_typed(path.admissible_domain)
        recovery_typed = cls._recovery_typed(path.recovery_contract, path.descendants)
        turtle_stable = path.turtle_stable and bool(path.preserved_criterion.strip())
        scaffold_burden = len(path.allowed_variation) + len(path.descendants)
        coverage_score = cls._coverage_score(path.descendants, canonical.descendants)

        scope_score = 1.0 if role_scope_typed else 0.0
        domain_score = 1.0 if domain_typed else 0.0
        recovery_score = min(1.0, 0.55 * float(recovery_typed) + 0.45 * coverage_score)
        stability_score = 1.0 if turtle_stable else 0.0
        sufficiency_score = min(
            1.0,
            0.40 * scope_score
            + 0.25 * float(bool(path.preserved_criterion.strip()))
            + 0.35 * coverage_score,
        )
        minimality_score = min(1.0, baseline_burden / scaffold_burden)
        composite = (
            scope_score
            + domain_score
            + recovery_score
            + stability_score
            + sufficiency_score
            + minimality_score
        ) / 6.0

        positive_gaps: list[str] = []
        if not role_scope_typed:
            positive_gaps.append("role scope not positively typed")
        if not domain_typed:
            positive_gaps.append("admissible domain not typed")
        if not recovery_typed:
            positive_gaps.append("recovery contract not typed")
        if not turtle_stable:
            positive_gaps.append("turtle stability not preserved")
        if not path.minimality_read.strip():
            positive_gaps.append("minimality witness not typed")

        path_admissible = len(positive_gaps) == 0
        derived_read = (
            "path remains a lawful primitive-family recovery route"
            if path_admissible
            else "path remains informative but is not yet positively typed as a lawful primitive-family recovery route"
        )

        return PrimitivePathEvaluation(
            name=path.name,
            base_family=path.base_family,
            variant=path.variant,
            path_admissible=path_admissible,
            role_scope_typed=role_scope_typed,
            domain_typed=domain_typed,
            recovery_typed=recovery_typed,
            turtle_stable=turtle_stable,
            scaffold_burden=scaffold_burden,
            scores={
                "scope": round(scope_score, 6),
                "domain": round(domain_score, 6),
                "recoverability": round(recovery_score, 6),
                "turtle_stability": round(stability_score, 6),
                "sufficiency": round(sufficiency_score, 6),
                "minimality": round(minimality_score, 6),
                "coverage": round(coverage_score, 6),
                "composite": round(composite, 6),
            },
            positive_gaps=tuple(positive_gaps),
            derived_read=derived_read,
        )

    @staticmethod
    def strictly_better_path(left: PrimitivePathEvaluation, right: PrimitivePathEvaluation) -> bool:
        if left.base_family != right.base_family:
            return False
        left_vector = (
            float(left.path_admissible),
            left.scores["recoverability"],
            left.scores["domain"],
            left.scores["turtle_stability"],
            left.scores["minimality"],
            left.scores["sufficiency"],
            left.scores["scope"],
        )
        right_vector = (
            float(right.path_admissible),
            right.scores["recoverability"],
            right.scores["domain"],
            right.scores["turtle_stability"],
            right.scores["minimality"],
            right.scores["sufficiency"],
            right.scores["scope"],
        )
        return all(l >= r for l, r in zip(left_vector, right_vector)) and any(
            l > r for l, r in zip(left_vector, right_vector)
        )

    @classmethod
    def derive_better_primitive_path_law(
        cls,
        evaluations: Sequence[PrimitivePathEvaluation],
    ) -> dict[str, str]:
        admissible = [evaluation for evaluation in evaluations if evaluation.path_admissible]
        best = max(admissible, key=lambda item: item.scores["composite"])
        return {
            "law": (
                "a better primitive-family recovery path preserves the same target descendant family "
                "with sharper positive domain typing, lower scaffold burden, and no loss of turtle stability"
            ),
            "formal": (
                "C_1 ≻_Y C_2 iff RoleScope_Y(C_1) >= RoleScope_Y(C_2), "
                "Domain_Y(C_1) >= Domain_Y(C_2), Recov_Y(C_1,D_Y) >= Recov_Y(C_2,D_Y), "
                "TurtleStable_Y(C_1) >= TurtleStable_Y(C_2), Minimality_Y(C_1) >= Minimality_Y(C_2), "
                "with at least one strict improvement and no throne collapse"
            ),
            "best_candidate": best.name,
            "best_target": best.base_family,
        }

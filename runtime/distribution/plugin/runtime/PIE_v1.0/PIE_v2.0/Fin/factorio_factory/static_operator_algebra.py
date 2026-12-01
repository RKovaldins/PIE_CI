from __future__ import annotations

"""Immutable operator-algebra contract represented by the Fin/Qwen system.

This module deliberately contains no Factorio observation, learned parameter,
optimizer, or per-forward rank calculation. ``A0`` is the structure being
represented; an output episode may carry its hash but may not update it.
"""

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping


STATIC_ALGEBRA_SCHEMA = "fin-static-operator-algebra-v0.1"
WORLD_GAUGE = "g_W"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


Matrix2 = tuple[tuple[int, int], tuple[int, int]]


def _mul2(left: Matrix2, right: Matrix2) -> Matrix2:
    return tuple(
        tuple(sum(left[row][k] * right[k][column] for k in range(2)) for column in range(2))
        for row in range(2)
    )  # type: ignore[return-value]


def _add2(*matrices: Matrix2) -> Matrix2:
    return tuple(
        tuple(sum(matrix[row][column] for matrix in matrices) for column in range(2))
        for row in range(2)
    )  # type: ignore[return-value]


def _scale2(value: int, matrix: Matrix2) -> Matrix2:
    return tuple(
        tuple(value * matrix[row][column] for column in range(2))
        for row in range(2)
    )  # type: ignore[return-value]


@dataclass(frozen=True)
class StaticOperatorAlgebra:
    """Finite, hash-addressed declaration of the fixed algebra ``A0``.

    The 60->61 dimensions encode the unilateral-shift defect without building
    dense matrices. For the canonical inclusion ``C(e_i)=e_i``:
    ``C†C=I_60`` and ``CC†=I_61-P0``. ``P0`` projects onto the final codomain
    coordinate and therefore has rank one.
    """

    projection: str = "Pi"
    complement: str = "Q=1-Pi"
    compression: str = "E_Pi(X)=Pi X Pi"
    cut: str = "I_X=Pi X Q+Q X Pi=[Pi,[Pi,X]]"
    shift: str = "C: H_60 -> H_61; C(e_i)=e_i"
    shift_domain_dimension: int = 60
    shift_codomain_dimension: int = 61
    deficiency_projection: str = "P0=projection onto codomain minus range(C)"
    gauge: str = WORLD_GAUGE
    tau: str = "declared-gauge-transport"
    world_subspace: str = "S_W"
    representation_collapse_classes: tuple[str, ...] = (
        "action-substitution",
        "erased-world-mismatch",
        "generated-evidence-as-world-evidence",
        "generator-as-world-witness",
        "gradient-through-cut",
        "runtime-rank-redefines-structural-index",
    )
    gradient_owners: tuple[str, ...] = ("Q_sys.theta", "Q_dom.theta")
    discrete_objects: tuple[str, ...] = (
        "Pi", "Q", "E_Pi", "C", "P0", "tau", "Cut_Pi", "B", "S_W",
    )

    @property
    def shift_image(self) -> tuple[int, ...]:
        """Sparse image of the canonical inclusion C, computed once from C."""
        return tuple(range(self.shift_domain_dimension))

    @property
    def deficiency_support(self) -> tuple[int, ...]:
        """The exclusion set B = range(P0) = codomain minus range(C)."""
        image = set(self.shift_image)
        return tuple(
            index for index in range(self.shift_codomain_dimension) if index not in image
        )

    @property
    def deficiency_rank(self) -> int:
        return len(self.deficiency_support)

    def descriptor(self) -> dict[str, Any]:
        return {
            "schema": STATIC_ALGEBRA_SCHEMA,
            "projection": self.projection,
            "complement": self.complement,
            "compression": self.compression,
            "cut": self.cut,
            "peirce_decomposition": "X=Pi X Pi + (Pi X Q+Q X Pi) + Q X Q",
            "shift": self.shift,
            "shift_domain_dimension": self.shift_domain_dimension,
            "shift_codomain_dimension": self.shift_codomain_dimension,
            "shift_laws": {
                "C_dagger_C": "I_60",
                "C_C_dagger": "I_61-P0",
            },
            "deficiency_projection": self.deficiency_projection,
            "deficiency_rank": self.deficiency_rank,
            "deficiency_support": list(self.deficiency_support),
            "B": {
                "definition": "codomain(C)-range(C)=range(P0)",
                "basis_coordinates": list(self.deficiency_support),
            },
            "gauge": self.gauge,
            "tau": self.tau,
            "world_subspace": self.world_subspace,
            "representation_collapse_classes": list(self.representation_collapse_classes),
            "gradient_owners": list(self.gradient_owners),
            "discrete_objects": list(self.discrete_objects),
        }

    @property
    def sha256(self) -> str:
        return _digest(self.descriptor())

    def validate(self) -> dict[str, bool]:
        """Check the fixed finite realization, never an episode's history."""
        domain = self.shift_domain_dimension
        codomain = self.shift_codomain_dimension
        image = self.shift_image
        pi: Matrix2 = ((1, 0), (0, 0))
        q: Matrix2 = ((0, 0), (0, 1))
        zero: Matrix2 = ((0, 0), (0, 0))
        identity: Matrix2 = ((1, 0), (0, 1))
        generic_x: Matrix2 = ((2, 3), (5, 7))
        pi_x = _mul2(pi, generic_x)
        x_pi = _mul2(generic_x, pi)
        commutator = _add2(pi_x, _scale2(-1, x_pi))
        double_commutator = _add2(
            _mul2(pi, commutator),
            _scale2(-1, _mul2(commutator, pi)),
        )
        off_diagonal = _add2(_mul2(_mul2(pi, generic_x), q), _mul2(_mul2(q, generic_x), pi))
        peirce_sum = _add2(
            _mul2(_mul2(pi, generic_x), pi),
            off_diagonal,
            _mul2(_mul2(q, generic_x), q),
        )
        return {
            "Pi_is_projection": _mul2(pi, pi) == pi,
            "Q_is_complementary_projection": _mul2(q, q) == q and _add2(pi, q) == identity,
            "Pi_Q_are_orthogonal": _mul2(pi, q) == zero and _mul2(q, pi) == zero,
            "peirce_decomposition_recovers_X": peirce_sum == generic_x,
            "cut_equals_double_commutator": off_diagonal == double_commutator,
            "C_is_injective": len(set(image)) == domain,
            "C_image_lies_in_codomain": all(0 <= index < codomain for index in image),
            "C_dagger_C_is_identity_on_domain": tuple(image) == tuple(range(domain)),
            "C_C_dagger_has_rank_60": len(set(image)) == domain == 60,
            "deficiency_is_rank_one": self.deficiency_rank == 1,
            "codimension_matches_deficiency": codomain - domain == self.deficiency_rank,
            "B_equals_deficiency_support": self.deficiency_support == (60,),
            "world_gauge_is_fixed": self.gauge == WORLD_GAUGE,
            "discrete_objects_have_no_gradient_owner": not (
                set(self.discrete_objects) & set(self.gradient_owners)
            ),
        }


@lru_cache(maxsize=1)
def fixed_algebra() -> StaticOperatorAlgebra:
    """Return the process-wide immutable algebra declaration."""
    algebra = StaticOperatorAlgebra()
    failed = [name for name, passed in algebra.validate().items() if not passed]
    if failed:
        raise RuntimeError(f"invalid static algebra declaration: {failed}")
    return algebra


def algebra_receipt() -> Mapping[str, Any]:
    algebra = fixed_algebra()
    return {
        "sha256": algebra.sha256,
        "descriptor": algebra.descriptor(),
        "checks": algebra.validate(),
    }

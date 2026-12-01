from __future__ import annotations

"""Exact runtime realization of the admitted sweep/transport candidate.

This module implements only the carrier-side structure admitted by the
``sweep_transport_operator_v0_1`` constraint pile.  In particular, it does
not choose a period 64, a 10^3 scale owner, or a cosmological readout.

The carrier group is the infinite dihedral group

    D_inf = Z semidirect Z_2
    (n,e)(m,h) = (n + (-1)^e m, e+h mod 2).

The film is a finite-support function on D_inf.  ``left_regular`` realizes

    (L_g f)(h) = f(g^-1 h)

by reindexing its finite support.  No frame content is created or erased.
"""

from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass(frozen=True, order=True)
class DihedralElement:
    n: int
    epsilon: int = 0

    def __post_init__(self) -> None:
        if self.epsilon not in (0, 1):
            raise ValueError("epsilon must be 0 or 1")

    def __mul__(self, other: "DihedralElement") -> "DihedralElement":
        sign = -1 if self.epsilon else 1
        return DihedralElement(
            self.n + sign * other.n,
            self.epsilon ^ other.epsilon,
        )

    def inverse(self) -> "DihedralElement":
        # (n,0)^-1=(-n,0); every (n,1) is a reflection and self-inverse.
        return DihedralElement(-self.n if self.epsilon == 0 else self.n, self.epsilon)

    def key(self) -> str:
        return f"{self.n}:{self.epsilon}"


IDENTITY = DihedralElement(0, 0)
ADVANCE = DihedralElement(1, 0)
REFLECT = DihedralElement(0, 1)

Film = dict[DihedralElement, Any]


def left_regular(film: Mapping[DihedralElement, Any], g: DihedralElement) -> Film:
    """Return L_g f without changing any carried frame values."""

    return {g * h: value for h, value in film.items()}


def expose(film: Mapping[DihedralElement, Any], aperture: DihedralElement = IDENTITY) -> Any:
    """Read one aperture.  Missing support is explicit residue, not a frame."""

    return film.get(aperture)


def transported_exposure(
    film: Mapping[DihedralElement, Any],
    g: DihedralElement,
    aperture: DihedralElement = IDENTITY,
) -> Any:
    return expose(left_regular(film, g), aperture)


def induced_aperture(g: DihedralElement, aperture: DihedralElement = IDENTITY) -> DihedralElement:
    """The aperture on the unswept film equivalent to a fixed post-sweep aperture."""

    return g.inverse() * aperture


def compose_word(word: Iterable[DihedralElement]) -> DihedralElement:
    result = IDENTITY
    for generator in word:
        result = result * generator
    return result


def orbit(word: Iterable[DihedralElement]) -> list[DihedralElement]:
    """Return the cumulative presentation coordinates, including identity."""

    result = IDENTITY
    path = [result]
    for generator in word:
        result = result * generator
        path.append(result)
    return path


def projector_wobble(support: set[int], permutation: tuple[int, ...]) -> set[int]:
    """Conjugate a diagonal projector by a permutation representation."""

    universe = set(range(len(permutation)))
    if set(permutation) != universe:
        raise ValueError("permutation must be a bijection of 0..N-1")
    if not support <= universe:
        raise ValueError("projector support outside carrier")
    return {permutation[index] for index in support}


def projector_complement(support: set[int], carrier: int = 11) -> set[int]:
    if not support <= set(range(carrier)):
        raise ValueError("projector support outside carrier")
    return set(range(carrier)) - support


def interface_cardinality(rank: int, carrier: int = 11) -> int:
    return 2 * rank * (carrier - rank)


def canonical_film(items: Iterable[tuple[DihedralElement, Any]]) -> tuple[tuple[str, Any], ...]:
    return tuple(sorted((position.key(), value) for position, value in items))


def exact_audit() -> dict[str, bool]:
    samples = [
        DihedralElement(-3, 0),
        DihedralElement(-2, 1),
        IDENTITY,
        ADVANCE,
        REFLECT,
        DihedralElement(4, 1),
    ]
    film = {element: f"frame::{index}" for index, element in enumerate(samples)}

    group_identity = all(
        IDENTITY * g == g and g * IDENTITY == g and g.inverse() * g == IDENTITY
        for g in samples
    )
    associative = all((g * h) * k == g * (h * k) for g in samples for h in samples for k in samples)
    defining_relation = REFLECT * REFLECT == IDENTITY and REFLECT * ADVANCE * REFLECT == ADVANCE.inverse()
    action_composes = all(
        left_regular(left_regular(film, h), g) == left_regular(film, g * h)
        for g in samples
        for h in samples
    )
    inverse_recovers = all(left_regular(left_regular(film, g), g.inverse()) == film for g in samples)
    exposure_conjugacy = all(
        transported_exposure(film, g) == expose(film, induced_aperture(g))
        for g in samples
    )
    nonerase = all(
        sorted(left_regular(film, g).values()) == sorted(film.values())
        and len(left_regular(film, g)) == len(film)
        for g in samples
    )

    rank5 = set(range(5))
    permutation = (2, 0, 1, 4, 3, 6, 5, 8, 7, 10, 9)
    wobbled = projector_wobble(rank5, permutation)
    complemented = projector_complement(rank5)
    wobble_preserves_rank = len(wobbled) == 5
    complement_exchanges_rank = len(complemented) == 6
    complement_is_involution = projector_complement(complemented) == rank5
    interface_preserved = interface_cardinality(5) == interface_cardinality(6) == 60

    return {
        "group_identity_and_inverse": group_identity,
        "group_associative_on_audit_basis": associative,
        "iota_squared_and_iota_a_iota_equals_a_inverse": defining_relation,
        "left_regular_action_composes": action_composes,
        "inverse_sweep_recovers_exact_film": inverse_recovers,
        "fixed_aperture_equals_induced_aperture": exposure_conjugacy,
        "transport_is_nonerasing": nonerase,
        "similarity_wobble_preserves_rank": wobble_preserves_rank,
        "complement_exchanges_rank_5_6": complement_exchanges_rank,
        "complement_is_involution": complement_is_involution,
        "interface_cardinality_60_is_complement_invariant": interface_preserved,
    }


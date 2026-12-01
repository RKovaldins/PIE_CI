"""Vertere -- the Latin triad translator operator.

Audited HONEST_HELPER_SCOPE_ONLY at SHADOW_COMPARE, fail_count 0, Theorem 1 PASS.

A token in a clause carries two coordinates. The relation type sits in the
lexeme; the triad position sits in the morphology.

    T(w) = ( rho(w), tau(w) )

    rho in {valere, equivalentia, esse}       relation type, from the ledger
    tau in {+1, 0, -1}                        triad position, from the split

        +1   the thing that forces            Pi X Pi
         0   can be no other way              I_X
        -1   the thing forced upon            Q X Q

Latin carries both coordinates. English carries rho and drops tau, which is why
one English token covers all three positions of a relation and the distinction
survives only in context. So the directions are not inverses:

    latin -> english     quotient over tau. total, lossy.
    english -> latin     tau has no source. target-indexed recovery, not lookup.

Running the second direction as a dictionary lookup is what makes it choke. It
is a generation, and it routes to the primitive generator rather than resolving
locally.

This operator types the coordinates and the direction. It does not parse
morphology it has not been given -- an undeclared coordinate is carried as
residue rather than guessed, which is the same contract the separator kernel
holds when it reads declared cards instead of inferring them.

The third ledger entry stays open on purpose. esse takes no patient, so its -1
face reads zero, and

    N(e) = 0  =/=>  e = 0

means that zero is a null face and not a gap. Writing a value into it would
promote a comparator equivalence into an identity, which is the seated defect
this whole ledger exists to stop.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable


# Relation types, seated in TRANSLATION_CORRECTION_LEDGER_v0_1.
RELATIONS: dict[str, dict[str, Any]] = {
    "valere": {
        "gloss": "has force upon",
        "english_collapse": "forced",
        "faces": {1: "the thing that forces", 0: "can be no other way", -1: "the thing forced upon"},
    },
    "equivalentia": {
        "gloss": "of equal force with",
        "english_collapse": "equal",
        "faces": {1: "the reference of the comparison", 0: "the comparing", -1: "the compared"},
    },
    "esse": {
        "gloss": "holds",
        "english_collapse": "is",
        # -1 is a null face, not an empty one. It is named and left unwritten.
        "faces": {1: "that which holds", 0: "the holding", -1: None},
    },
}

TAU_BLOCK = {1: "Pi X Pi", 0: "I_X", -1: "Q X Q"}
TAU_NAME = {1: "forcing", 0: "necessary", -1: "forced_upon"}

QUOTIENT = "latin_to_english"
GENERATION = "english_to_latin"


@dataclass(frozen=True)
class Read:
    token: str
    relation: str
    tau: int | None
    direction: str
    coordinate_recovered: bool
    null_face: bool
    residue: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "token": self.token,
            "relation": self.relation,
            "tau": self.tau,
            "tau_name": TAU_NAME.get(self.tau) if self.tau is not None else None,
            "block": TAU_BLOCK.get(self.tau) if self.tau is not None else None,
            "face": (RELATIONS[self.relation]["faces"].get(self.tau)
                     if self.relation in RELATIONS and self.tau is not None else None),
            "direction": self.direction,
            "coordinate_recovered": self.coordinate_recovered,
            "null_face": self.null_face,
            "carried_residue": list(self.residue),
        }


def direction_of(source_language: str) -> str:
    return QUOTIENT if str(source_language).strip().lower().startswith("lat") else GENERATION


def translate(
    token: str,
    relation: str,
    source_language: str,
    tau: int | None = None,
) -> Read:
    """Type one token. An undeclared position is carried, never guessed."""
    residue: list[str] = []
    direction = direction_of(source_language)

    if relation not in RELATIONS:
        return Read(token, relation, None, direction, False, False,
                    (f"relation_{relation}_not_in_ledger",))

    null_face = False
    recovered = tau is not None

    if direction == GENERATION and tau is None:
        # tau has no source in English. This is not a failure to look it up.
        residue.append(f"tau_absent_for_{token}_routes_to_primitive_generation")
    elif direction == QUOTIENT and tau is not None:
        # The quotient discards tau. Say so rather than dropping it silently.
        residue.append(f"tau_{TAU_NAME[tau]}_discarded_by_quotient_for_{token}")

    if tau is not None and RELATIONS[relation]["faces"].get(tau) is None:
        null_face = True
        residue.append(f"{relation}_tau_{TAU_NAME[tau]}_is_a_null_face_not_a_gap")

    return Read(token, relation, tau, direction, recovered, null_face, tuple(residue))


def translate_clause(cards: Iterable[dict[str, Any]], source_language: str) -> dict[str, Any]:
    """Read declared cards. Coordinates come from the cards, not from inference."""
    reads = [
        translate(
            token=str(card.get("token", "")),
            relation=str(card.get("relation", "")),
            source_language=source_language,
            tau=card.get("tau"),
        )
        for card in cards
    ]
    residue = [item for read in reads for item in read.residue]
    direction = direction_of(source_language)
    unrecovered = [r.token for r in reads if not r.coordinate_recovered]

    if direction == GENERATION and unrecovered:
        closure = "OPEN_CARRIED"
        finding = (
            f"{len(unrecovered)} token(s) carry no position coordinate; english to latin is a "
            "target-indexed recovery and routes to the primitive generator"
        )
        next_action_class = "operator_derivation"
    elif residue:
        closure = "ACCEPTED_WITH_RESIDUE"
        finding = "all tokens typed; quotient debt and null faces carried"
        next_action_class = ""
    else:
        closure = "ACCEPTED"
        finding = "all tokens typed on both coordinates"
        next_action_class = ""

    return {
        "primitive": "vertere_latin_triad_translator",
        "symbol": "Vertere",
        "equation": "T(w) = ( rho(w), tau(w) )",
        "direction": direction,
        "direction_read": (
            "quotient over tau; total and lossy" if direction == QUOTIENT
            else "tau has no source; recovery, not lookup"
        ),
        "reads": [read.as_dict() for read in reads],
        "unrecovered_positions": unrecovered,
        "finding": finding,
        "next_action_class": next_action_class,
        "closure": closure,
        "carried_residue": residue,
    }


def main() -> None:
    demo = [
        {"token": "cogit", "relation": "valere", "tau": 1},
        {"token": "rem", "relation": "valere", "tau": -1},
        {"token": "est", "relation": "esse", "tau": 0},
        {"token": "est", "relation": "esse", "tau": -1},
    ]
    print(json.dumps(translate_clause(demo, "latin"), indent=2, ensure_ascii=False))
    print()
    english = [{"token": "forced", "relation": "valere"}, {"token": "is", "relation": "esse"}]
    print(json.dumps(translate_clause(english, "english"), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

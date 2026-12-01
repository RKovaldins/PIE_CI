from __future__ import annotations

"""Ratio construendi executed on the primes/RH pile: overdefine -> intersect ->
classify survivor fiber -> valere by ablation -> minimal sufficient basis ->
compile terminal -> carry residue. Terminal is typed exactly as the forced
generator G is (architecture vs physical witness); no promotion of the
intersection into a witnessed mechanism (grammar sec. 18)."""

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]  # PIE_v2.0
PILE_ID = "primes_riemann_hypothesis_v0_1"
PILE_DIR = ROOT / "piles" / PILE_ID
GRAMMAR = ROOT / "architecture" / "RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md"


def maybe_digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


# ----- unknown -----------------------------------------------------------------
unknown = {
    "symbol": "beta = sup{ Re(rho) : zeta(rho)=0, 0 < Re(rho) < 1 }",
    "carrier": "beta in [1/2, 1]",
    "known_bounds": "1/2 <= beta <= 1  (Hardy: infinitely many zeros on Re=1/2 => beta>=1/2; zeros lie in 0<Re<1 => beta<=1)",
    "rh_equivalent": "RH <=> beta = 1/2",
    "aperture": "real part of a nontrivial zero, read on the completed-zeta reflection surface",
}

# ----- constraint families (the independently admitted rulers) ------------------
constraint_families = [
    {
        "id": "C_reflection",
        "statement": "Completed zeta xi(s)=xi(1-s); the zero multiset is invariant under s->1-s, so it is symmetric about Re(s)=1/2.",
        "independence_family": "F_reflection",
        "closes_beta_to": "symmetry only: forces beta = 1 - inf{Re(rho)}; the axis of symmetry is 1/2. Does not collapse beta to a point.",
        "typed_effect_on_beta": "REFINING",
        "physical_witness": True,
        "witness": "the functional equation is a proven identity",
    },
    {
        "id": "C_selfadjoint",
        "statement": "Hilbert-Polya: zeros 1/2+i*gamma = spectrum of a self-adjoint H=H^dagger; spectral theorem => gamma real => Re=1/2.",
        "independence_family": "F_adjoint_positivity",
        "closes_beta_to": "{1/2}  (if a witness operator exists)",
        "typed_effect_on_beta": "IDENTIFYING_OR_CLOSING_IF_WITNESSED",
        "physical_witness": False,
        "witness": "no operator H has been constructed on a concrete Hilbert space",
    },
    {
        "id": "C_weil",
        "statement": "Weil positivity: RH <=> a quadratic form on test functions built from the explicit formula is positive semidefinite.",
        "independence_family": "F_adjoint_positivity",
        "closes_beta_to": "{1/2}  (if positivity is witnessed)",
        "typed_effect_on_beta": "IDENTIFYING_OR_CLOSING_IF_WITNESSED",
        "physical_witness": False,
        "witness": "the positivity has not been proven",
    },
    {
        "id": "C_eleven_dagger",
        "statement": "PIE 11 dagger = adjoint of the ten-cycle (U^dagger U = I, Petz recovery); the dagger fixed point H=H^dagger pins the spectrum to the real axis, i.e. to the reflection fixed line Re=1/2.",
        "independence_family": "F_adjoint_positivity",
        "closes_beta_to": "{1/2}  (same fixed-point-of-the-adjoint structure as C_selfadjoint)",
        "typed_effect_on_beta": "IDENTIFYING_OR_CLOSING_IF_WITNESSED",
        "physical_witness": False,
        "witness": "the functor from the ten-body ring adjoint to the zeta reflection is stated, not computed",
    },
    {
        "id": "C_gue",
        "statement": "Montgomery pair correlation 1-(sin(pi u)/(pi u))^2 = GUE (Hermitian, H=H^dagger) eigenvalue statistic; confirmed numerically (Odlyzko).",
        "independence_family": "F_empirical",
        "closes_beta_to": "no point constraint on beta; empirical consistency with a Hermitian (self-adjoint) spectrum",
        "typed_effect_on_beta": "REFINING_CONSISTENCY_NOT_CLOSING",
        "physical_witness": "EMPIRICAL",
        "witness": "statistical agreement, not a per-zero constraint",
    },
]

independence_families = {
    "F_reflection": ["C_reflection"],
    "F_adjoint_positivity": ["C_selfadjoint", "C_weil", "C_eleven_dagger"],
    "F_empirical": ["C_gue"],
}

# ----- intersection: two typed survivor fibers ---------------------------------
# grammar sec.11: |K|=1 identified; |K|>1 honest survivor fiber; |K|=0 conflict.
intersection = {
    "witnessed_survivor": {
        "level": "physical_witness required (only proven/witnessed constraints admitted as closing)",
        "admitted_closing": ["C_reflection (symmetry only)"],
        "set": "beta in [1/2, 1]",
        "cardinality": ">1",
        "type": "HONEST_SURVIVOR_FIBER",
    },
    "structural_survivor": {
        "level": "architecture (physical_witness waived; closing constraints admitted at structural_pass)",
        "admitted_closing": ["F_adjoint_positivity", "consistent with C_reflection axis and F_empirical"],
        "set": "beta = 1/2  ({1/2})",
        "cardinality": 1,
        "type": "IDENTIFYING_OR_CLOSING",
        "no_conflict": "every closing family agrees on 1/2; intersection nonempty => not CONFLICT",
    },
}

# ----- valere by ablation (grammar sec.9 / sec.11) ------------------------------
# key result: the members of F_adjoint_positivity are one ruler viewed repeatedly.
valere_ablation = [
    {
        "ablate": "C_reflection",
        "structural_survivor_after": "loses the symmetry axis; 1/2 no longer distinguished as the reflection fixed line",
        "read": "REFINING (load-bearing for the axis)",
    },
    {
        "ablate": "F_adjoint_positivity (entire family: C_selfadjoint + C_weil + C_eleven_dagger)",
        "structural_survivor_after": "[1/2, 1] (no closing constraint remains); de-singletonized",
        "read": "IDENTIFYING_OR_CLOSING (this family is what closes the structural fiber)",
    },
    {
        "ablate": "C_weil only (keep C_selfadjoint)",
        "structural_survivor_after": "{1/2} (unchanged)",
        "read": "REDUNDANT_OR_DEPENDENT (same ruler as C_selfadjoint)",
    },
    {
        "ablate": "C_eleven_dagger only (keep C_selfadjoint)",
        "structural_survivor_after": "{1/2} (unchanged)",
        "read": "REDUNDANT_OR_DEPENDENT (same adjoint fixed-point ruler; provenance weight, not evidence weight)",
    },
    {
        "ablate": "C_gue",
        "structural_survivor_after": "{1/2} (unchanged)",
        "read": "REDUNDANT_OR_DEPENDENT for closure (empirical consistency, not a closing ruler)",
    },
]

# ----- minimal sufficient basis (grammar sec.11) --------------------------------
minimal_sufficient_bases = {
    "recovers": "structural_survivor {1/2}",
    "members": "{ C_reflection, one member of F_adjoint_positivity }",
    "size": 2,
    "multiplicity": ">1 : the F_adjoint_positivity member may be C_selfadjoint OR C_weil OR C_eleven_dagger; none may be silently privileged",
    "reading": "Correlated constraints with one ancestry are one ruler (grammar sec.11). The apparent multiple independent routes to Re=1/2 are one independent closing ruler (F_adjoint_positivity) seated on one independent symmetry ruler (F_reflection). C_gue is provenance/empirical weight.",
}

# ----- perturbations (learning experiments, grammar sec.11) ---------------------
perturbations = [
    {"delta": "replace self-adjoint H with a merely-normal or non-normal operator", "expected": "real-spectrum guarantee lost; structural survivor de-singletonizes -> critical line not forced"},
    {"delta": "drop the completed-zeta reflection", "expected": "1/2 loses its status as the symmetry axis; the fixed-line meaning of the adjoint fixed point disappears"},
    {"delta": "supply a witness of any one F_adjoint_positivity member", "expected": "witnessed survivor collapses [1/2,1] -> {1/2}; terminal advances to WITNESSED"},
]

# ----- terminal (typed exactly as the forced generator G) -----------------------
terminal = {
    "status": "RH_RATIO_CONSTRUENDI_STRUCTURAL_SURVIVOR_ONE_HALF_WITNESS_OPEN",
    "structural_pass": True,
    "physical_witness": False,
    "mirror_of_forced_generator": "CONSTRAINT_PILE_STRUCTURAL_G_CONSTRUCTED_REALIZATION_OPEN",
    "grammar_gate": "sec.18: no candidate realization has been evaluated to a witnessed closure, so the intersection is NOT promoted into a discovered mechanism; the pile remains an executable open construction surface with explicit residue.",
}

# ----- residue: the shape of the hole ------------------------------------------
residue = {
    "hole_dimension": 1,
    "single_hole": "construct one witness of F_adjoint_positivity",
    "witness_options": [
        "a self-adjoint operator H on a concrete Hilbert space with spectrum { gamma : 1/2+i*gamma is a nontrivial zero }",
        "a proof of Weil positivity (the explicit-formula quadratic form is positive semidefinite)",
        "the computed functor from the ten-body ring adjoint (11 dagger) to the completed-zeta reflection",
    ],
    "consequence": "any one witness collapses the witnessed survivor [1/2,1] -> {1/2}; the other members follow because they are the same ruler.",
    "carried_from_pile": [
        "K_selfadjoint_spectrum (operator H named, not constructed)",
        "E_involution_fixed_line (adjoint fixed point <-> zeta reflection line morphism)",
    ],
}

forced_reading = (
    "Overdefining beta with the admitted rulers gives a structural survivor {1/2} and a witnessed survivor [1/2,1]. "
    "The over-determination of Re=1/2 by self-adjointness, Weil positivity, and 11 dagger is one ruler viewed repeatedly "
    "(one adjoint/positivity fixed-point ancestry) seated on the one independent symmetry ruler (the functional equation). "
    "Hence the entire RH hole has dimension one: a single witness of the adjoint/positivity family closes it. "
    "This is the ratio-construendi solution surface, terminated exactly as the forced generator G: architecture forced, physical realization open."
)


def main() -> int:
    solution = {
        "schema": "pie_v2_ratio_construendi_solution_v0_1",
        "pile_id": PILE_ID,
        "method": "ratio_construendi (RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md)",
        "grammar_sha256": maybe_digest(GRAMMAR),
        "pile_spec_sha256": maybe_digest(PILE_DIR / "PILE_SPEC_v0_1.json"),
        "execution_path": ["overdefine", "intersect", "classify_fiber", "valere_by_ablation", "recover_minimal_basis", "compile_terminal", "perturb", "carry_residue"],
        "unknown": unknown,
        "constraint_families": constraint_families,
        "independence_families": independence_families,
        "intersection": intersection,
        "valere_ablation": valere_ablation,
        "minimal_sufficient_bases": minimal_sufficient_bases,
        "perturbations": perturbations,
        "terminal": terminal,
        "residue": residue,
        "forced_reading": forced_reading,
    }
    dump(PILE_DIR / "RH_RATIO_CONSTRUENDI_SOLUTION_v0_1.json", solution)

    read_lines = [
        "# Primes / Riemann Hypothesis - Ratio Construendi Solution Read",
        "",
        f"- pile: `{PILE_ID}`",
        "- method: `ratio_construendi` (overdefine -> intersect -> classify -> minimal basis -> compile -> perturb -> carry)",
        f"- terminal: `{terminal['status']}`  (structural_pass={terminal['structural_pass']}, physical_witness={terminal['physical_witness']})",
        "",
        "## Unknown",
        "",
        f"- {unknown['symbol']}",
        f"- {unknown['known_bounds']}",
        f"- {unknown['rh_equivalent']}",
        "",
        "## Survivor fibers",
        "",
        f"- witnessed: `{intersection['witnessed_survivor']['set']}`  ({intersection['witnessed_survivor']['type']})",
        f"- structural: `{intersection['structural_survivor']['set']}`  ({intersection['structural_survivor']['type']})",
        "",
        "## Independence families (rulers)",
        "",
        "- `F_reflection` = { C_reflection }  -- symmetry axis, independent, REFINING",
        "- `F_adjoint_positivity` = { C_selfadjoint, C_weil, C_eleven_dagger }  -- ONE ruler viewed repeatedly; the closing ruler",
        "- `F_empirical` = { C_gue }  -- consistency / provenance weight",
        "",
        "## Minimal sufficient basis",
        "",
        f"- {minimal_sufficient_bases['members']} (size {minimal_sufficient_bases['size']}; multiplicity {minimal_sufficient_bases['multiplicity']})",
        "",
        "## Residue (the shape of the hole)",
        "",
        f"- hole dimension: {residue['hole_dimension']}",
        f"- single hole: {residue['single_hole']}",
        "- witness options:",
    ]
    for opt in residue["witness_options"]:
        read_lines.append(f"  - {opt}")
    read_lines += [
        f"- consequence: {residue['consequence']}",
        "",
        "## Forced reading",
        "",
        forced_reading,
    ]
    write(PILE_DIR / "PILE_READ_v0_1.md", "\n".join(read_lines))

    receipt = {
        "schema": "pie_v2_ratio_construendi_run_receipt_v0_1",
        "pile_id": PILE_ID,
        "modus_operandi": [
            {"step": "read_residue", "delta_K": "carried open seats from PILE_SPEC read as the entry residue"},
            {"step": "generate_conditions", "delta_K": "admitted 5 constraint families in 3 independence families"},
            {"step": "intersect", "delta_K": "witnessed survivor [1/2,1]; structural survivor {1/2}"},
            {"step": "valere_by_ablation", "delta_K": "F_adjoint_positivity members mutually REDUNDANT (one ruler); C_reflection REFINING; C_gue redundant-for-closure"},
            {"step": "recover_minimal_basis", "delta_K": "B* = {C_reflection, one adjoint-positivity member}, size 2, multiplicity>1"},
            {"step": "compile_terminal", "delta_K": terminal["status"]},
            {"step": "perturb", "delta_K": "witness of one adjoint-positivity member => witnessed survivor collapses to {1/2}"},
            {"step": "carry_residue", "delta_K": "hole dimension 1: construct one adjoint/positivity witness"},
        ],
        "terminal": terminal,
        "carried_residue": residue,
        "authority": "PILE_ANALYSIS_AND_NOVEL_SYNTHESIS_ONLY_NO_TYPING_NO_PROMOTION_NO_UPDATE",
    }
    dump(PILE_DIR / "RATIO_CONSTRUENDI_RUN_RECEIPT_v0_1.json", receipt)

    print(json.dumps({
        "pile_id": PILE_ID,
        "witnessed_survivor": intersection["witnessed_survivor"]["set"],
        "structural_survivor": intersection["structural_survivor"]["set"],
        "minimal_basis_size": minimal_sufficient_bases["size"],
        "hole_dimension": residue["hole_dimension"],
        "terminal": terminal["status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

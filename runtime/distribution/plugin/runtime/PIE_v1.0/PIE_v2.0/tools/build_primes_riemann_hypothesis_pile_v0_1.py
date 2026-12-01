from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]  # PIE_v2.0
REPO = ROOT.parent                           # PIE_v1.0
PILE_ID = "primes_riemann_hypothesis_v0_1"
PILE_DIR = ROOT / "piles" / PILE_ID
INTAKE = PILE_DIR / "provenance" / "intake"
TRANSLATED = PILE_DIR / "provenance" / "translated"
ELEVEN_DAGGER_SOURCE = REPO / "runs" / "metric_lineage_compilation_v0_1" / "METRIC_LINEAGE_AND_CONJUGATE_AXES_v0_1.md"

EXECUTION_ORDER = [
    "intake",
    "admit",
    "attach",
    "intersect",
    "classify_fiber",
    "recover_minimal_basis",
    "compile",
    "execute",
    "bind",
    "perturb",
    "carry",
]


def maybe_digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def resident(
    resident_id: str,
    label: str,
    pressure: str,
    relation: str,
    scope: str,
    independence_family: str,
    source_ids: list[str],
    aptitudo: list[str],
    valentia: list[str],
    obligations: list[str],
    claim_class: str,
) -> dict[str, Any]:
    return {
        "id": resident_id,
        "label": label,
        "pressure": pressure,
        "relation": relation,
        "scope": scope,
        "independence_family": independence_family,
        "source_ids": source_ids,
        "aptitudo": aptitudo,
        "valentia": valentia,
        "obligations": obligations,
        "claim_class": claim_class,
        "admission": "ADMITTED_AS_CONSTRUCTION_PRESSURE",
    }


def constituent(
    constituent_id: str,
    label: str,
    reference: str,
    source_contribution: str,
    pie_inference: str,
    user_cross_connection: str,
    attribution_boundary: str,
    maps_to_residents: list[str],
    maps_to_hyperedges: list[str],
    provenance_class: str,
) -> dict[str, Any]:
    return {
        "id": constituent_id,
        "label": label,
        "reference": reference,
        "source_contribution": source_contribution,
        "pie_inference": pie_inference,
        "user_cross_connection": user_cross_connection,
        "attribution_boundary": attribution_boundary,
        "maps_to_residents": maps_to_residents,
        "maps_to_hyperedges": maps_to_hyperedges,
        "provenance_class": provenance_class,
        "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY",
    }


def main() -> int:
    intake_files = {
        "rh_zeta": INTAKE / "RH_ZETA_FUNCTIONAL_EQUATION_v0_1.md",
        "hilbert_polya": INTAKE / "HILBERT_POLYA_SELFADJOINT_v0_1.md",
        "montgomery_gue": INTAKE / "MONTGOMERY_PAIR_CORRELATION_GUE_v0_1.md",
        "explicit_formula": INTAKE / "EXPLICIT_FORMULA_PRIMES_ZEROS_v0_1.md",
    }
    translation_manifest = TRANSLATED / "TRANSLATION_MANIFEST_v0_1.json"

    constituents = [
        constituent(
            "c_zeta_functional_equation",
            "Zeta, Euler product, functional equation, RH statement",
            "https://en.wikipedia.org/wiki/Riemann_hypothesis",
            "Supplies zeta(s)=prod_p 1/(1-p^-s); the completed xi(s) with involution xi(s)=xi(1-s); the critical line Re(s)=1/2; the RH statement; consequences for pi(x)-Li(x).",
            "The reflection s<->1-s is an involution whose fixed set is the line Re(s)=1/2 -- an involution/fixed-point object usable as a PIE surface.",
            "The dagger in PIE is the adjoint (an involution); the completed-zeta reflection is the number-theory involution to seat opposite it.",
            "The page states standard analytic number theory. It supplies objects and formulas, not a PIE construction.",
            ["K_zeta_euler", "K_functional_involution", "K_claim_scope"],
            ["E_involution_fixed_line", "E_primes_as_spectrum"],
            "EXTERNAL_REFERENCE_TRANSLATED",
        ),
        constituent(
            "c_hilbert_polya",
            "Hilbert-Polya self-adjoint spectral conjecture",
            "https://en.wikipedia.org/wiki/Hilbert%E2%80%93P%C3%B3lya_conjecture",
            "Supplies the conjecture that zeros 1/2+i*gamma are eigenvalues of a self-adjoint H=H^dagger, so gamma real (spectral theorem); Berry-Keating H~(1/2)(xp+px)=-i(x d/dx + 1/2).",
            "Self-adjointness H=H^dagger is the fixed point of the adjoint involution; that fixed-point condition is the same shape as 11† (adjoint of the ten-cycle).",
            "11† = adjoint of the ten-cycle (U†U=I, Petz recovery) is the PIE-internal name of exactly the self-adjoint/recovery object Hilbert-Polya requires.",
            "The conjecture is unseated in mainstream mathematics; the page supplies the operator-shaped statement, not a constructed operator.",
            ["K_selfadjoint_spectrum", "K_adjoint_eleven_dagger"],
            ["E_involution_fixed_line", "E_hermitian_evidence"],
            "EXTERNAL_REFERENCE_TRANSLATED",
        ),
        constituent(
            "c_montgomery_gue",
            "Montgomery pair correlation and GUE statistics",
            "https://en.wikipedia.org/wiki/Montgomery%27s_pair_correlation_conjecture",
            "Supplies the pair correlation 1-(sin(pi u)/(pi u))^2, its identity with GUE (Hermitian, H=H^dagger) eigenvalue statistics, and Odlyzko's numerical confirmation near height 10^20.",
            "GUE is the ensemble of Hermitian (dagger) matrices; the empirical match is a face pointing at a self-adjoint origin of the zeros.",
            "The Hermitian ensemble ties the empirical spacing face to the same adjoint (11†) object as the Hilbert-Polya seat.",
            "The match is empirical/statistical; it is a face, not a mechanism.",
            ["K_pair_correlation_gue", "K_selfadjoint_spectrum"],
            ["E_hermitian_evidence"],
            "EXTERNAL_REFERENCE_TRANSLATED",
        ),
        constituent(
            "c_explicit_formula",
            "Explicit formula: primes <-> zeros duality",
            "https://en.wikipedia.org/wiki/Explicit_formulae_for_L-functions",
            "Supplies psi_0(x)=x - sum_rho x^rho/rho - log(2 pi) - (1/2) log(1 - x^-2) and Weil's pairing; the zeros are the frequencies dual to the primes.",
            "The explicit formula is the map that makes the primes the dual data of the zero-spectrum; it is the carrier between K_zeta_euler and K_selfadjoint_spectrum.",
            "Primes-as-spectrum is the surface on which a self-adjoint (11†) operator would act; the explicit formula seats that duality.",
            "Standard duality; supplies the pairing, not a PIE carrier realizing it.",
            ["K_explicit_duality", "K_zeta_euler"],
            ["E_primes_as_spectrum"],
            "EXTERNAL_REFERENCE_TRANSLATED",
        ),
        constituent(
            "c_eleven_dagger_notation",
            "11† = adjoint of the ten-cycle (PIE internal notation)",
            str(ELEVEN_DAGGER_SOURCE.resolve()),
            "Supplies the seated PIE reading (PART 4): dagger enters PIE only as the adjoint (U†U=I, Petz recovery); 11† is not a step but the adjoint of the ten-cycle, EpochClose_11 then Instantiate_1, closing the ring to seat 1; seat 11 is off the alternation (syncopated).",
            "This names, inside PIE, the adjoint/recovery/return object that the primes/RH sources describe as self-adjointness and the functional-equation involution.",
            "This is the user's own 11† notation; it is the PIE-side end of the bridge the external sources supply the other end of.",
            "PIE-internal notation. It is the seat being offered to the external objects, not an external theorem.",
            ["K_adjoint_eleven_dagger", "K_ten_cycle_return"],
            ["E_involution_fixed_line", "E_ten_cycle_return"],
            "INTERNAL_PIE_NOTATION",
        ),
    ]

    residents = [
        resident(
            "K_zeta_euler",
            "Primes <-> zeta via the Euler product",
            "Hold zeta(s)=prod_p 1/(1-p^-s) as the source object binding the primes to the analytic function whose zeros are in question.",
            "PRIMES_ENCODED_AS_EULER_PRODUCT",
            "Dirichlet series / Euler product over primes",
            "arithmetic_source",
            ["c_zeta_functional_equation", "c_explicit_formula"],
            ["prime_set", "euler_product", "analytic_continuation"],
            ["carry_prime_source", "keep_unique_factorization_face"],
            ["retain_prime_zeta_binding"],
            "EXTERNAL_ARITHMETIC_OBJECT",
        ),
        resident(
            "K_functional_involution",
            "Completed-zeta reflection and its fixed line",
            "Hold xi(s)=xi(1-s); the reflection s<->1-s is an involution whose fixed set is Re(s)=1/2.",
            "INVOLUTION_WITH_FIXED_LINE_ONE_HALF",
            "completed zeta xi and the reflection s <-> 1-s",
            "reflection_symmetry",
            ["c_zeta_functional_equation"],
            ["completed_zeta", "reflection", "fixed_line_re_one_half"],
            ["seat_the_reflection", "expose_fixed_line"],
            ["fixed_set_is_critical_line"],
            "EXTERNAL_SYMMETRY_OBJECT",
        ),
        resident(
            "K_selfadjoint_spectrum",
            "Self-adjoint operator whose spectrum is the zeros",
            "Hold the Hilbert-Polya pressure: zeros 1/2+i*gamma = spec(H) with H=H^dagger, so gamma real by the spectral theorem.",
            "SELF_ADJOINT_REAL_SPECTRUM",
            "Hermitian operator H = H^dagger (named, not constructed)",
            "spectral_seat",
            ["c_hilbert_polya", "c_montgomery_gue", "c_explicit_formula"],
            ["operator_H", "real_spectrum", "eigenvalue_gamma"],
            ["seat_spectral_pressure", "keep_H_equals_H_dagger", "leave_operator_as_open_seat"],
            ["spectrum_real_forces_line"],
            "NAMED_OPERATOR_OPEN_SEAT",
        ),
        resident(
            "K_adjoint_eleven_dagger",
            "11† : adjoint of the ten-cycle",
            "Hold 11† as the adjoint/recovery operator of the ten-body ring (U†U=I, Petz recovery; EpochClose_11 then Instantiate_1).",
            "ADJOINT_OF_THE_TEN_CYCLE",
            "PIE typed operator ring, seat 11 as adjoint/return",
            "pie_adjoint_seat",
            ["c_eleven_dagger_notation", "c_hilbert_polya"],
            ["adjoint_dagger", "round_trip_recovery", "seat_eleven_off_alternation"],
            ["seat_dagger_as_adjoint", "carry_recovery_round_trip"],
            ["dagger_is_the_adjoint_involution"],
            "PIE_INTERNAL_OPERATOR",
        ),
        resident(
            "K_pair_correlation_gue",
            "GUE (Hermitian) spacing statistics of the zeros",
            "Hold the empirical face: normalized zero spacings follow 1-(sin(pi u)/(pi u))^2, the GUE (Hermitian, dagger) statistic.",
            "HERMITIAN_ENSEMBLE_SPACING_FACE",
            "GUE eigenvalue pair correlation",
            "empirical_face",
            ["c_montgomery_gue"],
            ["pair_correlation", "gue_ensemble", "numerical_confirmation"],
            ["seat_empirical_face", "keep_hermitian_tag"],
            ["spacing_matches_hermitian_spectrum"],
            "EMPIRICAL_STATISTICAL_FACE",
        ),
        resident(
            "K_explicit_duality",
            "Primes as the frequencies dual to the zeros",
            "Hold the explicit-formula duality psi_0(x)=x - sum_rho x^rho/rho - ... as the map making the primes the Fourier dual of the zeros.",
            "PRIME_ZERO_FOURIER_DUALITY",
            "Riemann-von Mangoldt / Weil explicit formula",
            "duality_carrier",
            ["c_explicit_formula"],
            ["von_mangoldt", "sum_over_zeros", "fourier_duality"],
            ["seat_the_duality", "carry_zeros_as_frequencies"],
            ["primes_dual_to_zero_spectrum"],
            "EXTERNAL_DUALITY_OBJECT",
        ),
        resident(
            "K_claim_scope",
            "Coordinate separation of the seated classes",
            "Keep external theorems, empirical faces, PIE-internal notation (11†), and open seats in separate coordinates so the surface stays typed.",
            "TYPED_COORDINATE_SEPARATION",
            "scope coordinates of the pile",
            "scope_seat",
            ["c_zeta_functional_equation", "c_hilbert_polya", "c_montgomery_gue", "c_explicit_formula", "c_eleven_dagger_notation"],
            ["external_theorem", "empirical_face", "pie_notation", "open_seat"],
            ["keep_classes_separate"],
            ["coordinates_do_not_collapse"],
            "SCOPE_COORDINATE_SEAT",
        ),
    ]

    hyperedges = [
        {
            "id": "E_involution_fixed_line",
            "members": ["K_adjoint_eleven_dagger", "K_selfadjoint_spectrum", "K_functional_involution"],
            "relation": "ADJOINT_FIXED_POINT_ALIGNED_WITH_ZETA_REFLECTION",
            "joint_obligations": [
                "seat H=H^dagger (adjoint fixed point) opposite xi(s)=xi(1-s) (reflection fixed line Re=1/2)",
                "carry both as one involution-with-fixed-set object",
                "leave the identifying morphism between the two involutions as an open seat",
            ],
        },
        {
            "id": "E_primes_as_spectrum",
            "members": ["K_zeta_euler", "K_explicit_duality", "K_selfadjoint_spectrum"],
            "relation": "PRIMES_ARE_THE_DUAL_DATA_OF_THE_ZERO_SPECTRUM",
            "joint_obligations": [
                "seat the explicit formula as the carrier from primes to zeros",
                "hold the zeros as the spectrum a self-adjoint H would carry",
                "leave the PIE carrier realizing zeros-as-frequencies as an open seat",
            ],
        },
        {
            "id": "E_hermitian_evidence",
            "members": ["K_pair_correlation_gue", "K_selfadjoint_spectrum", "K_adjoint_eleven_dagger"],
            "relation": "GUE_HERMITIAN_FACE_POINTS_AT_THE_ADJOINT_SEAT",
            "joint_obligations": [
                "seat the GUE spacing as an empirical face of a Hermitian (dagger) spectrum",
                "attach that face to the 11† adjoint seat",
                "leave the generating mechanism (why Hermitian) as an open seat",
            ],
        },
        {
            "id": "E_ten_cycle_return",
            "members": ["K_adjoint_eleven_dagger", "K_claim_scope"],
            "relation": "ELEVEN_DAGGER_ROUND_TRIP_RECOVERY_SEAT",
            "joint_obligations": [
                "seat 11† as EpochClose_11 then Instantiate_1 (round-trip to seat 1)",
                "keep it in the PIE-internal coordinate, distinct from the external theorems",
            ],
        },
    ]

    # Construction status per resident: seated by a source, or named as an open seat to build on.
    constraint_results = {
        "K_zeta_euler": {"status": "SEATED_FROM_SOURCE", "seated_by": ["c_zeta_functional_equation", "c_explicit_formula"], "open_seat": False},
        "K_functional_involution": {"status": "SEATED_FROM_SOURCE", "seated_by": ["c_zeta_functional_equation"], "open_seat": False},
        "K_selfadjoint_spectrum": {"status": "NAMED_OPEN_SEAT", "seated_by": ["c_hilbert_polya"], "open_seat": True},
        "K_adjoint_eleven_dagger": {"status": "SEATED_FROM_PIE_NOTATION", "seated_by": ["c_eleven_dagger_notation"], "open_seat": False},
        "K_pair_correlation_gue": {"status": "SEATED_AS_EMPIRICAL_FACE", "seated_by": ["c_montgomery_gue"], "open_seat": False},
        "K_explicit_duality": {"status": "SEATED_FROM_SOURCE", "seated_by": ["c_explicit_formula"], "open_seat": False},
        "K_claim_scope": {"status": "SEATED_AS_SCOPE", "seated_by": ["all"], "open_seat": False},
    }

    candidate = {
        "id": "C_primes_rh_adjoint_surface_v0_1",
        "kind": "CONSTRUCTION_SURFACE",
        "primitive_parent": "K_functional_involution",
        "generator_parent": "adjoint_involution",
        "surface_boundary": "External theorems (zeta, functional equation, Hilbert-Polya, explicit formula), the empirical GUE face, the PIE-internal 11† notation, and the open seats are held in separate coordinates. This is a surface to work on.",
        "required_parts": {
            "objects": {
                "zeta_euler": "zeta(s)=prod_p 1/(1-p^-s)",
                "completed_involution": "xi(s)=xi(1-s), fixed line Re(s)=1/2",
                "self_adjoint": "H=H^dagger with spec(H) = { gamma : 1/2+i*gamma is a nontrivial zero } (named, open seat)",
                "explicit_duality": "psi_0(x)=x - sum_rho x^rho/rho - log(2 pi) - (1/2) log(1 - x^-2)",
                "gue_face": "pair correlation 1 - (sin(pi u)/(pi u))^2",
                "eleven_dagger": "11† = adjoint of the ten-cycle; U†U=I; EpochClose_11 then Instantiate_1",
            },
            "readout_maps": {
                "functional_equation": "reflection s<->1-s fixes Re(s)=1/2",
                "hilbert_polya": "H=H^dagger => real spectrum => zeros on the fixed line",
                "explicit_formula": "primes (von Mangoldt Lambda) = sum over zeros rho",
                "pair_correlation": "zero spacings ~ GUE (Hermitian) statistics",
                "eleven_dagger_bridge": "PIE adjoint 11† seated opposite the analytic adjoint/self-adjointness and the xi reflection",
            },
            "construction_procedure": [
                "intake the five sources (four external + the 11† notation)",
                "admit the zeta/Euler source and the completed-zeta involution",
                "attach the self-adjoint (Hilbert-Polya) seat and the explicit-formula duality",
                "intersect the analytic adjoint/involution with the PIE 11† adjoint of the ten-cycle",
                "classify: the shared object is an involution with a fixed set (real axis / Re=1/2)",
                "recover the minimal basis: { involution, fixed set, real spectrum, prime-zero duality }",
                "compile the surface; bind 11† to the adjoint seat",
                "perturb by ablation of each resident",
                "carry the open seats",
            ],
            "residue": [
                "K_selfadjoint_spectrum: the operator H is named but not constructed -- its state space, domain, and matrix elements are an open seat (the primary hole to work).",
                "E_involution_fixed_line: the morphism identifying the adjoint fixed point (H=H^dagger) with the zeta reflection fixed line (Re=1/2) is not yet written.",
                "E_primes_as_spectrum: a PIE carrier realizing zeros-as-frequencies (explicit formula as a seated operator) is an open seat.",
                "E_hermitian_evidence: the generating mechanism behind the GUE (Hermitian) spacing face is an open seat.",
                "K_adjoint_eleven_dagger: the functor from the ten-body ring's adjoint to the zeta reflection is stated as a bridge, not computed.",
            ],
        },
        "constraint_results": constraint_results,
        "component_ablations": [
            {
                "remove": "K_adjoint_eleven_dagger",
                "breaks": ["E_involution_fixed_line", "E_hermitian_evidence", "E_ten_cycle_return"],
                "preserves": ["K_zeta_euler", "K_functional_involution", "K_selfadjoint_spectrum", "K_explicit_duality"],
                "expected": "PIE_SPINE_DETACHED_EXTERNAL_OBJECTS_REMAIN",
            },
            {
                "remove": "K_functional_involution",
                "breaks": ["E_involution_fixed_line"],
                "expected": "FIXED_LINE_SEAT_LOST",
            },
            {
                "remove": "K_selfadjoint_spectrum",
                "breaks": ["E_involution_fixed_line", "E_primes_as_spectrum", "E_hermitian_evidence"],
                "expected": "SPECTRAL_PRESSURE_LOST",
            },
            {
                "remove": "K_explicit_duality",
                "breaks": ["E_primes_as_spectrum"],
                "expected": "PRIME_ZERO_DUALITY_UNSEATED",
            },
        ],
    }

    spec = {
        "schema": "pie_v2_constraint_pile_spec_v0_1",
        "pile_id": PILE_ID,
        "label": "Primes and the Riemann Hypothesis Construction Pile",
        "historical_parent_epoch": "cross-epoch (EPOCH 10 token-lattice translation; metric-lineage 11†)",
        "historical_parent_work": "universal_translation_v0_1_plus_metric_lineage_conjugate_axes",
        "parent_sources": [
            "eleven_dagger_metric_lineage_part_4",
        ],
        "imported_descendants": [
            "riemann_hypothesis_wikipedia_2026_09_29",
            "hilbert_polya_conjecture_wikipedia_2026_09_29",
            "montgomery_pair_correlation_wikipedia_2026_09_29",
            "explicit_formulae_for_l_functions_wikipedia_2026_09_29",
        ],
        "unknown": "On what PIE surface do the primes and the nontrivial zeros of zeta sit, once the analytic adjoint / self-adjointness and the completed-zeta involution are seated opposite the PIE 11† adjoint of the ten-cycle?",
        "candidate_question": "Can the adjoint/involution structure common to (a) H=H^dagger with real spectrum, (b) xi(s)=xi(1-s) with fixed line Re(s)=1/2, and (c) 11† = adjoint of the ten-cycle, be seated as one surface, exposing which seats are filled and which remain open?",
        "construction_triad": {
            "actor": "the PIE 11† adjoint (adjoint of the ten-cycle) meeting the analytic adjoint/involution structure of zeta",
            "actionable_surface": "zeta/Euler source, completed-zeta reflection, Hilbert-Polya self-adjoint seat, explicit-formula duality, GUE Hermitian face",
            "action": "seat the shared involution-with-fixed-set object, bind 11† to the adjoint seat, ablate each resident, and carry the open seats",
        },
        "intersection": "K = K_zeta_euler cap K_functional_involution cap K_selfadjoint_spectrum cap K_adjoint_eleven_dagger cap K_pair_correlation_gue cap K_explicit_duality cap K_claim_scope",
        "coupled_target": "primes <-> zeta zeros seated on an adjoint/involution surface whose fixed set is the critical line, with 11† as the PIE-side adjoint",
        "constituents": constituents,
        "residents": residents,
        "hyperedges": hyperedges,
        "execution_order": EXECUTION_ORDER,
        "candidates": [candidate],
        "carried_residue": candidate["required_parts"]["residue"],
        "next_pressure": "work the open seats: construct H, write the involution-identifying morphism, seat the explicit-formula carrier. Each is a child inquiry on this surface.",
        "terminal_policy": {
            "current": "PRIMES_RH_ADJOINT_SURFACE_PILE_CONSTRUCTED_WITH_OPEN_SEATS",
            "reason": "the pile is the surface to work on; filled seats and open seats are both first-class outputs",
        },
    }

    manifest_inputs = [
        ("intake_rh_zeta", intake_files["rh_zeta"]),
        ("intake_hilbert_polya", intake_files["hilbert_polya"]),
        ("intake_montgomery_gue", intake_files["montgomery_gue"]),
        ("intake_explicit_formula", intake_files["explicit_formula"]),
        ("translation_manifest", translation_manifest),
        ("eleven_dagger_source", ELEVEN_DAGGER_SOURCE),
    ]
    manifest = {
        "schema": "pie_v2_primes_rh_pile_manifest_v0_1",
        "pile_id": PILE_ID,
        "surface_kind": "PRIMES_AND_RH_ADJOINT_INVOLUTION_SURFACE",
        "provenance_rule": "online data was saved as raw intake and run through pie_translate_packet; the EPOCH 5 theory zoo was not modified",
        "immutable_inputs": [
            {"id": input_id, "path": str(path.resolve()), "sha256": maybe_digest(path)} for input_id, path in manifest_inputs
        ],
        "translation_contract": "PIE.UNIVERSAL_TRANSLATION.v0_1",
        "replay": {
            "builder": "tools/build_primes_riemann_hypothesis_pile_v0_1.py",
            "rule": "rebuilding regenerates the spec/ledger/manifest from the saved intake + translation manifest; raw sources are not re-fetched",
        },
    }

    ledger = {
        "schema": "pie_v2_constraint_pile_constituent_ledger_v0_1",
        "pile_id": PILE_ID,
        "historical_parent_epoch": spec["historical_parent_epoch"],
        "historical_parent_work": spec["historical_parent_work"],
        "joint_question": spec["unknown"],
        "layer_rule": "constituent != resident != hyperedge != candidate",
        "constituents": constituents,
    }

    ledger_lines = [
        "# Primes and the Riemann Hypothesis - Constituent Ledger",
        "",
        f"- pile: `{PILE_ID}`",
        "- status: `RECORDED_AT_INTAKE_NOT_COMPILED_AS_AUTHOR_CLAIMS`",
        "- rule: `constituent != resident != hyperedge != candidate`",
        "",
        "## Joint Question",
        "",
        spec["unknown"],
        "",
        "## Constituents",
        "",
        "| id | source contribution | PIE inference | attribution boundary | residents |",
        "|---|---|---|---|---|",
    ]
    for item in constituents:
        values = [
            item["id"],
            item["source_contribution"],
            item["pie_inference"],
            item["attribution_boundary"],
            ", ".join(item["maps_to_residents"]),
        ]
        ledger_lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values) + " |")

    dump(PILE_DIR / "PILE_SPEC_v0_1.json", spec)
    dump(PILE_DIR / "CONSTITUENT_LEDGER_v0_1.json", ledger)
    write(PILE_DIR / "CONSTITUENT_LEDGER_v0_1.md", "\n".join(ledger_lines))
    dump(PILE_DIR / "PILE_MANIFEST_v0_1.json", manifest)
    print(json.dumps({
        "pile_id": PILE_ID,
        "residents": len(residents),
        "hyperedges": len(hyperedges),
        "constituents": len(constituents),
        "open_seats": [rid for rid, r in constraint_results.items() if r["open_seat"]],
        "missing_inputs": [i["id"] for i in manifest["immutable_inputs"] if i["sha256"] is None],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

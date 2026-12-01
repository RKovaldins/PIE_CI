# Fin Pile: The Invariants and Their Provenance

## Status

**EXPLANATORY_PROVENANCE_NOTE — companion to `RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md`**

This note explains the invariants that seat into the Fin pile — the constraint
pile Fin ferments lawful worlds under — and states, for each, both its **outside
source** (established literature / fact) and its **PIE system source** (the file
and native operator form it is a translation of). It is not a derivation; the
derivations live in the cited files. It reconciles three earlier partial views
into one and supersedes their errors where noted.

> *Res non fingitur; concursu condicionum cogitur.*
> The object is not invented; it is forced by the convergence of constraints.

Two corrections are folded in and marked **[SUPERSEDES]** where they overturn an
earlier reading:
- ζ = √2 is **forced**, not a free anchor (the eleven-seats `rho_3` is closed).
- `I_caus`, `I_ent`, and the rest of the ten are **translations of native PIE
  invariants**, not asserted physics.

---

## 1. What goes into the pile

The Fin pile is a Ratio Construendi constraint hypergraph. Three node kinds:

```
constituents (outside sources)  ->  residents (K_* invariants)  ->  hyperedges (joint obligations)
```

- **Constituents** are the imported sources — Noether (1918), Landauer (1961), a
  film, a poem, a manuscript. Each carries an `attribution_boundary`.
- **Residents** are the invariants the constituents force — `K_conservation`,
  `K_definite_readout`, … These are what the pile actually holds.
- **Hyperedges** are the construction machinery: joint obligations binding
  several residents (`E_adaptive_factory`, `E_source_conservation`, …).

Source of record: `PIE_v2.0/piles/epoch_5_theory_zoo_generative_structure_v0_1/PILE_SPEC_v0_1.json`
(22 constituents, 16 residents, 15 hyperedges).

The invariants seat in **three layers**: imported reality invariants (Layer I),
theorem-forced structural invariants (Layer II), and the forced numeric layer
(Layer III). Layers II and III are PIE-internal; Layer I is imported but, as
§2 shows, is imported as a **translation** of native runtime invariants.

---

## 2. Layer I — Imported reality invariants (as translations)

The ten `I_*` in `core/reality_invariant_intake_v0_1.py` are **not** a bag of
asserted physics. Each is a physics-facing **translation** of a native PIE
runtime invariant — the native forms are declared in the world packs
(`CABBAGE UNIVERSE/**/invariant_pack.json`) and enacted in
`operators/pie_main_operator_v1_2.py`. `reality_invariant_intake` is the
translation layer. **[SUPERSEDES** the earlier "asserted physics / softest
entries" reading.**]**

| `I_*` | equation | native PIE form (system source) | outside reference |
|---|---|---|---|
| `I_cov`  | frame-change invariance | `orientation` / periodic parity of the ring | general covariance (Einstein) |
| `I_act`  | `δS = 0` | **route of least resistance** = `argmin E_face` (`Canon_select`) | Hamilton's stationary action |
| `I_stab` | `δ²S` classes modes | second-order **Hessian collision** (Lane A/B) | second variation — Jacobi/Morse |
| `I_cons` | `∂_μ J^μ = 0` | `conserved_quantities` (pack field) | Noether, *Invariant Variation Problems* (1918) |
| `I_caus` | `\|v\| ≤ c` | **`causal_radius`** (= 1, one cell/tick) | special-relativistic causality (light cone) |
| `I_prob` | `U†U = I, Σp = 1` | readout normalization / probability accounting | unitarity; Heisenberg complementarity |
| `I_ent`  | `Ṡ_tot ≥ 0` | **residue must be carried**: `ρ≠0 ⇒ carry, never refuse` + no free erase | second law (Clausius) |
| `I_diss` | `Ḟ ≤ 0` | dissipative descent lane | free-energy descent / Lyapunov |
| `I_erase`| `E ≥ k_BT ln2` | **failure** = `FailureReintegrate` (deletion costs residue) | Landauer (1961) |
| `I_obs`  | `H_int = 0 ⇒ no readout` | observation requires coupling | quantum measurement; Schrödinger cat (1935) |

The native invariants named in the working vocabulary map straight in:

| native name | native form | translates to |
|---|---|---|
| parity | 11-odd carrier + `orientation ±1` | `I_cov` / the lane pair |
| arity | `Two_split = 2` | `ζ = √(arity) = √2` (Layer III) |
| residue | `ρ` carried everywhere | `I_ent` + `I_erase` |
| failure | `FailureReintegrate` / audit-fail pullback | `I_erase` |
| route of least resistance | `argmin E_face` | `I_act` (`δS=0`) |
| entropy must increase | `ρ` accumulates, never refused | `I_ent` (`Ṡ≥0`) |

**Declared minimal intake** (`reality_invariant_intake`): `I_reality_min =
{δS=0, δ²S, ∂_μJ^μ=0, Ṡ_tot≥0, H_int≠0 for readout}` — the five that generate
the reality-facing pressure; the other five complete the pack.

### 2.1 Extended residents (imported reality beyond physics)

The pile extends the physics core with residents that have no `I_*` twin. These
are the non-physics reality Fin also imports. Each is cited in the pile.

| resident | pressure | outside source |
|---|---|---|
| `K_computational_accounting` | computational irreducibility | Wolfram |
| `K_adaptive_construction` | requisite variety | Ashby, *Design for a Brain* (1952) |
| `K_constants` | constants / unification diagnostic | Eddington, *Fundamental Theory* |
| `K_source` | reservoir / steady-state | Einstein, 1931 manuscript |
| `K_cosmology` | large-scale constraint | ΛCDM — Planck 2018 |
| `K_particles` | particle-zoo constraint | Standard Model |
| `K_axiomatic_realization` | axiomatic realization | Hilbert, *Mathematical Problems* (1900) |
| `K_formal_open_boundary` | incompleteness / open boundary | Gödel (1931) |
| `K_observer_inclusion` | observers in a closed universe | Harlow–Usatyuk–Zhao (2025); Hilbert |
| `K_background_independence` | geometric stage | Rovelli (Loop Quantum Gravity) |
| `K_definite_readout` | definite readout | Schrödinger, cat (1935) → `I_obs` |
| `K_consequence_transport` | consequence carries | Blake, *Auguries of Innocence* |
| `K_generator_recovery` | recover the generator | The Wachowskis, *The Matrix* (1999) |
| `K_LRD` | dense-gas cocoon / correction-angle | Kokorev et al. (2025) + author's own LRD manuscript |

---

## 3. Layer II — Forced structural invariants (PIE theorems)

Nothing here is imported. It is forced by the seated operator ring, the QEC
eleven-seat derivation, and the Petz recoverability import.

| forced invariant | statement | forced by |
|---|---|---|
| Sufficient recovery | descendants must preserve enough to reconstruct | Theorem 1 |
| Fixed-point uniqueness | one operative universe-class under stronger conditions | Theorem 2 |
| Tail-end spectral signature | late convergence is stiff-soft (Lyapunov covariance) | Theorem 3 |
| Operative closure with residue | close one object, carry `ρ≠0` typed | Theorem 9 / seat 11 |
| Second-order recovery of the law | recover the generator, not the branch (`Fer = κ⁻¹`) | Theorem 10 / seat 7 |
| Eleven-seat ring | each seat forced by the prior seat's debt | *Forcing of the Eleven Seats* |
| Derive the tool, not the instance | under a recurring demand, build the operator | Axiom 1 |

---

## 4. Layer III — The forced numeric layer (zero free parameters)

The entire numeric pack collapses to a **single root: "11 is odd."** Everything
descends from it. **[SUPERSEDES** the earlier "ζ is the lone free parameter"
reading; `rho_3` of the eleven-seats note is closed.**]**

| quantity | value | forcing |
|---|---|---|
| carrier | `N = 11` (`H₁₂₁ = ℂ¹¹ ⊗ ℂ¹¹`) | root: 11 is odd |
| minimal basis | `3 / 7 / 11` | triad-split / `Fer=κ⁻¹` / ring |
| partition | `SEL,INT,RES = k², 2k(N−k), (N−k)² = 25,60,36` | forced |
| survivors | `k ∈ {5,6}` — Lane A / Lane B, isospectral, spectrum `(61,0)` | degenerate argmax on odd `N` |
| `β = 1/INT` | `1/60` | forced |
| `Λ = 11/(k−1)` | `11/4` | forced |
| `ρ` (cokernel) | `1/61` (`C†C=I₆₀`, `CC†=I₆₁−P₀`) | forced |
| `ζ = √(arity)` | `√2` | **forced** — the `2` of `Two_split`, which exists because 11 is odd |

ζ's forcing is pinned by `runs/metric_lineage_compilation_v0_1/METRIC_LINEAGE_AND_CONJUGATE_AXES_v0_1.md`
§1.1.1 (`ζ = √(arity)`, the equal-amplitude two-axis diagonal norm) and by
`PIE_v2.0/natural_constants/README.md` (anchor triad `{Λ,β,ζ}` **superseded**; ζ
now the derived coordinate `Zeta_balance` off the ablation basis
`K_flow ∩ K_null_image ∩ K_forced_finite ∩ K_unit_morphism ∩ K_provenance`).

---

## 5. Pile · targets · survivors · predator

- **Pile** — the constraint hypergraph above; the attribution ledger itself.
- **Targets** — `coupled_target`: `candidate → cross-domain consequences → joint
  comparison → located residue → refined construction`. Over-carried instances of
  the residents, not new laws.
- **Survivors** — theories that pass the arena gate. Plural. Stamped
  `IDENTIFIED_SURVIVOR` in
  `PIE_v2.0/experiments/typed_engine_routing_v0_1/EXPANDED_TARGET_LIST_v0_2.json`
  (AdS/CFT, 't Hooft anomaly matching, asymptotic safety, causal sets, CDT, …).
- **Predator** — a label the Colosseum (`The_Colosseum/`) has applied to exactly
  **one** theory: **PIE**. Not a higher survivor — a different role. A survivor
  passes the arena; the predator hunts in it. The imported theories enter as
  `constituents → residents`; PIE is the generator that eats them. The eliminating
  force it wields is Theorem-3 **Nature-Pressure**
  (`CABBAGE UNIVERSE/theory/THEOREM_3_NATURE_PRESSURE_AND_CANDIDATE_SEATS_v0_1.md`):
  candidate seats ranked by how directly they match the recovery geometry
  (RG fixed points `β(g*)=0` strongest > decoherence > kinetic proofreading >
  Page-time).

---

## 6. The optimal form (what is over-defined, removed)

1. `I_*` (10) and the physics half of `K_*` are the **same invariants** — law-side
   vs source-side. Keep `K_*` (it carries the citation); the ten equal an `I_*`.
2. The numeric constants are **not independent** — they are `(N=11, k=5)`, and even
   ζ reduces to the split arity, which reduces to 11 being odd. Listing
   β, Λ, ρ, SEL, INT, RES as separate invariants is over-definition.
3. **Zero free parameters remain.** Every invariant is either imported-with-a-
   citation (Layer I) or forced-by-a-theorem (Layers II/III).

---

## 7. Residue (carried, open)

Not free parameters of the pack — open numerics carried as `ρ`:

- `rho_A` the `8/5` term is applied at two places in two records (multiplicative
  factor +444 ppm vs log10-exponent +1024 ppm); only the first closes the residual.
- `rho_B` the `31` in `4β/31` has no account anywhere read.
- `rho_C` the `447 ppm` gravity/quantum boundary — one residue across three
  readouts (proton pair, electron pair, `α_G`), sign-flipping on the reciprocal.

---

## References

### Outside sources (established literature / fact)
- Noether, *Invariant Variation Problems* (1918) — conservation.
- Landauer (1961) — erasure cost.
- Heisenberg — uncertainty / complementarity.
- Hilbert, *Mathematical Problems* (1900) — axiomatic realization.
- Gödel (1931) — incompleteness.
- Ashby, *Design for a Brain* (1952) — requisite variety.
- Wolfram — computational irreducibility.
- Rovelli — Loop Quantum Gravity.
- Schrödinger — cat thought experiment (1935).
- Einstein — general covariance; 1931 steady-state manuscript.
- Eddington — *Fundamental Theory*.
- ΛCDM — Planck 2018; Standard Model particle content.
- Harlow–Usatyuk–Zhao (2025) — observers in a closed universe.
- Kokorev et al. (2025) — dense-gas cocoon around an LRD.
- Blake, *Auguries of Innocence*; The Wachowskis, *The Matrix* (1999).
- Standard physics faces: Hamilton stationary action; Jacobi/Morse second
  variation; special-relativistic causality; Clausius second law; Lyapunov /
  free-energy descent; Petz recovery map; renormalization-group fixed points.

### PIE system sources
- `core/reality_invariant_intake_v0_1.py` — the ten `I_*` + minimal five.
- `operators/pie_main_operator_v1_2.py` — `CANONICAL_INVARIANTS` on the runtime types.
- `CABBAGE UNIVERSE/**/invariant_pack.json` — native forms (`causal_radius`,
  `orientation`, `conserved_quantities`, `recovery`).
- `PIE_v2.0/piles/epoch_5_theory_zoo_generative_structure_v0_1/PILE_SPEC_v0_1.json`
  — constituents → residents → hyperedges (the attribution ledger).
- `CABBAGE UNIVERSE/theory/ON_THE_FORCING_OF_THE_ELEVEN_SEATS_v0_1.md` — the numeric forcing.
- `CABBAGE UNIVERSE/theory/THEOREM_3_NATURE_PRESSURE_AND_CANDIDATE_SEATS_v0_1.md` — nature-pressure.
- `theorems/` — Theorems 1–13 + Axiom 1, with canonical sources in `CABBAGE UNIVERSE/theory/`.
- `runs/metric_lineage_compilation_v0_1/METRIC_LINEAGE_AND_CONJUGATE_AXES_v0_1.md` — ζ = √(arity).
- `PIE_v2.0/natural_constants/README.md` — anchor-triad supersession; `Zeta_balance`.
- `PIE_v2.0/experiments/typed_engine_routing_v0_1/EXPANDED_TARGET_LIST_v0_2.json` — `IDENTIFIED_SURVIVOR`.
- `The_Colosseum/` — the arena that names PIE the predator.
- `PIE_v2.0/architecture/RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md` — the grammar this note accompanies.

QEC.

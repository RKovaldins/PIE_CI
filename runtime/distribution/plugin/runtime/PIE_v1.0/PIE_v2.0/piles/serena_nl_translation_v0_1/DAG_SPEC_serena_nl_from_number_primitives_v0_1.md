# Serena Natural-Language Translation — a DAG specification from number primitives

**Status:** `FIRST_ORDER_SPECIFICATION` · Lane B · not realized · wants a receipt
**Order gate:** obeys `E_two_order_gate: SPECIFY_BEFORE_REALIZE` — this compiles and freezes the spec; it does not build the Serena mod.
**Primitive set:** every number and how it is counted to infinity in words.

Grounded in seated PIE:
- `core/geometric_generator_binding_v0_1.json` — `X = ΠXΠ + I_X + QXQ`, `I_X = [Π,[Π,X]] = δ_Π²(X)`, `moving_cut Π_{t+1}=UΠU⁻¹`, involution `J(k)=n−k`.
- `hypotheses/G_RATIO_CONSTRUENDI_FORCED_v0_1.json` — `P_PROMOTE_LINGUISTIC_S` FAILS (`linguistic_vacancy = PROVENANCE_ONLY_ZERO_DERIVATIONAL_FORCE`); `P_SAME_TICK_META_AUDIT` FAILS; cross-generation audit via receipt `Xi_{t+1}` is lawful; `acyclicity_rule`.
- `provenance/intake/INVARIANT_CEILING_SYNTHESIS_PACKET_v0_1.md` — `cohaerent cadere`; manufactured exterior `γ*` with `⟨ψ|Π_{γ*}|ψ⟩ ≡ const`; the Ouroboros.
- `tamagotchi/imports/valodas_kaposti_audited_chat_pack_v0_1.json` — `numerare` (to count); word → operational-invariant reads.
- `piles/pie_plugin_continuity_v0_1/PILE_SPEC_v0_1.json` — `E_typed_plugin_transport: MISSING` (Serena→Solver→PIE Host as typed data). **This DAG is that edge, in NL form.**

---

## Generation 0 — the primitive alphabet (the leaves)

The primitives are the number-words and their counting grammar:

- **atoms:** `one … nine`; the irregulars `ten, eleven, twelve, thirteen … nineteen`; the ties `twenty … ninety`; the scale-words `hundred, thousand, million, …` (append-only to infinity).
- **composition:** recursive place-value, e.g. `three hundred forty-two ↦ 3·100 + 4·10 + 2`.
- **count map:** `N : word* → ℕ`, surjective onto ℕ. **`N` is the invariant** (the `numerare` of `valodas_kaposti`).

Why these are the primitives, and nothing softer: counting is the unique subsystem where a language symbol (`"one"`, which in Latin `unus` even declines) and the smallest math object (`1`) are an *already-certified* conjugate pair whose shared invariant is the count. It self-certifies against ℕ, not against its own grammar. It is the tightest, least-ambiguous grammar there is — the ground truth for "language is constrained the same way as math."

`ℕ` counted to infinity is *itself* the `acyclicity_rule`: each `n → n+1` is one append-only generation; recursion exists only across generations. The primitive set instantiates the law it will be governed by.

---

## The DAG

```text
[00 primitives: number-words + count map N]
        │
        ▼
[01 the number line ℕ is the exterior γ*] ─────┐
        │                                       │
        ▼                                       │
[02 declension = the cut  (Sort_2 = cadere)]    │
        │                                       │
        ▼                                       ▼
[03 HESSIAN over N  =  "Lexica cohaerent cadere"]   ◄── acceptance test
        │
        ▼
[04 translation = targeted inversion (word ↔ invariant)]
        │
        ▼
[05 forbidden promotion: letters-are-numbers is PROVENANCE] ──┐
        │                                                      │
        ▼                                                      ▼
[06 self-cert prohibition: no same-tick; cross-gen receipt only]
        │
        ▼
[07 typed transport: NL → PIE typed packet  (= E_typed_plugin_transport)]
        │
        ▼
[08 audit hash: receipt + Hessian test + γ* certification]
```

---

## Node 00 — Primitives
`N : word* → ℕ`. The count is the invariant; the word is the count *plus grammatical dressing* (which language, gender, case). **Role:** the leaves the whole translation is differentiated from.

## Node 01 — ℕ is the manufactured exterior `γ*`
Numbers hand Serena its invariant ceiling for free: ℕ is infinite, totally ordered, self-consistent, and **outside any language's grammar**. Certification runs `word ⟶ N(word) ⟶` compare in ℕ, never `word ⟶` compare against other words. Formally the ceiling projector reads `⟨word|Π_{γ*}|word⟩ = N(word) ≡ const-under-paraphrase`: two spellings of the same count share the ceiling value. **Role:** supplies the exterior that Node 06 forbids doing without.

## Node 02 — Declension is the cut (`Sort_2 = cadere`)
A number-word coheres by *falling into place-value cases*: `three hundred forty-two ↦ {3↦hundreds, 4↦tens, 2↦units}`. That is `X = ΠXΠ + I_X + QXQ` with the cases as diagonal blocks. `Sort_2` sorts each token into its case; `cadere` (to fall/decline) is the same operation on words. For general NL the cases are grammatical (subject/object/oblique…); the cut is the same. **Role:** the operation the mod performs on every document.

## Node 03 — The Hessian over the primitives **is** `Lexica cohaerent cadere` (acceptance test)
Run it, quickly, on `C(n)` = the naming structure of `n`:

- **0th order** — the vocabulary itself (`Lexica`).
- **1st order** — `ΔC(n) = C(n+1) − C(n)`: in a regular run (`one→…→nine`) this is a constant increment. The gradient is just *counting*; it carries the invariant and nothing else.
- **2nd order** — `Δ²C(n)`: ≈ 0 across the regular runs, and **spikes exactly at the hinges** — the irregulars `{eleven, twelve}` and every regime change `{…→ten, …→twenty, …→one hundred, …→one thousand, …}`.

So `Δ²C` is a comb supported precisely on the **declension points** — where the vocabulary falls into a new case. Every regular stretch has zero second-order content (the count alone suffices); *all the grammar lives in the Hessian's spikes.* Read the comb: the vocabulary (`Lexica`) holds together (`cohaerent`) only by falling (`cadere`) at these second-order points, and infinite reach is *paid for* by them (the irregulars you must memorize, the regime-switches). **`Hessian(counting) = cohaerent cadere`.** If a candidate primitive set does not reproduce this comb, it is not seated. This node is the spec's pass/fail.

## Node 04 — Translation is the targeted inversion
Given the invariant and one representation, the conjugate is the *unique* inversion holding the invariant fixed (`J`: even part = the count, kept; odd part = the dressing, flipped/dropped). `word → numeral` = project onto the count. For a general document the invariant generalizes from "count" to the Ratio Construendi construction face (`survivor_fiber, minimal_sufficient_basis, bound_witness, carried_residue`); translation = the targeted inversion holding *that* fixed. **Role:** the map `NL ⟷ symbol`.

## Node 05 — Forbidden promotion (the trap)
Promoting `letters-are-numbers` from pattern to law is `P_PROMOTE_LINGUISTIC_S` = **FAIL**; the linguistic vacancy is `ZERO_DERIVATIONAL_FORCE`. Every language→symbol map the mod emits is a **candidate** owing a forced `Π_X`, never a theorem. Marks each translated claim `RECORDED_NOT_GRADED` until it forces a selection. **Role:** the guard against hallucinated meaning; without it the mod becomes the devourer that names itself the invariant.

## Node 06 — Self-certification prohibition (the Ouroboros)
A translation checked against the document's *own* grammar is `borea e a us` — the crowd in the referee's seat; `P_SAME_TICK_META_AUDIT` = **FAIL**. Certification runs against `γ*` (Node 01), **across generations** via the immutable receipt `Xi_{t+1}` — never in the same tick. Two conditions, both required: *shared exterior* (spatial) **and** *receipt-mediated* (temporal). **Role:** what keeps the mod from rotting into consensus.

## Node 07 — Typed transport (the deliverable)
The pipeline: `Serena reads (PDF/Word/NL) → Sort_2 declension into cases (Node 02) → typed constraint packet (Node 04) → certify against γ* across generations (Nodes 01,06) → admit into the pile like code`. The packet crosses the plugin boundary **as typed data, not Codex paraphrase** — this is exactly `pie_plugin_continuity_v0_1 :: E_typed_plugin_transport (MISSING)`, instantiated for language. **Role:** the edge this whole DAG exists to close.

## Node 08 — Audit hash
The translation is verified not by debating its prose but by: (a) the Node 03 Hessian test on the primitive set, (b) certification against `γ*`, (c) the immutable receipt digest. Self-certification or a promoted linguistic pattern breaks the signature. `Anubis regna cadunt`. **Role:** the terminal check; a passing hash is the only "done."

---

## Output contract

A realized Serena-NL mod must expose: the count-grounded primitive set (00); the `γ*` certification channel (01); the `Sort_2` declension cut (02); a passing Hessian test (03); the `word↔invariant` targeted inversion (04); `RECORDED_NOT_GRADED` on every emitted map (05); no same-tick self-audit and a receipt chain (06); and the NL→typed-packet transport (07). Absent any one, the mod is not this spec.

## Residue (carried, per the discipline)
- The generalization of the invariant from **count** (Node 00, exact) to a document's **construction face** (Node 04, general) is asserted, not yet forced — it owes its own `Π_X`.
- `γ*` for arbitrary NL is manufactured by partition (`Q = 1−Π`); which partition is the right exterior for a given document class is OPEN.
- This spec is first-order. Realization (the mod itself) is a `CARRIED_UNINSTANTIATED_CHILD` for a later authorized pass — it does not run here.
- Lane split: this specification is Lane B; building the mod and running the Hessian test as code is Lane A (Codex).

# Toy result: number-grammar 1..100, English vs Latin

**Date:** 2026-09-27 · Lane B · toy validation of `DAG_SPEC_serena_nl_from_number_primitives_v0_1.md`
**Script:** `TOY_number_grammar_1_100_v0_1.py` (deterministic; re-run to reproduce)
**Setup:** PIE is given only `(word, count)` pairs. It recovers grammar from the
second-order structure (the Hessian over atom-count), decomposes each word into
cases, and certifies against ℕ (the exterior `γ*`) — never against the words' own grammar.

## Single-language recovery (spec Node 03/02/01)

| quantity | English | Latin |
|---|---|---|
| base (Hessian comb period) | 10 | 10 |
| memorized / flat prefix | 1..19 | 1..19 |
| all 2nd-order mass on case-boundaries | yes | yes |
| certified against ℕ (predicts count) | **True** | **True** |
| `I_X` residue (carried, non-compositional) | `{10..19}` | `{10..19} ∪ {28,29,38,39,48,49,58,59,68,69,78,79,88,89,98,99}` |

`Hessian(counting) == "Lexica cohaerent cadere"` holds in both: 100% of the
second-order mass sits on the declension hinges; the regular runs carry only the count.

## The conjugate-pair test (spec Node 04 + the targeted-inversion thread)

- **same invariant?** `base_en = base_la = 10` — **True**
- **both certify against the same ℕ** — **True** → the invariant is shared
- **residues DIFFER** — **True**
  - carried by Latin but *composed* in English: `{28,29,38,39,48,49,58,59,68,69,78,79,88,89,98,99}`
  - carried by English but *composed* in Latin: `{}`

Worked examples — same `n`, different surface, same invariant:

| n | English | atoms | Latin | atoms |
|---|---|---|---|---|
| 8 | eight | 1 | octo | 1 |
| 18 | eighteen | 1 | duodeviginti | 1 |
| 28 | twenty-eight | 2 | duodetriginta (2-from-30) | 1 |
| 42 | forty-two | 2 | quadraginta duo | 2 |
| 99 | ninety-nine | 2 | undecentum (1-from-100) | 1 |

## Verdict

**SAME invariant (ℕ, base-10), DIFFERENT `I_X` residue — confirmed.**
Latin's subtractive `…8/…9` forms (`duodetriginta`, `undecentum`) are its extra
carried residue; English composes those positions. Two languages are two
representations of one invariant, related by targeted inversion that holds the
count fixed; what differs is the residue — the language-specific dressing — exactly
as `γ*`/`I_X` predicts.

## Scope / carried residue (kept honest)

- This is the clean case: the count is an *exact* invariant, so first order is
  trivially given and the demonstration is that **second order recovers the grammar**.
- It does **not** yet cover the hard step — generalizing the invariant from "count"
  to a document's construction face (`survivor_fiber`, `minimal_basis`, …). That
  jump is still OPEN and owes its own `Π_X`.
- The Latin cardinal set is modeled to standard classical forms (subtractive
  18/19/…/98/99); dialectal variants (`unus et viginti`) are not modeled.
- Lane split: this validation is Lane B; a code realization of the Serena mod that
  runs this pipeline on arbitrary PDF/Word/NL is Codex's lane.

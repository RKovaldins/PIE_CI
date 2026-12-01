# Toy result: number-grammar 1..100, six languages

**Date:** 2026-09-27 · Lane B · validation of `DAG_SPEC_serena_nl_from_number_primitives_v0_1.md`
**Script:** `TOY_number_grammar_1_100_multilang_v0_2.py` (deterministic; re-run to reproduce)
**Languages:** English, Latin, French, German, Spanish, Latvian.
**Setup:** each surface is parsed back to its count (targeted inversion → the invariant);
PIE reports base (Hessian comb period), composition order, and `I_X` residue.

## Result

| language | base | order | `I_X` residue (size) | certified vs ℕ |
|---|---|---|---|---|
| English | 10 | tens-first | `{11–19}` (9) | True |
| Latin | 10 | tens-first + subtractive | `{11–19, 28,29,38,39,…,98,99}` (25) | True |
| French | **20** | vigesimal (70=60+10, 80=4×20, 90=4×20+10) | `{11–16}` (6) | True |
| German | 10 | **units-first**, fully fused | `{11–19}` (9) | True |
| Spanish | 10 | tens-first, fused 20s | `{11–19, 21–29}` (18) | True |
| Latvian | 10 | transparent (X·10 / X+10) | `{11–19}` (9) | True |

One invariant, six dressings — `99`:
`ninety-nine · undecentum · quatre-vingt-dix-neuf · neunundneunzig · noventa y nueve · deviņdesmit deviņi` → all **99**.

## What it shows

- **The invariant is universal.** All six parse back to the same ℕ (1..100); zero mismatches. The count is language-independent — it is `γ*`, the manufactured exterior every representation certifies against.
- **The grammar is not.** Base, composition order, and residue all differ:
  - **base is representation-dependent** — French's Hessian reads **20** (vigesimal), the rest read 10;
  - **order** differs — German composes units-first (`ein-und-zwanzig`), the rest tens-first;
  - **residue** differs — 4 distinct `I_X` sets among 6 languages; Latin's subtractive block is largest, French's smallest.
- This is the targeted-inversion / conjugate-pair claim at scale: the languages are many representations related by inversions that all hold the same invariant fixed; what varies is entirely in the residue and the recovered rule.

## Honest scope / caveats

- **Clean case only.** The count is an *exact* invariant, so this demonstrates second-order recovery of grammar, not the hard step — generalizing the invariant from "count" to a document's construction face (still OPEN, owes its own `Π_X`).
- **French base = 20 is the *dominant* comb period**, not the whole story: French is mixed (base-10 below 70, base-20 above). The autocorrelation reports the strongest single period.
- **German required sub-word segmentation.** German fuses number-words orthographically (`einundzwanzig`), so the cut (`Sort_2`) had to run on morphemes, not whitespace tokens — a real signal for the mod: tokenization granularity is language-dependent, and the cut must be able to go sub-word.
- **Residue is measured at the token/morpheme level.** Latvian is morphologically transparent (`divdesmit` = 2×10, `vienpadsmit` = 1+10); at whole-token level its residue matches English's `{11–19}`, but fully segmented it approaches zero — the most regular of the set.
- Numeral sets are modeled to standard forms; dialectal variants (`unus et viginti`, `septante`) are not modeled.
- Lane split: this validation is Lane B; a mod that runs this pipeline over arbitrary PDF/Word/NL is Codex's lane.

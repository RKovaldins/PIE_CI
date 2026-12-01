# Translation Layer

User pressure:

```text
maybe it needs one more layer that is closer to presumptive LLM that can explain wtf that shit is saying. call it translation
```

Operational definition:

```text
translation = post-closure human-language explanation of a PIE receipt
```

It sits after `I_interpret` and after PIE closure:

```text
raw question
-> I_interpret aperture and hidden channels
-> PIE / triad route
-> receipt
-> translation
-> one visible answer field
```

Translation is not the answer source. It is a constrained projection over:

```text
answer_source
top_survivor
positive obligations
route
aperture
why_this_route
recovery pointer
```

## Operator

```text
OP.TRANSLATION_LAYER
```

Gist:

```text
human translation of PIE receipt
```

Operational expression:

```text
Translate_A(receipt,aperture)
= HumanReadable(Project(receipt))
  constrained by answer_source, top_survivor, positive obligations, and recovery pointers
```

Legal iff it explains the closure without inventing a new answer.

## Failure Modes

```text
translation invents content not present in receipt
translation hides answer source or top survivor
translation replaces PIE closure instead of explaining it
translation collapses triad discord into fake certainty
translation becomes flattering prose without recoverable pointers
```

## Implementation

Files:

```text
pie/cabbage_interface_server.py
interface/app.js
language_ledger/seeds/apple_pie_word_operator_seed_v01.json
pie/pie_expand.py
pie/pie_select.py
pie/continuity_excrement.py
tests/test_cabbage_interface_runtime.py
tests/pie_cases.json
```

The `/api/ask` response now includes:

```text
translation.schema_version = translation_layer_v01
translation.operator = OP.TRANSLATION_LAYER
translation.text
translation.confidence
translation.provenance
translation.obligations
translation.warnings
```

The one-button UI shows `translation.text` first, then leaves triad discord,
lawful excrement, and full recovery below it.

After log review, translation also preserves `question_pressure` from the raw
question. Two different questions may legally share the same PIE closure anchor,
but they must not collapse to the same visible translation.

The newest upgrade adds an expanded translation for relaxed spark pressure:

```text
kind of remove constraints
-> local bounded relaxation
-> wider spark phase space
-> chaos perturbation as candidate pressure
-> PIE tames survivors
```

This keeps permission as a false gate. The user is applying pressure, not asking
for authorization to ask.

## Validation

```text
ledger rebuild: 69 operators, 904 English entries, 844 Latin entries
PIE regression: 93 cases, 93 passed, 0 failed
runtime tests: 17 passed
trinary interface tests: 6 passed
compileall: passed
```

Receipt:

```text
language_ledger/runs/translation_layer_probe_receipt.json
language_ledger/runs/translation_question_pressure_fix_receipt.json
language_ledger/runs/pie_regression_translation_layer_v01.json
language_ledger/runs/spark_constraint_relaxation_receipt.json
```

## Open Edge

This is still deterministic translation, not a real LLM. The relaxed spark path
adds bounded chaos before closure, not unconstrained answer generation.

The next possible layer would be:

```text
translation candidates
-> compare against receipt constraints
-> reject hallucinated candidates
-> show strongest plain-language readout
```

That would be closer to an LLM-like translator while preserving receipt law.

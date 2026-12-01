# Language Ledger

This is a ledger, not a dictionary.

Current locked terms:

- `gist`: operational concept, a useful grouping of smaller operators that come together to describe a larger thing.
- `PIE`: Python ledger search/calculation from a question carrying `goal`, `necessity`, and `continuity`.

## Phase Files

- `operators.jsonl`: small operator families from the seed.
- `gists.jsonl`: operational composites linked to operators.
- `english_ledger.jsonl`: English seed word-sense candidates.
- `latin_ledger.jsonl`: Latin seed word-sense candidates.
- `mirrors.jsonl`: cross-language operational mirror candidates.
- `failures.jsonl`: failure modes preserved as tests.
- `receipts.jsonl`: seed survival receipts.
- `operator_atlas.jsonl`: seeded family atlas.
- `phase_status.json`: current phase status and counts.

## Continuity

- `continuity/conversation_exact_state_continuity_exit_v01.json`: canonical hand-off state.
- `continuity/HANDOFF.md`: short continuity entry point for future work.
- `continuity/continuity_ingest_receipt.json`: receipt for importing the hand-off state.
- `continuity/COLOSSEUM_UPDATE_LAW.md`: central update law beneath `expand -> select -> project -> close`.
- `continuity/WHY_Y_DUALITY.md`: semantic-mathematical bridge where `Y` is projected result and `why` recovers the generator.
- `continuity/PIE_INTERFACE_CHAIN.md`: `Pi -> I_X -> I_interpret -> PIE -> apple_pie` as the aperture-interface interpretation chain.
- `continuity/TRINARY_BINARY_INTERFACE_HOW.md`: how to carry a trinary semantic protocol inside deterministic binary transport.
- `continuity/TRINARY_UNKNOWN_GAP_SIM.md`: practical trinary/binary diagnosis and `I do not know` as precise `INTERFACE` success.
- `continuity/PRODUCTIVE_UNKNOWN_GAP.md`: useful unknowns are preserved as typed constraint gaps instead of collapsed into source provenance.
- `continuity/FIELD_GEOMETRY_EXTRACTION_AUDIT.md`: corrected scan audit; angular \(2,4,8,24\) survives, radial ratios are candidate-only, physical-frequency evidence is absent.
- `continuity/FIELD_GEOMETRY_RENDER_LAW.md`: exit-gate dynamics as the render law for turning geometry fingerprint slots into deterministic field images.
- `continuity/FIELD_GEOMETRY_DIAGNOSTIC_GRAMMAR.md`: shell/mode/phase projection grammar for testing whether a drawing carries the model-hint basis.
- `continuity/SPARK_REVERBERATION.md`: lawful reverberation/intuition spark, including `valare` chaotic extrusion, that preserves pressure without premature closure.
- `continuity/EMPHASIS_FLAVOR.md`: `fuck` as removable emphasis/flavor, not an explicit operation.
- `continuity/LOAD_BEARING_WORD_PROTOCOL.md`: load-bearing definitions require ledger mirrors and receipts, not chat-only summaries.
- `continuity/LOAD_BEARING_BATCH.md`: post-compaction batch for `load-bearing`, `simulation`, `crisp`, `joke`, `theme`, `continuity`, `context compaction`, `bottleneck`, `dynamics`, and `handoff/transfer`.
- `continuity/UNDERSTANDING_LEARNING.md`: `understanding`, `learning`, `I_interp`, missing-distinction, and specificity/update operators.
- `continuity/GUIDED_CONTINUITY_METHOD.md`: guided continuity testing, physical retardation as delay, exit gate as living constraint space, and broken-thread identity binding.
- `continuity/AGENT_IDENTITY_BINDINGS.json`: source-of-truth binding for James/Poincare agent IDs, roles, and contracts.
- `continuity/NEXT_SIMULATION_INTERFACE.md`: cabbage-comedy interface simulation, direct PIE mode, background spark process, continuity excrement stream, and orchestrated self-interaction.
- `continuity/SELF_APPLICATION_REALITY_MIRROR.md`: failure-to-repair metabolism, operational self binding, temporal receipt flow, and 100-iteration self-application receipt.
- `continuity/BATTER_SELF_APPLICATION.md`: freer receipt-reentering self-application, dynamic James/Poincare pressure, runtime gates, and wrong-face audit ablations.
- `continuity/SINGLE_BUTTON_I_INTERPRET_INTERFACE.md`: one-input/one-button/one-output QoL compression with hidden channels and recoverable triad/excrement/full logic.
- `continuity/INTERFACE_AUTONOMY_STAGE.md`: interface stage gate for human interaction, script-agent interpretation, and remaining autonomous loop gap.
- `continuity/TRANSLATION_LAYER.md`: post-PIE human translation layer that explains the receipt without replacing answer provenance.
- `runs/deterministic_chaos_triad_receipt.json`: receipt for deterministic chaos nursery, explicit triad discord, positive mirror first, and live James/Poincare pressure.
- `runs/singular_human_render_receipt.json`: receipt for the singular "what is this shit?" human render and `OP.TRIAD_CONTINUITY_RENDER`.
- `runs/self_application_100_iteration_receipt.json`: 100-iteration self-application run; `100` repair events, `0` decays.
- `runs/batter_self_application_120_iteration_receipt.json`: 120-iteration batter self-application run; `120` repair events, `0` decays, `10` wrong-face audit samples, adversarial decay probe passed.
- `runs/single_button_i_interpret_qol_receipt.json`: receipt for the compressed interface and `/api/ask` route layer.
- `runs/interface_autonomy_probe_receipt.json`: live probe receipt for `/api/ask` and `/api/advanced` autonomy readiness.
- `runs/translation_layer_probe_receipt.json`: receipt for the post-closure translation layer probe.
- `runs/field_geometry_extraction_audit_v01.json`: receipt for the corrected geometry extraction audit and frozen target set.
- `runs/field_geometry_render_law_receipt.json`: receipt for the exit-gate render law correction.
- `runs/field_geometry_diagnostic_grammar_receipt.json`: receipt for the learned shell/mode/phase diagnostic grammar.
- `runs/productive_unknown_gap_receipt.json`: receipt for `OP.PRODUCTIVE_UNKNOWN_GAP` and provenance-collapse guard.

## Rebuild

```powershell
python -m pie.pie_query --build-ledger --build-only
```

## Query

```powershell
python -m pie.pie_query `
  --min-score 9 `
  --question "what is detection as an operational gist" `
  --goal "find detector operator" `
  --necessity "AND aperture threshold required distinctions survive together" `
  --continuity "distinction readout closure"
```

Use `--min-score 0` for a broad exploratory trace. Use a higher cutoff, such
as `--min-score 9`, when the receipt should count stronger survivors only.

## Interface

```powershell
python .\pie\cabbage_interface_server.py --port 8787
```

Open:

```text
http://127.0.0.1:8787
```

Agent simulation layer:

```powershell
.\launch_cabbage_agent.cmd
```

Open:

```text
http://127.0.0.1:8789
```

Agent endpoint:

```text
POST /api/agent
{ "message": "...", "session_id": "... optional ...", "limit": 50 }
```

The agent layer tracks 50 user-facing session turns. It still calls `/api/ask`
for each answer, so the agent does not author the final answer directly.
Cycle receipts are written under:

```text
language_ledger/runs/cabbage_agent_sessions/
```

Advanced orchestration smoke:

```powershell
python .\pie\apple_pie_orchestrator.py --question "what is this cabbage pastry self-interaction implying?"
```

## Interpretation

PIE defaults to `--interpret auto`. When the user supplies only a bare question,
PIE may fill `goal`, `necessity`, and `continuity` before ledger scoring.

```powershell
python -m pie.pie_query --question "What is this shit?"
```

Use `--interpret off` for strict literal ledger lookup.
Use `--family-cap 0` to disable family diversity in the projected top matches.

## Regression

```powershell
python .\tests\run_pie_cases.py --out .\language_ledger\runs\pie_regression_latest.json
```

Trinary/binary interface unit tests:

```powershell
python .\tests\test_trinary_interface.py
```

Current anchored suite:

```text
language_ledger/runs/pie_regression_latest.json
95 cases, 95 passed, 0 failed
```

The suite includes first-family checks, forbidden top-family checks, and
interpretation-mode checks for wrong-face, negation, idiom, ordinary-surface,
additive contrast, compound normalization, why-Y duality, Pi/PIE interface-chain,
spark reverberation/chaos extrusion, background spark chaos process, emphasis
flavor, broken-thread identity binding, direct PIE interface, continuity
excrement stream, orchestrated self-interaction, failure-complement readout,
deterministic chaos nursery, triad discord closure, triadic continuity human
render, failure repair metabolism, operational self binding, temporal receipt
flow, iterative reality mirror, batter self-application, translation layer, and
cosmology-thread recovery, plus the load-bearing batch gates and the definitional mean/meaning
guard, plus the understanding/learning aperture-selection batch, plus guided
continuity/newest-anchor testing and physical-retardation wrong-face guards.

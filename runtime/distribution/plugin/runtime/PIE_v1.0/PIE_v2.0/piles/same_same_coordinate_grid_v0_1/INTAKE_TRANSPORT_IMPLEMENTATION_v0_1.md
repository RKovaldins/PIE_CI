# Intake transport: implemented return

## Request and parent

Repair the transferred plugin's missing ordinary-intake edge, rather than
requiring an LLM to author `context.obligation` or interpret arbitrary route
labels. This is implementation of the existing collision pile, not a new pile
or a new core promotion.

- Plan: `pie-plan::6b59fa0f52508357e0b75715`
- Transaction: `pie-tx::325fa34a9a4ff21adab17b2c`
- ENGINE: `pie-engine::f12c38a8bca364ab3a0ddf74`
- Frozen pile: `PILE_SPEC_v0_1.json`, SHA-256
  `311d126ae3006bf80fb5473a77c6cb272d4f1ccd1ef3b4448607905ecd42b274`
- Frozen core v0.35: SHA-256
  `ea9f6a9648b254880b4f48853491ccdd365290006b8f5ff6d4525f6dcdf33e6a`
- Frozen operator v1.14: SHA-256
  `c81dad54c532d76a7f6ad8200e1d7c48025fa8b88e68bbc460e9c799dcf704b5`

## Connected operation

```text
demand + source-bound domain form
  -> pie_prepare_request
  -> declared schema + filled value fields
  -> universal translator grammar bridge + obligation compiler
  -> context.obligation + source-bound capability packet
  -> checked forcing recovery
  -> exact next_action(tool, arguments)
  -> existing executable operation
  -> immutable execution witness
  -> pie_return_result
  -> reusable applicability contract
```

`UserPromptSubmit` invokes preparation. Missing bindings return a fillable form,
not a request for the LLM to invent predicates or guess from primitive labels.
Ordinary routing invokes compilation when intake is supplied; preparation does
not replace the active cell. Source-bound formulas, types and the independent
goal belong to the schema. The caller supplies its value fields, not the goal
as a premise or the operation's expected consequence.

Executable `next_action` packets survive proxy and hook transport. The hook text
is the bare Codex event payload; thread metadata remains separate. Actual tool
returns generate the exact return call. Missing inputs wait for bindings rather
than causing a stop/re-prompt loop.

Current built-in forms bind incremental executable ancestry and matched Hessian
charts. External current, hashed domain schemas are supported. Raw demand and
unencoded residue remain visible. The implementation does not claim arbitrary
prose entailment or invent domain schemas from words.

An artifact outside the admitted executable ancestry needs a current child and
an actual admitted parent. That form field is transported to the existing atlas
operation. The compiler no longer accepts a preservation-only no-op as evidence
that an unadmitted target was processed.

A validated miss is wired to the existing atlas/Qwen/warden continuation once.
Its output remains an advisory construction proposal. That callback has a
regression witness, not a newly demonstrated live-Qwen derivation; no claim of
automatic executable authority for all generated proposals is made.

## Source changes

- `Fin/pie_runtime/obligation_intake.py`: source-bound form compiler.
- `Fin/pie_runtime/development_assistant.py`: intake before forcing, located
  derivation continuation, and actual ancestry-binding execution transport.
- `Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py`: preparation
  and derivation tools, connected intake hook, and exact executable/return edges.
- `Fin/codex_plugin_pie_host_v0_1/skills/pie-host-runtime/SKILL.md`: the actual
  form/compiler procedure, retained authority and stopping boundaries.
- `Fin/tests/test_pie_obligation_intake.py`: compiler/backend regressions.
- `Fin/codex_plugin_pie_host_v0_1/tests/test_obligation_transport.py`: tool and
  bare hook-payload transport regressions.
- Existing `test_pie_mcp_proxy_v0_1.py`: replace expectations for the disconnected
  Serena-to-unrelated-planning shortcut with preparation/compilation.
- `Fin/tools/run_pie_intake_pilot_v0_1.py`: installed fresh-process front-door
  witness, using the existing MCP wire client.

## Actual installed witness

Installed root:
`C:/Users/Administrator/.codex/plugins/cache/personal/pie-host-runtime/0.1.0+codex.20260928180854`

Tested installation: 919 manifest files; installed verification `PASS`, no failed
files. Content-set SHA-256:
`02c63d4fea9baaf4032968984b3585f5e39ac6fffc5245c7a102ee5c920f3ff9`.
This identifies the installation used for the witness, not a claim that later
source proof files are already part of that frozen snapshot.

The pilot starts a fresh MCP process from an unrelated working directory. It
asks the plugin for its form, fills current artifact/ancestry values, and follows
returned action packets. The caller supplies **no** `context.obligation`,
`runtime_contracts`, precondition, transition or goal.

- Intake: `COMPILED`.
- Executor: `PIEDerivationAtlas.refresh_changed`.
- Observed: `inputs = 1`, `affected = 2`, `history_preserved = true`.
- Actual tool consequence: `passed = true`.
- Hook-derived return: `CLOSE_CURRENT`.
- Warm recovery: `FORCING_CACHE_HIT`.
- Changed source bytes/current child hash: `FORCING_CACHE_COLD`, followed by a
  new real execution and return.
- Actual backend stop/start: PID `15656 -> 17000`, same client data root;
  fresh proxy recovery afterward: `FORCING_CACHE_HIT`, intake still `COMPILED`.

Evidence: `evidence/intake_transport_v0_1/`, including `preparation.json`,
`cold-route.json`, `execution-and-return.json`, `warm-route.json`,
`changed-interface.json`, `filled-intake.json`, and `restart-recovery.json`.

Real first execution witness:
`C:/Users/Administrator/.codex/plugins/data/pie-host-runtime-personal/backend/forcing-returns/ab69ee5f2250f64c54bd989439af1518432d7622f849903564bb6fb5d5a8f1de.json`

SHA-256: `516302cd25af032bfa931b48eb3748a1c5ee31bf3b23350d57261b8b2cf51ef6`.

The earlier preservation-only no-op was returned with its unexpected residue,
retained in ancestry, and corrected. It is not counted as the successful target
execution above.

## Regression and deployment boundary

Passed: 13 intake tests, 4 transport tests, 17 existing proxy/solver/continuity
tests, 17 existing forcing tests, and 10 deployment tests; skill validation
passed. The optional isolated cold-backend deployment test was skipped. The
installed Codex-owned backend was actually restarted and its durable front-door
contract recovery was demonstrated separately, as recorded above.

Code executes from the plugin root. The admitted user repository remains a
distinct target/data field; mutable receipts remain in the client data root.
Storage location and historical source paths are not executable fallbacks.
Other clients' processes or state were not copied or stopped.

The repaired backend is running. The already-open chat's MCP process and hook
catalog were loaded before installation: restart Codex to expose
`pie_prepare_request`, `pie_derive_gap`, and the revised hook code to fresh chats.
The fresh-process pilot verifies those installed tools without claiming that
the old chat's catalog hot-reloaded.

To replay recovery without changing the test artifact:

```powershell
& 'C:/Users/Administrator/.codex/plugins/data/pie-host-runtime-personal/python/Scripts/python.exe' `
  'Fin/tools/run_pie_intake_pilot_v0_1.py' `
  --plugin-root 'C:/Users/Administrator/.codex/plugins/cache/personal/pie-host-runtime/0.1.0+codex.20260928180854' `
  --phase recover
```

No new core successor was requested. Unsupported domains still require their
explicit translation schema; a missing schema is a concrete input boundary,
not permission to reinterpret a label as an executable operation.

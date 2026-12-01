---
name: pie-host-runtime
description: Use before inspecting the repository for any PIE or Factorio-mod development task. For a staged core, operator, plugin, solver, or continuity change, compile request plus recovered lineage with pie_plan_update before pie_engine_start. Use pie_begin_update for a transaction without planning/ENGINE, pie_route_task for ordinary bounded work, and pie_status for backend readiness.
---

# PIE Host Runtime

## Typed recovery and construction

For an already typed obligation, give `pie_route_task` a `context.obligation`:
scope, gauge, invariant, typed variables, source-bound field/formal/context
premises, requested goal, and the declared alternative-fiber coverage. Keep any
untranslated part in `unencoded_residue`. Source hashes bind premises; they do
not prove that an authored predicate exhausts its source's meaning.

Use cached contract identities, or supply source-bound `runtime_contracts` on a
cold request. A contract retains identity/mechanism/description, ordered steps,
ports, witnessed interfaces, predicates, dependencies and forcing ancestry.
Recovery checks actual Z3 counterexamples. Coordinates locate candidates; they
do not select by name or proximity. Distinct survivors retain OR. Necessity is
only within the declared, nonempty, adequately covered fiber.

`FORCING_CACHE_HIT` means current applicability, not execution. Route-only legacy
lemmas retain `PIE_TOOL_ROUTE_ONLY`; contract byte recovery retains
`SOURCE_BOUND_CONTRACT_NOT_EXECUTION`. Neither certifies a new world result.

Call `pie_execute_contract` only with explicit `context.execution_authorized=true`.
The current callable capabilities are the existing incremental atlas refresh and
source-bound matched Hessian comparison. Unsupported realizations return a
located capability gap. Return the observed readout and immutable
`execution_witness` through `pie_return_result`; only that returned consequence
can bind a new reusable contract. A located composition gap can use
`context.construction` with retained parts and witnessed glue; this invokes the
existing Ratio Construendi compiler, not a replacement generator.

ZP's supported v0.35 projection is recovered at solver startup and frozen in the
backend reference. It currently checks process/meta routing and description vs
actual-return authority, not every core law. Mutable typed domain models and
their parent heads are stored separately. Monitor/return deltas invalidate only
incident contracts; stale bytes stay available as ancestry. Unmet current
obligations reopen. Valid close with exterior child residue records it and stops.

This plugin binds development to the resident PIE runtime so a task becomes one
bounded cell instead of an open-ended repository crawl. It exists to stop the
failure loop: *broad search -> context expansion -> compaction -> reconstruction
-> drift.*

## When to use

Before you inspect files, grep, or run tests for a PIE / Factorio-mod
development request, call `pie_route_task` for ordinary work or
`pie_plan_update` for a staged update. Treat its answer as the boundary of the
work, not a suggestion. `pie_engine_start` may consume only a verified plan.

## Workflow

For ordinary bounded work, `pie_route_task` remains available. For a core,
operator, plugin, solver, or continuity update that must carry derivation state,
use the ENGINE route:

1. Freeze SHA-256 anchors for the current core, operators, and finished pile.
2. Before planning, use Serena to recover the exact target file/symbol inventory
   and the exact ENGINE lineage as typed mappings, contracts, and source
   artifacts. Put the primary target and no more than six exact files in the
   planning context as `primary_artifact` and `admitted_files`. Never substitute
   prose labels. The proxy normalizes those files into the backend aperture and
   supplements them only with existing in-repository lineage artifacts.
3. Call `pie_plan_update` with request `R`, lineage `L`, exact inventory,
   anchors, and the typed
   domain parent. It creates `τ`, routes the aperture, derives and executes:
   `P_H(R,L) = (Sigma_isotropic, Sigma_anisotropic, Sigma_plus, Sigma_minus,
   H, J_H, rho_H)`. `J_H` fixes the isotropic invariant, reverses only the
   anisotropic role coordinates, is involutive, and permits typed operational
   residue.
4. Call `pie_engine_start` with the returned `plan_identity`. A plan is
   single-use. ENGINE inherits the plan's aperture, invariant, authority split,
   and residue; it returns `invariants` as the next stage.
5. Confirm the plan returned the target inventory. Give Serena only those
   admitted files and recover symbols, dependency edges, and content hashes.
   If the target is absent, reopen planning; do not begin implementation.
6. Advance exactly one edge at a time with `pie_engine_step`:
   `invariants -> generic_engine -> variation -> field_equation -> dynamics ->
   expand -> select -> project -> close`. Use `REOPEN` when the current stage
   failed and `ADVANCE` when it lawfully produced the next input. Residue may
   survive an advance and must not auto-execute.
7. Keep the model split explicit throughout the path:
   `Z^P` is frozen within the transaction; `Z^{S,d}` is a mutable recoverable
   domain descendant with its own memory. They need not be isomorphic. Compare
   only through the domain interface:
   `Align_B(d,t) iff chi_d(Z^{S,d}_{t,0}) = H_t = chi_P(Z^P_t)`.
8. Inspect or extend `Z^P` through the distinct `pie-plugin-solver` only when
   required. Mutate `Z^{S,d}` through `pie-solver` without rewriting `Z^P`.
   A mutation in `ker chi_d` is domain learning, not a core update.
9. Act only inside returned admitted files. After ENGINE reaches `close`, call
   `pie_return_result` with the same transaction packet, changed files,
   consequence, and residue. Ordinary closure does not request promotion. Set
   `promotion_requested=true` and `explicit_update_decision=PROMOTE_SUCCESSOR`
   only for a certified successor attempt. Failed `Align_B` blocks that
   promotion but cannot revoke a valid ordinary closure.
10. Stop after `CLOSE_CURRENT`, `REOPEN_CURRENT`, or
   `CLOSE_AND_CARRY_CHILD`. A carried child is recorded, never automatically
   executed.

`pie_begin_update` remains available for a write-ahead transaction that does
not need the staged ENGINE carrier. `pie_brain_sync` checks domain-relative
fixed-point alignment and returns differing result coordinates as `I_PS`.
`Align_B` is not structural equality and is not successor promotion.

Plans, transactions, ENGINE heads, and their event digests are retained in the
backend run root under `plugin-host-runtime/`. A plugin-process restart recovers
those heads; raw backend receipts remain outside the working context.

`PIEplugin.BRAIN` owns `Z^P`; `PIEsolver.BRAIN` owns each `Z^{S,d}`. Their
composite BRAIN exposes generated/check faces and the typed comparison gate.
Orchestration owns `Freeze -> Begin -> Mutate -> Compile -> Solve -> Verify ->
Return -> (Promote xor CarryResidue) -> Commit`. Do not merge those residents.

The compact cell still contains scope, active obstruction, routed action, at
most six admitted files, interfaces, stopping condition, and residue. If the
route omits a required implementation file, use Serena to resolve its exact
identity and re-route it explicitly; do not substitute labels or broad search.

## Backend

The tools call a Codex-owned HTTP service at `127.0.0.1:27631`. The plugin's
`SessionStart` hook starts it automatically and seats its service state, logs,
receipts, atlas, and lemma cache below `${PLUGIN_DATA}/backend`, separate from
other clients. If automatic launch fails, recover it from the repository root
with an explicit client-owned run root:

```
python "Fin/tools/run_pie_development_assistant_v0_1.py" start --host 127.0.0.1 --port 27631 --run-root "<Codex plugin data>/backend"
```

Check readiness any time with `pie_status`.

## Enforcement boundary

The trusted `PreToolUse` hook enforces one demonstrated failure boundary: while
a PIE cell is active and supplies admitted files, it refuses repository-wide
searches and broad test runs that name none of those files. It does not police
edits, infer interfaces, enlarge the cell, or execute carried residue. The
route/return tools remain the authority for the working boundary and closure.

## Durable hook-thread network

The plugin's Codex lifecycle hooks transport events into the orchestration-owned
`pie_hook_dispatch` tool. `UserPromptSubmit` opens an `intake_analysis` thread;
`PostToolUse` returns explicit tool consequences; `PostCompact` recovers the
compact Xi head; and `Stop` applies the continuation gate. Session start remains
a command hook because MCP may not be ready yet. Pre-tool enforcement remains a
separate aperture guard.

The registered process types are `intake_analysis`,
`pile_creation_analysis`, `planning_contracts`, `building`, `testing`,
`celebration`, and `report_stop`. They are typed process seats, not a mandatory
serial pipeline. Orchestration selects an outgoing edge only when it was already
authorized by the current thread result.

For a thread return

`R_i = (verdict, unmet_obligations, residue, authorized_edges, new_authority)`,

automatic continuation is lawful only when:

`verdict = CLOSE_CURRENT`, both obligation and new-authority sets are empty, and
exactly one authorized edge is enabled. `REOPEN_CURRENT` may retry only through
a named same-scope, same-authority mechanical correction with remaining retry
budget. `CLOSE_AND_CARRY_CHILD` records the child and stops. Surviving residue
never authorizes its own execution.

The route lemma cache retains scope `PIE_TOOL_ROUTE_ONLY`. A hit can skip route
generation, but it cannot certify a code edit, test, runtime, or world result.
`pie_hook_status` reads the compact thread head without opening raw receipts.

The hook network belongs to orchestration and Xi continuity. It does not merge
with BRAIN: `Z^P` remains the frozen plugin/system reference and `Z^{S,d}` the
mutable domain descendant.

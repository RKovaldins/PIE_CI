---
name: pie-engine
description: Carry or resume a multi-operation PIE development or research task with recoverable state, authority, actual executor returns and bounded stopping. Use for ENGINE orchestration, not as a mandatory wrapper for ordinary conversation.
---

# PIE ENGINE

For agent delegation or model-worker invocation only:

THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation are explicit-request-only. Ordinary scoped PIE work uses the installed tools directly. Authorization flags record the user's actual permission; they do not create it.

ENGINE is the runtime carrier of a path, not its concrete executor. A plan,
compiler, Qwen proposal, simulation and comparison perform different work.

\[
(R,\mathcal L,H)\to\operatorname{PlanUpdate}\to\operatorname{ENGINE}
\to E_i\to W_i\to\operatorname{Return}_i\to\operatorname{ENGINE}_{i+1}.
\]

The readable development order is pile, plan, build, verify, update, certify.
Discovery need not follow that order. Recover the next operation from the
current demand, returned consequences and unresolved relations. Revisit an
earlier role when new evidence changes its inputs; do not restart everything.
Sorting, inversion, recovery, translation and comparison recur across roles.
Skills are reusable paths, not disjoint inventories of tools.

## Carry the work

- Check `pie_status` when readiness is unknown. Use the installed host's PIE
  tools, preserving its dedicated state and existing shared Serena connection.
- Recover an existing ENGINE and its parent before starting a successor.
  An unresolved identity names a recovery question; it does not prove deletion.
  A storage directory is a projection of continuity, not the meaning of Xi.
- For a new staged task, use [pie-plan](../pie-plan/SKILL.md), then call
  `pie_engine_start` with its verified, single-use `plan_identity`.
- Preserve the request, source-bound parents, invariant, aperture, domain
  state, authority, current stage, actual returns and residue across cuts.
  Repository-wide work needs a durable coverage/continuation record across
  bounded cells; one six-file aperture is not the whole assignment.
- Advance the actual returned stage with `pie_engine_step`, one edge per call:
  `invariants → generic_engine → variation → field_equation → dynamics →
  expand → select → project → close`. This carrier order does not impose a
  one-pass order on discovery. Supply executor consequences, not intended work.
- At close, use `pie_return_result` with the transaction, real changed files,
  observed consequence, witness identities and scoped residue.

Bind concrete work on its executor call with `context.engine_work` containing
the owned `engine_identity`, current `stage`, `work_identity` and expected
`operation`. The runtime retains its actual witness, selected construction and
artifact bindings; recording this return does not advance ENGINE. Close a
subordinate cell without passing the parent's transaction as its closure.
The hook resumes a running parent only through that explicit bound relation;
an unrelated active engine is not continuation authority.

`pie_return_result` defaults to `completion_role: CURRENT_OPERATION`. Use
`CURRENT_REQUEST` only when the user's current requested scope is complete.
An operation's `CLOSE_CURRENT` alone must not become a whole-turn stop command.

Use [pie-pile](../pie-pile/SKILL.md), [pie-build](../pie-build/SKILL.md),
[pie-verify](../pie-verify/SKILL.md), [pie-update](../pie-update/SKILL.md) or
[pie-certify](../pie-certify/SKILL.md) when that work is actually required.
An operation named in history or a document is not an invocation.

## Stop at the right floor

Certification carries the reusable dependency closure `pile -> plan -> build
-> verify -> (update -> verify)* -> certify`. Every boundary may reopen what
it depends on. ENGINE carries the actual returns; stage advancement is not
substitute evidence. For installed targets, an update's return must distinguish
built, deployed and loaded states and include post-reload verification before
that target boundary closes. Do not stop at packaging while reporting a live
update complete, or turn this dependency law into an automatic infinite loop.

Distinguish action completion, obligation closure, transaction return and turn
stopping. Interpret a status with its typed relation, affected object and
authorized continuation. `NEEDS_BINDINGS` can be a successfully located
construction demand. `REOPEN_CURRENT` can coexist with a completed action and
a stopped turn; do not infer a restart requirement or failure from its name.
If its target/reason is absent, preserve that ambiguity rather than inventing it.
Stop at the returned boundary; residual work does not authorize itself.

## Receiver workspace binding

In a generated receiver field, read WORKSPACE.json's roots/roles first, not its
whole runtime_source_index. Use the current cone's exact source bindings for
retrieval. Executable payload, writable field and host-local state are different
roots; a runtime reference does not imply a writable source counterpart.

Native CLI execution uses the field cwd and PIE_*_ROOT environment bindings for
plans/projects/evidence/runs/exchange/claims/inbox. Preserve explicit argv and
bind output arguments for legacy source-relative defaults; no universal rewrite
is claimed. Put owned requests/products/seals in the recorded exchange roots.
Keep Codex/OpenCode state separate and use the one shared guarded HTTP Serena.
Use current tools/forms rather than remembered handles or sender paths.
The supplied example is a demo plan only; in this situation the user supplies
local theory artifacts. It does not authorize a game build or imply acceptance.
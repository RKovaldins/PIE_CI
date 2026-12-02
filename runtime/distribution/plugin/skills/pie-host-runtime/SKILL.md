---
name: pie-host-runtime
description: Use before inspecting the repository for any PIE or PIE-plugin development task. Route the task with pie_route_task into a bounded cell first; use pie_plan_update before pie_engine_start for a staged core, operator, plugin, solver or continuity change; pie_status for backend readiness.
---

# PIE Host Runtime

For agent delegation or model-worker invocation only:

THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation are explicit-request-only. Ordinary scoped PIE work uses the installed tools directly. Authorization flags record the user's actual permission; they do not create it.

## Work joins and source cone

The installed research-tool registry is exposed by `pie_tools`: list/narrow,
describe an exact identity, then prepare its actual form. It is not necessary
to scan a tools folder or guess schemas. Use [pie-tools](../pie-tools/SKILL.md)
for modular construction. Existing-chat coordination is exposed by
`pie_agent_bind`, `pie_agent_dispatch`, `pie_agent_status` and
[pie-agents](../pie-agents/SKILL.md). Both capabilities and their protocols are
part of the installed package, not knowledge inherited from an old chat.

For task-relative packet recovery, use
[pie-understanding](../pie-understanding/SKILL.md) and the installed
`RecoverableUnderstanding` operation. Recover existing navigation handles with
[present-arms](../present-arms/SKILL.md) and `NavigationRecover`. A requested
semantic proposal uses `SemanticPacketProposal` with current generation
authorization and its actual resident-worker receipt. Packet recovery and
proposal generation retain source, role and residue; neither authorizes an
external action.

Certification retains `pile -> plan -> build -> verify -> (update -> verify)*
-> certify` as reusable dependencies. Every boundary may reopen incident work.
Bind the claimed object/floor; for a live plugin, UPDATE includes deployment,
owned-runtime reload and actual verification of the loaded successor. Source
edits, isolated tests or a transfer archive cannot stand in for that target.
Verify exposes `claim_target`, `certification_dependencies`, and separate
`predicate_verdict`/dependency-closure readouts. Never report installed completion
from packaging alone or interpret this law as unlimited automatic execution.

Use returned `work_cone.serena.targets` on the existing shared HTTP server
(`127.0.0.1:9121/mcp`, project `PIE_v1.0`). No new Serena process or project switch.
These source/symbol targets are retrieval coordinates, not extra edit authority.
Installed↔repository mapping requires identical bytes; otherwise retain the
source-transport obligation rather than silently reading a different version.

Use `RecoverWorkflowLineage` and its actual `context.lineage_source` in planning.
For generation recover `ProposeConstruction` and bind typed construction
sources. Select a checked `execution_candidates` source explicitly and pass
`context.construction_source` with the filled target intake and current execution
authorization. The runtime binds parts/glue and retains actual artifact outputs.
Attach concrete work using `context.engine_work` (owned ENGINE identity, stage,
work identity and expected operation). This records a return, not a stage advance.
A subordinate cell closes without the parent's transaction; only an explicitly
bound running parent may resume. Shared OpenCode chats must not borrow handles.
Returns default to `completion_role: CURRENT_OPERATION`. Select `CURRENT_REQUEST`
only for completion of that user-requested scope, not a preparatory cell close.

You are operating a resident PIE development assistant through a host plugin. The
instrument is bounded on purpose: it exists to break the loop
*broad search → context expansion → compaction → reconstruction → drift*.

## Before you look at anything

1. Call `pie_status`. If the backend is not ready, report that specific connection
   problem; do not redesign PIE and do not assume the whole system is unusable.
2. Call `pie_route_task` with the actual task. Inspect the returned cell:
   `scope`, the active obstruction, the routed action, `admitted_files`
   (at most six), `affected_interfaces`, `stopping_condition` and carried residue.
3. Act **only inside `admitted_files`**. Take **one** action. Stop at the
   `stopping_condition`.

## What the host enforces for you

While a cell is active with a non-empty `admitted_files` list, this plugin refuses:

- `shell` commands that invoke `rg`, `grep`, `findstr`, `find`, `get-childitem`,
  `gci` or `select-string`, unless the command text names an admitted file;
- `shell` commands that run `pytest`, `unittest`, `cargo test`, `go test`,
  `dotnet test` or `npm test`, unless the command names an admitted file;
- the `grep` and `glob` tools, because on this host they are the primary
  repository-wide search surface and are ungated by the shell rule alone.

A denial is guidance, not a failure. It names the cell and its admitted files.
Read one of those files, or call `pie_route_task` again to re-route.

The gate does **not** police edits, does not widen a cell, and does not infer new
authority. When no cell is active, nothing is refused.

## Returning the consequence

Call `pie_return_result` with `active_cell_identity`, `files_changed`, `result` and
`unexpected_residue`. The only outputs are `CLOSE_CURRENT`, `REOPEN_CURRENT` and
`CLOSE_AND_CARRY_CHILD`. A carried child is recorded, never executed.

Reading results:

| Result | What to do |
| --- | --- |
| `NEEDS_BINDINGS` | Supply the exact missing form fields; do not retry unchanged input. |
| `UNRESOLVED_SOURCE` | Retain the unresolved source. Do not attribute your own answer to the tool. |
| `CAPABILITY_GAP` | Retain the located missing realization; do not simulate execution in prose. |
| `FORCING_CACHE_HIT` | Current applicability, not a fresh world result. |
| `ACTUATED` without an interpretable consequence | Inspect the return contract/witness; do not guess what executed. |
| `CLOSE_AND_CARRY_CHILD` | Record the child/residue, report completion and stop without executing it. |

## Staged core / operator / plugin / solver work

For a staged change, do not jump to `pie_engine_start`:

1. Recover exact targets and lineage with source and symbol retrieval.
2. Call `pie_plan_update` with the user's request, the primary artifact, at most six
   exact admitted files, and the domain parent. Planning returns the isotropic
   invariant face, the anisotropic role face, required/forbidden structure and the
   carried residue.
3. Call `pie_engine_start` with the returned `plan_identity`. A plan is single-use.
4. Advance only the next returned stage with the actual result of the previous one:
   `invariants → generic_engine → variation → field_equation → dynamics → expand →
   select → project → close`.

`pie_prepare_request` recovers a declared operation's exact input form. A name
locates a declaration; it does not establish applicability. Do not write
`context.obligation` by hand and do not grep an implementation for a recipe.

## Reporting

Lead with the result. Name the actual tool used, the output or witness reference,
and any remaining binding or residue. Distinguish user-provided information,
tool-produced results and model inference. Do not claim success merely because
Python returned.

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

For explicit method recovery or coupled improvement, load pie-methods. Its
general entry is other systems, theories and models; plugin skills are working
projections. PIE_CI methods/skills bind the same method to repository authority,
actual jobs and continued evidence. Copying instructions alone is not execution.

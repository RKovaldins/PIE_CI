# Using PIE from a fresh LLM session

This is an operating guide for the installed PIE conjugate tool system. Use it without assuming access to earlier conversations. It describes the current interfaces; it does not add core laws or grant permission to execute unrelated work.

## What you are operating

PIE seats an admitted demand and its context in the current derivation field. The current invariants constrain that field. Recovery, sorting, construction, checking, execution and storage are parts of the same instrument, including the tools that let you interact with it.

The ordinary tool path is:

\[
\text{demand + source/context bindings}
\rightarrow\text{declared input form}
\rightarrow\text{typed request}
\rightarrow\text{forcing recovery or construction}
\rightarrow\text{executable contract}
\rightarrow\text{actual consequence}
\rightarrow\text{return and continuity}.
\]

Your job is to carry the user's demand through those interfaces. A name locates a declaration; it does not establish applicability. A route, proposed composition or convincing explanation is not a completed execution.

## First connection

1. Read the installed `pie-host-runtime` skill and the tool schemas exposed in this session. Follow applicable workspace instructions. Discover the actual tool names rather than assuming a particular client's MCP prefixes.
2. Call `pie_status`. Record readiness and the current core identity. A running backend alone does not demonstrate a particular tool path.
3. Call Serena's `initial_instructions`, then `get_current_config`. Use Serena for source and symbol retrieval whenever possible. If source access is needed, verify one small, exact query rather than indexing or reading the entire repository.
4. Recover the receiver's actual bindings: active project, plugin executable root, target repository and writable client data root. Keep these identities separate. Never derive executable locations from receipt storage, guess an AppData path, or copy another PC's absolute paths.
5. Recover an existing transaction or hook head only if this task continues one. Use `pie_hook_status` with the actual session identity; do not adopt an unrelated prior cell.

On the present Codex installation, Serena is one persistent Codex-owned HTTP server at `http://127.0.0.1:9121/mcp`, shared across chats and bound to `PIE_v1.0`. Do not launch a second stdio Serena, change its shared active project, or restart it merely to initialize a fresh chat. Other installations must use their verified receiver configuration.

If a service or native tool is unavailable, identify that specific connection problem. Do not redesign PIE or report that the entire system is unusable. Use an existing configured recovery mechanism within the user's authorization; disruptive shared-service restarts need approval.

## Calling a specific tool

Use `pie_prepare_request` with the actual demand and the explicitly requested operation. This applies to declared tools, pile construction, ENGINE and update gateways. You do not need a separately registered MCP tool named `Sort_2` or `Abstract_Y` to recover their declared realizations.

For example, a form-only query is:

```json
{
  "question": "Use ConstructPile. Recover its declared input form only, without executing it.",
  "scope": "pile_input_recovery"
}
```

Then:

1. Read the returned form, required fields and source bindings. If several realizations survive, compare their declared input contracts. Ask a targeted question if the available data cannot select one.
2. Fill `context.intake.values` from the user's supplied data or exact recovered sources. Retain the returned `schema_id` or `schema_ref`. Compute required hashes from current bytes. Do not invent values, predicates, historical traces or source hashes.
3. Follow the returned `next_action.tool` and `next_action.arguments`, adding only the requested missing bindings. If the next action is another preparation call, supply the missing values before repeating it.
4. Run an executable contract only when execution is within the user's request. `pie_execute_contract` requires `context.execution_authorized=true`. A user's request to build or run authorizes the normal scoped action; a form-only or explanation request does not.
5. Preserve the actual returned value, readout, `execution_witness`, output paths and residue. Return the action's consequence through `pie_return_result` using its active cell and transaction, not another cell's identity.

The installed catalogue is compiled from source declarations. It is not a list of interchangeable semantic guesses. Do not grep implementations to learn a routine invocation, execute a catalogue printer as the requested operation, or replace a requested operation with the universal translator because its name sounds helpful. Source inspection is appropriate when the task is to investigate or modify that implementation.

An empty CLI argument list uses that script's original defaults. It does not apply the script to the current prompt. Fixed historical workflows require their explicit opt-in and retain their original bindings.

## Filling forms without inventing the translation

`context.obligation` is the typed request used by forcing recovery. Ordinary intake is supposed to compile it from a declared form and its values. Do not manually write it to get past a missing intake edge. An already-existing, source-bound typed obligation may be reused as such.

The universal translator checks the admitted schema's grammar bridge and can produce candidate operation or document packets. A packet is not automatically a dispatch, proof or answer. Preserve any `unencoded_residue`; unencoded prose has not become a formal premise merely because you summarized it.

For a missing binding, retrieve the exact source with Serena or ask the user for the exact missing field. If no suitable domain schema exists, report that specific missing admission/translation interface. Do not fabricate a schema and treat its predicates as established source meaning.

Each operation has its own declared input shape. Recover that shape for the requested operation and supply its actual inputs. A missing source binding remains a missing source binding; a model-inferred answer does not become a tool result.

For pile building, recover `ConstructPile`. Its form admits a filled specification and source bindings through the existing constraint-pile factory. Preserve the produced pile, factory receipt and any open candidate fiber; a list of LLM-authored labels is not equivalent to that construction.

## Ordinary work and staged development

For ordinary bounded work, use the prepared form and the returned route/execution path. `pie_route_task` is the ordinary routing gateway. Its admitted files and affected interfaces belong to this request, not whichever paths happen to be familiar from an earlier conversation.

For a staged core, operator, plugin, solver or continuity change:

1. Use Serena to recover exact targets, relevant symbols and lineage. Bootstrap target discovery is not permission for an unrestricted repository crawl.
2. Bind current core/operator/pile hashes, the domain parent, and actual mapping/contract/source references. Planning context carries `primary_artifact` and at most six exact `admitted_files`. Dependency paths that invalidate a cache entry are not automatically files you may edit.
3. Call `pie_plan_update` with those bindings and the user's request. Planning produces the isotropic invariant face, anisotropic role face, required/forbidden structure, targeted involution and carried residue.
4. Start ENGINE with the verified returned `plan_identity`. A plan is single-use. Advance only the next returned stage with the actual result of the preceding stage:

   ```text
   invariants → generic_engine → variation → field_equation → dynamics
              → expand → select → project → close
   ```

5. Implement within the admitted boundary and run the smallest relevant witness. If a necessary target is absent, recover its exact identity and reopen planning rather than silently importing old task paths.
6. Return the consequence with the same transaction. Ordinary completion does not promote a core successor. Promotion requires the separate explicit update decision and its certification path.

`pie_begin_update` is the write-ahead alternative for a transaction that does not need planning/ENGINE. It is not a shortcut around a required staged plan.

Do not report an ENGINE stage as successful by submitting a description of what it would do. Specifications, dry runs and executed consequences are different objects.

## BRAIN, orchestration and storage

| Component | Operating responsibility |
| --- | --- |
| Serena | Exact source, symbol and reference retrieval. |
| Atlas and theory-zoo references | Locate retained ancestry and relevant admitted structure; coordinates alone do not establish applicability. |
| Contract and lemma cache | Retain methods/compositions, their forcing conditions, witnesses, dependencies and ancestry. Reuse follows current applicability checks. |
| Qwen lanes | Produce source-recorded derivation/construction candidates on the supported miss path; proposals alone do not authorize execution. |
| `pie-plugin-solver` | PIEplugin BRAIN's system/reference side, \(Z^P\). |
| `pie-solver` | PIEsolver BRAIN's mutable, recoverable domain side, \(Z^{S,d}\), with its own parent and memory. |
| Orchestration and hooks | Transport events, select authorized process edges and maintain transaction/continuation gates. |
| \(\Xi\) storage | Preserve receipts, parents, heads, returned consequences and carried residue across sessions. |

Keep system and domain models distinct:

\[
Z^P\text{ is frozen within the transaction},\qquad
Z^{S,d}_{k+1}=U_d(Z^{S,d}_k,\text{admitted data}).
\]

Their comparison is through the declared invariant interface:

\[
\chi_d(Z^{S,d}_{0})=H_t=\chi_P(Z^P_t),
\]

not an assertion that their structures are equal. Use `pie_brain_sync` for its supported alignment check. Do not swap the solver owners, reconstruct their bootstraps from prose or overwrite the system model with domain hypotheses.

The currently supported v0.35 system projection checks process/meta routing and description versus actual-return authority; it is not a complete solver encoding of every PIE law. Consult the actual model/version for a particular claim.

Process-level candidates go to the Sort/Gen paths; meta-level candidates go to the core-update path. A candidate's seating does not establish that its proposed process has already run.

## Reading results and stopping

| Result | What to do |
| --- | --- |
| `NEEDS_BINDINGS` | Supply the exact missing form fields; do not retry unchanged input. |
| `UNRESOLVED_SOURCE` | Retain the unresolved source/residue. Do not attribute your own answer to the tool. |
| `CAPABILITY_GAP` | Retain the located missing realization; do not simulate execution in prose. |
| `FORCING_CACHE_HIT` | Reuse the applicable contract through its execution gateway; this is not a fresh world result. |
| `PIE_TOOL_ROUTE_ONLY` or `SOURCE_BOUND_CONTRACT_NOT_EXECUTION` | Keep certification at its declared scope. |
| `ACTUATED` without an interpretable consequence | Inspect the defined return contract/witness; do not guess what executed from the label. |
| `CLOSE_CURRENT` | Report the completed bounded action and stop. |
| `REOPEN_CURRENT` | Report the scoped unmet obligation; only take an explicitly allowed, bounded mechanical correction. |
| `CLOSE_AND_CARRY_CHILD` | Record the child/residue, report completion and stop without executing it. |

A valid closure may retain exterior residue. Surviving residue does not itself authorize another action. A validated construction miss can enter the existing derivation path once, including `pie_derive_gap` where appropriate. This is neither an endless retry loop nor a rule to abandon work at its first correctable obstruction.

Hook guidance carries process state; it is not a new user request. A displayed atlas/Hessian form does not mean every greeting, explanation or documentation request belongs to those domains. Form recovery can finish with a form; it need not proceed to execution. For a real action, return its observed consequence rather than only narrating completion.

After restart or compaction, recover retained heads and source identities rather than rebuilding the story from memory. Keep raw receipt dumps out of working context; retrieve only the compact head and exact records required by the current task.

## Reporting to the user

Lead with the result. Give the actual tool/composition used, the output or witness reference, and any remaining binding or residue. Distinguish user-provided information, tool-produced results and model inference. Do not claim success merely because Python returned or a schema validated: invocation success and the requested domain result may differ.

For ordinary conversation, answer naturally. For tool work, execute the requested operation instead of writing an explanation that sounds like execution.

## Local references

Resolve these relative to the receiver's PIE v2 root, not the sender's PC:

- `Fin/codex_plugin_pie_host_v0_1/skills/pie-host-runtime/SKILL.md` — source operating contract; read the installed copy for live behavior.
- `piles/same_same_coordinate_grid_v0_1/ALL_TOOLS_EXPOSURE_UPDATE_v0_1.json` — retained all-tools exposure update and remaining gaps. The containing folder's role is PILE_COLLISIONS; its path was retained for ancestry.
- `runs/pie_all_tools_cold_proof_v0_1.json` — cold-client interface and execution checks.

Connection check on 2026-10-11: PIE reported READY; native Serena configuration and an exact symbol query succeeded. Recheck on the receiving session rather than treating this dated observation as permanent health.

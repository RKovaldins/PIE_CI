---
name: pie-understanding
description: Recover task-relative understanding from source-bound PIE packets when the user asks to recover meaning, compare receiver interpretations, continue an interrupted inquiry, or identify a missing distinction. Use the installed RecoverableUnderstanding operation; ordinary conversation does not request an audit.
---

# PIE recoverable understanding

For agent delegation or model-worker invocation only:

THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation are explicit-request-only. Ordinary scoped PIE work uses the installed tools directly. Authorization flags record the user's actual permission; they do not create it.

Enter from the user's current question or an obstruction encountered while
carrying that authorized question. Bind the receiver, requested distinction,
source versions, and permitted action before recovering a packet. An old chat,
an interesting inconsistency, or a packet's existence does not open new work.

Discover `RecoverableUnderstanding` with `pie_tools` describe, then recover its
current form with `pie_prepare_request`. The operation takes a source-bound
`case_source` with a path, whole-file SHA-256, and optional JSON pointer. Read the
returned case grammar; choose only its supported validate, recover, fibre, or
transport action. Supply the actual filled form instead of a caller-authored
`context.obligation`. Packet callbacks are fixed readout adapters; the native
entry does not accept arbitrary executable code.

Keep each channel's role and source binding through recovery. Preserve values,
explicit nulls, missing selections, withheld results, errors, and unresolved
relations separately. A hash mismatch calls for a successor source binding;
retain the old observation and its consequence instead of silently reusing it.
Retain alternatives when the available readout cannot select one.

When thought-gremlin and array packets occur together, use the gremlin's
task-relative pressure or question to determine the distinction being sought.
Use the array's realized source observations as evidence for that distinction.
Neither role confers authority on the other. Packet status, successful
validation, and a proposed next action do not establish that an external action
ran or that a claim was certified.

If the authorized question requests a semantic proposal, recover the current
`SemanticPacketProposal` form. Bind its source packet and separate current
generation authorization. The executor uses the resident Qwen slot and returns
an actual worker receipt. Carry that return as a proposal with its provenance;
describing a worker request or adding deterministic packet metadata does not
count as semantic generation.

## Existing gremlin bridge

Use the installed `runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_thought_gremlin.py`
with the plugin's runtime Python. Bind the existing owned gremlin directory and
port explicitly; `--directory` selects its persisted identity and access token.
The launcher reads `access_token.txt` itself. Never print that token or the
backend's per-boot packet-worker token. After an owned backend restart, its
bridge must use the current token file rather than a copied credential.

For an already submitted, source-bound task, use this command sequence. Replace
the placeholders with the current installed paths and owned bindings:

```text
<python> <installed-launcher> status --directory <owned-directory> --port <owned-port>
<python> <installed-launcher> packet-generate --directory <owned-directory> --port <owned-port> --request-file <generation-request.json>
<python> <installed-launcher> packet-status --directory <owned-directory> --port <owned-port>
<python> <installed-launcher> packet-continue --directory <owned-directory> --port <owned-port> --request-file <continuation-request.json>
```

Bind the current request's generation authorization separately from source
content. A generation request for the existing task has this shape:

```json
{"task_id":"<existing-task-id>","generation_authorized":true,"request_id":"<current-generation-request-id>","max_age_seconds":180}
```

The manager records actual gremlin activity, freezes source versions and
dispatches asynchronously. The initial acknowledgment does not establish model
completion. Inspect `packet-status` until the selected job has an actual worker
return. Preserve its receipt path/hash, original input, raw decode, errors or
withholding, validation and returned candidate ID. Stop on a failed, invalid or
stale packet and carry that obstruction into the user's inquiry.

The resident compact path asks the already loaded model's base view for semantic
synthesis and source selection under the shared adapter lock. The host binds
the frozen task, sources, channels and parent metadata to that response; those
fields are deterministic packaging, not model-generated understanding. The
receipt records that attribution, the task-relative input projection and its
omissions while retaining the full original packet and raw output. Recovery
does not promote the synthesis to verified semantic truth.

For the gremlin's bound `observe_recovery` receiver, copy the returned task's
exact role and family and bind a separate current continuation grant:

```json
{
  "candidate_id":"<returned-candidate-id>",
  "receiver":{
    "task_id":"<same-task-id>",
    "role":"<returned-task-role>",
    "family":"thought_gremlin_source_understanding",
    "available_channels":["synthesis","source_evidence"],
    "operation":"observe_recovery",
    "authorization":{"source":"CURRENT_REQUEST","task_id":"<same-task-id>","operation":"observe_recovery","grant_id":"<current-receiver-grant-id>"}
  },
  "feedback":[]
}
```

Issue that grant only when the user's current inquiry authorizes the bounded
observation. Inspect the actual continuation result, recovered channel statuses,
observation consequence and `successor_candidate_id`; a proposed continuation
is insufficient. To request another authorized generation, use a fresh request
ID for the same task and set `parent_candidate_id` to that returned successor.
This preserves actual consequences and feedback in the next packet's ancestry.

Restart retains gremlin identity, tasks, candidates, receipts and completed
consequences. It does not inherit current generation or receiver grants.
Reinspect status and source freshness, then bind current requests again. A job
or continuation marked `INTERRUPTED` preserves uncertainty about its return;
do not automatically repeat a receiving operation whose effects are unknown.

Continue only along an authorized, supported recovery edge. Report the actual
native result, its source/witness binding, the receiver-relative conclusion,
and the remaining distinction or residue. Stop when the requested distinction
is recovered or the returned missing binding requires user information. For
navigation handles, use the [present-arms skill](../present-arms/SKILL.md).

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

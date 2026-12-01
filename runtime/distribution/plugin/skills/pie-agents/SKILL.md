---
name: pie-agents
description: "THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools. Bind existing OpenCode chats, dispatch bounded work and recover sealed results using PIE's installed agent runtime and workspace contracts. Use for agent coordination, not to infer that missing spawn names mean no orchestration exists."
---

THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation are explicit-request-only. Ordinary scoped PIE work uses the installed tools directly. Authorization flags record the user's actual permission; they do not create it.

# Installed agent coordination

Use `pie_project_create`/`pie_project_state` for the Codex-managed project under
the receiver's `WORKSPACE.json` inbox/projects root. Declare bounded tasks, use
`pie_project_claim` for exclusive ownership and `pie_project_products` to locate
returned batches. These tools expose T07's project/ownership contracts; they do
not invent another work queue or certify a manifest's semantic claims. A host
location is not portable actor identity, and a contributor is not the claimant.

For contribution integration, create the project with current field-relative
`pile_ref`, `plan_ref` and `scaffolding` rows (task, planned part, interface,
destination). Task declarations may restrict capabilities, constraints and toy
tests. An old scaffold without these bindings is not a seated build plan; use an
explicit successor rather than overwriting it. Recover the complete record with
`pie_project_contribution(action="describe")`, then validate or submit as the
exact task's actor/session. Submit retains an immutable byte-bound validation
return visible through project state. `VALIDATED_AWAITING_COMPARISON` means the
source-bound comparison/Hessian return is still needed. Use the same tool's
`compare` action with the submitted `contribution_id`, a new `comparison_id`,
the exact claimant actor/session and current `comparison_source={path,sha256}`.
`describe` exposes the complete comparison face and arguments. The saved face
binds the same project/task/pile/plan/artifact/interface and an explicit mapping
from every original candidate identity or chart axis to declared constraint
hyperedges. Forcing consumes bound runtime contracts; Hessian consumes two bound
charts (contribution first), matching labeled axes/gauge/invariant and bound
parameters. Do not make up predicates or numeric charts from prose to fill it.
An absent face returns a located construction obligation. A present face runs
the existing forcing checker or matched-Hessian mechanism and saves immutable
`comparisons/<contribution>/<comparison>.json` beside the submission. Project
state exposes its hyperedges and whether inputs remain current. Excluded and
surviving candidates are distinct readouts; a Hessian delta is curvature of the
declared action, not a similarity score or a correctness certificate. Changed
sources require re-examination and a successor, not repaired hashes.
Neither validation nor comparison copies the artifact or certifies it. Keep research findings
and produced/found artifacts distinct. Do not infer semantic agreement from ID
membership or use a placement label as execution authority.

The native tools are `pie_agent_bind`, `pie_agent_dispatch` and `pie_agent_status`. They expose the existing OpenCode chat transport plus PIE's ownership/exchange/return discipline. Check these before looking for guessed spawn tools or rebuilding a coordinator. Binding creates no chat or model; Codex App tools retain control of Codex-native chats.

Bind the specific existing session to an owner, role and scope. Inspect the returned session location and installed onboarding contract. Dispatch only with the human's authorization to message that chat, a unique dispatch identity, assignment, explicit write scope and return root. Keep model/provider settings and separate Codex/OpenCode state unchanged. `resume=false` queues without requesting inference; use `resume=true` only when an authorized worker should run. Inspect actual acknowledgment; ambiguous delivery is not a reason to resend blindly.

Assignments must point to current PIE tools/skills and shared Serena cone targets. Identify inputs, expected products, permitted mutations and stopping boundary. Do not send an entire chat history or a generic review when an executable capability task is needed.

Workers claim their assigned task using exclusive create-new. Shared state, constraints, source hashes and sealed products coordinate independent lanes. Publish products with REPORT, CURRENT_STATE and an `exchange_packet.py`-verified manifest in the workspace's exchange/return root. Preserve claim ownership and immutable parents; a peer contribution is not claimant completion. Do not repair drift by replacing hashes.

Use `pie_agent_status` and the returned manifest to recover work. A dispatch acknowledgment is not execution; publication is not a PIE return; operation closure is not whole-plan certification. Recheck incident dependencies and bind actual worker consequences to the orchestrator's own ENGINE. Never borrow a worker's live cell or transaction handle. Missing return seats must identify the actual relation to construct, not trigger fabricated acknowledgment.

The installed protocol is `assets/PIE_AGENT_PROTOCOL_v0_1.md` relative to the plugin root. Receiver `WORKSPACE.json` supplies claims/inbox/exchange roots. The required folders, protocol and seal helper belong to the package/workspace manifests; they are not knowledge a particular chat must remember.

OpenCode chats share mutable backend state unless isolation is established.
Serialize stateful native work through the receiver claims root's
`OPENCODE_RUNTIME.json` lease; do not create a per-project lock that pretends to
isolate that same backend. Qwen generation additionally needs the shared
exchange root's exclusive `QWEN_LEASE.json`. Use current typed proposal sources
and the resident pair; never duplicate model processes. Occupied leases demand
a bounded pending record and independent work, not spinning or stealing.

After compaction recover the same project, claim, current cone, owned handles
and next boundary. Do not rerun completed work simply to manufacture a return
handle. Bind the precise existing chat with the runtime tool before dispatch.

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
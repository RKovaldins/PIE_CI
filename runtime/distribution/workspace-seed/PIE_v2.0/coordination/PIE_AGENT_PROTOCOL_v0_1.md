THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation are explicit-request-only. Ordinary scoped PIE work uses the installed tools directly. Authorization flags record the user's actual permission; they do not create it.

# Installed agent coordination contract

The project/ownership/publication mechanism is the generalized T07 cluster
successor. `pie_project_create`, `pie_project_state`, `pie_project_claim` and
`pie_project_products` expose it through native tools. The current receiver
WORKSPACE.json locates the inbox; Codex-managed projects live inside that inbox's
projects directory. Each project carries its tasks, claims, requests and owned
result batches. Project creation does not inherit sender sessions or locks.

Use `pie_agent_bind` to bind an existing OpenCode chat, an owner, a role and a bounded scope. The installed authenticated OpenCode CLI verifies that exact session. No new chat, model or server is created. Codex-native chat lifecycle remains with Codex App tools; this adapter does not pretend to control it.

Use `pie_agent_dispatch` with the binding, a unique dispatch identity, current human authorization, assignment, explicit write scope and result-return root. The installed runtime writes an immutable request before sending it and retains the server acknowledgment. `resume: false` queues the message without requesting an agent run. An ambiguous acknowledgment is not retried automatically. Reusing a dispatch identity with different work is refused.

An agent must use the installed PIE paths and one shared HTTP Serena. Begin with `pie_tools` and the relevant skill; do not reverse-engineer the repository to discover tools already declared. Resolve the current cone and exact source bindings. Do not borrow another chat's ENGINE/cell, mutate a shared model, or expand a task's write scope.

The workspace supplies claims, inbox and exchange roots. Claim ownership with exclusive create-new. Publish products, source/dependency hashes, REPORT and CURRENT_STATE; seal and verify through the packaged `exchange_packet.py`. A peer contribution does not transfer claim ownership. Source drift demands re-examination, not replacing a recorded hash. Preserve immutable parents.

Use `pie_agent_status` to recover the binding and dispatch records. Message acknowledgment, published files, a PIE operation return and task completion are different events. The orchestrator verifies current sealed results and binds actual consequences to its own work carrier before closing the task.

OpenCode chats share one mutable host backend. Stateful routing, cells, ENGINE
and solvers require an exclusive OPENCODE_RUNTIME.json lease in the receiver's
global claims root, not a separate project lock. Record actual owned handles;
release only your lease at a safe returned boundary. Qwen generation also uses
the existing exchange root's exclusive QWEN_LEASE.json. If occupied, record the
pending typed demand, observed owner and resumption point; do independent work
instead of polling or stealing. Use ProposeConstruction's current typed sources,
resident models, checked construction bindings and actual executor returns.

Serena uses the one shared HTTP server and current exact source cone. Initial
instructions and symbolic retrieval are required; no new stdio process, shared
project switch or broad scan. Byte equality or supported transport is required
before treating repository code as the installed implementation.

Compaction resumes the same project/claim/next operation. NEEDS_BINDINGS carries
the named missing relation and supported form; REOPEN_CURRENT reports its exact
affected object and reason, not an automatic retry or restart instruction.

# Request-bound Serena retrieval

Routed work already produces `work_cone.serena.targets`. The proxy now binds
that recovered cone before returning it to the coordinating LLM. The resulting
`source_retrieval` supplies a `cone_identity` and native `pie_source_query`.
Supply that identity and a literal text query, a symbol fragment, or
`mode: overview`. Do not copy or guess source paths into the query.

The runtime builds exact-file Serena calls, checks all source/counterpart hashes
before dispatch and again after retrieval, and uses only the existing shared
HTTP server and project. Each immutable handle carries its own cell and field;
there is no global last-cone selector. Changing the route does not change an
older handle's targets. Handles are read bindings, not continued cell/edit
authorization. New sources require a newly routed cone, not editing the old one.

This is retrieval enforcement for this entry point, not a security sandbox:
ordinary native Serena calls still exist with their existing path guard.
An empty/insufficient cone returns a construction obligation. An empty search
does not prove absence outside the cone. Automatic expansion is never granted.
Source discovery before a bound cone and interpretation of free-form requests
remain upstream PIE/coordinator work; this patch adds neither.

## Explicit deferred gaps: indexing and freshness

- `LSP_INITIAL_INDEX_NOT_CONE_SCOPED`: Pyright/Marksman can still load the whole
  configured workspace, including generated mirrors, before a scoped query runs.
- `LSP_FRESHNESS_POLL_NOT_CONE_SCOPED`: Serena's file-change notifier can still
  enumerate the workspace. Query byte-currentness is not global index freshness.
- Future work must scope initialization/polling while preserving cross-file
  references, on-demand expansion, cache identity and concurrent clients. Do not
  disable Markdown, mutate the shared project per request, or present this seam
  as a fix for those initialization costs.
- Future natural-language adapters remain separate realizations; this patch
  preserves their extension path but does not supply their semantics.

Acceptance: calls constructed from the routed cone, drift refuses retrieval,
independent handles remain isolated, no caller path/tool/endpoint override, and
live shared Serena answers. Native discovery needs a tool-list reload on install.

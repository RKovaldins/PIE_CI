# Codex-owned single Serena server

## Request-scoped cache integration v0.3 (2026-11-28)

Queued workers inherit their request's cache scope through ContextVar snapshots.
Literal text/document searches do not run unrelated language-server cache work;
symbol queries save only their suitable running server. Cache maintenance never
restarts a failed server. Targeted symbolic execution retains upstream recovery.
Initial indexing and cross-file freshness polling remain shared.

This fixes a measured failure in which a Python symbol was recovered, but a
subsequent inventory Markdown query and unrelated cache restart blocked its
return. The PIE source-query compiler now dispatches according to target role
and reports exclusions while validating the whole immutable cone.

## Read-only PDF and Word packs (2026-11-18)

The existing HTTP singleton supports PDF and Word `.docx`/`.docm` retrieval
through its ordinary overview, symbol and pattern tools. `document_packs.json`
declares the enabled packs; `pypdf==6.4.1` is required in the Serena environment.
Word uses Python ZIP/XML. Original page/part/paragraph anchors and source hashes
travel with the projected text. Empty/scanned pages, legacy `.doc`, corruption
and output budgets remain explicit outcomes. Editing binary documents is refused.

The packs execute on demand inside the original task dispatcher. Python and
Markdown retain their LSPs, JSON is not enabled, and the active project is not
changed. Deploy with the selected language/document installer, then use
`reload_owned_serena.ps1` to retire only the verified child of the existing
supervisor. Verify with actual MCP document calls after the listener recovers.

See `PIE_v2.0/architecture/LANGUAGE_INDEX_AND_DOCUMENT_PACKS_v0_1.md` for the
translator, exact corpus recovery, limits and repeatable update commands.

## Reliability integration v0.1 (2026-10-17)

`ensure_serena.ps1` now runs the versioned `serena_runtime_guard.py` using the
installed Serena environment. It supports Serena 1.7.0 on Windows x64 and fails
closed on other Serena versions; it does not rewrite `site-packages`.

- Symbol/text queries require a project-relative target. Root-wide queries
  return `BIND_SOURCE_TARGET`. Directory queries have a 128-file admission
  budget; split larger discovery into explicit sub-cones. This is a resource
  guard, not a semantic PIE applicability certificate. Bundled runtime mirrors
  require exact-file access rather than directory discovery.
- The dispatcher waits for real task completion, not a cancelled Future. A
  stuck worker beyond its configured timeout + 15 seconds retires the owned
  process (exit 75), so no second worker can race its LSP state or restart.
- The existing per-user mutex still owns one service. The supervisor checks
  Windows listener state without creating probe connections, retains generation
  logs, and restarts after three missing-listener observations. Query latency
  alone does not trigger a restart. An owned Windows job cleans LSP descendants
  even if the Python worker exits first. Restart budget: three, then stop.
- Codex and OpenCode keep the same `http://127.0.0.1:9121/mcp` connection and
  shared `PIE_v1.0` project. No per-client state or plugin core is merged.

Small checks: run `test_serena_runtime_guard.py` with the Serena environment's
Python; `check_clients.py` opens two independent clients and checks a rejected
root query followed by a working exact-file symbol query. The supervisor test
uses an isolated ephemeral port and deliberately removes its own listener.

Deployment copies only the launcher, guard and check script into the existing
singleton directory after backing up the old launcher. Rollback restores that
launcher and restarts the owned singleton; no cache deletion is needed.

The historical installation notes below describe the original launcher.

Installed on 2026-10-07 for this desktop only. No PIE core, pile, Claude config,
language-server settings, or symbol cache was changed.

- Project: `C:\Users\Administrator\Downloads\11D\FIIIIIIn\PIE_v1.0`
- MCP endpoint: `http://127.0.0.1:9121/mcp`
- Launcher: `C:\Users\Administrator\.codex\serena-singleton\ensure_serena.ps1`
- User startup hook: `C:\Users\Administrator\.codex\hooks.json`
- Codex MCP entry: URL only; no Serena command, args, or launch environment.
- Original config: `C:\Users\Administrator\.codex\serena-singleton\config.pre-serena-http.20261007-215530.toml`

The hidden launcher owner holds a per-user Windows named mutex throughout the
Serena process lifetime. Duplicate owners exit without starting Serena. HTTP
clients share one Serena agent and its active project; project state is not
isolated per chat. The service remains running after a client disconnects.

The SessionStart command invokes the ensure operation, not a second MCP server.
It emits the bare event-specific hook JSON. New hooks may require Codex trust
approval. App-level hook ordering and cold startup after reboot still need an
actual Codex restart check; these are not established by the manual hook test.

Verified before restart: two simultaneous independent HTTP MCP sessions each
listed 23 tools including `find_symbol`; four simultaneous duplicate owner
attempts exited and left one HTTP Serena launcher; warm hook output parsed as
SessionStart JSON. Config comparison confirmed all non-Serena settings unchanged.

Old stdio instances were deliberately not terminated. Restart Codex to retire
them and load the new URL connection. Eliminating duplicate starts does not by
itself fix the previously observed cache-save or cancellation stalls.

`check_clients.py` repeats the connection test without LLM API calls or semantic
tool execution. Runtime stdout/stderr logs live beside the installed launcher.

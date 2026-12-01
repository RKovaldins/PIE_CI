# PIE Host Runtime — OpenCode host plugin

Deployment update, 2026-10-16: see [DUAL_HOST_DEPLOYMENT_v0_1.md](DUAL_HOST_DEPLOYMENT_v0_1.md).
OpenCode keeps port 27631 and its own state; Codex uses port 27632 and its own
state. Both use the same installed bundle and existing Serena HTTP singleton.
This supersedes the shared-backend arrangement described historically below.

A port of the PIE desktop-app plugin (`PIE_v2.0/Fin/codex_plugin_pie_host_v0_1`, and
its Claude sibling) to **OpenCode**. It turns an OpenCode session into a bounded
PIE cell: before you look at the repository, PIE routes the task and returns at
most six admitted files, one action and a stopping condition. While a cell is
active, the host plugin refuses broad repository search and broad test execution.

The stated purpose is unchanged from the original:

> stop *broad search → context expansion → compaction → reconstruction → drift*.

## What is installed where

| Path | Role |
| --- | --- |
| `PIE_v2.0/Fin/opencode_plugin_pie_host_v0_1/index.ts` | plugin entrypoint |
| `PIE_v2.0/Fin/opencode_plugin_pie_host_v0_1/src/*.ts` | binding, backend, bridge, gate, dispatch |
| `PIE_v2.0/Fin/opencode_plugin_pie_host_v0_1/skills/pie-host-runtime/SKILL.md` | operating skill |
| `PIE_v2.0/Fin/opencode_plugin_pie_host_v0_1/opencode.binding.json` | **the only** receiver-local absolute paths |
| `opencode.json` (repository root) | loads the plugin; asks for shell so the gate can run |
| `~/.config/opencode/data/pie-host-runtime/` | OpenCode-owned writable state (backend run-root, xi heads) |

The plugin is loaded from the repository, not copied into OpenCode's data
directory, so the executable closure and the research object stay in one place.

## Host mapping: Codex → OpenCode

The Codex plugin uses a plugin manifest plus `hooks/hooks.json`. OpenCode has no
hook manifest, so each entry is expressed with the plugin API:

| Codex | OpenCode |
| --- | --- |
| `.mcp.json` server `pie-host-runtime` | one owned proxy process, bridged in `src/bridge.ts` |
| `.mcp.json` server `pie-plugin-solver` | `ctx.mcp.transform`, only when `register_solvers` is true |
| `SessionStart` command hook | `ensureBackend()` primed at setup |
| `PreToolUse` on `Bash` | `ctx.permission.hook("evaluate")` |
| `UserPromptSubmit` → `pie_hook_dispatch` | `ctx.session.hook("prompt")` |
| `PostToolUse` → `pie_hook_dispatch` | `ctx.tool.hook("execute.after")` |
| `PostCompact` → `pie_hook_dispatch` | `ctx.session.hook("compaction")` |
| `Stop` → `pie_hook_dispatch` | `ctx.event.subscribe` on the idle event |
| `skills/pie-host-runtime/SKILL.md` | `ctx.skill.transform` |
| `<PLUGIN_DATA>/backend` run-root | `~/.config/opencode/data/pie-host-runtime/backend` |

### Why the proxy is bridged instead of registered as MCP

The proxy (`mcp_proxy/pie_mcp_proxy_v0_1.py`) keeps durable transaction, plan,
engine and hook-thread state **per process**. Registering it twice — once for the
model, once for the plugin's own lifecycle dispatch — would fork PIE's write-ahead
heads. So the plugin owns exactly one proxy process and forwards the model's tool
calls to it. The Z3 solver servers are stateless workers and are registered
normally as MCP.

## The boundary gate

Ported from `hooks/pie_pre_tool_use_v0_1.py`, including its alias rules for
`admitted_files`. It denies, **only while a cell is ACTIVE with a non-empty
`admitted_files` list**:

- `shell` commands using `rg`, `grep`, `findstr`, `find`, `get-childitem`, `gci`
  or `select-string`, unless the command names an admitted file;
- `shell` commands running `pytest`, `unittest`, `cargo test`, `go test`,
  `dotnet test` or `npm test`, unless the command names an admitted file;
- in `shell+tools` mode (the default) also the `grep` and `glob` tools.

The third member is an OpenCode-specific addition, not a port. OpenCode replaces
Codex's `Bash` + `rg` with first-class `grep` and `glob` tools; without it the
port would gate the shell while leaving this host's primary search surface
ungated, which would make the plugin's purpose unenforced here. Set
`enforcement: "shell"` in the binding file for exact behavioural parity with the
Codex plugin.

The gate does **not** police edits, does not widen a cell and does not infer new
authority — the same boundary the Python original declared.

### Known conditional inertness (carried residue)

The gate is conditional on PIE's router returning a non-empty `admitted_files`.
`pie_route_task` frequently returns `NEEDS_BINDINGS` with `admitted_files: []`
first, and in that state **nothing is refused** — not by this plugin and not by
the Python original either (`if not admitted: return {}`). Verification of a
routing task on this receiver observed exactly that. Enforcement therefore
depends on PIE's routing, not on the host plugin alone.

## Choosing the executable bundle

This is the part that most needs care, because the repository contains **several
generations** of the plugin and they are not equivalent.

The bundle root is resolved in this order, and every candidate must declare its
executable closure (`runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/forcing_map.py`
plus the backend launcher) before it is accepted:

1. `<plugin>/runtime` — a self-contained snapshot, when the plugin ships one;
2. `bundle_root` from `opencode.binding.json`;
3. `PIE_PLUGIN_ROOT_BUNDLE` from the environment.

Version strings do **not** discriminate: every candidate advertises
`0.1.0+codex.20260928180854`, and the proxy's `SERVER_VERSION` is `0.7.0`
everywhere. The discriminator is `BUNDLE_MANIFEST.json → content_set_sha256`,
cross-checked against what the live backend reports as
`path_bindings.bundle_sha256`.

On this receiver, `opencode.binding.json` binds
`bundle_root` to the **installed** Codex plugin bundle, whose digest is
`cf0b7333e33e3bbe39b4b89547ca582f7f9ce85050d220113cdd3b06bccd2f82`. Two
independent sources agree it is the newest: its own `BUNDLE_MANIFEST.json`, and
the live PIE backend reporting the same digest with its `runtime_root` inside that
bundle. It is also the bundle that currently serves port 27631, so the OpenCode
plugin and the Codex app are executing the same code.

The repository snapshot at `PIE_v2.0/Fin/codex_plugin_pie_host_v0_1` is
deliberately **not** adopted: its digest is `3296ab7d…`, and three of its
`runtime/` files predate the current `pie_runtime` sources. Adopting it would
silently run an older closure.

## Receiver bindings

`opencode.binding.json` is the only file allowed to hold host-specific absolute
paths, mirroring `runtime.local.json` in the original. It declares:

| Field | Meaning |
| --- | --- |
| `python` | receiver interpreter for the launcher, proxy and solver workers |
| `repository_root` | the admitted writable PIE v1 field |
| `bundle_root` | the executable closure |
| `backend.host` / `backend.port` | default `127.0.0.1:27631` |
| `data_root` | OpenCode-owned writable state; default `~/.config/opencode/data/pie-host-runtime` |
| `enforcement` | `off` \| `shell` \| `shell+tools` |
| `inject_context` | push the active cell into the model's system context |
| `register_solvers` | also register the Z3 solver MCP servers |
| `tools` | `all` (13) or `core` (5) forwarded tools |

No path is inferred from a receipt, cache or storage directory. The backend is
adopted when healthy and is never killed; it is only stopped when this host owns
the process by a recorded `service-state.json` PID on its own run-root.

## Verification

```powershell
node --test .\src\cell.test.ts
```

13 tests pin the gate against the Python original's alias and regex behaviour,
including the case where the bare module name is *not* an alias — a limitation
that was verified against `pie_pre_tool_use_v0_1.py` rather than assumed.

End-to-end on this receiver: the backend reports `READY` on
`127.0.0.1:27631` with `run_root` under OpenCode's data directory and
`bundle_sha256 = cf0b7333…`; `pie_status`, `pie_route_task`,
`pie_prepare_request` and `pie_hook_dispatch` all return typed payloads; and
`pie_hook_status` reads back a durable thread
(`pie-hook::a6c7ad51fd8951f4c42ae6e6`, state `WAITING_USER`) written to
`data/pie-host-runtime/xi/events.jsonl`.

## Open items

- The `pie-host-runtime` patch was installed and its new request-aperture
  behaviour is observable live (`request_aperture_ab33273df8000868` carried in the
  `NEEDS_BINDINGS` detour). It is **not** certified: no full Colosseum or Hessian
  rerun has been performed since the patch.
- `Stop` dispatch depends on discovering the idle event name at runtime. The
  plugin logs every event type it observes once, so the mapping can be corrected
  from evidence.
- OpenCode's own loader logs `failed to load plugin … ctx.logger.info` for this
  plugin during reload. Setup completes (tools, skill, backend all work), so it
  appears to affect the reload path rather than the initial load. Not diagnosed.
- The `session.idle` and `prompt` dispatch paths were registered but produced no
  thread events for this session's prompts. Whether the hooks fire at all is now
  visible in the OpenCode log at
  `~/.local/share/opencode/log/opencode.log`.

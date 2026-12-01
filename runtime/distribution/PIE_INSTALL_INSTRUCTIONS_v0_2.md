# Install PIE: Windows, Codex and OpenCode

This package supplies one executable/model payload, both native host adapters,
the current workflow skills, and a fresh working field. It does not copy the
sender's sessions, claims, credentials, environments or Serena index.
OpenModelica is optional. The example is a demo plan only; in this situation
the user supplies local theory artifacts. No Meowniverse code/assets are included.

## Before setup

Install Python 3.12 x64 (including the `py` launcher), uv/uvx, Codex and OpenCode.
The current OpenCode adapter targets the native @opencode/cli 2.x API, including
the desktop application's CLI, not a different similarly named package.
Keep the extracted release together, e.g. C:/PIE. Network access is required to
install pinned Python dependencies, CPU Torch and Serena 1.7.0. This is not an
offline Python-environment image. Extra domain tools are not silently installed:
paper authoring requires orx and a working LaTeX toolchain; their live workflow
qualification remains in RELEASE_ACCEPTANCE.json. Linux is not qualified.

## Verify and configure

Check the ZIP's SHA-256 against its .zip.sha256 sidecar before extracting it.
Open PowerShell in the extracted directory containing setup.py:

```powershell
py -3.12 ./setup.py verify
py -3.12 ./setup.py configure --workers 3
```

Configure installs dependencies, binds the actual receiver paths and generates
workspace/PIE_v1.0 if it is absent. It does not start services, grant hook trust,
create agent sessions or register either app. To inspect the workspace before
dependency installation, run `py -3.12 ./setup.py workspace --workers 3` BEFORE
configure; do not run workspace again after configure has already created it.
Existing workspaces are never overwritten or merged. For another field use
--repository-root with its PIE_v1.0 directory. A preexisting field must contain
PIE_v2.0. Optional --reuse-python and --serena bind already installed dependencies.
Reconfiguration needs a fresh extraction, not overwriting a live installation.

No particular user name, drive, extraction directory or development checkout is
required. For example, to use separate paths (including spaces):

```powershell
py -3.12 ./setup.py configure --repository-root "D:/Research/My field" --data-root "D:/PIE data"
```

The field's name is your choice; its internal layout contains PIE_v2.0.
Configure writes receiver-local Python, plugin, data and field bindings. Keep the
extracted payload in place after configuration. To move it, extract and configure
a fresh copy. Historical research locators retain their provenance; they are not
installation prerequisites. A browser tunnel is optional and requires your own
tunnel identity and credentials; the author's connection is never distributed.

Agent delegation and model-worker invocation require an explicit user request.
Installing PIE or reading an example does not authorize either.

The generated field contains WORKSPACE.json, AGENTS.md, an architecture snapshot,
the populated demo plan, onboarding prompts and empty coordination directories.
It is not a full copy of the development repository. Runtime sources/models stay
in plugin/runtime; the runtime_source_index locates them without granting edit
authority or pretending a writable field counterpart exists.

## Start and install the native hosts

```powershell
py -3.12 ./setup.py start
py -3.12 ./setup.py register
```

Register adds the Codex marketplace. In Codex, install PIE Host Runtime from
PIE Transfer, approve its requested hook trust, and restart the app. Keep the
extracted release: receiver bindings refer to its payload and workspace.

Configure also prepares hosts/opencode/opencode.binding.json and
OPENCODE_CONFIG_ADDITIONS.json. Merge the latter's `plugins` entry into your
native OpenCode config (normally ~/.config/opencode/opencode.jsonc). Preserve
existing plugins/settings/secrets; do not replace your entire config with this
fragment. It names hosts/opencode/index.ts in THIS extraction, not a sender
cache, external MCP proxy or repository development path. Restart OpenCode.
Its native adapter registers the eight skills, PIE tools, both solvers and the
same explicitly bound HTTP Serena endpoint. Native registration still requires
an actual app reload check; writing the fragment is not that check.

Open workspace/PIE_v1.0 as the project in both apps so AGENTS.md and WORKSPACE.json
are visible. Codex orchestrates; OpenCode workers receive bounded assignments.
The onboarding prompts are under PIE_v2.0/onboarding. Worker count describes
roles/directories, not pre-created chats or autonomous background workers.

## Ownership and file locations

- Codex backend: 127.0.0.1:27632, receiver-data/codex (dedicated history).
- OpenCode backend: 127.0.0.1:27631, receiver-data/opencode (dedicated history).
- Serena: one guarded receiver-owned HTTP server, 127.0.0.1:9121/mcp.
- One shared installed code/model payload; no duplicate Qwen weights per worker.
- Field roots: plans, projects, evidence, runs, exchange, claims and inbox are
  explicitly recorded in WORKSPACE.json. Shared Qwen ownership uses the exchange
  lease; a worker must not steal another owner's lease or start its own model tree.

Later Codex session-starts use the receiver startup helper. The OpenCode native
adapter can request the same receiver Serena guard even when OpenCode opens
first. This is one ownership mechanism, not another stdio Serena. Occupied ports
with unmatched ownership are refused, not killed. Inspect the receiver logs;
never cure a connection miss by launching another singleton.

Generated-workspace CLI calls use the field as cwd and receive PIE_REPOSITORY_ROOT,
PIE_WORKSPACE_ROOT and PIE_PLANS/PROJECTS/EVIDENCE/RUNS/EXCHANGE/CLAIMS/INBOX_ROOT.
Explicit argv is preserved. Legacy scripts with source-relative or hard-coded
paths still require an explicit supported adapter/output argument; these are not
silently rewritten. Backend receipts and ENGINE heads remain host-local state,
not research outputs to copy into claims/inbox.

## Check real operation

In each restarted app, call pie_status and inspect its field/runtime/run-root
bindings. Confirm different backend ports/history and the intended shared code.
Call Serena initial_instructions then one exact cone-provided symbol query on
PIE_v1.0. Confirm all eight workflow skills and the separate system/domain solver
tools are visible. Native API connection is not proved by matching file hashes.

Read the demo PLAN.md under PIE_v2.0/plans/examples/tamagotchi-world, then use
pie-plan to create/save/reload a separate plan from your own artifacts. A plan
draft is not human acceptance or a build. For staged implementation, recover
lineage, use pie_plan_update and ENGINE, execute the bound work, and return its
actual consequence through its own live handles. Never borrow an expired cell.

Run one delegated sealed exchange, one supported Qwen construction/actual return,
and a restart recovery check before claiming the complete installed workflow.
RELEASE_ACCEPTANCE.json distinguishes measured scopes from unrun cases. Historical
receipts and synthetic source tests are not fresh-PC results or general scientific
validation. Declining OpenModelica must not disable any non-Modelica path.

# Install the PIE Windows transfer

This is a source-and-model transfer for **Codex on another Windows PC**. It
contains the executable PIE bundle, Qwen weights/adapters, custom MCP-Solver
source, distinct system/domain launchers, finished pile specifications, a
writable source field, calibration evidence, the operating guide and an actual
initial prompt. It does not contain a copied Python environment, Serena index,
credentials, sender receipts/locks or live solver mutations. Python dependencies
and Serena require network access during setup. OpenModelica, Julia, Factorio
and other independently installed domain applications are not included.

## 1. Extract and verify

Keep the ZIP and its `.zip.sha256` sidecar together. In ordinary PowerShell,
compare `(Get-FileHash -Algorithm SHA256 .\PIE_TRANSFER_20261011_v0_1_final.zip).Hash`
with the sidecar. Extract it to a short writable path, such as `C:\PIE`.
Do not run inside the ZIP. Keep the complete extracted directory together.

Install Python **3.12 x64**, the Python launcher, Codex and `uv` first. Then open
PowerShell in the extracted directory (the one containing `setup.py`):

```powershell
py -3.12 .\setup.py verify
```

This checks every transferred file against the transfer manifest. An unexplained
mismatch is not a successful installation.

## 2. Create receiver-local dependencies and bindings

```powershell
py -3.12 .\setup.py configure
```

Setup creates `receiver-data\python`, installs the recorded runtime dependency
versions and CPU Torch, installs **Serena 1.7.0** in receiver-owned UV tool/bin
directories, checks its version and recompiles the operation forms against the
receiver's actual bundled source. It does **not** edit global Codex configuration,
grant hook trust or start services. Downloads can be substantial; do not copy
the sender's virtual environment to avoid them.

For an already installed, working runtime and Serena, use explicit local paths:

```powershell
py -3.12 .\setup.py configure --reuse-python C:\PIE-runtime\Scripts\python.exe --serena C:\Users\Receiver\.local\bin\serena.exe
```

These are examples of receiver paths, not paths to copy literally from the
sender. Default project is `workspace\PIE_v1.0`; optionally pass
`--repository-root` pointing to an existing receiver PIE v1 root containing
`PIE_v2.0`. Existing project files are not overwritten. Optional `--data-root`,
`--backend-port` and `--serena-port` are explicit receiver bindings. Ports must
be distinct; defaults are **27631** (PIE) and **9121** (Serena).

`RECEIVER_SETUP_RECEIPT.json` preserves the parent transfer/bundle hashes and the
new receiver bindings. A new Serena project gets an exact receiver `uvx.exe` and
Python executable in its Python language-server command; existing project
configuration is preserved. Approve Serena's project trust if requested, since
language-server-specific settings are used only for trusted projects.
Configuration changes the prepared deployment, so later
`setup.py verify` checks the receiver bundle rather than expecting the original
distribution's mutable configuration bytes. Reconfiguration requires extracting
a fresh copy; existing installations/data are not silently overwritten.

## 3. Start services and register the marketplace

```powershell
py -3.12 .\setup.py start
py -3.12 .\setup.py register
```

The first command starts the **bundled** PIE backend and one persistent,
Codex-owned **streamable HTTP** Serena bound to the receiver field. It must be
running before the app connects to its MCP URL. Serena is shared across Codex
chats, not restarted per chat. The receiver owner holds a named mutex for the
server lifetime; an occupied port without matching ownership is refused, not
adopted or killed. Logs are under `receiver-data\serena` (or the chosen data root).

The registration command requires `codex` on PATH and executes the supported
`codex plugin marketplace add` command. If the desktop did not put Codex on PATH,
run that command with its actual executable path and this extracted directory
as the argument. Do not overwrite another user's `config.toml`.

Open Codex's plugin directory, select the **PIE Transfer** marketplace and install
**PIE Host Runtime**. Approve the plugin's requested hook trust explicitly.
Restart Codex, open the receiver's `workspace\PIE_v1.0\PIE_v2.0` as the project,
and allow its MCP connections. Disable conflicting old PIE/Serena registrations
explicitly; do not keep a second stdio Serena or another plugin with the same
server names active. Keep the extracted directory: the installed cache copy
still refers to the receiver's runtime and project/data bindings.

SessionStart uses receiver-bound Python to ensure both services after later app
launches. It only replaces an older PIE backend when the existing ownership
record matches. It does not stop arbitrary processes. If the first connection
happened before Serena was ready, reconnect the Serena MCP connection after
`setup.py start`; do not create another instance.

## 4. Verify the real connected system

In a fresh Codex chat, use the tools to check:

- `pie_status`: backend **READY**, correct runtime bundle and field roots.
- Serena `initial_instructions`, `get_current_config`, then one exact symbol
  query: correct `PIE_v1.0` project and working Python language server.
- `pie-plugin-solver`: seeded **system reference** `ZP`, not the domain parent.
- `pie-solver`: distinct **domain** `ZS` parent (50 items), its monitor and solve.

If a language server fails, inspect the receiver's Serena logs. The old handoff
documented failures of UV/minor-version discovery across redirected AppData
paths. Bind the receiver's actual `uvx.exe` and exact Python executable in its
Serena language-server settings if needed; never copy sender-specific AppData
paths. Marksman/other language-server failures are separate diagnoses.

Read `PIE_FRESH_LLM_INSTRUCTIONS_v0_1.md`, then paste the **whole task prompt**
from `PIE_INITIAL_PROMPT_v0_1.md`. It constructs a real calibration pile through
the gateway and returns the consequence. This is the acceptance test, not merely
an initialization or a printed tool catalogue. No user form needs filling in.

`CALIBRATION_EVIDENCE_INDEX.json` distinguishes historical embedded returns from
missing/deleted temporary files. The historical proof is preserved byte-for-byte;
its sender paths are provenance, not local aliases. Recover its embedded
`pile_actual_return.output`/factory records. Today's current declaration and
your new execution require their own witness. Save new calibration artifacts in
the receiver workspace, not over the historical proof.

## Ownership, recovery and boundaries

`plugin\runtime` is the versioned executable snapshot. `workspace\PIE_v1.0` is a
separate writable source field; large Qwen weight files occur only in the runtime.
`receiver-data` holds dependencies, Serena service state and startup data. Once
installed, Codex's `PLUGIN_DATA` holds the plugin's receipts/backend data. Never
infer executable source locations by walking upward from receipt storage.

`ZP` and `ZS` are different models; they compare through a typed invariant
interface, not structural equality. Domain mutations can be session-local:
save their exact replay/lineage through PIE before restart. A fresh domain
process loads its protected parent; that alone is not recovery of unsaved work.
The source-derived system projection is intentionally scoped, not a formalization
of every core law. Monitor outputs are guidance, not automatic promotion.

The ZIP contains local source/model licenses where supplied. Third-party runtime
libraries are installed from their distributions, not relicensed by this package.
Do not publish private source, models or receipts merely because they are zipped.

Relocated sender tests establish the recorded package-level observations. A
clean foreign PC's dependency installation, Codex trust/connection and fresh
calibration still require acceptance there. Simultaneous Codex/Claude operation
on one PC remains carried residue, not a claimed completed feature.

Packaging references: [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins),
[Serena HTTP operation](https://oraios.github.io/serena/02-usage/020_running.html).

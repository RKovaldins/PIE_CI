# PIE plugin executable/data bindings

Executable plugin components belong to this plugin root. The MCP entry points,
backend launcher, protected-Z3 implementation, universal translator, registry,
core/operator snapshot and required Qwen assets are bundled here. Relative MCP
paths resolve from this root; `PLUGIN_DATA` owns writable client receipts,
service state, caches and the Python environment. Neither AppData nor an index
file's parent chain is authority for finding executable code.

Caution: systems outside the user's system can break routing if they relocate
or virtualize AppData, substitute a plugin/data root, or keep an older process
alive after an update. This deployment rejects mismatched `PLUGIN_ROOT`, escaped
or absent bundled components, and missing backend source bindings. It does not
guess a repository from storage or silently fall back to the development tree.

`BUNDLE_MANIFEST.json` retains original source paths as provenance, source hashes,
deployed hashes, and the small packaging-only transformations. Those original
paths are not executable fallback locations or aliases. The bundle is a versioned
snapshot: rebuilding/installing is required to update it from the working repo.
`runtime.local.json` separately names the admitted repository field, if supplied.
That is a target/data binding, not an executable fallback. The bundled router
and protected implementation continue to execute inside this plugin. With no
repository binding the bundled PIE snapshot is the field. It does not silently
synchronize that separate working tree or import sender
solver history. External documents, worlds and independently managed domain
solver sessions remain explicit inputs, not copied process state.

Python with the Qwen libraries and the custom solver's third-party dependencies
is required. `runtime.local.json` records the receiver-local Python interpreter;
set `PIE_RUNTIME_PYTHON` to override it. Custom MCP-Solver *source* is in this
plugin; its original repository environment is not an executable requirement.

SessionStart replaces an older backend only when its PID matches this client's
saved service-state record. Other clients are never stopped. Existing receipts
are retained, even when the atlas must rebind from a development tree to this
bundled tree. A relocated install is tested separately from those live receipts.

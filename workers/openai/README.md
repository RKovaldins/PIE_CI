# OpenAI model frontend through PIE contracts

This source copy contains the existing PIE contract controller and subscription
frontend. It is separate from the deterministic OpenCode worker and from the
resident-Qwen alternatives worker. See [the worker lineage](../../docs/WORKERS.md).

Use the receiver's PIE Python with the versions in `requirements.txt`. Set
`PIE_PLUGIN_ROOT` to an existing installation, or use the repository-relative
plugin payload after completing its documented setup. No author-specific
installation path is required.

`python subscription_frontend.py --help` exposes its export/run/serve commands.
Export prepares a fresh receiver configuration; a model run requires the user's
current authorization and authentication. The demonstrated subscription route
uses the installed Codex client and ChatGPT sign-in. The retained API transport
in `pie_agent.py` has its separate API authentication and billing.

`python -m unittest discover -s workers/openai -p test_controller.py -v` from the
repository root checks the controller protocol with local source-bound fixtures
and mock HTTP. It starts no model session and performs no native work.

`SOURCE.json` records source digests and the receiver-path transformation.
Session transcripts, authentication files and private controller state are not
part of this source copy.

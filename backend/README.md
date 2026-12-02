# Backend source and its connections

The executable backend copy is in
[`runtime/distribution/plugin/runtime/PIE_v1.0`](../runtime/distribution/plugin/runtime/PIE_v1.0).
It is the source payload used by the existing plugin installer, rather than a
second backend with a separate release identity.

[`TOOLS.json`](TOOLS.json) lists every registered operation, its native intake,
registry position, implementation symbol and source digest. It also inventories
the executable script sources. Missing executable sources make export fail.
Caller-supplied research datasets remain inputs to those tools.

[`DEPENDENCY_MAP.json`](DEPENDENCY_MAP.json) marks the actual Python import sites
by source file and line, alongside the external processes. Package versions,
licenses, notices and optional components remain in the distribution's
[`DEPENDENCIES.json`](../runtime/distribution/DEPENDENCIES.json).

The source-admission and live-backend results are in
[`evidence/source-admission`](../evidence/source-admission/ACCEPTANCE.md).

The main connections are:

| Component | Source entry | Role |
| --- | --- | --- |
| Host MCP | `plugin/mcp_proxy/pie_mcp_proxy_v0_1.py` | Native callable forms and host transport |
| Backend | `PIE_v2.0/Fin/pie_runtime/development_assistant.py` | Resident routing, construction and execution |
| MCP-solver / Z3 | `plugin/runtime/tools/mcp-solver-v3/` | Typed constraints and plan checking |
| SymPy | `pie_runtime/thought_gremlin/recovery_kernel.py` and the affine model | Exact finite recovery and operation closure |
| OpenCode | `pie_runtime/thought_gremlin/opencode.py` | File and shell jobs for the non-LLM controller |
| Qwen / Torch / Transformers / PEFT | `factorio_factory/semantic_packet.py` and resident model services | Explicitly invoked proposal generation |
| OpenAI subscription frontend | [`workers/openai`](../workers/openai) | A separate model session whose tools come from PIE state |
| Lean / leanexport / Nanoda | `tools/PIE_colloseum_certify_thelean.py` | Optional scoped proof checking |
| OpenResearch / TeX | manuscript adapter and manuscript specification | Paper authoring and compilation |
| GitHub runner | [`integration/controller.py`](../integration/controller.py) | Admitted event execution and retained consequences |
| Source admission | [`runtime/source_admission.py`](../runtime/source_admission.py) | Consume existing core/collision/certification evidence for an exact Git tree |

Paths beginning `PIE_v2.0` are relative to the backend copy. Model binaries retain
the exact external archive/member bindings in [`SOURCE_ASSEMBLY.json`](../SOURCE_ASSEMBLY.json).

Reproduce the inventory with `python integration/export_backend.py --plugin
YOUR_INSTALLED_PLUGIN --repository YOUR_PIE_CI_CHECKOUT`. Receiver roots are inputs.

# PIE plugin dependencies

Original PIE software and associated documentation: MIT, copyright 2026 Ričards Kovaldins. Third-party components retain their own licences and notices.

## Bundled components

| Component | Licence | Retained notice |
|---|---|---|
| MCP-solver | MIT | [Licence text](third_party_notices/bundled/MCP-solver/LICENSE) |
| OpenResearch authoring adapter | MIT | [Licence text](third_party_notices/bundled/OpenResearch-authoring-adapter/LICENSE) |
| Qwen3-0.6B | Apache-2.0 | [Licence text](third_party_notices/bundled/Qwen3-0.6B/LICENSE) |

The model manifest pins the base weights, both adapters and training-lineage files by hash. MCP-solver retains its optional MiniZinc, SAT, ASP and LLM-client declarations in `DEPENDENCIES.json`.

## Installed Python runtime

Setup installs these declarations, plus **Torch 2.6.0 CPU** from the PyTorch CPU wheel index:

```text
transformers==5.16.1
peft==0.20.0
accelerate==1.14.0
safetensors==0.8.0
tokenizers==0.23.2
numpy==2.5.3
mcp==1.28.1
z3-solver==5.1.0.0
tomli==2.4.1
six==1.17.0
nest_asyncio==1.6.0
```

The JSON inventory records the observed transitive dependency graph, exact package versions, raw `Requires-Dist` declarations and retained licence files. The recorded sender Torch build uses CUDA; receiver setup explicitly selects CPU Torch. This graph is evidence of the observed environment, rather than a universal lock for all platforms.

## Document packs and optional features

Serena's document pack declares `pypdf==6.4.1`. The separately observed environments and static import audit expose reporting, numerical, rendering, solver-client and training-script dependencies, including their source locations. Unresolved local module bindings remain local bindings; they are not invented PyPI requirements.

## External tools

| Tool | Requirement | Used for / delivery |
|---|---|---|
| CPython | 3.12 x64 | Receiver setup and runtime; Receiver installation |
| uv / uvx | Available on PATH | Isolated Serena and language-server installation; Receiver installation |
| Codex | Desktop/CLI supporting local plugin marketplaces and hooks | Codex host path; Receiver installation |
| OpenCode | @opencode/cli 2.x native plugin API; source reference 2.4.1 | OpenCode host path; Receiver installation |
| Serena | serena-agent==1.7.0 | One guarded HTTP source-navigation service; Installed by setup |
| Pyright | pyright==1.1.403 | Python language server; uvx on demand |
| orx and LaTeX | orx-paper-compatible authoring and a working TeX distribution | Manuscript authoring/compilation; Optional receiver installation |
| OpenModelica | omc executable and domain-required Modelica libraries | Modelica experiments; Optional receiver installation |
| MiniZinc and backend solver | See bundled MCP-solver mzn extra | MiniZinc solver path; Optional receiver installation |
| Secure MCP Tunnel client | Compatible tunnel-client with receiver-owned tunnel identity and credential | Browser access; Optional separate installation; no credentials bundled |

Consult `DEPENDENCIES.json` for the complete recorded declarations, import audit, conditional solver extras, licence hashes and model bindings. Paths beginning `plugin/runtime/` identify files inside the extracted release. `third_party_notices/` retains licence texts recovered from the recorded installed environments. Optional integrations run only when selected and authorized.

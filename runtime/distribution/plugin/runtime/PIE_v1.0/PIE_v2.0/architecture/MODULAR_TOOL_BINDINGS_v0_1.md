# Rebinding existing tool scripts

Each script in the shipped tool inventory has a `<module>::REBIND` operation.
The operation executes the original script body or one of its public entrypoints
in an isolated invocation worker. Its source file stays unchanged.

## Discover the exact form

Use `pie_tools(action="list", query="<script name>")`, then describe the exact
identity. The response includes the ordinary input contract and:

- `rebinding_contract.source`: the script's current path and SHA-256.
- `rebinding_contract.entrypoints`: module execution and public functions.
- `rebinding_contract.ports`: source-derived data ports and their default expressions.
- `rebinding_contract.port_page.next_offset`: another bounded port page, when needed.
- `rebinding_input_schema`: the complete data-binding shape.
- `operation.rebinding.operation`: the whole-script rebinding entry point.

Page ports using the same `describe` identity with `offset` and `limit`. The
catalogue stores each source contract once, so function discovery does not repeat
the whole script's port table. Function/CLI calls also accept optional `bindings`;
existing explicit arguments keep their original meanings.

## Bind data, paths and readouts

Supply the actual tool's native intake through `pie_execute_contract`, with
`execution_authorized: true` under the current user's authority. A rebinding
invocation's values contain `arguments` and `bindings`.

```json
{
  "arguments": {"entrypoint": "__main__", "argv": []},
  "bindings": {
    "modules": [{
      "source": {"path": "tools/example.py", "sha256": "<current script hash>"},
      "values": {
        "global:INPUT": {"source": {"path": "evidence/new-input.json", "sha256": "<input hash>"}},
        "global:OUT_DIR": {"value": "runs/current-investigation"}
      }
    }]
  }
}
```

Port names above are schematic; select the names actually returned for the
chosen source. `global:NAME` identifies module data. `literal:LINE:COLUMN`
identifies a particular path literal, including one inside a function. Module
globals and local variables sharing a name remain distinct. Overlapping ports
require a single binding choice.

Values have one of these forms:

| Form | Operation |
|---|---|
| `{"value": ...}` | JSON data; strings remain data |
| `{"source": {"path": ..., "sha256": ...}, "read": "path"}` | Current source path; default source mode |
| Same source with `"read": "json"` or `"text"` | Read the current bound object or text |
| `{"callable": {"path": ..., "sha256": ..., "symbol": ...}}` | Explicit public source callable |
| `{"callables": {"axis": {"path": ..., "sha256": ..., "symbol": ...}}}` | Source-bound readout map |

Public function entrypoints accept `arguments.parameters` and
`arguments.positional`. Async and variadic functions run in the same isolated
worker. For an unchanged original script use `bindings: {"use_defaults": true}`;
legacy CLI calls retain their explicit original-default selection.

Bindings select data expressions, not replacement Python source. Imports,
function bodies, branches and declared stage contracts retain their source
identity. The worker checks selected module and input hashes before dispatch,
records bound/used ports and its control fingerprint, and returns actual output.
Nested importlib loads use the same invocation-local bindings. Later calls and
other clients retain independent module state.

## Full cross-lane construction

`CrossLaneRecoverableHessian` accepts:

```json
{
  "lane_sources": {
    "left": {"path": "evidence/lane-a.json", "sha256": "<hash>"},
    "right": {"path": "evidence/lane-b.json", "sha256": "<hash>"}
  },
  "parameters": {
    "hessian": {"STEP": {"value": 0.02}}
  }
}
```

The supplied objects must support the bound observation frame. Source-bound
readout maps and sector/group parameters let a caller state that frame; its
scientific adequacy belongs to the domain's verification obligations. The
original pair is available through explicit `run_original_workflow: true`.

The executable composition always requires:

`freeze/compare → transport → comparator/audit → matched Hessian`

Each stage retains its source, actual output hash and parameter binding. The
next stage checks the expected predecessor sequence and current object. A fibre
comparison returns a different object; it cannot complete a missing stage or
occupy the Hessian output port. Source invocation, full composition completion
and domain certification have distinct scopes.

## Coverage and verification

The catalogue's `rebinding_coverage` records the complete discovered inventory,
covered count and every uncovered source. `rebinding_contracts` retains the
source-bound per-script records, including scripts exposing only module bodies.
An invocation is authorized by the current task; rebinding itself grants no
model-worker, agent, deployment or publication authority.

The regression suite exercises new inputs/output paths, literal paths, local
shadowing, importlib dependencies, independent workers, stale sources, explicit
defaults, protected stage data, async calls, and all four native collision stages
on a new lane pair. Current run evidence is under
`PIE_v2.0/runs/all_tool_rebinding_20261128/`.

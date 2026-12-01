# Native construction preparation

`PrepareConstruction` closes manual template authoring before the resident
Qwen path. Supply `target_operation` (an exact installed composition identity)
and `target_values` (its filled native values). It calls existing `compile_intake`,
retains exact errors, checks runtime parts, and writes immutable typed templates
under the host's existing `run_root`.

    pie_tools describe target -> PrepareConstruction -> ProposeConstruction
      -> checked execution_candidates -> target intake + construction_source
      -> pie_execute_contract -> actual return

Use returned `construction_sources` unchanged under the shared Qwen lease.
Q_sys preserves constraints; Q_dom selects an admitted source. The existing
constructor materializes that source; the executor consumes retained parts
rather than substituting the default composition.

Model-facing source coordinates are short (`construction-source-0.json`, etc.)
and local to one invocation. The returned `admitted_source_coordinates` retains
the actual path/SHA map. A coordinate can resolve only to an already admitted,
current source; the materializer retains that source in the actual output.
This avoids spending the decode budget repeatedly copying host prefixes/hashes.

Preparation invokes no target or model. `preparation_processed` means a
structured result returned. Success is `CONSTRUCTION_TEMPLATE_PREPARED`.
Missing values retain the target's actual fillable intake. New laws, producer
selection by an action, and arbitrary code generation need their own construction.

The observer example supplies archived R and computes R=e*Pi, g=e^T*eta*e.
Scale changes and orientation reversal retain the ratio 2. The live paired
Qwen witness establishes source selection, checking and actual execution.
It does not establish independent discovery of the supplied producer matrix.

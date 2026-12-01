# Parameter construction and finite reference decisions

`ConstructResponseProducer` instantiates the recovered archived equation

    R_clean = orientation * diag(Lambda/zeta, Lambda/zeta, Lambda).

The source-bound parameter case contains the archive equation source, exact
Lambda/zeta variants and an explicit chart, index bridge and frame metric.
It contains no R matrix. The constructor writes an immutable geometry case
under the existing host run_root and returns its actual `case_source`.

`ConstructResponseGeometry` joins that constructor to existing ResponseGeometry.
The second step consumes the actual generated file and computes e and g=e^T eta e.
In the packaged spatial identity chart the ratio is zeta^2. Changing zeta changes
the output; Lambda scaling and orientation have their separately computed effects.
This executes an archived rule, not the variational action selecting that rule.

Discover the new parameter-only case through ObserverMechanismExamples. The full
case grammar is on both native declarations. To exercise resident generation:

    PrepareConstruction(target_operation=ConstructResponseGeometry, target_values)
      -> ProposeConstruction(returned construction_sources)
      -> target_intake + retained execution_candidate.context
      -> pie_execute_contract -> actual constructor and geometry results

## Corrected Qwen boundary

Previously both roles emitted complete free-form GuardFace records; Q_sys could
drift into an unrelated path and exhaust its budget before closing JSON.
The explicitly marked construction-reference domain now has a compact finite
response language. Q_sys can preserve declared witnessed edges or withhold;
Q_dom can propose any admitted source index or withhold. No source is selected
by the decoder. With a single admitted source, the remaining choice is to propose
it or withhold. General guard emission outside this domain remains unchanged.

The existing finite token trie bounds syntax. The raw compact choice and model
token provenance are retained. Role metadata, empty world predictions, the role
basis vector and the mapping from source index to bound reference are deterministic
expansion, explicitly marked in decode_provenance. They are not claimed as model
discoveries or independent physical predictions. Actual checker/executor authority
and source-currentness checks remain downstream. Model weights are unchanged.

# Structural grounding for a new pile

`ConstructPile` now has two structural entry routes, separate from provenance:

- Bind `specification.structural_family_source = {path, sha256, scope}` to an
  existing checked construction.
- Or supply `specification.primitive_family_request` with a nonempty `scope`
  and `output_directory` inside the configured writable receiver field.
  Optional `variation_categories` selects variants actually produced by the
  current operator. Unknown labels are refused, not interpreted by the LLM.

For no known historical ancestor, explicitly use `historical_parent_epoch: null`.
Do not invent an epoch, substitute a category name for ancestry, or fill in a
historical parent merely to satisfy a gate. Ordinary historical-parent input
continues to work. Providing both structural routes at once is refused.

The runtime reuses `current_operator().generate_primitive_paths()` and its
evaluator. The six supplied definitions are retained as description constituents,
not treated as six mutually exclusive kinds of object. Variations affect their
candidate scaffolding. No second generic ENGINE or new universal taxonomy is
created. The existing ENGINE may carry this operation and its actual return.

The output contains categories, serial/parallel histories, selected and unselected
split branches, partition/splitting/count differences, common start/stop states,
source bindings, and explicit residue. It is saved as a content-addressed JSON
artifact, replay-checked, and returned to the existing pile factory.

The currently supported variations are canonical, overscaffolded, underdomained,
recovery_gap, throne_collapse, and parent_child_collapse. The current full bank has
31 candidates; no caller-specified count is forced. Canonical-only selection keeps
all six constituent definitions. The evaluator's finite record distinctions are
not a proof of domain behavior, a complete new description, or arbitrary
scope-to-new-domain family generation. Those require their actual bindings.

`produced_artifacts` and the factory source snapshot retain actual output bytes.
Generation/structural grounding does not certify a scientific model, execute a
descendant, promote the core, or establish historical ancestry.

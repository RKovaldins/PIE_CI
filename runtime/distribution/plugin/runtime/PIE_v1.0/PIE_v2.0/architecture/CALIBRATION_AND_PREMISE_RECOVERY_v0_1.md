# Calibration and retrospective premise recovery

Native entry points: `CalibrationExamples` and `CalibrateReadout`, discoverable through `pie_tools` list -> describe -> prepare -> execute. Implementation: `Fin/pie_runtime/calibration.py`. Scientific and philosophical scope is seated by `piles/calibration_and_premise_recovery_v0_1/PILE_SPEC_v0_1.json`; the complete attributed discussion and correction chain are preserved there.

## What the mechanism does

A familiar object calibrates interpretation of an existing operator. Its actual source-bound transformations reveal conservation, different closure under preserved identity, and what the current aperture leaves unread. The calibration can teach an LLM or human how to read PIE before applying that reading to unfamiliar material.

The outward research target is hidden descriptive premises behind prior reasoning. Given C_object and C_chosen entails P, examine whether P still follows on an explicitly constructed face retaining C_object and varying C_chosen. The current implementation ablates named, attributed non-evidence premises through the existing forcing checker. A countermodel witnesses conditional dependence. It does not automatically determine that a premise is a preference, interpret an unstated scientific claim, or refute a whole theory.

User-provided hypotheses include: recognition expects correct solutions to present familiar, organizable fingerprints; inadequate recognition may be mistaken for impossibility; scope and admissibility rules may carry descriptive preferences; scientific inquiry may revise them. The user's belief in a coherent unified explanation is preserved without treating prior scope, frozen formalism or recognition rules as universal necessities. No prevalence of these errors is asserted.

## Contract and supported faces

`CalibrationExamples` consumes an empty values object and returns loaded-runtime absolute SHA-bound case sources. These are receiver-local bindings generated from bundled files, not sender file references. It also returns the complete `case_forms` grammar.

`CalibrateReadout` consumes `case_source: {path, sha256, pointer?}`. The bound JSON object has `schema: pie-calibration-case-v0.1`, `question`, and `kind`. Nested case-directory sources begin `./` and may not escape that directory. Arbitrary other files require their explicit source bindings. No directory crawl, project switch, or automatic external-source discovery is performed.

- `finite_components`: `model_source` binds a JSON model with `components` (state -> distinct finite atoms), `recurrent_cycle`, `boundary_cycle`, and `element`. This insertion face requires deleting the one extra boundary element to recover the supplied recurrent trajectory. Optional integer cyclic `transport` is `{offset, modulus}`. `unread` carries unencoded properties. The `music_chord_observation` adapter reads the bundled original tab-derived `source_facts`, constructs 12-TET triads, and uses the declared recurrence/boundary selection. It is not an audio analysis or automatic proof of unique minimality.
- `chart_transport`: `left` and `right` use existing `source_chart` bindings `{source:{path,sha256},pointer?}`. Optional `left_transport`/`right_transport` use existing `transport_chart`; that mechanism checks the invariant-covector law. Typed axes, gauge and invariant must match after transport. Equality is exact on this supplied common face; it is never silently globalized into whole-object identity.
- `premise_dependence`: `request_source`, `candidate_sources` (1-64), and `variations` (1-8). The request is the existing finite ForcingRequest. Every premise in field/formal/context/constructor_constraints additionally carries `id`, `role`, and `source.pointer` selecting a source record with the identical `expression` and `role`. Roles: evidence, descriptive_choice, hypothesis, interpretation, unknown. Each variation is `{id, remove_premise_ids}`. Evidence cannot be removed by this operation. Goal, encoded observations, candidates, scope, gauge and invariant stay fixed. A hypothesis role never proves its premise true. Explicit source-bound alternative scopes require their own cases and a lawful comparison transport; this ablation does not pretend to generalize scope automatically.

## Actual composition and returns

Bound request -> recover source/question -> evaluate finite reads, chart transport, or existing `forcing_map.recover` -> carry readout/construction/residue. Every stage consumes the actual preceding returned object; evaluation rereads the case bytes. `calibration_processed` reports completion of the readout path, including a located obstruction. It is not a successful scientific verdict. Missing/invalid faces carry required inputs and `object_refuted: false`; no new investigation is authorized automatically.

For the musical S3, N_recurrence=0, N_boundary=1, N_interface_gain=7/10. The 7/10 is explicitly the sum of the two inserted-edge Jaccards minus the direct-edge Jaccard (1/2 + 1/5 - 0). It is a component-overlap readout, not an elegance score or perceptual measurement. The zero baseline is universal only over these declared reads. The original null/readout snapshots remain evidence; fresh results are new executor returns.

## How to interpret and use it

PIE's witnessed distinctions and equivalences may correct the human classification brought to a comparison. Do not test this by installing that same prior classification as the required answer. Preserve what the common face actually establishes and the source of each premise. A representation failure does not establish that its object is absent or impossible.

Preserve scientific exploration's freedom: keep the actual move, predecessor, retained evidence, consequences and open justification. Do not turn this into a mandatory freeze-before-discovery ritual. The retrospective question is which hidden premise made an earlier conclusion appear necessary. Do not reverse it into necessity-demoted-to-preference, redirect it into testing the user/PIE, or manufacture an unrequested elegance/necessity investigation.

For a staged investigation, use the existing lineage -> pie_plan_update -> ENGINE carrier. Execute only currently authorized work. Installation requires the source/module, regenerated deployed registry, examples, skills and manifest to ship together; source-only tests are not loaded-host verification.

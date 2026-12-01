# Assisted plan authoring — local working prototype

## Source-shaped authoring candidate (2026-10-17)

Repository operation `AuthorPlan` now declares two ordered components:
`recover_planning_inputs` -> `derive_planning_draft`. The first calls the
existing `recover_workflow_lineage`; the second rechecks that exact result and
derives candidate steps, dependencies and interfaces from its current declared
components. Resident/joint obligations come from the bound pile, not a
caller-authored step template. Different selected operations remain separate
candidate compositions: this does not synthesize missing cross-operation glue.

The coordinating LLM supplies attributed user quotes (`U_` IDs), interpretation,
candidate operation selection and optional recorded resident/hyperedge coverage.
Those correspondences are not semantic proofs; uncovered conditions remain
visible, including user demands not justified by a recorded correspondence.
Candidate work is never executed by authoring. This is a real source-recovery
to-draft join, **not a complete autonomous plan generator or adequacy checker**.

The repository CLI can consume that same request and save the resulting packet:

```powershell
python Fin/tools/run_pie_assisted_plan_v0_1.py --root .. from-pile --request <request.json> --output <new-root-relative-document-version>
```

Request fields: bound root-relative `pile_source`, `operation_ids`, `title`,
`intent`, `summary`, attributed `user_inputs`, optional `coverage` rows containing
`operation_id`, `resident_ids`, `hyperedge_ids`, and `open_questions`. The declared
tool form exposes those shapes. A source-derived request refuses handwritten
`steps`/`constraints`; changing actual source interfaces reopens saved context.
The old `draft` command remains an explicitly manual scratchpad mode.

This implementation/declaration is a **repository update candidate**, not an
installed gateway. Deployment to both host bundles and receiver verification
belong to the shared update after candidate qualification. Raw recovered lineage
retains runtime-store bindings; do not claim L2 portability of that dependency
closure merely because the document's local sources use relative paths.

The independent retrieval lane is checking the remaining source/theorem
composition beyond this bounded implemented join. Its findings may refine it;
the existing core/pile authorities are unchanged.

### Coordinated update preparation and local witness

On 2026-10-17 Codex dispatched the idle lanes before this implementation:

- Newer OpenCode T07 lane: isolated corrected portable-cluster successor and
  `UPDATE_CANDIDATE_MAP.md`, reproducing the older lane's reported path-detector,
  member-set and capability-floor discrepancies before correction. Dispatch
  `msg_149e02e2d0016cIKUck6Q3Xqxu` to session
  `ses_eba4b579cffd7Gm1OZiCYKbZHW` was admitted with resume requested.
- Dedicated retrieval lane: `MATH_PLANNING_002`, including a parsed successor to
  the malformed evidence JSON and the remaining core-cited planning sources.
  Dispatch `msg_149e036cd001afX4Qt3hc01W1K` to session
  `ses_eb666447affeJ651d2YJBrLn4K` was admitted with resume requested.
- Older DeepSeek lane: not interrupted or redirected. Its ongoing peer review
  and evidence qualification remain independently attributable.

Local verification command: `python Fin/tests/test_assisted_planning_v0_1.py -v`.
The source-shaped implementation run exercised 18 checks: 17 passed, one
Windows symlink-creation case skipped. The actual catalogue-component test uses
the declared executor twice, recovers two real repository operation declarations
against a labelled synthetic demand, saves a new document, and reloads the exact
packet. This is not a live installed MCP `AuthorPlan` witness, a meaningful
domain-plan adequacy certificate, a Qwen generation witness, or completion of
T07/R6's entire contract.

Integration gate: consume qualified immutable worker successors; keep historical
receipt integrity distinct from live-reference applicability; compare the
combined candidate against the unchanged requirements; then deliberately build
and install a shared bundle with independent host state and recheck fresh
clients. Full-install closure remains separate, with only OpenModelica optional.

The user talks; the coordinating LLM fills the scratchpad. This helper checks
its references and saves the resulting plan. It does not generate a plan from
arbitrary prose, decide the user's goal, prove entailment, or execute a build.

Real example input: `runs/assisted_planning_document_v0_1/DEMAND_PACKET_v0_1.json`.
It preserves actual user quotes, attributed constraints, exact source bindings,
proposed interfaces/checks, open decisions and the complete-package requirement.
The domain construction form's 9–11 component/interface/assembly structure is
an example; its chemistry is not hard-coded into this authoring format.

## Use

From `PIE_v2.0`, with an available Python:

```powershell
python Fin/tools/run_pie_assisted_plan_v0_1.py --root .. draft --packet runs/assisted_planning_document_v0_1/DEMAND_PACKET_v0_1.json --output PIE_v2.0/runs/assisted_planning_document_v0_1/example_v0_1
python Fin/tools/run_pie_assisted_plan_v0_1.py --root .. load --document PIE_v2.0/runs/assisted_planning_document_v0_1/example_v0_1
```

`draft` writes one human-facing `PLAN.md` plus `context.json` and `RECEIPT.json`
in a **new** version directory. It refuses an existing output and invalid/stale
anchors. A successor can bind a `parent` context source; the old version stays.
This is not native `ConstructPile` output and must not be passed off as one.

`load` checks saved product hashes and current referenced sources. Changed
external sources return `REVIEW_REQUIRED` with exact incidence while retaining
the old interpretation; altered saved products are rejected. Relative bindings
support relocation by changing only the declared root. No automatic hash repair.

## Human review without compulsory document reading

Present the saved summary, relevant source/context and unresolved choices in
conversation. The user may explicitly accept that interpretation without
reading every line. The assistant records the actual acceptance statement in
a source artifact and supplies its path/hash binding to `review`:

```powershell
python Fin/tools/run_pie_assisted_plan_v0_1.py --root .. review --document <root-relative-version> --mode summary --statement <binding.json> --output <new-root-relative-review.json>
```

The review event binds the exact context, presented summary or full document,
and reported user statement. `load --review <review-binding.json>` recovers
that event with its context. Silence, writing the document and plan SAT are
not acceptance. Identity remains caller-attested, not cryptographically
authenticated. Acceptance **never** toggles `execution_authorized`.

The assistant, not the human, fills fields and computes bindings. Keep source
claims, user intent, assumptions, interpretations and evidence claims distinct;
the helper verifies their recorded references, not their semantic truth.

## Existing PIE composition and current boundary

Use pie-pile/plan/build/verify/update/certify as the work demands. A one-document
draft does not require cycling every research stage. ENGINE can carry authoring
inside a larger task. Executable staged planning still uses recovered lineage
and `pie_plan_update`; source references in a saved document are not executable
ancestry or runtime contracts. Use Serena for exact incident code, and the
existing Qwen constructor path only where a typed proposal domain is admitted.

Current implementation is the **repository CLI/module**, with local tests and
an actual saved/reloaded example. It is **not yet a deployed native PIE gateway**.
Later registration must expose this exact input/output contract and retain the
same review/authority distinctions, rather than making a new label look executable.

The required full-install bundle remains future release work. Only OpenModelica
is optional; this prototype does not establish package completeness or licenses.

## Recovered construction boundary — 2026-10-17

This section records source inspection, not a completed planning implementation.
The existing formatter remains provisional; registering it under a planning
name would not supply the missing construction.

### Two objects, not two competing definitions

The core declares `K_b : ConstraintPile` and `P_b : ImplementationPlan`, then
requires tracing demand -> contract -> operator -> executable tool -> ancestry
and comparing the recovered plan with its pile. See
[`TYPED_OPERATOR_RING` lines 17–20 and 48–55](../../core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt).

`pie_plan_update`'s `_compile_conjugate_plan` is a concrete transaction/carrier
realization. It retains the request hash and lineage, fixes core/operator/pile
anchors and ENGINE order, and builds four fixed authority-role pairs. Its Z3
model asserts the typing/invariant/residue Booleans and checks its encoded
role involution. It does **not** derive a demand-specific work graph, executable
step interfaces, or the semantic sufficiency of the recorded lineage. Preserve
this carrier; do not call its scoped conjugacy result a general planning proof.

Sources: `Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py`,
`_validate_planning_lineage` lines 1330–1343 and `_compile_conjugate_plan`
lines 1354–1535, inspected through Serena. Source SHA-256:
`31563f7dc23de0cf39850d0b846ae20d1ad26faebe82d8e2197b260712a037bb`.
The legacy lineage validator checks nonempty arrays; the separate recovered
`lineage_source` path must not be confused with that legacy check.

### Composition is essential, not optional form decoration

The core explicitly cites Theorem 10 sections 2 and 8:

\[
\Phi_\Lambda=\operatorname{Compile}\circ\operatorname{Comp}
\circ\operatorname{Rec}\circ\operatorname{Sort}_2\circ\operatorname{Gen}.
\]

Recovering the roles without their order and compatibility recovers a catalogue,
not the law. Thus a list of skill titles, executors or document sections cannot
stand in for the construction the user requested. This is a conditional source
law, not evidence that every realization is already implemented.

Source: [Theorem 10](../../theorems/THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md),
sections 2, 5, 8 and 10; the complete source was read after recovery of the
core's explicit citation.

Ratio Construendi sections 13–14 supply the developmental distinction:

\[
\rho\to\operatorname{GenerateCondition}\to\operatorname{Admit}
\to\operatorname{Attach}\to\operatorname{Intersect}
\to\operatorname{ClassifyFiber}\to\operatorname{Compile}
\to\operatorname{Perturb}\to\rho'.
\]

It requires locating the unresolved distinction/aperture, independently grounded
conditions, typed hyperedges, survivor classification, a sufficient basis, and
comparison against the frozen parent. Section 23 keeps each generation acyclic
while allowing append-only successor generations. None of this requires a
human-facing document to repeat the complete genesis or all ENGINE stages.

Source: [Ratio Construendi](RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md),
sections 13, 14 and 23. `construct_forced_generator_g_v0_1.py` is a particular
architecture construction realization; its name alone does not establish a
generic conversation-to-plan executor.

### The join to construct next

The following is a source-motivated implementation demand, **not an already
executed composition**:

\[
\text{attributed conversation + bound sources}
\to K_{\rm demand}
\to\text{recovered candidate compositions with ordered interfaces}
\to\operatorname{Compare}(K_{\rm demand},P_{\rm candidate})
\to\text{reviewable draft + alternatives + located open seats}.
\]

The coordinating LLM contributes interpretation and unresolved design work.
Existing pile/recovery/construction/comparison mechanisms must perform their
actual admitted work. A retained reference or a nonempty step list cannot be
silently promoted into an executable composition or semantic proof. If a
required operator lacks an applicable realization, preserve that exact join as
open rather than inventing a tool combination.

The current helper can render this returned structure and preserve review
events. It must not prescribe the structure and then claim to have derived it.
The transaction plan/ENGINE carries a larger authorized change when needed;
automatic execution, all-stage traversal and build authority are not mandatory
features of authoring one document.

### Retrieval contribution qualification

The `MATH_PLANNING_001/batch_001/REPORT.md` contribution supplied useful exact
source locations. Report SHA-256 at inspection:
`6d46e3dbfd5741d7c0e94c2072f7b26f15f240f7ed38aabeb08333ef6cafd883`.
Its claim equating the general implementation plan with the concrete conjugate
carrier is not adopted. Neither is its conclusion that every helper must itself
run ENGINE or acquire execution authority. Its categorical-absence statement
does not establish repository-wide absence from a bounded Theorem 8 reading.

The supplied `EVIDENCE.json` failed JSON parsing at line 740; `CURRENT_STATE.md`
was not readable at the requested location. This contribution has therefore
been read as attributed source leads, not accepted as a complete sealed packet.
No worker-owned files were modified. The helper source inspected was SHA-256
`0d38640ac9f99c87d7de4bbfce34309a6f5006171e00b64729e7d133de873509`.

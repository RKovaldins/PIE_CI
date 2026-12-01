# Assisted planning and complete transfer — user-demand addendum

Source: the user's 2026-10-17 continuation after the two OpenCode workers finished.
This extends the update plan; it neither rewrites the sealed architecture pile
nor certifies a new implementation. Scope and implementation choices below
distinguish the user's demand from the coordinating LLM's proposed realization.

## User-defined direction

- Continue the architecture/update plan in parallel through the existing PIE
  plugins, skills, ENGINE and shared Serena; consume worker results through
  state and source constraints, preserving their independent ownership.
- Codex's main task is assisted planning: extend an existing tool or construct
  a small tool that helps an LLM turn conversation, pointed-at artifacts,
  corrections and research into a filled planning document.
- The human defines the intent; the LLM fills the scratchpad/form. The tool
  saves that interpretation for review and subsequent contextual loading.
  It must not choose the human's goals or autonomously execute the plan.
- Preserve how user statements, LLM interpretations and literature contributed
  to the build. Context can be accepted without requiring the human to read
  the entire plan; retain exactly which summary and sources were accepted.
- Near completion, provide transferable full-install bundles. The required
  system is a package deal. **Only OpenModelica's simulator/visualizer is an
  optional installed component.** Paper tooling, PIE, required solvers/models,
  Serena and their admitted dependency closure are not optional substitutes.

## Proposed bounded realization (Codex interpretation, not a new core law)

Conversation -> attributed scratchpad -> bound intent/constraints -> draft
document -> human review or explicit summary acceptance -> revised document.

The assistant does the interpretation; a deterministic authoring helper checks
references and renders the filled record. It does not pretend to translate
arbitrary prose by itself. Saving, source validity, human acceptance, executable
planning and actual construction are different operations.

One small document should not require a whole build transaction. ENGINE may
carry the document work when needed; its use does not enlarge write authority.
The existing `pie_plan_update` remains the staged executable-planning gateway,
not the human conversation parser and not replaced by a Markdown renderer.

Required authoring properties:

1. Retain user intent and exact quoted inputs; mark paraphrase as interpretation.
2. Keep attributed constraints, assumptions, alternatives and undecided choices.
3. Bind local sources by declared-root-relative path and SHA-256; resolve JSON
   pointers/resident IDs where supplied. Reject absent, stale or escaping anchors.
4. Link proposed steps to actual constraints/sources, input/output interfaces,
   intended checks, dependencies and stopping. Planned work is not execution.
5. Report uncovered constraints and open seats rather than inventing bindings.
6. Save versioned outputs without overwriting the parent. Reload from the saved
   packet and report changed incident bindings before reusing its context.
7. Human acceptance is an explicit, source-bound event over either the full
   document or its presented summary. No response, saving or LLM enthusiasm is
   not acceptance. Acceptance of a plan is not execution authorization.

The virtual-system form is an example of typed layers, composition, witness
and action separation; its chemistry-specific equations are not transplanted
as a universal planning ontology. T07 R6 supplies the anchor/open-seat/adequacy
requirements. Generic adaptation remains source/target/authority/loss aware;
no claim of universal invertibility or semantic completeness is added.

## Transfer acceptance (required end state; not an existing installer claim)

Carry code, models, schemas, skills, required toolchains, paper/LaTeX support,
source/provenance manifests, instructions and dependency/license inventory.
Do not copy private tokens, live claims/locks, client histories or sender
absolute-path bindings. Preserve one code bundle, independent client state,
one Serena service and accounted Qwen ownership. Client choice is a host
binding, not a second incompatible implementation.

Receiver checks must cover relocation, offline payload completeness or explicit
installer acquisition requirements, checksums, executable compatibility,
independent host state and first usable work. Never call a download bootstrap
an offline full bundle. Required components must not be silently skipped;
licensing, hardware capacity, host authentication or unavailable distributable
binaries are located packaging obligations, not invented completion.

With OpenModelica declined, the rest must install and work; its pathway returns
an explicit optional-prerequisite state rather than causing core startup failure.
Modelica remains parallel to paper authoring, not the definition of experiment.

## Distribution example and generated workspace — 2026-10-17 continuation

The package must include a generated, populated example plan for "create
interactive Tamagotchi-world simulation", informed by the user's existing work
and the actual downloaded Meowniverse. Recipient-facing references use verified
public sources, not sender-local paths. User design is not relabelled as a
literature result. Packaging must exercise the new capabilities and patches.

The installer must generate the minimal operational workspace for PIE, multiple
OpenCode workers and one Codex orchestrator, with required source/authority
closure, shared coordination, separate host state and one Serena service.
The scoped requirements, proposed workspace and acceptance workload are in
`DISTRIBUTION_EXAMPLE_AND_WORKSPACE_v0_1.md`. That addition specifies the demand;
it does not claim the example, installer or release certification already ran.

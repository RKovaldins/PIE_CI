# Verification as a first-class path — task 3

Recovered on 2026-10-16 using Serena, the installed PIE gateways, source code and checked historical returns. This is a source-bound path specification and construction, **not a runtime installation or a new whole-plugin certificate**. The separate OpenCode tasks 1–2 and their state remain untouched.

## Object and authority

\[
V(K_0,S,B;q,p,\Xi)\longrightarrow(C,\mathcal E,H,\rho,W).
\]

Here \(K_0,S\) are the authoritative pre-build pile/specification; \(B\) is the actual contestant; \(q\) fixes the claimed scope; \(p\) fixes the chart/action parameters. \(W\) contains actual executor returns. Authority does not flow backward from a contestant to its specification.

\[
(K_0,S)\xleftarrow{\mathrm{authoritative\ intake}}
\operatorname{UT/admit}(B)
\xrightarrow{\mathrm{Colosseum}}(C,\mathcal E,\rho).
\]

Verification and update are reusable paths carried by ENGINE. Discovery can re-enter any affected obligation; the stage graph below is a dependency description, not a mandatory one-way research pipeline.

## Existing executable composition

The declared `ColosseumTrial` has three executable adapter components:

1. `colosseum_plugin_self_snapshot`: explicit **authority + contestant** packets pass through unchanged. If they are absent, it constructs the plugin-specific self-snapshot. Generic explicit-packet intake already exists; no new snapshot generator is presumed necessary for every domain.
2. `colosseum_translate_admit`: checks source hashes and resident/source membership, translates, normalizes face bindings and retains quarantine/residue. Its `AdmittedContestant` output is not yet graded.
3. `colosseum_trial`: separation → normalization → exact state → law trial → recoverability exit. Returns scratchpad, result hyperedges, survivors, killed alternatives, debts, authority/comparison charts and scoped recoverability.

Sources: `Fin/pie_runtime/operation_catalogue.py` (`ColosseumTrial` declaration); `operation_adapters.py` (the three named symbols). Exact source hashes and historical receipt hashes are in [SOURCE_BINDINGS_v0_1.json](SOURCE_BINDINGS_v0_1.json).

The next existing executor is `Fin/pie_runtime/forcing_map.py::matched_chart_hessians`. Its input is **two source-bound chart bindings**, not a guessed vector. `runtime_contracts.py::source_chart` checks bytes, pointer, dimensions, labels, types, conventions, gauge and invariant. Supported transports must establish a common face; otherwise the result names `MISSING_COMMON_FACE_TRANSPORT` as the construction demand.

For the existing trial receipt \(W_C\), the concrete bridge is:

```json
{
  "chart_pair": {
    "charts": [
      {"source": {"path": "<actual trial receipt>", "sha256": "<receipt SHA-256>"}, "pointer": "/actual_results/2/authority_chart"},
      {"source": {"path": "<same actual trial receipt>", "sha256": "<same SHA-256>"}, "pointer": "/actual_results/2/comparison_chart"}
    ],
    "parameters_source": {"path": "<actual parameter file>", "sha256": "<parameter SHA-256>"}
  }
}
```

The reproducible audit emits the **filled historical example**, not these placeholders, as `MATCHED_HESSIAN_INTAKE_v0_1.json`. It points to the exact extracted `CHART_PAIR_v0_1.json` faces. Extraction preserves the raw parent receipt's hash and JSON pointers, and the extractor's hash; chart values are not re-authored. Recover the installed `matched_hessians` form, supply that payload and follow its returned execution action. Do not hand-author `context.obligation` or infer a capability from a label.

Native intake of the whole historical witness located a stale reference to a deleted temporary foreign-client receipt. The new pile therefore admits the **checked audit readout**, not the old execution cone. `SOURCE_BINDINGS_v0_1.json` retains raw receipt provenance; `WITNESS_AUDIT_v0_1.json` pins the historical bytes as archival records, explicitly not current executable dependencies. This is a concrete instance of the G3 transport demand, not evidence that the old trial failed or permission to discard its ancestry.

\[
H_A=\nabla^2 A_p(z_A),\quad H_B=\nabla^2 A_p(z_B),\quad
\Delta H=H_A-H_B.
\]

This is curvature of the **declared local action**, with its implemented normalization and sector-weight calculation. It is not automatically a universal similarity metric, truth score or physical validation. Before/after comparison also requires unchanged or lawfully transported chart and action semantics; equal matrix dimensions alone do not suffice.

The trial already emits semantic result hyperedges **before** Hessian computation. Thus “Compare → Hessian → hyperedges” describes refinement/join of those relations, not a claim that the numeric Hessian creates their meanings from nothing:

\[
(C,\mathcal E_C,\rho_C)+\Delta H
\xrightarrow{\text{resident-ID/evidence/source join}}
\mathcal E_{\mathrm{located}}+\rho_{\mathrm{join}}.
\]

## The actual historical loop

`tools/materialize_plugin_reverification_v0_1.py` checks hashes, extracts the trial/Hessian faces, checks authority-axis equality, computes changes against the saved baseline and materializes the results. It does **not** synthesize arbitrary code patches.

`tools/install_plugin_verification_correction_v0_1.py` installs an explicit correction set, preserves before copies and records before/after hashes. It does **not** derive that set from hyperedges. In the witnessed development, the LLM inspected source symbols and supplied that missing semantic join.

\[
(\mathcal E_C,\Delta H,\mathrm{SourceClosure}(B))
\xrightarrow{\text{historically model-mediated}}
\mathrm{PatchContract}
\xrightarrow{\text{authorized actual update}}B'
\xrightarrow{V(K_0,S,\cdot;q,p,\Xi)}V_2.
\]

The audit checks the saved before/after receipts and their chart-pointer transport. The after-correction example has 29 coordinates: eight supported and 21 open. Seven support faces were restored relative to the immediate before-correction run. The recorded after response matches the earlier comparison baseline; that is a scoped response equality, not evidence that the whole plugin became certified.

The repeated trial/Hessian calls were real. Their orchestration and correction synthesis were not demonstrated as one generic automatic verification/update executor. The machine-readable graph records each edge's actual status rather than inventing a missing component where an executable one already exists.

## Coverage is not just a positive score

The default self-snapshot maps a limited set of cold-probe checks to resident claims. Its executable laws check `claim_count >= 1`, attached to the specification's obligation strings. The resulting `MATCHED_AND_WITNESSED` score is a **support-map face** under those laws.

That is useful evidence, but it does not independently establish the full semantics of every obligation named by the resident. `unresolved_debts == []` means all obligation strings received a binding; it does not prove that each bound predicate is an adequate test of that obligation. Preserve this distinction without discarding the successful checks.

\[
\operatorname{Bound}(o,\ell)\ne\operatorname{Adequate}(\ell,o),
\qquad\operatorname{HasClaim}(r)\not\Rightarrow\bigwedge_{o\in O_r}o(B).
\]

This adequacy distinction is a **derived connection demand** of this recovery, not a claim that an existing installed adequacy checker has run.

## Remaining connections, precisely located

The JSON graph contains their typed ports, current realizations and constructive demands G1–G7:

| Demand | What must connect | Existing realization / boundary |
| --- | --- | --- |
| G1 | Domain evidence → authority-shaped contestant and adequate law bindings | Explicit packets work; default snapshot is plugin-specific |
| G2 | Support presence ↔ syntactic law binding ↔ semantic obligation coverage | Trial emits support scores; default laws test claim counts |
| G3 | Actual trial receipt → checked matched-Hessian form | Generic executors work; historical caller supplies source pointers |
| G4 | Hyperedge + curvature incidence + original evidence → source-located patch contract | Materializer computes incidence; source interpretation was model-mediated |
| G5 | Authorized patch contract → actual recoverable successor | Fixed installer exists; general update binding must be recovered, not assumed absent repository-wide |
| G6 | Successor → affected-interface replay against the same authority | Repeated native calls witnessed; whole-path carrier glue is not one recovered contract |
| G7 | Verified predicates + scope + returned evidence → certificate and explicit exclusions | Trial has scoped fields; a general aggregate certificate executor was not recovered here |

These are **located construction obligations**, not blanket failure judgments. No broad repository-negative claim follows from inspecting this bounded closure. Tasks 1–2 can contribute other realizations without invalidating this path contract.

An actionable patch contract must retain:

\[
\langle o,\mathcal E_o,\text{evidence},\text{symbol},\text{parent hashes},
\text{allowed edits},\text{expected interface},\text{affected cone},
\text{authority},\text{return requirement}\rangle.
\]

No Hessian magnitude supplies those missing fields by itself. Conversely, a source-supported lawful comparison relation can supply an edit demand without imposing an unrelated testing ritual; the required witness follows the claim and its consequences.

## Reverification, certification and stopping

\[
\operatorname{Cert}(q)\Leftarrow
\operatorname{Recoverable}(K_0,S,B',W_{V_2})
\land\bigwedge_{o\in q}\bigl[\operatorname{Adequate}(\ell_o,o)\land\operatorname{Pass}(\ell_o,W_{V_2})\bigr].
\]

This is the proposed aggregate contract, not an installed theorem-checking implementation. A certificate must name the exact predicates, authority hashes, actual build/configuration, law/experiment witnesses, exclusions, residue and successor/transaction lineage. A bounded `CLOSE_CURRENT` certifies neither all plugin semantics nor core promotion.

\[
C_\Xi(\tau)=\operatorname{Recover}_\Xi(parent,proposal,route,action,consequence,residue,close,child)_\tau.
\]

The continuity theorem requires `Begin < Dispatch < WorldReturn < Commit` and recoverability of parent and successor. Client stores are projections, not the definition of \(\Xi\). This task does not merge the intentionally independent Codex/OpenCode development lanes.

Reopen the **affected** obligations/interfaces on an actual changed return. Close the requested verified scope when its obligations are discharged; retain exterior seats as carried results. `NEEDS_BINDINGS`, `RECOVERABILITY_OPEN` and an unapplied patch contract are different typed outcomes, not interchangeable failures.

For **this task**, stop after delivering the recovered composition, source-bound pile, witness audit and connection demands. Do not install a new Verify surface, patch runtime, rerun unrelated experiments or promote core authority.

## Reproduce and continue

From `PIE_v2.0`:

```powershell
python tools/audit_verification_path_v0_1.py
```

This audits existing receipts and regenerates only this task's source bindings, audit and constructor input. It never starts a backend, runs the cold suite or installs code. The native `ConstructPile` return is preserved separately as `FACTORY_RECEIPT_v0_1.json`; its actual constructed pile is `PILE_SPEC_v0_1.json`.

Read `VERIFICATION_PATH_v0_1.json` for exact stage/edge records. Construction success binds the recovered specification; it does not certify that its unimplemented connections have been built.

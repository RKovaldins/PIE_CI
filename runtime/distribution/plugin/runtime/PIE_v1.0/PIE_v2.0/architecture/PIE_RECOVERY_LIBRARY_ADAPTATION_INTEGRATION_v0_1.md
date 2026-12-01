# Task 1 library + Task 2 adaptation — integrated recovery family

Seated 2026-10-16. The two OpenCode packages are retained as immutable parents:

- `piles/repo_wide_path_recovery_intake_v0_1/PILE_SPEC_v0_1.json`, SHA-256 `c56336fa815a95a5b50deb556022736a7df23c0d566264e763e494e8710479ed`.
- `piles/generic_adapter_derivation_v0_1/PILE_SPEC_v0_1.json`, SHA-256 `431f05694a09eb4e86a4ad78169d81d805a5ab1985f2433a88228c00fa7d33ea`.

Their native factory receipts, coverage/derivation notes and solver-evidence record are seven packaged source-bound parents. Old catalogue hashes remain historical observations; they are not silently replaced with current executable bindings.

## Where it lives

The lemma-cache family now distinguishes:

\[
\mathcal C=\mathcal C_{route}\sqcup\mathcal C_{contract}\sqcup\mathcal C_{recovery}.
\]

This is an operational family with separate authority types, not a claim that the records are interchangeable or mathematically equivalent.

`HexDecLemmaCache.recover_knowledge` delegates to `RecoveryLibrary`. The recovery family contains **nine path records and one generic-adaptation construction contract**. It does not insert those ten records into executable `contract_ids` or the route-certificate index.

Portable library: `Fin/spec/recovery_library_v0_1.json` in source, and `runtime/PIE_v1.0/PIE_v2.0/Fin/spec/recovery_library_v0_1.json` inside the shared plugin bundle.

Client-local cache: `<client data>/backend/lemma-cache/recovery/`. Each immutable recovery record has canonical `.dec.json` bytes and a matching `.hex` representation. Parent hashes are checked on lookup; stale parents return a binding-recovery demand. Old certificates remain addressable. Current executable declaration references are resolved separately from the historical record and do not certify applicability or execution.

\[
\text{recovered knowledge}\not\Rightarrow\text{new executable capability}.
\]

Instead:

\[
\mathcal C_{recovery}+D_t+\text{domain bindings}
\to\text{candidate construction/check}
\to\text{actual returned consequence}
\to\mathcal C_{contract}.
\]

Existing capabilities can already be recovered through their current declarations. A genuinely missing adapter still needs construction and an actual return; merely indexing its requirements does not construct it.

## Task 2 is connected, not just filed

The Task 1 generic-adapter seat and translation component explicitly reference `adapter/generic` as a **derived contract successor whose executable realization remains open**. The adaptation contract links back to its recovered component/parent records. The originals are not rewritten to suggest that a generic constructor existed all along.

The existing `_derive_located_gap` path retrieves the adapter contract and places it in the atlas/Qwen construction payload as source-bound advisory knowledge. Generated evidence rank remains zero and executable authorization remains false. A missing constructor binding can still be a legitimate located construction demand; this integration does not conceal or automatically repair it.

No live Qwen generation was run to certify this change. An isolated captured-CPU test checks that the existing construction path receives the advisory contract. Existing warden/checker and actual-return requirements remain in force.

## Corrected scope of the derivation

The original solver report is preserved and attributed. Its integrated reading is narrower:

- C1: in the reported finite encoding, a three-element source cannot inject into a two-element target. Universal invertibility is refuted; adaptation itself is not.
- C2: SAT establishes feasibility of the supplied invariant-preserving encoding. It does not establish necessity or universal adapter existence.
- A two-sided finite bijection requires equal cardinalities. A left inverse on the image has a different scope.
- Exact `Decode(Transport(Encode(x))) = x` applies to admitted lossless transport. A lossy adapter instead needs an explicit recovery/quotient scope or sufficient retained residue—not an invented inverse.

For an admitted recovery scope \(q\), the construction obligation can therefore distinguish:

\[
\operatorname{Recover}(A(s),\rho(s))\sim_q s
\]

from an unjustified universal claim that \(A^{-1}\) exists. Translation remains a component of adaptation, not its definition.

## Call it

Prepare the installed operation:

```json
{"question":"RecoverLibrary"}
```

Fill `pie.intake.recovery_library` and follow `next_action`. Select `kind: "path"`, `"adapter_contract"` or `"all"`; optional `entry_ids` narrows the lookup and `details: true` opens the actual retained constraints/relations. `RecoverKnowledge` is an alias. This executes a real **knowledge lookup**, not the referenced domain tool.

Library output explicitly says `RECOVERY_KNOWLEDGE_NOT_APPLICABILITY_EXECUTION_OR_CERTIFICATION` and `execution_authorized: false`. Use current declared forms and domain bindings before constructing or executing a referenced mechanism. In particular, there is no disguised `derive_adapter` executable behind that name.

## Witnesses and deployment

- Native cold lookup: **10 writes, 0 hits**, `RECOVERED_KNOWLEDGE`.
- Native warm lookup: **10 hits, 0 writes**, same ten entries and no execution authority.
- Cold native witness: `runs/recovery_library_integration_v0_1/COLD_LOOKUP_WITNESS_v0_1.json`, SHA-256 `e45bc7cfe285a2e1eb95eef4c56159b0fc57e90b0b36a061b306763bd25ff0ad`.
- Warm native witness: `runs/recovery_library_integration_v0_1/WARM_LOOKUP_WITNESS_v0_1.json`, SHA-256 `37e37efce3f7b616e9c9e21d1e3c39cd9f7ed76ef2b081ea3e3b4b8840d94e4d`.
- Eight recovery-library tests pass, plus six verification-path regressions. Tests include warm lookup after re-instantiation, source-change invalidation, tamper rejection and unchanged route/contract admission counts for direct recovery lookup. They do not imply that the native lookup operation itself cannot later obtain its own legitimate executable contract.
- Shared bundle digest: `544db759ed461b6daccbf93246bd7f43b3a929ae088a9b548bc5a59016e38dc5`.
- Installation receipt: `runs/recovery_library_integration_v0_1/install/20261016T165703063785Z/receipt.json`; receiver controls unchanged, rollback copies retained.

Codex's dedicated backend was reloaded and reports the new recovery family READY with ten entries. The final library-data revision is loaded on lookup; the backend's startup bundle stamp predates that data-only refinement, so use the actual manifest/native witness hashes to identify it. OpenCode's active backend and Serena were not restarted. OpenCode can discover the shared callable declaration; its automatic backend-construction integration needs its own reload at an appropriate lane boundary. No client state was merged, no solver was cleared, no new domain adapters were claimed and no core authority was promoted.

The final read-only lookup cell is not the original ENGINE editing cell. Its aperture does not authorize reporting aggregate source/deployment edits as effects of that lookup. The host-return source also recognizes `passed`/`success`, not the earlier hand-authored `action_passed` key. These are located return-interface distinctions, not evidence against the witnessed library behavior. The integration receipt records both cell identities; do not infer a whole-update close from the native lookup's successful readout.

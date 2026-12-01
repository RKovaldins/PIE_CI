# Original finite-construction acceptance

[GitHub → PIE → published return](https://github.com/RKovaldins/PIE_CI/actions/runs/46727678288)

The original plan called for a source-bound finite readout-transport construction and a control that loses a declared distinction. Both installed cases were executed without changing their bytes.

For source coordinates `(10,10)` and `(13,7)`, the visible output is the same `(10,10)`. The lossless case retains residues `(0,0)` and `(3,-3)`: its joint rank is two and the source is recoverable. The erasure case removes the residue carrier: its joint rank is one and PIE reports `LOCALLY_NULL_JOINTLY_LOST`, with an explicit missing-carrier obligation. Both invocations execute successfully; their recoverability outcomes differ.

The source quadratic separates those states by 36. The supplied downstream quadratic returns zero for both. PIE preserves the failed factorization and the source-access requirement rather than attributing the source probe to the visible observer.

The admitted lossless operation also passed all seven real interruption/recovery controls and ran through the actual GitHub workflow. Its native return was retained locally before the publisher reported it. The earlier source-integrity workflow and all failed attempts remain separate records.

To reproduce, recover `ObserverMechanismExamples`, then prepare `ReadoutTransport`. Bind `case_source` to each exact case in `observer-cases/`, including its SHA-256; keep `FORMALISM.json` beside it. Compare `joint_rank`, `joint_recoverable`, `comparisons`, `order_test` and `next_construction`. For GitHub execution, bind the resulting complete native request using `integration/configure.py --route run=REQUEST.json`, then dispatch `pie-orchestrate.yml` with `operation=run`, `kind=issue` and the target issue number while the registered host runner is online.

The runner used one admitted job and exited. The live dreaming setting remains disabled; no useful generated executable candidate is asserted.

# Source admission through PIE

An exact candidate may enter source when its applicable core-update disposition,
five-stage Colosseum, matched Verify result and scoped certification dependencies
are closed. This is the existing PIE decision carried into a Git operation.

`runtime/source_admission.py` consumes the native execution witness. It checks
the authority, unchanged required claim scope, exact obligation bindings,
Hessian, dependency freshness, artifact identity and candidate/core/examiner
review. It does not manufacture another certificate. Core/operator changes also
require the existing core-update sequence with explicit candidate bindings.

The artifact binds the complete Git difference and exact candidate tree, including
deletions and file modes. Source admission for one tree cannot admit a later
revision. An advanced author head requires revalidation. Unrelated open research
remains retained outside the declared source claim.

`integration/promote.py authorize` consumes the host-owned request and policy
and emits a path-free public grant. `publish` verifies the destination and current
author head and uses an ordinary fast-forward push. It cannot force a branch or
bypass repository rules. Workers receive no publication token.

`.github/workflows/pie-promote.yml` binds these two operations. The trusted local
job reads a SHA-256-named admission request from `PIE_SOURCE_ADMISSION_ROOT`,
`PIE_SOURCE_ADMISSION_POLICY` supplies the host policy and `PIE_SOURCE_CHECKOUT`
identifies the candidate repository. The publishing job consumes only that run's
grant artifact. No issue body chooses those host paths or replaces the policy.

Publication changes source. An installed-backend update uses the existing
deploy/reload/reverify path and retains its exact installed-target receipt.
Source acceptance is not silently described as installed acceptance.

The local runner must be available for the admitted job. Existing on-demand
registration is retained; this change does not install a background service.

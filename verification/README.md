# Verification lane: PIE_CI

Claim: chatgpt-verification / chatgpt-verification-20261201-01. Project pie-dev-repo-v1.
This directory is the declared verification destination. No installed PIE files, publication, frozen experiments, other lane directories or runner registrations were edited.

## Run the executable gate

From this directory:
    python -m unittest -v test_verification_gate
    python verification_gate.py --request REQUEST.json --policy TRUSTED_POLICY.json --field RECEIVER_FIELD --journal TRUSTED_JOURNAL

Python 3.10+ standard library. The test log was actually produced in an isolated Linux container. Windows staging files have the same source text with CRLF line endings; their SHA-256 values were checked via the live PIE executor. Windows execution and a real trusted runtime adapter are separate obligations.

## Runtime / GitHub interface

The trusted event adapter must derive changed_paths from the admitted base/head Git diff, not from contributor prose. It must provide the admitted project/task/event identity and exact file bindings. REQUEST schema pie-ci-verification-request-v0.1 fields:
- project_id, task_id, event_id, changed_paths (relative POSIX paths);
- pile_ref, plan_ref, artifact, sources (each {path,sha256}, exact bytes);
- native_values mapping a selected check ID to the actual filled native intake, where needed.

TRUSTED_POLICY is selected by the trusted coordinator/runner, never read from an untrusted PR checkout. It contains exact pile_ref and plan_ref, routes [{pattern,checks}], checks keyed by ID ({kind, timeout_seconds, expect where applicable, optional_formal_scope for Lean}), evidence_roots and executor_argv. Every changed path must map to at least one check; unbound coverage is withheld. Routes/checks must be constructed from the actual affected interfaces and actual test commands of the returned lanes, not guessed from filenames.

The exact missing transport binding is TRUSTED_POLICY.executor_argv: a trusted command which accepts a single JSON packet on stdin and returns a single JSON object on stdout. The gate passes check_id, kind, request, check, input_sha256, packet_sha256 and, for native checks, native_request (the exact installed pie_execute_contract input). It requires packet_sha256 echo and executed=true, plus:
- software: actual exit_code, stdout, stderr from the selected independent check on the admitted candidate;
- Verify, CrossLaneRecoverableHessian, CheckEvidenceManifest: native_return, the actual parsed PIE execution response, with execution_witness whose bytes are available under evidence_roots;
- Lean: result_ref, selecting the actual formal result for the bound expression and generated code.

Executor must use existing runtime/worker leases, enforce bounded execution, bind actual current inputs, and run contribution code only in an isolated environment without publishing credentials. This gate is not a sandbox and does not infer a transport from an English label. No runner activation or new credentials are needed to run the fixture controls. The integration lane must select the actual executor command and validate its trust boundary.

The gate writes start.json before dispatch, dispatch-NNN.json before the external call, and step-NNN.json with the actual raw process response and interpreted scoped verdict. return.json binds selected step hashes. Same event and inputs replay the retained return without execution; changed inputs conflict; interrupted/active work returns RECOVERY_REQUIRED and retains the exact dispatch. An ambiguous dispatch must be reconciled against the existing runtime journal, never automatically repeated. No result file is a global certification.

## Native paths and evidence roles

Installed Verify: bind -> admit -> trial -> compare. Colosseum: separation, normalization, exact-state construction, law trial, recoverability exit. Supply authority specification/sources/laws, explicit contestant source bindings/translation/faces, matched parameters_source, claim_scope, artifact claim_target, and applicable certification_dependencies. Parent reverification uses actual source/pointer bindings. A predicate pass is not dependency closure. The code checks the full native execution witness and explicitly declared output predicates; it refuses a prepared request or an implicit default self-snapshot for project verification.

CrossLaneRecoverableHessian: freeze -> transport -> comparator/audit -> hessian. The full chain ran on the registered source-bound historical lane pair, retaining all four stage hashes; see EVIDENCE.json. Do not copy its numeric coordinates to project lanes. Each project's lane pair needs actual lane state objects, source hashes and readouts defining a common frame with explicit freeze PROBE_BASIS/GROUPS, transport GROUPS/QUOTIENT_FEATURES and hessian STEP/SECTOR_MAP. The common comparison face must be recovered from actual interface evidence. A fibre comparison is not the full chain. No project lane products had returned when this lane checked.

CheckEvidenceManifest checks immutable evidence and live dependency review separately. Select actual manifest path/hash; it is not semantic truth or claim completion.

## Optional Lean connection

Recovered actual entrypoints:
    python tools/PIE_math_code.py execute --expr '(x^2-1)/(x-1)' --out NEW_OUTPUT
    python tools/PIE_colloseum_certify_thelean.py --expr '(x^2-1)/(x-1)' --code NEW_OUTPUT/generated.py --out NEW_CERT_OUTPUT
The latter also accepts --specification, --dependencies, --lean-bin, --mathlib-root. The math execute entry supports --no-certify for an explicit diagnostic-only exit.

The existing tool chain parses the restricted rational source AST, generates exact Fraction code, independently parses the target AST and constructs Lean denotations, preserves denominator exclusions, checks original Comparator exports with Lean default, Lean paranoid and Nanoda, then uses native Verify/Colosseum and matched Hessians. Dependencies: Python, SymPy, Z3, original Comparator, Lean 4.36.0, matching Mathlib and leanexport. Windows original export checking uses no-sandbox; do not claim a sandboxed source build. Kernel acceptance concerns these admitted rational denotations; adapter correctness, general Python refinement, general T2 and informal intent remain separate.

The three completed finite closure receipts were recovered and their verification files hash-checked. No proof rerun. Ordinary code changes do not acquire a Lean obligation: only a policy explicitly selecting a bounded formal claim invokes it. Verify closure, dependency status and kernel acceptance stay separate.

## Contribution and local continuation

The native contribution record requires project_id, task_id, claimant, exact pile_ref and plan_ref, capability_refs, constraint_refs, built_artifact path/hash/origin, contributes_to part/interface, common_comparison_face, and exact destination. Validate/submit through pie_project_contribution; comparison consumes the typed forcing or chart-pair binding. Neither validation nor submission places files or certifies. Use actual project state and task products before comparison. The native project scaffold declared verification / contribution_to_verification_result, but an interface label is not an actual comparison chart.

Local runner: run the two staged Python files with python -m unittest -v test_verification_gate; retain actual Windows output in a fresh evidence location. Bind executor_argv to the actual runtime lane implementation, populate selected rules from actual sealed products, perform a real native contribution trial, recover actual pile constraint/face IDs from PILE_SPEC_v0_1.json (large read returned a source-bound receipt), validate and submit the scoped contribution. Do not activate the runner or publish until authorized. The gate controls and native historical example are completed; project contribution comparison and real integrated execution remain open.

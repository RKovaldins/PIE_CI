# PIE_CI — PIE develops PIE

GitHub events become admitted undertakings. An exclusive durable claim binds each undertaking to a host-approved PIE operation. Actual returns are retained before a result is reported. A repeated event reuses its record; an interrupted event requires explicit recovery.

The repository contains the PIE runtime source distribution, browser-built GitHub and verification adapters, a trusted controller, and a bounded dreaming-derived worker. Source ancestry and dependency boundaries are recorded in `SOURCE_ASSEMBLY.json`.

## Use an existing PIE installation

Configure the receiver field and private host state explicitly:

```powershell
python integration/configure.py --field YOUR_FIELD --plugin YOUR_PLUGIN --python YOUR_PIE_PYTHON --host YOUR_PRIVATE_HOST_DIRECTORY --repository-id YOUR_REPOSITORY_ID
```

The command prints the exact `WORKSPACE.json`, runtime binding and ledger locations. Set the runner's `PIE_RUNTIME_CONFIG` and `PIE_LEDGER_ROOT` to those returned paths. The selected installation and receiver stay separate from a GitHub job's checkout.

The default approved operation checks the assembled source bindings through PIE. `--route run=REQUEST.json`, `--route review=REQUEST.json`, and `--route dream=REQUEST.json` bind other complete native requests by their exact bytes. This retains the installed registry's full capability selection rather than translating GitHub prose into privileged commands.

For a fresh installation, `runtime/bootstrap.py` verifies and configures the complete pinned distribution archive. `runtime/distribution/` contains its source and portable assets. Eight model/training binaries remain external; their exact archive members and the complete archive digest are listed in `SOURCE_ASSEMBLY.json`. The complete distribution is required for model-backed operation.

## GitHub paths

- `.github/workflows/pie-ci.yml`: software controls on Linux and Windows.
- `.github/workflows/pie-orchestrate.yml`: event admission, trusted execution and separate reporting.
- `.github/PIE/adapter.py`: permissions, identities, durable event ledger, duplicate handling, cancellation and recovery.
- `integration/controller.py`: approved request → actual PIE executor → retained witness → result.
- `generators/worker.py`: bounded competing proposals, preserved raw generations, optional bound construction/trial continuations and durable pressure identity.
- `verification/verification_gate.py`: affected-interface checks, actual software/native returns and optional scoped Lean checks.

Host settings select `PIE_AUTOMATION_ENABLED`, `PIE_RUNTIME_BOUND`, `PIE_REPOSITORY_ID` and the explicit execution budgets. Dreaming additionally requires `PIE_DREAM_ENABLED` and a current packet-bound generation grant. Model proposals retain zero evidentiary authority until their consequential trials are bound and executed.

The optional formal path is `PIE_math_code → original three kernels → PIE Verify/Colosseum → scoped certificate`. Ordinary software checks do not automatically invoke Lean.

## Reproduce the controls

```text
python -m unittest discover -s runtime -p test_runtime.py -v
python -m unittest discover -s .github/tests -p test_adapter.py -v
python -m unittest discover -s verification -p test_verification_gate.py -v
python integration/live_trial.py --host YOUR_PRIVATE_HOST_DIRECTORY --out A_FRESH_TRIAL_DIRECTORY
```

The live trial uses explicit local event stimuli and the actual PIE service. It interrupts the controller after a real consequence is saved, restarts the event ledger, and checks that recovery reuses that consequence. GitHub-issued workflow runs are recorded separately under `evidence/`.

MIT licensing applies to the PIE integration source; bundled dependencies retain their own licenses and provenance in the distribution.

## Executed integration

The [acceptance record](evidence/ACCEPTANCE.md) links the actual GitHub-to-PIE return, recovery trial, complete cross-lane composition and native binding successor. It also retains the generator's open construction seat and the on-demand runner lifecycle.

The [original finite-construction acceptance](evidence/READOUT_ACCEPTANCE.md) additionally executes the installed lossless/erasure pair, carries the lossless case through interruption and recovery, and links its actual GitHub-issued run.

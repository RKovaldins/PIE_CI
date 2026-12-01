# Adaptation derivation record — generic_adapter_derivation_v0.1

Parent task: PIE_RESEARCH_PATH_TASK_PLAN_v0_1 Task 2
Pile: `generic_adapter_derivation_v0_1` (PILE_SPEC_v0_1.json)
Factory receipt: `FACTORY_RECEIPT_v0_1.json` (closure: CONSTRAINT_PILE_COMPILED_CANDIDATE_FIBER_OPEN)
Execution witness: `C:\Users\Administrator\.config\opencode\data\pie-host-runtime\backend\forcing-returns\5aaf6b2df3f96a96b0c8544182bf357c6466e3b1b5c3d22b6e3720439398ba75.json`
Solver evidence: `SOLVER_EVIDENCE_v0_1.json`

## Status of `derive_adapter`

`derive_adapter` has **no declared operation binding** in the compiled catalogue
(`tool_operations_v0_1.json`). It is derived here as a **construction obligation**,
not recovered as an existing callable. `universal_translator` is a recovered
**component**, not the complete adaptation mechanism.

## Recovered adaptation mechanisms (from Task 1)

| Mechanism | Source | Role |
|---|---|---|
| `invoke_declared` / `call_target` | `Fin/pie_runtime/operation_adapters.py` | Declared-target invocation adapter |
| `construct_pile` | `Fin/pie_runtime/operation_adapters.py` | Pile factory compile |
| `colosseum_translate_admit` | `Fin/pie_runtime/operation_adapters.py` | Translate + admit |
| `colosseum_trial` | `Fin/pie_runtime/operation_adapters.py` | Five ordered gates |
| `universal_translator` | `tools/run_pie_universal_translation_v0_1.py` | Translation component |

## Derived generic adapter contract

A generic `derive_adapter(S, T, C) -> {A_i} + rho` must:

1. **Representation/grammar translation** — translate between source and target
   grammars (component: `universal_translator`). Forced by: representation change.
2. **Source and target interfaces** — preserve typed input/output ports distinctly.
   Forced by: interface binding.
3. **Operational-floor-reference-role preservation** — preserve the
   valere/valentia/residuum roles (forcer, relation, forced-upon). Forced by: grammar.
4. **Invariant and authority preservation** — preserve the invariant image and the
   certificate scope. Forced by: authority preservation.
5. **Executable realization** — realize the adapter as a source-bound callable with a
   verified declaration. Forced by: invocation binding.
6. **Supported recovery/transport** — preserve recoverability; require
   `Decode_k(T_h_to_k(Encode_h(x))) = x` for admitted transports. Forced by: recovery.
7. **Returned consequences** — return the actual consequence with typed residue.
   Forced by: return contract.
8. **Explicit loss/residue** — retain what the adapter cannot transport. Forced by: residue law.

## Discriminating witnesses / counterexamples (domain solver)

| Probe | Claim | Encoding | Result | Verdict |
|---|---|---|---|---|
| C1 | Every adapter is invertible. | \|S\|=3 > \|T\|=2; injectivity (pigeonhole) | **UNSAT** | Counterexample confirmed: invertibility is NOT forced |
| C2 | A constraint-preserving adapter exists when source invariants embed in target. | `P(s) => Q(a(s))` | **SAT** | Witness confirmed: invariant preservation is forced when target admits |

## Proposed generic construction procedure

1. Recover the source and target grammars and their declared interfaces.
2. Translate the source representation into the target grammar (component).
3. Preserve the source and target interfaces distinctly.
4. Preserve the operational-floor reference roles (valere/valentia/residuum).
5. Preserve the invariant image and certificate scope.
6. Realize the adapter as a source-bound callable with a verified declaration.
7. Preserve recoverability and supported transport.
8. Return the actual consequence with explicit loss/residue.

## Supported realizations

- `invoke_declared` / `call_target` — declared-target invocation (executable).
- `construct_pile` — pile factory compile (executable).
- `colosseum_translate_admit` — translate + admit (executable).
- `universal_translator` — translation component (executable).

## Alternatives

- **Invertible adapter** — only when `|S| <= |T|` and a bijection exists (NOT forced).
- **Forgetful/projection adapter** — valid but non-invertible (C1 counterexample).
- **Constraint-preserving adapter** — forced when the target admits the source invariant image (C2 witness).

## Exact missing interfaces

1. **`derive_adapter` operation binding** — no declared operation in the compiled catalogue.
2. **Constructor binding for the gap derivation** — the installed bundle intake compiler is not in the repository subpath (`NEEDS_CONSTRUCTOR_BINDING`).
3. **Qwen faces** — `qwen_faces_generated: false`; the Qwen pair has not generated candidate faces for the adapter gap.
4. **Candidate fiber** — UNINSTANTIATED_CANDIDATE_FIBER; no candidate has entered comparison.

## Source change observed during session

`PIE_v2.0/Fin/pie_runtime/operation_catalogue.py` was modified during the session
(36274 → 39908 bytes, at 2026-10-16 19:06:38; hash `e6c0f602…` → `3818100d…`).
The Task 1 pile recorded the pre-change hash; the Task 2 pile records the current hash.

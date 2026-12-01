# Coverage record — repo-wide path recovery intake v0.1

Parent task: PIE_RESEARCH_PATH_TASK_PLAN_v0_1 Task 1
Pile: `repo_wide_path_recovery_intake_v0_1` (PILE_SPEC_v0_1.json)
Factory receipt: `FACTORY_RECEIPT_v0_1.json` (closure: CONSTRAINT_PILE_COMPILED_CANDIDATE_FIBER_OPEN)
Execution witness: `C:\Users\Administrator\.config\opencode\data\pie-host-runtime\backend\forcing-returns\a535bf5584d821862ad3c63ece7ce143b8d2566a405b11811f337746e755d493.json`

## Coverage table

| # | Source region | Discovered relation | Source location / hash | State | Next relevant edges |
|---|---|---|---|---|---|
| 1 | Ratio Construendi grammar | Pile grammar + valere/valentia/residuum vocabulary | `architecture/RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md` / 513d87d3… | reviewed | E_pile_to_specification, E_translation_to_adapter |
| 2 | Pile factory | validate_spec, candidate_fiber, build_receipt | `tools/run_constraint_pile_factory_v0_1.py` / 41bb62ca… | reviewed | E_pile_to_specification, E_intake_to_factory |
| 3 | Operation catalogue | Declared tool field; ConstructPile + ColosseumTrial intake forms | `Fin/pie_runtime/operation_catalogue.py` / e6c0f602… | reviewed | E_pile_to_specification, E_intake_to_factory |
| 4 | Operation adapters | invoke_declared/call_target; construct_pile; Colosseum path | `Fin/pie_runtime/operation_adapters.py` / e37caf52… | reviewed | E_translation_to_adapter, E_build_to_verify, E_ancestry_to_continuity |
| 5 | compare_verify pile | Witnessed comparison pile (9 residents, 6 hyperedges) | `piles/compare_verify/PILE_SPEC_v0_3.json` / 255b7df2… | reviewed | E_build_to_verify |
| 6 | Derivation atlas | PIEDerivationAtlas.refresh_changed | `Fin/pie_runtime/derivation_atlas.py` / b0762ae6… | reviewed | E_ancestry_to_continuity, E_build_to_verify |
| 7 | Obligation intake | incremental_atlas + matched_hessians intake compilation | `Fin/pie_runtime/obligation_intake.py` / 22410e50… | reviewed | E_ancestry_to_continuity, E_intake_to_factory |
| 8 | Universal translator | Translation component (operation/document) | `tools/run_pie_universal_translation_v0_1.py` / 469d13f4… | reviewed | E_translation_to_adapter |
| 9 | Modular operations | recover_operation + declared-signature matching | `Fin/pie_runtime/modular_operations.py` / 9fbcd121… | reviewed | E_intake_to_factory |
| 10 | Compiled tool registry | Declared operation identities + intake forms | `Fin/spec/tool_operations_v0_1.json` / ed41a5b1… | reviewed | E_intake_to_factory |

## Connection map (recovered executable paths)

- **pile → specification**: ConstructPile (`pie.intake.construct_pile`) compiles a filled specification through the Ratio Construendi factory. Declaration is not executable realization.
- **specification → build**: The operation field (`operation_catalogue.py`) supplies declared forms; `invoke_declared`/`call_target` bind a declared target and call the source-bound callable.
- **build → verify**: ColosseumTrial (self-snapshot → translate+admit → five ordered gates) and the matched-Hessian chart comparison. The pile owns coordinates and law; the contestant supplies state but no verdict.
- **verify → experiment**: The derivation atlas (`PIEDerivationAtlas.refresh_changed`) refreshes executable ancestry; the comparison trial produces survivors/quarantine/killed alternatives.
- **experiment → draft paper**: OUT OF SCOPE (Task 5). No `draft_papper` tool recovered in this aperture.
- **translation → adapter**: `universal_translator` is a recovered component; the generic `derive_adapter` is an open derivation seat (Task 2).

## Immutable source/witness references

- Pile spec: `PIE_v2.0/piles/repo_wide_path_recovery_intake_v0_1/PILE_SPEC_v0_1.json`
- Factory receipt: `PIE_v2.0/piles/repo_wide_path_recovery_intake_v0_1/FACTORY_RECEIPT_v0_1.json`
- Execution witness: `C:\Users\Administrator\.config\opencode\data\pie-host-runtime\backend\forcing-returns\a535bf5584d821862ad3c63ece7ce143b8d2566a405b11811f337746e755d493.json` / b2821fe6…
- Intake input: `C:\Users\Administrator\.config\opencode\data\pie-host-runtime\backend\intake-inputs\d67c28c085bba16e4f1216510196e921614c2eea87aa3aef9115a58ff9d2416c.json` / 0c5b7cbd…

## Precisely located unresolved relations

1. **incremental_atlas affected=0**: The repository-intake realization (`pie.intake.incremental_atlas`) returned `affected: 0` for the five admitted artifacts. The realization is bound to its indexed ancestry, not to the caller's file admission. This is an exact interface gap, retained as residue.
2. **derive_adapter**: Not yet derived. Only `universal_translator` is a recovered component. The generic adaptation derivation is Task 2.
3. **draft_papper**: Not recovered in this aperture (Task 5, out of scope).
4. **Tasks 3–6**: Verification composition, integrated workflow, paper drafting, and Modelica simulation are outside this intake aperture.
5. **Candidate fiber**: UNINSTANTIATED_CANDIDATE_FIBER — no candidate has entered comparison. Next pressure: generate candidate with dynamics, readout maps, construction procedure, and residue.

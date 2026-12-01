# PIE v1.0 Epoch 5 -> Z3 projection

This bridge uses the existing Epoch 5 theory-packet contract as PIE's solver
intermediate representation. It does not invent a parallel schema.

The projection is:

```text
P_pie_v1_runtime -> iota_Z3 -> Z_pie_Z3 + rho_Z3
```

The recovery obligation is:

```text
R_Z3(iota_Z3(P_pie_v1_runtime), rho_Z3) ~= P_pie_v1_runtime
```

## Compilation modes

- `direct_equation`: the source constraint has an executable Z3 assertion.
- `route_contract_with_PIE_runtime_owner`: Z3 constrains route order and
  closure dependencies; PIE retains execution of the named route operators.
- `ownership_contract`: Z3 constrains the declared runtime-owner surface.
- `carried_residue`: no backend adapter exists; the source equation remains in
  `rho_Z3` and is never silently treated as zero.

## Generated artifacts

- `generated/pie_v1_model_payload.json`: exact source payload and model index.
- `generated/pie_v1_epoch5_packet.json`: current PIE runtime in the Epoch 5 packet.
- `generated/pie_v1_z3_projection.json`: one compilation record per constraint.
- `generated/pie_v1_z3_items.json`: protected MCP-Solver bootstrap items.
- `generated/pie_v1_z3_items_v0_2.json`: append-only successor bootstrap with
  equation-witness admission and the internal/readable closure split.
- `generated/pie_v1_z3_items_v0_2_receipt.json`: parent/output hashes and the
  exact promotion seat.
- `generated/pie_monitor_registry.json`: inherited monitor channels and readouts.

## Cockpit monitoring

When `PIE_MONITOR_PROJECTION` and `PIE_MONITOR_REGISTRY` are configured, the
MCP server exposes:

- `get_monitoring_snapshot`: current solver revision, solve state,
  closure/residue readout, projection coverage, inherited channels, and
  suggested next operators.
- `get_monitoring_history`: bounded mutation/solve event history.

Monitor guidance is not automatically fed back into the constraint model. A
named output must be explicitly reintroduced as route pressure or a solver
constraint. This keeps passive diagnosis separate from control.

## Rebuild and test

```powershell
& .\.venv\Scripts\python.exe .\pie_bridge\build_pie_v1_model.py
& .\.venv\Scripts\python.exe .\pie_bridge\test_epoch5_z3_projection.py
& .\.venv\Scripts\python.exe .\pie_bridge\smoke_test_pie_bootstrap.py
& .\.venv\Scripts\python.exe .\pie_bridge\promote_pie_bootstrap_v0_2.py
& .\.venv\Scripts\python.exe .\pie_bridge\smoke_test_pie_bootstrap_v0_2.py
```

The projection test requires a satisfiable base model, satisfiable close and
residue branches, zero silent loss, and unsatisfiable explicit contradictions
of the directly compiled invariants.

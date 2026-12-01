from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "ratio_construendi_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "ratio_construendi_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "RATIO_CONSTRUENDI_CORE_UPDATE_PACKAGE_v0_1.md"
CORE_OUT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_13.py"
FACTORY_PATH = PIE_ROOT / "tools" / "run_ratio_construendi_v0_1.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sample_packet() -> dict[str, Any]:
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": "rho_ratio_construendi_seed",
        "source_domain": "core",
        "residue_text": "an existing diagnostic must become an executable construction route",
        "forced_roles": ["invariant", "trajectory", "witness", "provenance", "residue"],
        "indicators": {"under_specified": True},
    }


def build_package() -> dict[str, Any]:
    operator = load_module(OPERATOR_PATH, "pie_main_operator_v1_13_compile").PIEMainOperatorV23
    factory = load_module(FACTORY_PATH, "run_ratio_construendi_v0_1_compile")
    sample = factory.build_receipt(
        sample_packet(),
        primary_obstruction="under_specified",
        action_class="operator_refinement",
    )
    return {
        "schema": "pie_ratio_construendi_core_update_package_v0_1",
        "candidate_name": "ratio_construendi",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": operator.legacy_core_version,
        "candidate_core_version": operator.core_version,
        "operator_surface": "PIEMainOperatorV23",
        "operator_owner": operator.operator_ownership_map()["ratio_construendi"],
        "ancestral_pressures": {
            "Noether-pressure": {
                "equations": [
                    "delta_B Psi != 0",
                    "delta_B L = partial_mu K_B^mu",
                    "J_B^mu = dL/d(partial_mu Psi) delta_B Psi - K_B^mu",
                    "partial_mu J_B^mu = 0 on solutions",
                ],
                "system_pressure": "admitted change must expose and preserve the governing invariant carry",
                "attribution_scope": "ancestral pressure, not a quotation or complete account of Noether's work",
            },
            "Wolfram-pressure": {
                "equations": [
                    "S_n = F^n(S_0)",
                    "y_n = Read(S_n)",
                    "compact F plus invariants does not imply a cheap route to y_n",
                ],
                "system_pressure": "the required trajectory and its resource account cannot be replaced by a compact rule description",
                "attribution_scope": "ancestral pressure, not a quotation or complete account of Wolfram's work",
            },
        },
        "construction_law": {
            "constraint_intersection": "K = K_math intersect K_eng",
            "minimal_sufficient_pile": "B_star = Argmin_{P' subset P}{|P'| : K(P') = K(P)}",
            "witness_realization": "x_hat = Bind(Execute(Compile(B_star)), Z_t)",
            "developmental_state": "Z_t = (P_t, M_t, Xi_t, rho_t)",
            "recursion": "rho_t -> GenerateCondition -> Intersect -> Compile -> Bind -> Perturb -> rho_(t+1)",
        },
        "constraint_members": list(operator.construction_constraints),
        "sample_survivor": sample["survivor_routes"],
        "sample_witness": sample["witness"],
        "valentia": sample["valentia"],
        "new_laws": [
            "DiagnosticForcesConstructionAction",
            "InvariantCarrySurvivesAdmittedVariation",
            "CompactGeneratorDoesNotEraseTrajectoryCost",
            "MinimalPilePreservesSurvivorFiber",
            "CompiledWitnessMustBindIntoState",
            "ConstructionResidueReentersGeneration",
            "ConstructionClassValentiaIsOutwardUnconsumedPorts",
        ],
        "source_cluster": {
            "invariant_intake": str(PIE_ROOT / "core" / "reality_invariant_intake_v0_1.py"),
            "self_sort_parent": str(PIE_ROOT / "operators" / "pie_main_operator_v1_9.py"),
            "self_projection_parent": str(PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"),
            "construction_description": str(
                PIE_ROOT / "PIE_v2.0" / "architecture" / "RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md"
            ),
            "failure_runtime": str(PIE_ROOT / "tools" / "run_failure_reintegrate_v0_1.py"),
        },
        "runtime_binding": {
            "surface": str(PIE_ROOT / "tools" / "run_failure_reintegrate_v0_1.py"),
            "change": "typed obstruction now selects and binds a construction witness before exporting its next action",
            "downstream_interfaces_modified": False,
        },
        "recovery": {
            "parent_projection": "Pi_parent(K_v0_33)=K_v0_32",
            "delete_read": "deleting RatioConstruendi restores label-only failure reintegration while v0.32 remains intact",
        },
        "carried_residue": [],
    }


def render_markdown(packet: dict[str, Any]) -> str:
    return rf"""# RATIO_CONSTRUENDI_CORE_UPDATE_PACKAGE_v0_1

```text
Noether-pressure: variation -> invariant carry
Wolfram-pressure: compact generator != executed trajectory
PIE: typed residue -> constraint pile -> survivor -> compile -> bind -> perturb
```

\[
K=K_{{math}}\cap K_{{eng}},
\qquad
\mathcal B^\star=\operatorname{{Argmin}}_{{\mathfrak P'\subseteq\mathfrak P}}
\{{|\mathfrak P'|:K(\mathfrak P')=K(\mathfrak P)\}}
\]

\[
\widehat x=\operatorname{{Bind}}(\operatorname{{Execute}}(\operatorname{{Compile}}(\mathcal B^\star)),Z_t)
\]

- frozen parent: `{packet['prior_core_version']}`
- owner: `{packet['operator_surface']}.ratio_construendi`
- runtime binding: `tools/run_failure_reintegrate_v0_1.py`
- downstream interface edits: `false`
- status: `{packet['status']}`
"""


def render_core(packet: dict[str, Any]) -> str:
    return f"""TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE

PARENT_EPOCH: 13
CHILD_EPOCH: 13
PARENT_CORE_VERSION: {packet['prior_core_version']}
SUCCESSOR_CHANGE: RatioConstruendi_v0_1
OPERATOR_OWNER: PIEMainOperatorV23
PRIMITIVE_PARENT: PrimitiveGenerator

The v0.32 self-projection primitive remains unchanged. This child adds the
developmental inverse of self-sort. Self-sort classifies existing artifacts;
RatioConstruendi converts typed residue into the minimal lawful construction
pile and binds its unique executable witness into the current pressure state.

ANCESTRAL PRESSURES:
  Noether-pressure:
    admitted variation must expose invariant carry.
    delta_B L = partial_mu K_B^mu
    partial_mu J_B^mu = 0 on solutions.

  Wolfram-pressure:
    S_n = F^n(S_0)
    y_n = Read(S_n)
    compact F plus its invariants does not erase the required trajectory.

  These names identify ancestry-bearing pressures. They are not quotations and
  do not claim to summarize either source body.

CONSTRUCTION:
  K_math = intersection_j Sat(C_j)
  K_eng  = recoverable invariant survivors under admitted transforms
  K       = K_math intersect K_eng

  B_star = Argmin_{{P' subset P}} |P'| subject to K(P') = K(P)
  x_hat  = Bind(Execute(Compile(B_star)), Z_t)
  Z_t    = (P_t, M_t, Xi_t, rho_t)

RECURSION:
  rho_t -> GenerateCondition -> Intersect -> Compile -> Bind -> Perturb -> rho_(t+1)

LOAD-BEARING CONSTRAINTS:
  diagnostic_fit
  invariant_preservation
  trajectory_accounting
  witness_realization
  provenance_binding

VALENTIA:
  member valences connect invariant transport, trajectory execution, survivor
  intersection, witness realization, and residue recursion.
  the class outward ports are the unconsumed connections exported by the bound
  construction witness.

RUNTIME BINDING:
  FailureReintegrate no longer exports only an action label.
  It asks RatioConstruendi to derive the action from the obstruction, prove the
  minimal sufficient pile by deletion, bind the witness, and export its
  valentia with the next pressure.

NEW LAWS:
  DiagnosticForcesConstructionAction
  InvariantCarrySurvivesAdmittedVariation
  CompactGeneratorDoesNotEraseTrajectoryCost
  MinimalPilePreservesSurvivorFiber
  CompiledWitnessMustBindIntoState
  ConstructionResidueReentersGeneration
  ConstructionClassValentiaIsOutwardUnconsumedPorts

RECOVERY:
  Pi_parent(K_v0_33)=K_v0_32
  Delete(RatioConstruendi_v0_1)
    => v0.32 survives and FailureReintegrate returns to label-only routing.

FORCING_RESIDUE: rho_genesis_missing_from_operative_core
OPEN_OBLIGATION: perturb every construction constraint and prove the runtime handoff
"""


def main() -> None:
    packet = build_package()
    write_json(JSON_OUT, packet)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MD_OUT.write_text(render_markdown(packet), encoding="utf-8")
    CORE_OUT.write_text(render_core(packet), encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

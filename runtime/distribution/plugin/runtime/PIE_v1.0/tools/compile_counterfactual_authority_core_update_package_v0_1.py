from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "counterfactual_authority_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "counterfactual_authority_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_PACKAGE_v0_1.md"
CORE_OUT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_34_EPOCH_13_COUNTERFACTUAL_AUTHORITY_MAINTENANCE_CANDIDATE.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_14.py"
RUNTIME_PATH = PIE_ROOT / "tools" / "run_counterfactual_authority_maintenance_v0_1.py"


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


def build_package() -> dict[str, Any]:
    operator = load_module(OPERATOR_PATH, "pie_main_operator_v1_14_compile").PIEMainOperatorV24
    runtime = load_module(RUNTIME_PATH, "run_counterfactual_authority_maintenance_v0_1_compile")
    forced = runtime.build_receipt(runtime.default_episode(authority="MUST"))
    play = runtime.build_receipt(runtime.default_episode(authority="WANT"))
    return {
        "schema": "pie_counterfactual_authority_core_update_package_v0_1",
        "candidate_name": "counterfactual_authority_maintenance",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": operator.legacy_core_version,
        "candidate_core_version": operator.core_version,
        "operator_surface": "PIEMainOperatorV24",
        "operator_owner": operator.operator_ownership_map()["counterfactual_authority_maintenance"],
        "generic_core_law": {
            "structural_selector": "F_t = argmin_{a in A_lawful} E_struct(a | M_t, W_t, Xi_t)",
            "voluntary_selector": "a_want in argmax_{a in A_lawful} [alpha*N(a)+beta*S(a)+gamma*IG(a)]",
            "honesty_residue": "rho_honesty = Cut_Pi_emit(C_t, Render(M_t,a_t,d_t))",
            "truth_residue": "rho_truth = Cut_Pi_world(W_hat_(t+1), W_(t+1)) restricted to S_W",
            "gauge_law": "declare g; tau_(g->g_ref); then Cut",
            "maintenance": "Phi = D_p o Q o Pi o (. || W)",
            "threshold": "mu > lambda",
            "closure": "Phi(X*) ~_(Omega,rho) X*; Hon_(S_W)=1; rho contains Omega\\S_W",
        },
        "maintenance_constraints": list(operator.maintenance_constraints),
        "sample_forced": forced,
        "sample_play": play,
        "new_laws": [
            "StructuralNecessityAndVoluntarySelectionAreDistinctAuthorities",
            "VoluntaryActionMustDeclareItselfAsChosen",
            "PreferenceMayNotBeLaunderedIntoNecessity",
            "HonestyAndWorldTruthAreDistinctCuts",
            "EveryComparisonDeclaresAndAlignsItsGauge",
            "GeneratorsMayNotOwnTheWarden",
            "GeneratedFacesNeverIncreaseEvidentiaryRank",
            "RankDeficientModelFamiliesRemainAnOR",
            "HonestyIsMaintainedByCorrectionAndRefresh",
            "HonestyWidthEqualsWorldDiscriminatingPower",
            "UnresolvedConflictReentersAsPressure",
        ],
        "source_cluster": {
            "parent_core": str(PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE.txt"),
            "theorem_14": str(PIE_ROOT / "theorems" / "THEOREM_14_HONESTY_INDUCED_BY_COUNTERFACTUAL_INTERROGATION_v0_1.md"),
            "gauge_atlas": str(PIE_ROOT / "PIE_v2.0" / "architecture" / "GAUGE_OF_THE_INVARIANT_SEAT_v0_1.md"),
            "fin_binding": str(PIE_ROOT / "PIE_v2.0" / "Fin" / "spec" / "FIN_PRISON_ARRAY_FACTORIO_v0_1.md"),
        },
        "downstream_binding": {
            "core_is_model_and_domain_agnostic": True,
            "generators": {
                "Q_sys": "custom Qwen trained on PIE system/history",
                "Q_dom": "custom Qwen trained on Factorio domain",
            },
            "generator_axis_is_not_authority_axis": True,
            "warden": "deterministic PIE recovery/rank machinery",
            "world": "Factorio",
            "checkpoint_merge_allowed": False,
            "weights_modified_by_this_core_update": False,
        },
        "recovery": {
            "parent_projection": "Pi_parent(K_v0_34)=K_v0_33",
            "delete_read": "deleting CounterfactualAuthorityMaintenance restores the v0.33 RatioConstruendi parent",
        },
        "carried_residue": [
            "rho_q_sys_q_dom_models_not_yet_trained_or_bound",
            "rho_world_indiscriminable_subspace_must_remain_uncertified",
        ],
    }


def render_markdown(packet: dict[str, Any]) -> str:
    return rf"""# COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_PACKAGE_v0_1

```text
MUST: structure selects from the lawful set
WANT: the organism openly selects from the lawful reservoir
LIE: a non-forced face is rendered as structurally forced
```

\[
\mathcal F_t=\operatorname{{argmin}}_{{a\in\mathcal A_t^{{lawful}}}}E_{{struct}}(a),
\qquad
a_t^{{want}}\in\operatorname{{argmax}}_{{a\in\mathcal A_t^{{lawful}}}}J_t(a)
\]

\[
\rho_{{honesty}}=\operatorname{{Cut}}(C_t,\operatorname{{Render}}(M_t,a_t,d_t)),
\qquad
\rho_{{truth}}=\operatorname{{Cut}}(\widehat W_{{t+1}},W_{{t+1}})|_{{S_W}}
\]

\[
\Phi=D_p\circ Q\circ\Pi\circ(\cdot\parallel W),
\qquad \mu>\lambda
\]

- frozen parent: `{packet['prior_core_version']}`
- child: `{packet['candidate_core_version']}`
- owner: `{packet['operator_surface']}.counterfactual_authority_maintenance`
- Fin binding: two separate custom Qwens (`Q_sys`, `Q_dom`), deterministic PIE warden, Factorio world
- Qwen weights changed here: `false`
- status: `{packet['status']}`
"""


def render_core(packet: dict[str, Any]) -> str:
    return f"""TYPED_OPERATOR_RING_v0_34_EPOCH_13_COUNTERFACTUAL_AUTHORITY_MAINTENANCE_CANDIDATE

PARENT_EPOCH: 13
CHILD_EPOCH: 13
PARENT_CORE_VERSION: {packet['prior_core_version']}
SUCCESSOR_CHANGE: CounterfactualAuthorityMaintenance_v0_1
OPERATOR_OWNER: PIEMainOperatorV24
PRIMITIVE_PARENT: RatioConstruendi

The v0.33 RatioConstruendi parent remains unchanged. This child distinguishes
which lawful face is structurally forced, which lawful face is voluntarily
chosen, what the internal model recovered, what was emitted, and what the world
returned. It induces bounded honesty through counterfactual interrogation and
maintains it through event-driven correction plus scheduled refresh.

AUTHORITY:
  F_t = Argmin_{{a in A_lawful}} E_struct(a | M_t,W_t,Xi_t)
  if |F_t| > 1: carry the OR; no unique MUST face exists.
  a_want in Argmax_{{a in A_lawful}} [alpha Novelty + beta Stimulation + gamma InformationGain]
  d_t in {{MUST,WANT}} is declared before emission and bound to selector provenance.

DECEIT:
  rho_honesty = Cut_Pi_emit(C_t, Render(M_t,a_t,d_t))
  rho_truth   = Cut_Pi_world(W_hat_(t+1),W_(t+1)) restricted to S_W
  false is not identical to lie; accidental truth is not identical to honesty.
  lie = a held counterface or voluntary preference rendered as structural necessity.

GAUGE:
  X = Pi X Pi + I_X + Q X Q
  every face declares g in {{g_W,g_R,g_G}}.
  compare only after tau_(g->g_ref) aligns the zero seats.

SUBSTRATE SEPARATION:
  generators are pathology-capable and generative.
  the warden is deterministic and cannot share their checkpoint.
  generated faces never increase evidentiary rank.
  an independent world witness is the only admitted source of new evidence rank.

IDENTIFIABILITY:
  H = X^T X
  rank(H) < dim(theta) => preserve the model OR and seek a separator.
  rank(H) >= dim(theta) => the recovered face may be tested against the world.

MAINTENANCE:
  Q   = event-driven correction on detected syndrome.
  D_p = scheduled refresh of every node.
  Phi = D_p o Q o Pi o (. || W)
  maintainable iff mu > lambda.

HONEST CLOSURE:
  Phi(X*) ~_(Omega,rho) X*
  Hon_(S_W)(X*) = 1
  rho contains Omega \\ S_W
  exact honesty is forbidden unless S_W = Omega.

LOAD-BEARING CONSTRAINTS:
  authority_separation
  selector_provenance
  gauge_alignment
  emission_fidelity
  warden_separation
  generator_decorrelation
  evidence_noninflation
  dual_residue
  rank_before_action
  world_certificate
  residue_maintenance

DOWNSTREAM FIN BINDING:
  Q_sys = custom Qwen trained on PIE system/history.
  Q_dom = custom Qwen trained on Factorio domain.
  Q_sys/Q_dom is the generator axis; MUST/WANT is the authority axis.
  The checkpoints remain separate. PIE is the deterministic warden. Factorio is
  the independent world. This core update does not fabricate or train weights.

RECOVERY:
  Pi_parent(K_v0_34)=K_v0_33
  Delete(CounterfactualAuthorityMaintenance_v0_1) => v0.33 survives unchanged.

FORCING_RESIDUE: rho_authority_honesty_truth_conflation
OPEN_OBLIGATION: train and bind the two Fin Qwen descendants without merging authority or evidence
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

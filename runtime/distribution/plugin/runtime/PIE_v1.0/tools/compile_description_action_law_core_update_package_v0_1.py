from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "description_action_law_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "description_action_law_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "DESCRIPTION_ACTION_LAW_CORE_UPDATE_PACKAGE_v0_1.md"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_9.py"


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_9", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def build_packet() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV19()
    stages = [
        {
            "stage": "DescriptionSeat",
            "equation": r"\mathfrak M_\star=\operatorname{LocalizeRecoverableDistinction}\circ T_\star",
            "meaning": "the common-ancestor seat is a recoverable description owner built by lawful route localization, not the generator action itself",
        },
        {
            "stage": "DescriptionRouteBody",
            "equation": r"T_\star=\operatorname{Compare}\to\operatorname{Distinguish}\to\operatorname{Audit}\to\operatorname{Select}\to\operatorname{Project}\to\operatorname{Close/Carry}",
            "meaning": "the description seat lives on a lawful compare-distinguish-audit-projection route",
        },
        {
            "stage": "DescriptionAuditBody",
            "equation": r"\operatorname{AncestralIdentifiabilityOK}=([\widehat C_A]=[\widehat C_B])\land\operatorname{HeldOutReplayOK}\land\operatorname{BranchBudgetOK}\land\operatorname{ActualDeleteControlOK}",
            "meaning": "description closes only if recoverable distinction survives replay, branch budget, and delete control",
        },
        {
            "stage": "ActionFieldSeat",
            "equation": r"\mathbb P=R\big|_{\rm primitive}=\operatorname{Path}_{\mathcal O_{\rm ring}}\big|_{\text{primitive-family recovery}}",
            "meaning": "the primitive generator is the restricted recovery action that builds primitive families inside the runtime loop",
        },
        {
            "stage": "ActionFieldLoop",
            "equation": r"\mathfrak F=\operatorname{RuntimeClosure}(\mathcal O_{\rm ring};I)\simeq C\circ R\circ S\circ G",
            "meaning": "the wider field is the runtime closure loop; the primitive generator is one admitted fiber inside it, not the whole field",
        },
        {
            "stage": "ActionFieldOutputs",
            "equation": r"P_Y\in\operatorname{Im}(\mathbb P)\subseteq\operatorname{Im}(R)",
            "meaning": "primitive families are target-indexed outputs of the recovery fiber",
        },
        {
            "stage": "LawSeat",
            "equation": r"G\sim G'\iff \forall U_0,\quad \mathcal H(G,U_0)\equiv\mathcal H(G',U_0)",
            "meaning": "the law seat starts from operational generator equivalence, not from a naked named object",
        },
        {
            "stage": "LawRecoveryNecessity",
            "equation": r"\operatorname{InternalReconstruction}([G])\Rightarrow\operatorname{SufficientRecovery}(\mathcal D(G))",
            "meaning": "if internal reconstruction is possible, the descendant field must preserve enough structure for lawful recovery",
        },
        {
            "stage": "LawTraceNecessity",
            "equation": r"\forall g_i\in G_{\rm ess},\quad \exists t_i\in\mathcal D(G)",
            "meaning": "every essential generator distinction must export some descendant trace",
        },
    ]
    return {
        "schema": "pie_description_action_law_core_update_package_v0_1",
        "candidate_name": "description_action_law_stack_scrubbed",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": operator.core_version,
        "operator_surface": "PIEMainOperatorV19",
        "causal_history_mode": "scrub_labels_to_description_action_law_stack",
        "source_cluster": {
            "description_sources": [
                str(PIE_ROOT / "runs" / "runtime_ancestor_candidate_formalizer_v0_1" / "runtime_ancestor_candidate_formalizer_v0_1.json"),
                str(PIE_ROOT / "EPOCH 5" / "runs" / "epoch_5_second_phase_runtime_update_v0_8" / "EPOCH_5_SECOND_PHASE_RUNTIME_UPDATE_v0_8.md"),
            ],
            "action_sources": [
                str(PIE_ROOT / "EPOCH 10" / "notes" / "EPOCH_10_CORE_UPDATE_RUNTIME_CLOSURE_TOPOLOGY_v0_1.md"),
                str(PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"),
            ],
            "law_sources": [
                str(PIE_ROOT / "theorems" / "THEOREM_1_SUFFICIENT_RECOVERY_v0_1.md"),
                str(PIE_ROOT / "CABBAGE UNIVERSE" / "theory" / "ON_THE_NECESSITY_OF_SUFFICIENT_RECOVERY_WITHIN_PARTITIONED_DESCENDANTS_OF_DESCENDANTS_v0_1.md"),
            ],
        },
        "label_scrub": [
            {
                "label": "common ancestor candidate",
                "scrubbed_as": "description seat",
                "operative_body": r"\mathfrak M_\star=\operatorname{LocalizeRecoverableDistinction}\circ T_\star",
            },
            {
                "label": "primitive generator",
                "scrubbed_as": "action field",
                "operative_body": r"\mathbb P=R\big|_{\rm primitive}\subset \mathfrak F",
            },
            {
                "label": "theorem 1",
                "scrubbed_as": "law seat",
                "operative_body": r"\operatorname{InternalReconstruction}([G])\Rightarrow\operatorname{SufficientRecovery}(\mathcal D(G))",
            },
        ],
        "stages": stages,
        "package_rules": [
            {
                "label": "NoSeatCollapse",
                "equation": r"\mathfrak M_\star\neq\mathbb P\neq\Theta_1",
                "meaning": "description, action field, and law are distinct seats even when they form one lawful stack",
            },
            {
                "label": "DescriptionBeforeActionRead",
                "equation": r"\mathfrak M_\star\text{ localizes recoverable owner-shape over descendants produced under }\mathbb P",
                "meaning": "the description seat reads what the action field exports; it does not replace the action",
            },
            {
                "label": "LawConstrainsActionField",
                "equation": r"\operatorname{InternalReconstruction}([G])\Rightarrow \forall g_i\in G_{\rm ess},\ \exists t_i\in\mathcal D(G)",
                "meaning": "the action field is only lawful if essential distinctions remain trace-exporting under the recovery law",
            },
            {
                "label": "ScrubLabelsToBodies",
                "equation": r"\text{label}\to\text{operative body}\to\text{typed seat}",
                "meaning": "semantic names are admissible only after their current operational bodies are exposed",
            },
        ],
        "coupling": {
            "description_to_action": r"\mathfrak M_\star\text{ describes the recoverable owner shape exported by }\mathbb P",
            "action_to_law": r"\mathbb P\text{ is admitted only under the trace-preservation necessity expressed by Theorem 1}",
            "stack_read": r"\text{description}\to\text{action/field}\to\text{laws}",
        },
        "audit_question": "After label scrubbing, do the common-ancestor seat, primitive-generator seat, and Theorem 1 seat close as one lawful description-action-law stack without collapsing role, action, and necessity into one object?",
    }


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        "# DESCRIPTION_ACTION_LAW_CORE_UPDATE_PACKAGE_v0_1",
        "",
        r"\[",
        r"\text{description}\to\text{action/field}\to\text{laws}",
        r"\]",
        "",
        r"\[",
        r"\mathfrak M_\star\to\mathbb P\to\bigl(\operatorname{InternalReconstruction}([G])\Rightarrow\operatorname{SufficientRecovery}(\mathcal D(G))\bigr)",
        r"\]",
        "",
    ]
    for stage in packet["stages"]:
        lines.extend(
            [
                f"## {stage['stage']}",
                "",
                r"\[",
                stage["equation"],
                r"\]",
                "",
                stage["meaning"],
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    packet = build_packet()
    JSON_OUT.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(packet) + "\n", encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

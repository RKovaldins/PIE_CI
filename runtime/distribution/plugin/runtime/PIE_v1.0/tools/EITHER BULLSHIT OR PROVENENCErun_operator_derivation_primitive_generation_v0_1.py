"""Primitive generator, set for Y=operator.

Same generator that produced Sigma_star = P|_{Y=separator}. It has no parameter
interface, so the target is set here and the receipt records what it was set to.

    P = R|_primitive        P_Y in Im(P) subseteq Im(R)
    PrimitiveIsRoleNotObjectClass

Y is the argument. The separator face froze it into an executor identity, which
is the role-into-object-class conflation the local-cut family exists to forbid;
this run sets Y=operator on the same generator rather than writing a second one.

The target is the class the failure reintegrator already routes and that nothing
has ever answered:

    missing_operator -> operator_derivation
    "Derive the least operator that makes the current route executable
     without inventing extra ontology."
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_9.py"
RUN_DIR = PIE_ROOT / "runs" / "operator_derivation_primitive_generation_v0_1"
JSON_OUT = RUN_DIR / "operator_derivation_primitive_generation_v0_1.json"
MD_OUT = RUN_DIR / "OPERATOR_DERIVATION_PRIMITIVE_GENERATION_v0_1.md"

# --- generator settings -----------------------------------------------------
TARGET_Y = "operator"
PARENT_FAMILY = "P_control_shell"
VARIANT = "operator_target"

TARGET_ROLE = "derive the least operator that makes the current route executable"
ADMISSIBLE_DOMAIN = (
    "routes whose next action class is operator_derivation under an admitted "
    "failure packet with the acting operator absent"
)
RECOVERY_CONTRACT = (
    "recover a minimal admitted route-executing operator and then dispatch the "
    "blocked route on the descendant surface"
)
MINIMALITY_READ = (
    "prefer the least admitted executing operator over invented ontology or "
    "owner-changing scaffold"
)
NEW_DESCENDANTS = ("route_executing_operator", "dispatch_closure", "executing_witness")
NOTES = ("P|_{Y=operator} is the operator face of the seated primitive generator.",)


def load_operator(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def as_dict(obj: Any) -> Any:
    if hasattr(obj, "__dataclass_fields__"):
        return {f: as_dict(getattr(obj, f)) for f in obj.__dataclass_fields__}
    if isinstance(obj, (tuple, list)):
        return [as_dict(v) for v in obj]
    if isinstance(obj, dict):
        return {k: as_dict(v) for k, v in obj.items()}
    return obj


def main() -> None:
    OPERATOR = load_operator(OPERATOR_PATH).PIEMainOperatorV19

    family_map = {f.name: f for f in OPERATOR.canonical_primitive_families()}
    parent = family_map[PARENT_FAMILY]

    path = OPERATOR.path_from_family(
        parent,
        VARIANT,
        target_role=TARGET_ROLE,
        admissible_domain=ADMISSIBLE_DOMAIN,
        recovery_contract=RECOVERY_CONTRACT,
        minimality_read=MINIMALITY_READ,
        descendants=parent.descendants + NEW_DESCENDANTS,
        notes=NOTES,
    )
    evaluation = OPERATOR.evaluate_primitive_path(path)
    packet = OPERATOR.primitive_recovery_owner_packet(path, evaluation)
    packet["alias_read"] = f"P|_{{Y={TARGET_Y}}}"
    packet["surface_owner"] = "PrimitiveGenerator"

    receipt: dict[str, Any] = {
        "schema": "pie_operator_derivation_primitive_generation_v0_1",
        "date": str(date.today()),
        "tool_surface": "PrimitiveGenerator",
        "symbol": "P_primitive",
        "generator_settings": {
            "target_Y": TARGET_Y,
            "parent_family": PARENT_FAMILY,
            "variant": VARIANT,
            "sibling_face": "Sigma_star = P|_{Y=separator}",
        },
        "path": as_dict(path),
        "evaluation": as_dict(evaluation),
        "primitive_owner_packet": as_dict(packet),
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ev = receipt["evaluation"]
    MD_OUT.write_text(
        "\n".join(
            [f"# OPERATOR_DERIVATION_PRIMITIVE_GENERATION_v0_1", "",
             f"- target: `P|_{{Y={TARGET_Y}}}`",
             f"- parent family: `{PARENT_FAMILY}`",
             f"- sibling face: `Sigma_star = P|_{{Y=separator}}`", "",
             "## Evaluation", ""]
            + [f"- `{k}`: {v}" for k, v in ev.items() if not isinstance(v, (list, dict))]
            + ["", "## Positive gaps", ""]
            + ([f"- {g}" for g in ev.get("positive_gaps", [])] or ["- none"])
            + [""]
        ),
        encoding="utf-8",
    )

    print(json.dumps({
        "target": f"P|_{{Y={TARGET_Y}}}",
        "parent_family": PARENT_FAMILY,
        "evaluation": {k: v for k, v in ev.items() if not isinstance(v, (list, dict))},
        "positive_gaps": ev.get("positive_gaps", []),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

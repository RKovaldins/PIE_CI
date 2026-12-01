from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"


def load_operator():
    spec = importlib.util.spec_from_file_location("pie_request_aperture_operator_v0_1", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load request-aperture operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV22


OPERATOR = load_operator()


def clean_text(value: Any) -> str:
    return " ".join(str(value or "").split())


def digest_payload(*values: Any) -> str:
    blob = json.dumps(values, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def card_values(cards: list[dict[str, Any]], *keys: str) -> list[str]:
    values: list[str] = []
    for card in cards:
        for key in keys:
            value = clean_text(card.get(key))
            if value:
                values.append(value)
                break
    return values


def request_descendants(translation_receipt: dict[str, Any]) -> dict[str, list[str]]:
    form = translation_receipt.get("translation_form") or {}
    declared = form.get("declared_input_cards") or []
    return {
        "declared_clauses": card_values(declared, "raw_text", "input_id"),
        "invariants": card_values(form.get("invariant_cards") or [], "statement", "invariant_id"),
        "pressures": card_values(form.get("pressure_cards") or [], "description", "pressure_id"),
        "controls": card_values(form.get("control_cards") or [], "description", "control_id"),
        "common_causes": card_values(form.get("common_cause_cards") or [], "description", "common_cause_id"),
    }


def requested_seats(translation_receipt: dict[str, Any]) -> list[str]:
    form = translation_receipt.get("translation_form") or {}
    return sorted(
        clean_text(row.get("field_id"))
        for row in form.get("domain_fields") or []
        if row.get("requested") and clean_text(row.get("field_id"))
    )


def instantiate(
    prompt: str,
    translation_receipt: dict[str, Any],
    compiler_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prompt_text = clean_text(prompt)
    descendants = request_descendants(translation_receipt)
    primitive = OPERATOR.self_projection_primitive(11)
    request_digest = digest_payload(prompt_text)
    aperture_id = f"request_aperture_{request_digest[:16]}"
    source_form_id = clean_text((translation_receipt.get("translation_form") or {}).get("form_id"))
    compiler_payload = compiler_payload or {}

    frozen_parent = {
        "aperture_kind": "request_relative",
        "primitive_equivalence_class": primitive.equivalence_class,
        "request_identity": None,
        "declared_clauses": [],
        "invariants": [],
        "pressures": [],
        "controls": [],
        "common_causes": [],
        "requested_seats": [],
    }
    candidate_child = {
        "aperture_kind": "request_relative",
        "primitive_equivalence_class": primitive.equivalence_class,
        "request_identity": request_digest,
        **descendants,
        "requested_seats": requested_seats(translation_receipt),
    }
    generated_cut = OPERATOR.generate_aperture_cut(
        [
            {
                "frozen_parent": frozen_parent,
                "candidate_child": candidate_child,
                "recoverability": {"violations": []},
            }
        ],
        seed_cut={
            "recovered": ["aperture_kind", "primitive_equivalence_class"],
            "monotone": [
                "declared_clauses",
                "invariants",
                "pressures",
                "controls",
                "common_causes",
                "requested_seats",
            ],
            "free": ["request_identity"],
        },
    )
    role_faces = {
        str(face.tau): {
            "block": face.block,
            "operator": face.operator,
            "direct_read": face.direct_read,
        }
        for face in primitive.role_faces
    }
    structural_signature = {
        "role_counts": {key: len(value) for key, value in descendants.items()},
        "requested_seats": candidate_child["requested_seats"],
        "deepest_stage": clean_text(translation_receipt.get("deepest_stage")),
    }
    return {
        "schema": "pie-request-relative-aperture-v0.1",
        "status": "REQUEST_APERTURE_INSTANTIATED",
        "aperture_id": aperture_id,
        "request_digest": request_digest,
        "request_text": prompt_text,
        "source_form_id": source_form_id,
        "parent_plan": "generic_operational_demand_intake",
        "primitive_parent": "P_local_cut",
        "primitive_owner": "PIEMainOperatorV22.self_projection_primitive",
        "primitive_equivalence_class": primitive.equivalence_class,
        "projection_owner": {
            "coordinates": list(primitive.owner_coordinates),
            "tau_role_map": role_faces,
        },
        "faces": {
            "identify": {
                "tau": 1,
                "request_digest": request_digest,
                "source_form_id": source_form_id,
                "request_text": prompt_text,
            },
            "generate": {
                "tau": 0,
                "descendants": descendants,
                "compiler_target": compiler_payload.get("compiler_target") or {},
            },
            "describe_recover": {
                "tau": -1,
                "requested_seats": candidate_child["requested_seats"],
                "generated_cut": generated_cut,
            },
        },
        "structural_signature": structural_signature,
        "structural_signature_digest": digest_payload(structural_signature),
        "closure_subject": aperture_id,
        "projection_law": "Pi_request K_(n+1) = K_n for this request aperture",
    }


def bind_translation(
    translation_receipt: dict[str, Any],
    request_aperture: dict[str, Any],
) -> dict[str, Any]:
    receipt = copy.deepcopy(translation_receipt)
    form = receipt.setdefault("translation_form", {})
    parent_binding = dict(form.get("domain_binding") or {})
    aperture_id = clean_text(request_aperture.get("aperture_id"))
    form["domain_binding"] = {
        "domain_id": aperture_id,
        "domain_label": f"Request-relative aperture {aperture_id}",
        "parent_plan": parent_binding,
        "request_digest": request_aperture.get("request_digest"),
    }
    form["parent_owner_class_digest"] = form.get("owner_class_digest")
    form["request_owner_class_digest"] = digest_payload(
        form.get("owner_class_digest"),
        request_aperture.get("request_digest"),
    )
    ancestry = f"request_aperture::{aperture_id}"
    for row in form.get("domain_fields") or []:
        row["aperture_id"] = aperture_id
        row["local_seat_id"] = f"{aperture_id}::{clean_text(row.get('seat_id'))}"
        row["derived_from"] = sorted(set(list(row.get("derived_from") or []) + [ancestry]))
    for collection_name in (
        "declared_input_cards",
        "invariant_cards",
        "pressure_cards",
        "control_cards",
        "common_cause_cards",
    ):
        for row in form.get(collection_name) or []:
            row["aperture_id"] = aperture_id
    receipt["request_aperture"] = copy.deepcopy(request_aperture)
    receipt["closure_subject"] = aperture_id
    return receipt


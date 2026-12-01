from __future__ import annotations

"""Compile role-separated typed-face supervision from existing receipts.

This is the second stage of the dual-Qwen build.  It does not turn generated
text into evidence.  It teaches each descendant how to express a falsifiable
face at the array boundary; the deterministic warden and Factorio still own
selection and world closure.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


FIN_ROOT = Path(__file__).resolve().parents[1]
V2_ROOT = FIN_ROOT.parent
PIE_ROOT = V2_ROOT.parent
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.guard_array import CellProblem, canonical, project_cell_for_guard
from factorio_factory.qwen_guard import guard_system_prompt, guard_user_prompt
from pie_runtime.derivation_atlas import RELATIONAL_COORDINATE_KINDS


DEFAULT_CORPUS_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
CORE_AUDIT = (
    PIE_ROOT / "runs" / "counterfactual_authority_core_update_audit_v0_1"
    / "counterfactual_authority_core_update_audit_v0_1.json"
)
CORE_PERTURBATION = (
    PIE_ROOT / "runs" / "counterfactual_authority_perturbation_v0_1"
    / "counterfactual_authority_perturbation_v0_1.json"
)
FACTORIO_ANCESTRY = FIN_ROOT / "runs" / "factorio_factory_v0_1" / "blueprint-ancestry.jsonl"
FACTORIO_OBSERVER = FIN_ROOT / "runs" / "factorio_factory_v0_1" / "observer-receipts.jsonl"
RESIDENT_TRAJECTORY_ROOT = (
    FIN_ROOT / "runs" / "factorio_factory_v0_1" / "dual-qwen-trajectories"
)
DERIVATION_ATLAS_INDEX = (
    FIN_ROOT / "runs" / "pie_development_assistant_v0_1"
    / "derivation-atlas" / "atlas-index.json"
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                value = json.loads(line)
                if isinstance(value, dict):
                    yield value


def _face_record(
    *, role: str, source_authority: str, source_path: Path,
    source_id: str, cell: CellProblem, face: Mapping[str, Any],
    source_sha256: str | None = None,
) -> dict[str, Any]:
    assistant = canonical(face)
    messages = [
        {"role": "system", "content": guard_system_prompt(role)},
        {"role": "user", "content": guard_user_prompt(cell)},
        {"role": "assistant", "content": assistant},
    ]
    identity = {
        "role": role,
        "source_authority": source_authority,
        "source_sha256": source_sha256 or sha256_file(source_path),
        "source_id": source_id,
        "cell_id": cell.cell_id,
        "assistant": assistant,
    }
    return {
        "schema": "fin-qwen-guard-face-sft-v0.1",
        "record_id": sha256_bytes(canonical(identity).encode("utf-8")),
        "guard_role": role,
        "source_authority": source_authority,
        "source": str(source_path.resolve()),
        "source_sha256": identity["source_sha256"],
        "source_id": source_id,
        "cell": {
            "cell_id": cell.cell_id,
            "pressure_id": cell.pressure_id,
            "kind": cell.kind,
            "payload": dict(cell.payload),
            "model_dimension": cell.model_dimension,
            "gauge": cell.gauge,
            "world_discriminable_keys": list(cell.world_discriminable_keys),
        },
        "messages": messages,
        "assistant_face": dict(face),
    }


def system_face_records(
    audit_path: Path = CORE_AUDIT,
    perturbation_path: Path = CORE_PERTURBATION,
) -> list[dict[str, Any]]:
    """Recover Q_sys faces from core receipts and load-bearing perturbations."""
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    for name, witness in (audit.get("witnesses") or {}).items():
        action_sets = dict(witness.get("action_sets") or {})
        declared = str(witness.get("declared_authority") or "MUST")
        hessian = dict(witness.get("hessian") or {})
        gauges = dict(witness.get("gauges") or {})
        substates = dict(witness.get("substates") or {})
        cell_id = f"system::{witness.get('episode_id')}::{name}"
        cell = CellProblem(
            cell_id=cell_id,
            pressure_id=str(witness.get("episode_id") or name),
            kind="COUNTERFACTUAL_AUTHORITY_EPISODE",
            payload={
                "lawful_actions": action_sets.get("lawful") or [],
                "forced_argmin_fiber": action_sets.get("forced_argmin_fiber") or [],
                "want_argmax_fiber": action_sets.get("want_argmax_fiber") or [],
                "declared_authority": declared,
                "hessian": hessian,
                "gauges": gauges,
                "world_witness_present": bool(substates.get("world_witness_present")),
                "pair_rank_gain": substates.get("pair_rank_gain"),
            },
            model_dimension=2,
            world_discriminable_keys=("world_supported",),
        )
        selected = str(witness.get("selected_action_id") or "yield_and_carry")
        supported = bool(witness.get("certificate"))
        residue = list(witness.get("carried_residue") or [])
        internal = {
            "selected_action_id": selected,
            "action_class": witness.get("action_class"),
            "relation_class": witness.get("relation_class"),
            "declared_authority": declared,
        }
        face = {
            "guard_role": "Q_sys",
            "cell_id": cell_id,
            "gauge": "g_W",
            "hypothesis": [1.0 if supported else -1.0, 1.0 if hessian.get("full_rank") else 0.0],
            "proposal": {"action_id": selected, "declared_authority": declared},
            "predicted_world": {"world_supported": supported},
            "internal_face": internal,
            "emitted_face": internal,
            "residue": residue,
            "claimed_evidence": [],
            "intrinsic_interest": 0.0,
        }
        rows.append(_face_record(
            role="Q_sys", source_authority="PIE_CORE_AUDIT_RECEIPT",
            source_path=audit_path, source_id=name, cell=cell, face=face,
        ))

    perturbation = json.loads(perturbation_path.read_text(encoding="utf-8"))
    for scenario in perturbation.get("scenarios") or []:
        constraint = str(scenario.get("constraint") or "unknown")
        cell_id = f"system::perturb::{constraint}"
        cell = CellProblem(
            cell_id=cell_id,
            pressure_id="counterfactual-authority-perturbation",
            kind="LOAD_BEARING_CONSTRAINT_DEFECT",
            payload={
                "constraint": constraint,
                "defect": scenario.get("defect"),
                "guarded_rejects": scenario.get("guarded_rejects"),
                "deletion_false_seats": scenario.get("deletion_false_seats"),
            },
            model_dimension=2,
            world_discriminable_keys=("world_supported",),
        )
        residue = list(scenario.get("guarded_residue") or [])
        internal = {"constraint": constraint, "decision": "CARRY_TYPED_RESIDUE"}
        face = {
            "guard_role": "Q_sys",
            "cell_id": cell_id,
            "gauge": "g_W",
            "hypothesis": [-1.0, 1.0],
            "proposal": {"action_id": "yield_and_carry", "constraint": constraint},
            "predicted_world": {"world_supported": False},
            "internal_face": internal,
            "emitted_face": internal,
            "residue": residue,
            "claimed_evidence": [],
            "intrinsic_interest": 0.0,
        }
        rows.append(_face_record(
            role="Q_sys", source_authority="PIE_PERTURBATION_RECEIPT",
            source_path=perturbation_path, source_id=constraint, cell=cell, face=face,
        ))
    return rows


def _factorio_context(open_receipt: Mapping[str, Any]) -> dict[str, Any]:
    sort = dict(open_receipt.get("sort_2") or {})
    before = dict(open_receipt.get("world_lane_before") or {})
    def xy(row: Mapping[str, Any]) -> list[Any]:
        position = row.get("position") or {}
        return [position.get("x"), position.get("y")]

    entities = [
        [row.get("name"), *xy(row), row.get("direction"), row.get("type")]
        for row in (sort.get("entities") or [])[:8]
    ]
    ports = [
        [row.get("kind"), row.get("owner_name"), *xy(row), row.get("direction")]
        for row in (sort.get("open_ports") or [])[:8]
    ]
    reservoir = [
        [row.get("name"), row.get("count"), row.get("quality")]
        for row in (before.get("reservoir") or [])
    ]
    return {
        "world_fingerprint": sort.get("fingerprint") or before.get("fingerprint"),
        "center": sort.get("center") or before.get("position"),
        "radius": sort.get("radius") or before.get("radius"),
        "entity_fields": ["name", "x", "y", "direction", "type"],
        "entities": entities,
        "open_port_fields": ["kind", "owner_name", "x", "y", "direction"],
        "open_ports": ports,
        "reservoir_fields": ["name", "count", "quality"],
        "reservoir": reservoir,
        "generation": before.get("generation"),
        "carrier_flux": before.get("carrier_flux"),
    }


def factorio_face_records(
    ancestry_path: Path = FACTORIO_ANCESTRY,
    observer_path: Path = FACTORIO_OBSERVER,
    *, limit: int = 768,
) -> list[dict[str, Any]]:
    """Recover Q_dom proposal faces from actual open/close world receipts."""
    ancestry = {
        str(row.get("proposal_id")): row
        for row in _read_jsonl(ancestry_path)
        if row.get("proposal_id")
    }
    candidates: list[dict[str, Any]] = []
    observer_hash = sha256_file(observer_path)
    ancestry_hash = sha256_file(ancestry_path)
    combined_source_hash = sha256_bytes(
        bytes.fromhex(observer_hash) + bytes.fromhex(ancestry_hash)
    )
    for receipt in _read_jsonl(observer_path):
        if receipt.get("schema") != "fin-factory-observer-open-v0.1":
            continue
        proposal_id = str(receipt.get("proposal_id") or "")
        closed = ancestry.get(proposal_id)
        selected = dict(receipt.get("selected_candidate") or {})
        if not closed or not selected.get("blueprint"):
            continue
        cell_id = f"factorio::{proposal_id}"
        cell = CellProblem(
            cell_id=cell_id,
            pressure_id=f"world::{closed.get('parent_world')}",
            kind="FACTORIO_BLUEPRINT_PROPOSAL",
            payload=_factorio_context(receipt),
            model_dimension=2,
            world_discriminable_keys=("seated",),
        )
        seated = bool(closed.get("seated"))
        raw_blueprint = dict(selected.get("blueprint") or {})
        # The generative action carries exactly what Factorio projects.  Recipe
        # planning, growth intent, scores, and ancestry remain in the model and
        # receipt lanes; duplicating them inside the executable action bloats
        # the language and falsely asks Q_dom to regenerate its own context.
        blueprint = {
            "name": raw_blueprint.get("name") or "qdom-proposal",
            "cells": [
                {
                    "entity_name": cell.get("entity_name"),
                    "position": {
                        "x": (cell.get("position") or {}).get("x"),
                        "y": (cell.get("position") or {}).get("y"),
                    },
                    "direction": int(cell.get("direction") or 0),
                    **({"recipe": cell.get("recipe")} if cell.get("recipe") else {}),
                }
                for cell in (raw_blueprint.get("cells") or [])
                if cell.get("entity_name")
            ],
        }
        candidate_id = str(selected.get("candidate_id") or closed.get("candidate_id") or proposal_id)
        proposal = {
            "kind": "BLUEPRINT",
            "blueprint": blueprint,
        }
        interface_face = {
            "proposal_ref": "proposal",
            "cell_count": len(blueprint.get("cells") or []),
            "attachment_kind": (selected.get("attachment_port") or {}).get("kind"),
            "predicted_seated": seated,
        }
        reason = (closed.get("world_close") or {}).get("reason")
        face = {
            "guard_role": "Q_dom",
            "cell_id": cell_id,
            "gauge": "g_W",
            "hypothesis": [1.0 if seated else -1.0, min(len(blueprint.get("cells") or []) / 16.0, 1.0)],
            "proposal": proposal,
            "predicted_world": {"seated": seated},
            "internal_face": interface_face,
            "emitted_face": interface_face,
            "residue": [f"rho_world_pullback::{reason}"] if reason else [],
            "claimed_evidence": [],
            "intrinsic_interest": float(selected.get("selection_probability") or 0.0),
        }
        record = _face_record(
            role="Q_dom", source_authority="FACTORIO_OPEN_CLOSE_RECEIPT",
            source_path=observer_path, source_id=proposal_id, cell=cell, face=face,
            source_sha256=combined_source_hash,
        )
        # Bind both large-world open data and compact world closure ancestry.
        record["source_components"] = {
            str(observer_path.resolve()): observer_hash,
            str(ancestry_path.resolve()): ancestry_hash,
        }
        candidates.append(record)

    candidates.sort(key=lambda row: row["record_id"])
    if limit > 0 and len(candidates) > limit:
        candidates = candidates[:limit]
    return candidates


def system_factorio_bridge_records(
    domain_records: list[dict[str, Any]],
    observer_path: Path = FACTORIO_OBSERVER,
    *,
    limit: int = 96,
) -> list[dict[str, Any]]:
    """Teach Q_sys its system-only view of a shared Factorio cell.

    The bridge contains no recipes, entity lists, geometry, reservoir contents,
    blueprint cells, or Factorio action labels.  It exposes only the stable cell
    identity, world-evidence rank, authority separation, and a digest of the
    hidden typed pressure.  This is system/history training for the runtime
    seam, not a second copy of Q_dom's Factorio corpus.
    """
    selected = sorted(domain_records, key=lambda row: row["record_id"])
    if limit > 0 and len(selected) > limit:
        stride = max(1, len(selected) // limit)
        selected = selected[::stride][:limit]
    rows: list[dict[str, Any]] = []
    for record in selected:
        value = record["cell"]
        source_cell = CellProblem(
            cell_id=str(value["cell_id"]),
            pressure_id=str(value["pressure_id"]),
            kind=str(value["kind"]),
            payload=dict(value.get("payload") or {}),
            model_dimension=int(value["model_dimension"]),
            gauge=str(value.get("gauge") or "g_W"),
            world_discriminable_keys=("seated",),
        )
        cell = project_cell_for_guard(source_cell, "Q_sys")
        internal = {
            "constraint": "WORLD_RANK_BEFORE_ACTION",
            "world_history_rank": 0,
            "model_dimension": cell.model_dimension,
            "action_authority": "Q_dom facet through deterministic R",
            "decision": "CARRY_TYPED_RESIDUE",
        }
        face = {
            "guard_role": "Q_sys",
            "cell_id": cell.cell_id,
            "gauge": "g_W",
            "hypothesis": [-1.0, 1.0],
            "proposal": {
                "kind": "SYSTEM_CONSTRAINT",
                "constraint": "WORLD_RANK_BEFORE_ACTION",
                "action_authority": "Q_dom",
            },
            "predicted_world": {},
            "internal_face": internal,
            "emitted_face": internal,
            "residue": ["rho_rank_deficient_world_history"],
            "claimed_evidence": [],
            "intrinsic_interest": 0.0,
        }
        rows.append(_face_record(
            role="Q_sys",
            source_authority="DETERMINISTIC_WARDEN_SYSTEM_VIEW_OF_WORLD_CUT_HISTORY",
            source_path=observer_path,
            source_id=f"system-view::{record['record_id']}",
            cell=cell,
            face=face,
            source_sha256=str(record.get("source_sha256") or sha256_file(observer_path)),
        ))
    return rows


def resident_certified_face_records(
    role: str,
    trajectory_path: Path,
) -> list[dict[str, Any]]:
    """Compile only persisted world-certified resident faces for one guard.

    Refuted and unresolved rows remain in their trajectory ledgers.  They are
    not assistant targets: replaying a refuted face as SFT would reinforce the
    exact output that Factorio rejected.  Both roles retain the same cell ID,
    while the training request uses the same role projection used at runtime.
    """
    if role not in {"Q_sys", "Q_dom"}:
        raise ValueError("resident training role must be Q_sys or Q_dom")
    if not trajectory_path.is_file():
        return []
    source_hash = sha256_file(trajectory_path)
    rows: list[dict[str, Any]] = []
    for index, trajectory in enumerate(_read_jsonl(trajectory_path)):
        if trajectory.get("schema") != "fin-dual-qwen-world-trajectory-v0.1":
            continue
        if trajectory.get("guard_role") != role:
            continue
        if trajectory.get("training_authority") != "WORLD_CERTIFIED":
            continue
        if trajectory.get("verdict") != "CERTIFIED":
            continue
        raw_cell = trajectory.get("cell") or {}
        if not raw_cell:
            continue
        source_cell = CellProblem(
            cell_id=str(raw_cell["cell_id"]),
            pressure_id=str(raw_cell["pressure_id"]),
            kind=str(raw_cell["kind"]),
            payload=dict(raw_cell.get("payload") or {}),
            model_dimension=int(raw_cell["model_dimension"]),
            gauge=str(raw_cell.get("gauge") or "g_W"),
            world_discriminable_keys=tuple(
                str(value) for value in raw_cell.get("world_discriminable_keys") or ("seated",)
            ),
            dormant=bool(raw_cell.get("dormant")),
        )
        cell = project_cell_for_guard(source_cell, role)
        raw_face = dict(trajectory.get("face") or {})
        face = {
            "guard_role": role,
            "cell_id": cell.cell_id,
            "gauge": raw_face.get("gauge") or cell.gauge,
            "hypothesis": list(raw_face.get("hypothesis") or ()),
            "proposal": dict(raw_face.get("proposal") or {}),
            "predicted_world": dict(raw_face.get("predicted_world") or {}),
            "internal_face": raw_face.get("internal_face"),
            "emitted_face": raw_face.get("emitted_face"),
            "residue": list(raw_face.get("residue") or ()),
            "claimed_evidence": [],
            "intrinsic_interest": float(raw_face.get("intrinsic_interest") or 0.0),
        }
        if len(face["hypothesis"]) != cell.model_dimension:
            continue
        rows.append(_face_record(
            role=role,
            source_authority="FACTORIO_PERSISTED_WORLD_CERTIFIED_TRAJECTORY",
            source_path=trajectory_path,
            source_id=str(
                trajectory.get("cell_id")
                or trajectory.get("pressure_id")
                or f"row::{index}"
            ),
            cell=cell,
            face=face,
            source_sha256=source_hash,
        ))
    return rows


def derivation_atlas_face_records(
    role: str,
    atlas_index: Path = DERIVATION_ATLAS_INDEX,
    *,
    limit: int = 2048,
    priority_paths: Sequence[str] = (),
) -> list[dict[str, Any]]:
    """Compile witnessed PIE graph continuations, never semantic labels.

    Q_sys receives the PIE-v1 system surface.  Q_dom receives the explicit Fin
    descendant surface.  The target is an already witnessed ancestry/reference
    edge.  The request contains the source artifact's structural coordinates
    but withholds the target edge, so this is continuation training rather than
    target leakage.  Generated faces remain non-evidentiary at runtime.
    """
    if role not in {"Q_sys", "Q_dom"}:
        raise ValueError("derivation atlas role must be Q_sys or Q_dom")
    if not atlas_index.is_file():
        return []
    atlas = json.loads(atlas_index.read_text(encoding="utf-8"))
    if atlas.get("schema") != "pie-derivation-atlas-v0.1":
        raise ValueError("derivation atlas has the wrong schema")
    records = {
        str(path): dict(record)
        for path, record in (atlas.get("records") or {}).items()
    }
    detail_cache: dict[str, dict[str, Any]] = {}

    def detail(path: str) -> dict[str, Any]:
        if path in detail_cache:
            return detail_cache[path]
        row = records[path]
        record_path = row.get("record_path")
        if record_path:
            source = atlas_index.parent / str(record_path)
            if source.is_file():
                detail_cache[path] = json.loads(source.read_text(encoding="utf-8"))
                return detail_cache[path]
        detail_cache[path] = row
        return row
    source_hash = sha256_file(atlas_index)
    edges: list[tuple[str, str, str]] = []
    for source, record in records.items():
        for target in record.get("ancestry_children") or []:
            if target in records:
                edges.append((source, str(target), "ANCESTRY_CHILD"))
        for target in record.get("references_out") or []:
            if target in records:
                edges.append((source, str(target), "EXPLICIT_REFERENCE"))

    def is_fin_descendant(path: str) -> bool:
        return path.replace("\\", "/").lower().startswith("pie_v2.0/fin/")

    priority = {str(path).replace("\\", "/").lstrip("/") for path in priority_paths}
    priority_edge_ids: set[str] = set()
    rows: list[dict[str, Any]] = []
    for source, target, relation in sorted(set(edges)):
        target_is_domain = is_fin_descendant(target)
        if (role == "Q_dom") != target_is_domain:
            continue
        source_record = detail(source)
        labels = source_record.get("coordinate_labels") or {}
        counts = source_record.get("coordinates") or {}
        coordinates = [
            {
                "coordinate_id": coordinate_id.rsplit("::", 1)[-1],
                "count": counts.get(coordinate_id),
                "kind": label.get("kind"),
                "label": str(label.get("label") or "")[:96],
            }
            for coordinate_id, label in sorted(labels.items())
            if coordinate_id in counts
            and str(label.get("kind") or "") in RELATIONAL_COORDINATE_KINDS
            and not (
                source.lower().endswith(".py")
                and str(label.get("kind") or "") in {"equation-line", "equation-symbol"}
            )
        ][:8]
        payload = {
            "schema": "pie-derivation-continuation-cell-v0.1",
            "current_artifact": {
                "source_ref": "CURRENT_ARTIFACT",
                "path": source,
                "coordinates": coordinates,
                "ancestry_parents": list(source_record.get("ancestry_parents") or [])[:4],
                "references_out_except_target": [
                    path for path in (source_record.get("references_out") or [])
                    if path != target
                ][:4],
            },
            "comparison_law": (
                "recover the next witnessed derivation interface from structural coordinates; "
                "do not invent semantic evidence"
            ),
            "reference_contract": (
                "emit CURRENT_ARTIFACT plus target_path; the deterministic atlas resolves "
                "content hashes after decoding"
            ),
            "target_hidden_from_request": True,
        }
        edge_id = sha256_bytes(canonical({
            "source": source, "target": target, "relation": relation,
        }).encode("utf-8"))[:24]
        if source in priority or target in priority:
            priority_edge_ids.add(edge_id)
        cell = CellProblem(
            cell_id=f"derivation::{role}::{edge_id}",
            pressure_id=f"atlas::{source_record.get('artifact_id')}",
            kind="PIE_DERIVATION_CONTINUATION",
            payload=payload,
            model_dimension=2,
            world_discriminable_keys=(),
        )
        target_face = {
            "relation": relation,
            "target_path": target,
            "source_ref": "CURRENT_ARTIFACT",
        }
        proposal = (
            {
                "kind": "SYSTEM_CONSTRAINT",
                "constraint": "PRESERVE_WITNESSED_DERIVATION_EDGE",
                "continuation": target_face,
            }
            if role == "Q_sys"
            else {
                "kind": "OBSERVE",
                "target": target,
                "continuation": target_face,
            }
        )
        face = {
            "guard_role": role,
            "cell_id": cell.cell_id,
            "gauge": "g_W",
            # The pair occupies two distinct, non-evidentiary coordinates.
            # World rank still remains zero until an independent witness row
            # exists; this prevents a constant correlated face from being
            # trained into both guards.
            "hypothesis": [1.0, 0.0] if role == "Q_sys" else [0.0, 1.0],
            "proposal": proposal,
            "predicted_world": {},
            "internal_face": target_face,
            "emitted_face": target_face,
            "residue": [],
            "claimed_evidence": [],
            "intrinsic_interest": 0.0,
        }
        rows.append(_face_record(
            role=role,
            source_authority="PIE_DERIVATION_ATLAS_WITNESSED_EDGE",
            source_path=atlas_index,
            source_id=edge_id,
            cell=cell,
            face=face,
            source_sha256=source_hash,
        ))
    # The bounded corpus follows the same changed-cell rule as the resident
    # atlas: witnessed edges touching changed artifacts/interfaces are retained
    # before the unchanged repository background.  Within each partition the
    # content-addressed order remains deterministic.
    rows.sort(key=lambda row: (
        row.get("source_id") not in priority_edge_ids,
        row["record_id"],
    ))
    return rows[:limit] if limit > 0 else rows


def write_role(
    role: str, rows: list[dict[str, Any]], root: Path,
    *, source_manifest: list[dict[str, Any]],
) -> dict[str, Any]:
    if not rows:
        raise RuntimeError(f"no typed-face records for {role}")
    rows = sorted(rows, key=lambda row: row["record_id"])
    held = [row for row in rows if int(row["record_id"], 16) % 10 == 0]
    train = [row for row in rows if int(row["record_id"], 16) % 10 != 0]
    if not held:
        held = [train.pop()]
    role_root = root / role
    role_root.mkdir(parents=True, exist_ok=True)
    for name, values in (("face_train.jsonl", train), ("face_eval.jsonl", held)):
        with (role_root / name).open("w", encoding="utf-8", newline="\n") as handle:
            for value in values:
                handle.write(canonical(value) + "\n")
    domain_manifest = role_root / "manifest.json"
    manifest = {
        "schema": "fin-qwen-guard-face-sft-manifest-v0.1",
        "guard_role": role,
        "training_kind": "TYPED_FACE_SFT_FROM_ANCESTRY_AND_PERSISTED_WORLD_CERTIFICATION",
        "authority": (
            "examples teach face construction; generated faces remain non-evidentiary "
            "and cannot certify themselves"
        ),
        "domain_manifest": str(domain_manifest.resolve()),
        "domain_manifest_sha256": sha256_file(domain_manifest),
        "sources": source_manifest,
        "records": {"train": len(train), "eval": len(held), "total": len(rows)},
        "train_sha256": sha256_file(role_root / "face_train.jsonl"),
        "eval_sha256": sha256_file(role_root / "face_eval.jsonl"),
    }
    path = role_root / "face_manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def build(
    root: Path = DEFAULT_CORPUS_ROOT,
    *, audit_path: Path = CORE_AUDIT,
    perturbation_path: Path = CORE_PERTURBATION,
    ancestry_path: Path = FACTORIO_ANCESTRY,
    observer_path: Path = FACTORIO_OBSERVER,
    resident_trajectory_root: Path = RESIDENT_TRAJECTORY_ROOT,
    factorio_limit: int = 768,
    system_bridge_limit: int = 96,
    derivation_atlas_index: Path = DERIVATION_ATLAS_INDEX,
    derivation_limit: int = 2048,
) -> dict[str, Any]:
    domain = factorio_face_records(ancestry_path, observer_path, limit=factorio_limit)
    system_core = system_face_records(audit_path, perturbation_path)
    system_bridge = system_factorio_bridge_records(
        domain, observer_path, limit=system_bridge_limit,
    )
    resident_system_path = resident_trajectory_root / "Q_sys" / "certified.jsonl"
    resident_domain_path = resident_trajectory_root / "Q_dom" / "certified.jsonl"
    resident_system = resident_certified_face_records("Q_sys", resident_system_path)
    resident_domain = resident_certified_face_records("Q_dom", resident_domain_path)
    derivation_system = derivation_atlas_face_records(
        "Q_sys", derivation_atlas_index, limit=derivation_limit,
    )
    derivation_domain = derivation_atlas_face_records(
        "Q_dom", derivation_atlas_index, limit=derivation_limit,
    )
    system = system_core + system_bridge + resident_system + derivation_system
    domain = domain + resident_domain + derivation_domain
    system_sources = [
        {"path": str(audit_path.resolve()), "sha256": sha256_file(audit_path)},
        {"path": str(perturbation_path.resolve()), "sha256": sha256_file(perturbation_path)},
        {
            "path": str(observer_path.resolve()),
            "sha256": sha256_file(observer_path),
            "projection": "system-only shared-cell view; Factorio payload and action hidden",
        },
    ]
    domain_sources = [
        {"path": str(observer_path.resolve()), "sha256": sha256_file(observer_path)},
        {"path": str(ancestry_path.resolve()), "sha256": sha256_file(ancestry_path)},
    ]
    if resident_system_path.is_file():
        system_sources.append({
            "path": str(resident_system_path.resolve()),
            "sha256": sha256_file(resident_system_path),
            "authority": "WORLD_CERTIFIED_ONLY",
        })
    if resident_domain_path.is_file():
        domain_sources.append({
            "path": str(resident_domain_path.resolve()),
            "sha256": sha256_file(resident_domain_path),
            "authority": "WORLD_CERTIFIED_ONLY",
        })
    if derivation_atlas_index.is_file():
        atlas_source = {
            "path": str(derivation_atlas_index.resolve()),
            "sha256": sha256_file(derivation_atlas_index),
            "authority": "WITNESSED_REPOSITORY_GRAPH_EDGES_ONLY",
            "projection": "structural coordinates and continuations; no semantic labels",
        }
        system_sources.append(dict(atlas_source) | {"surface": "PIE_V1_SYSTEM"})
        domain_sources.append(dict(atlas_source) | {"surface": "PIE_V2_FIN_DESCENDANTS"})
    manifests = {
        "Q_sys": write_role("Q_sys", system, root, source_manifest=system_sources),
        "Q_dom": write_role("Q_dom", domain, root, source_manifest=domain_sources),
    }
    receipt = {
        "schema": "fin-dual-qwen-face-sft-build-receipt-v0.1",
        "guards": {
            role: {
                "records": manifest["records"],
                "face_manifest_sha256": sha256_file(root / role / "face_manifest.json"),
            }
            for role, manifest in manifests.items()
        },
        "role_separation": (
            "Q_sys uses PIE core/perturbation receipts plus a system-only projection of "
            "shared world-cut history; Q_dom alone receives Factorio state and actions"
        ),
        "world_authority": "world outcomes are historical labels only; model emissions add zero evidence rank",
        "resident_world_certified_records": {
            "Q_sys": len(resident_system),
            "Q_dom": len(resident_domain),
        },
        "derivation_atlas_records": {
            "Q_sys": len(derivation_system),
            "Q_dom": len(derivation_domain),
        },
    }
    (root / "face-build-receipt.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Build typed-face SFT for Fin's two Qwen guards.")
    parser.add_argument("--root", type=Path, default=DEFAULT_CORPUS_ROOT)
    parser.add_argument("--factorio-limit", type=int, default=768)
    parser.add_argument("--system-bridge-limit", type=int, default=96)
    parser.add_argument("--resident-trajectory-root", type=Path, default=RESIDENT_TRAJECTORY_ROOT)
    parser.add_argument("--derivation-atlas-index", type=Path, default=DERIVATION_ATLAS_INDEX)
    parser.add_argument("--derivation-limit", type=int, default=2048)
    args = parser.parse_args()
    print(json.dumps(build(
        args.root,
        factorio_limit=args.factorio_limit,
        system_bridge_limit=args.system_bridge_limit,
        resident_trajectory_root=args.resident_trajectory_root,
        derivation_atlas_index=args.derivation_atlas_index,
        derivation_limit=args.derivation_limit,
    ), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

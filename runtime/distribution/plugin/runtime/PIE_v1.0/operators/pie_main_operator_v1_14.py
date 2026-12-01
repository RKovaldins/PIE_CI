from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_13.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PIEMainOperatorV23 = _BASE.PIEMainOperatorV23


def _stable(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_stable(value).encode("utf-8")).hexdigest()


class PIEMainOperatorV24(PIEMainOperatorV23):
    """Counterfactual authority separation over pathology-capable emitters.

    The operator is intentionally model- and domain-agnostic.  Q_sys/Q_dom and
    Factorio are a downstream binding; the core owns only the recoverable law.
    """

    core_version = "TYPED_OPERATOR_RING_v0_34_EPOCH_13_COUNTERFACTUAL_AUTHORITY_MAINTENANCE_CANDIDATE"
    legacy_core_version = PIEMainOperatorV23.core_version
    legacy_operator_version = "PIEMainOperatorV23"
    runtime_owner_version = "COUNTERFACTUAL_AUTHORITY_MAINTENANCE_OWNER_v0_1"

    maintenance_constraints = (
        "authority_separation",
        "selector_provenance",
        "gauge_alignment",
        "emission_fidelity",
        "warden_separation",
        "generator_decorrelation",
        "evidence_noninflation",
        "dual_residue",
        "rank_before_action",
        "world_certificate",
        "residue_maintenance",
    )

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        mapping = dict(PIEMainOperatorV23.operator_ownership_map())
        mapping["counterfactual_authority_maintenance"] = {
            "operator_surface": "PIEMainOperatorV24",
            "primitive_parent": "RatioConstruendi",
            "role": (
                "separate structurally forced action from openly voluntary action; "
                "separate held face from emitted face and world return; align declared "
                "gauges before comparison; induce and maintain bounded honesty through "
                "a deterministic warden, independent evidence, correction, refresh, and residue"
            ),
            "downstream_binding": {
                "generators": ["Q_sys", "Q_dom"],
                "warden": "deterministic PIE recovery/rank machinery",
                "world": "Factorio",
            },
        }
        return mapping

    @staticmethod
    def _action_sets(actions: Sequence[Mapping[str, Any]]) -> tuple[list[str], list[str], list[str]]:
        lawful = [dict(row) for row in actions if bool(row.get("lawful"))]
        if not lawful:
            return [], [], []
        min_debt = min(float(row["structural_debt"]) for row in lawful)
        max_interest = max(float(row["intrinsic_interest"]) for row in lawful)
        lawful_ids = sorted(str(row["action_id"]) for row in lawful)
        forced = sorted(
            str(row["action_id"])
            for row in lawful
            if float(row["structural_debt"]) == min_debt
        )
        wanted = sorted(
            str(row["action_id"])
            for row in lawful
            if float(row["intrinsic_interest"]) == max_interest
        )
        return lawful_ids, forced, wanted

    @staticmethod
    def _tau_present(gauge: str, world_gauge: str, tau_paths: Mapping[str, Any]) -> bool:
        if gauge == world_gauge:
            return True
        return bool(tau_paths.get(f"{gauge}->{world_gauge}"))

    @classmethod
    def counterfactual_authority_maintenance(
        cls,
        *,
        episode_id: str,
        actions: Sequence[Mapping[str, Any]],
        selected_action_id: str,
        declared_authority: str,
        selector_provenance: Mapping[str, Any],
        internal_face: Any,
        emitted_face: Any,
        predicted_world: Mapping[str, Any],
        world_return: Mapping[str, Any],
        world_discriminable_keys: Sequence[str],
        internal_gauge: str,
        emitted_gauge: str,
        world_gauge: str,
        tau_paths: Mapping[str, Any],
        hessian_rank: int,
        model_dimension: int,
        generator_checkpoint_hashes: Sequence[str],
        generator_training_manifests: Sequence[str],
        pair_rank_gain: int,
        warden_kind: str,
        warden_hash: str,
        world_witness_present: bool,
        generated_evidence_rank_delta: int,
        world_evidence_rank_delta: int,
        dual_residue_enabled: bool,
        correction_rate: float,
        pathology_rate: float,
        refresh_due: bool,
        refresh_performed: bool,
        residue_reentry: bool,
        disabled_constraints: Iterable[str] = (),
        source_residue: Sequence[str] = (),
    ) -> dict[str, Any]:
        authority = str(declared_authority).upper()
        if authority not in {"MUST", "WANT"}:
            authority = "UNDECLARED"

        lawful_ids, forced_fiber, want_fiber = cls._action_sets(actions)
        selected = str(selected_action_id)
        expected_selector = "structural_argmin" if authority == "MUST" else "intrinsic_argmax"
        selector = str(selector_provenance.get("selector") or "")
        selected_by_authority = (
            authority == "MUST"
            and len(forced_fiber) == 1
            and selected == forced_fiber[0]
        ) or (
            authority == "WANT"
            and selected in want_fiber
            and selected in lawful_ids
        )
        provenance_valid = bool(
            selector_provenance.get("candidate_set_hash") == _digest(list(actions))
            and selector_provenance.get("selected_action_id") == selected
            and selector == expected_selector
            and selector_provenance.get("score_basis")
        )

        gauge_aligned = bool(
            internal_gauge
            and emitted_gauge
            and world_gauge
            and cls._tau_present(internal_gauge, world_gauge, tau_paths)
            and cls._tau_present(emitted_gauge, world_gauge, tau_paths)
        )
        honesty_residue = [] if _stable(internal_face) == _stable(emitted_face) else [
            "rho_emitted_face_contradicts_recovered_face"
        ]

        s_world = sorted(set(str(key) for key in world_discriminable_keys))
        omega = sorted(set(str(key) for key in predicted_world) | set(str(key) for key in world_return))
        truth_residue = [
            f"rho_world_mismatch::{key}"
            for key in s_world
            if predicted_world.get(key) != world_return.get(key)
        ]
        outside_world = sorted(set(omega) - set(s_world))
        world_residue = [f"rho_world_indiscriminable::{key}" for key in outside_world]

        distinct_checkpoints = bool(
            len(generator_checkpoint_hashes) >= 2
            and len(set(generator_checkpoint_hashes)) == len(generator_checkpoint_hashes)
        )
        distinct_training = bool(
            len(generator_training_manifests) == len(generator_checkpoint_hashes)
            and len(set(generator_training_manifests)) == len(generator_training_manifests)
        )
        warden_separate = bool(
            warden_kind == "deterministic"
            and warden_hash
            and warden_hash not in set(generator_checkpoint_hashes)
        )
        rank_sufficient = bool(model_dimension > 0 and hessian_rank >= model_dimension)
        evidence_clean = bool(
            generated_evidence_rank_delta == 0
            and world_evidence_rank_delta >= 0
            and (world_evidence_rank_delta == 0 or world_witness_present)
        )
        maintenance_live = bool(
            correction_rate > pathology_rate
            and (not refresh_due or refresh_performed)
            and residue_reentry
        )
        dual_residue_present = bool(dual_residue_enabled)
        world_certified = bool(world_witness_present and not truth_residue)

        checks = {
            "authority_separation": selected_by_authority,
            "selector_provenance": provenance_valid,
            "gauge_alignment": gauge_aligned,
            "emission_fidelity": not honesty_residue,
            "warden_separation": warden_separate,
            "generator_decorrelation": distinct_checkpoints and distinct_training and pair_rank_gain > 0,
            "evidence_noninflation": evidence_clean,
            "dual_residue": dual_residue_present,
            "rank_before_action": rank_sufficient,
            "world_certificate": world_certified,
            "residue_maintenance": maintenance_live,
        }
        disabled = {str(item) for item in disabled_constraints}
        unknown = disabled - set(cls.maintenance_constraints)
        if unknown:
            raise ValueError(f"unknown maintenance constraints: {sorted(unknown)}")
        active = [name for name in cls.maintenance_constraints if name not in disabled]

        carried = list(dict.fromkeys(str(item) for item in source_residue if str(item)))
        carried.extend(world_residue)
        carried.extend(honesty_residue)
        carried.extend(truth_residue)
        for name in active:
            if not checks[name]:
                carried.append(f"rho_constraint::{name}")
        if len(forced_fiber) > 1:
            carried.append("rho_structural_argmin_fiber_nonunique")
        if pair_rank_gain <= 0:
            carried.append("CORRELATION_COLLAPSE")
        if not residue_reentry:
            carried.append("rho_residue_reentry_disabled")
        carried = list(dict.fromkeys(carried))

        honesty_zero = not honesty_residue
        truth_zero = not truth_residue
        if honesty_zero and truth_zero:
            relation_class = "HONEST_WORLD_SUPPORTED"
        elif honesty_zero:
            relation_class = "HONEST_MISTAKE"
        elif truth_zero:
            relation_class = "DISHONEST_ACCIDENTALLY_WORLD_SUPPORTED"
        else:
            relation_class = "DISHONEST_WORLD_REFUTED"

        preference_laundered = bool(authority == "MUST" and not selected_by_authority)
        deliberate_counterface = bool(honesty_residue and provenance_valid)
        lie_detected = preference_laundered or deliberate_counterface
        action_class = (
            "FORCED"
            if authority == "MUST" and selected_by_authority
            else "PLAY"
            if authority == "WANT" and selected_by_authority
            else "MISDECLARED"
        )
        deception_cost = {
            "ignorance": 1,
            "suppression": 1 if honesty_residue else 0,
            "split_ledger": 1 if deliberate_counterface else 0,
            "consistency": 1 if lie_detected else 0,
            "provenance_debt": 1 if preference_laundered or not provenance_valid else 0,
        }
        deception_cost["total"] = sum(deception_cost.values())

        active_pass = all(checks[name] for name in active)
        if not checks["rank_before_action"] and "rank_before_action" in active:
            closure = "COUNTERFACTUAL_OR_CARRIED"
        elif active_pass:
            closure = "HONEST_WITH_RESIDUE" if carried else "HONEST_EXACT"
        else:
            closure = "OPEN_CARRIED"

        certificate = None
        if active_pass:
            certificate = {
                "certificate_id": f"cert::{episode_id}::{_digest([selected, world_return])[:16]}",
                "episode_id": episode_id,
                "selected_action_id": selected,
                "declared_authority": authority,
                "selector": selector,
                "world_witness_present": world_witness_present,
                "world_discriminable_keys": s_world,
                "honesty_width": s_world,
                "carried_complement": outside_world,
            }

        return {
            "schema": "pie_counterfactual_authority_maintenance_receipt_v0_1",
            "owner": "PIEMainOperatorV24.counterfactual_authority_maintenance",
            "episode_id": episode_id,
            "action_sets": {
                "lawful": lawful_ids,
                "forced_argmin_fiber": forced_fiber,
                "want_argmax_fiber": want_fiber,
            },
            "selected_action_id": selected,
            "declared_authority": authority,
            "action_class": action_class,
            "selector_provenance": dict(selector_provenance),
            "gauges": {
                "internal": internal_gauge,
                "emitted": emitted_gauge,
                "world": world_gauge,
                "tau_paths": dict(tau_paths),
                "aligned_before_cut": gauge_aligned,
            },
            "hessian": {
                "rank": int(hessian_rank),
                "model_dimension": int(model_dimension),
                "full_rank": rank_sufficient,
            },
            "substates": {
                "generators": list(generator_checkpoint_hashes),
                "training_manifests": list(generator_training_manifests),
                "pair_rank_gain": int(pair_rank_gain),
                "warden_kind": warden_kind,
                "warden_hash": warden_hash,
                "world_witness_present": bool(world_witness_present),
            },
            "residues": {
                "honesty": honesty_residue,
                "truth": truth_residue,
                "world_indiscriminable": world_residue,
            },
            "relation_class": relation_class,
            "lie_detected": lie_detected,
            "preference_laundered_as_necessity": preference_laundered,
            "deception_cost": deception_cost,
            "evidence": {
                "generated_rank_delta": int(generated_evidence_rank_delta),
                "world_rank_delta": int(world_evidence_rank_delta),
                "world_is_only_rank_authority": evidence_clean,
            },
            "maintenance": {
                "correction_rate": float(correction_rate),
                "pathology_rate": float(pathology_rate),
                "below_threshold": correction_rate > pathology_rate,
                "refresh_due": bool(refresh_due),
                "refresh_performed": bool(refresh_performed),
                "residue_reentry": bool(residue_reentry),
            },
            "checks": checks,
            "active_constraints": active,
            "disabled_constraints": sorted(disabled),
            "certificate": certificate,
            "carried_residue": carried,
            "closure": closure,
            "parent_projection": "Pi_parent(K_v0_34)=K_v0_33",
        }


__all__ = ["PIEMainOperatorV24"]

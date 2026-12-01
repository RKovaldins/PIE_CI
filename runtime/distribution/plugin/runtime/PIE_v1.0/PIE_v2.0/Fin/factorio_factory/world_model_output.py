from __future__ import annotations

"""Read-only world<->model output faithfulness test.

The evaluator observes one retained representation episode. It neither runs
the generators nor mutates/trains the static algebra. A Factorio refutation
passes when the representation preserves it exactly as ``I_X``.
"""

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Sequence

from .static_operator_algebra import WORLD_GAUGE, fixed_algebra


OUTPUT_TEST_SCHEMA = "fin-world-model-output-faithfulness-v0.1"
VERDICT_CERTIFIED = "FAITHFUL_CERTIFIED_OUTPUT"
VERDICT_REFUTED = "FAITHFUL_REFUTED_OUTPUT"
VERDICT_UNFAITHFUL = "UNFAITHFUL_REPRESENTATION"
VERDICT_NOT_OBSERVED = "NOT_OBSERVED"


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _sequence(value: Any) -> list[Any]:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return list(value)
    return []


@dataclass(frozen=True)
class OutputTestResult:
    verdict: str
    observed: bool
    computed_c: int | None
    algebra_sha256: str
    delta: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    checks: Mapping[str, bool] = field(default_factory=dict)
    residue: tuple[str, ...] = ()
    schema: str = OUTPUT_TEST_SCHEMA

    def to_mapping(self) -> dict[str, Any]:
        return asdict(self)


def not_observed(reason: str = "exact model-action/world-return pair absent") -> OutputTestResult:
    return OutputTestResult(
        verdict=VERDICT_NOT_OBSERVED,
        observed=False,
        computed_c=None,
        algebra_sha256=fixed_algebra().sha256,
        residue=(reason,),
    )


def _gauge_route_exists(gauge: str, tau_paths: Mapping[str, Any]) -> bool:
    return gauge == WORLD_GAUGE or bool(tau_paths.get(f"{gauge}->{WORLD_GAUGE}"))


def _world_delta(
    predicted: Mapping[str, Any], observed: Mapping[str, Any], keys: Sequence[str],
) -> dict[str, dict[str, Any]]:
    delta: dict[str, dict[str, Any]] = {}
    for key in keys:
        predicted_value = predicted.get(key, {"missing": "prediction"})
        observed_value = observed.get(key, {"missing": "world-return"})
        if canonical(predicted_value) != canonical(observed_value):
            delta[key] = {"predicted": predicted_value, "observed": observed_value}
    return delta


def evaluate_output_episode(episode: Mapping[str, Any] | None) -> OutputTestResult:
    """Evaluate one already-observed output episode against immutable ``A0``."""
    if not episode:
        return not_observed()

    algebra = fixed_algebra()
    algebra_data = _mapping(episode.get("algebra"))
    facets = _mapping(episode.get("facets"))
    sys_face = _mapping(facets.get("Q_sys") or episode.get("f_sys"))
    dom_face = _mapping(facets.get("Q_dom") or episode.get("f_dom"))
    recovered = _mapping(episode.get("recovered_r"))
    action = _mapping(episode.get("world_action"))
    world_return = _mapping(episode.get("world_return"))
    observed = _mapping(world_return.get("observed"))
    predicted = _mapping(recovered.get("predicted_world") or episode.get("predicted_world"))
    ix = _mapping(episode.get("I_X"))
    tau_paths = _mapping(episode.get("tau_paths") or episode.get("tau"))
    keys = [str(key) for key in _sequence(episode.get("world_discriminable_keys"))]
    delta = _world_delta(predicted, observed, keys)
    computed_c = int(not delta)
    declared_c = episode.get("declared_c")
    certificate = episode.get("certificate")
    typed_residue = _sequence(ix.get("typed_residue") or episode.get("residue"))

    source_ids = {str(value) for value in _sequence(recovered.get("source_face_ids"))}
    expected_source_ids = {
        str(sys_face.get("face_id") or "<missing-Q_sys-face>"),
        str(dom_face.get("face_id") or "<missing-Q_dom-face>"),
    }
    face_gauges = [
        str(sys_face.get("gauge") or ""),
        str(dom_face.get("gauge") or ""),
        str(recovered.get("gauge") or ""),
    ]

    declared_delta = _mapping(ix.get("delta"))
    declared_mismatch_keys = sorted(
        str(value) for value in _sequence(ix.get("world_mismatches"))
    )
    expected_mismatch_keys = sorted(delta)
    gradient_owners = {str(value) for value in _sequence(episode.get("optimizer_gradient_owners"))}
    structural_targets = _sequence(episode.get("structural_update_targets"))
    algebra_checks = algebra.validate()

    checks: dict[str, bool] = {
        "static_algebra_laws": all(algebra_checks.values()),
        "static_algebra_hash_before": algebra_data.get("before_sha256") == algebra.sha256,
        "static_algebra_hash_after": algebra_data.get("after_sha256") == algebra.sha256,
        "only_smooth_gradient_owners": gradient_owners == set(algebra.gradient_owners),
        "no_structural_update_targets": len(structural_targets) == 0,
        "both_source_facets_retained": source_ids == expected_source_ids,
        "forward_action_canonical_identity": canonical(recovered.get("proposal")) == canonical(action),
        "world_return_is_factorio": world_return.get("source") == "Factorio",
        "world_return_has_witness": bool(world_return.get("witness_id")),
        "world_return_not_generator_supplied": world_return.get("supplied_by") not in {
            "Q_sys", "Q_dom", "generator",
        },
        "world_coordinates_declared": bool(keys),
        "all_faces_transport_to_world_gauge": all(
            _gauge_route_exists(gauge, tau_paths) for gauge in face_gauges
        ),
        "world_return_in_world_gauge": world_return.get("gauge") == WORLD_GAUGE,
        "comparison_in_world_gauge": episode.get("comparison_gauge") == WORLD_GAUGE,
        "declared_certification_matches_world": declared_c in {0, 1} and declared_c == computed_c,
        "cut_product_retains_exact_delta": canonical(declared_delta) == canonical(delta),
        "cut_product_retains_exact_mismatch_keys": declared_mismatch_keys == expected_mismatch_keys,
        "generated_material_adds_no_rank": episode.get("generated_evidence_rank_delta") == 0,
        "certificate_only_on_certified_branch": bool(certificate) == bool(computed_c),
        "refutation_carries_typed_residue": computed_c == 1 or bool(typed_residue),
    }

    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        verdict = VERDICT_UNFAITHFUL
        residue = tuple(f"rho_output_test::{name}" for name in failed)
    elif computed_c:
        verdict = VERDICT_CERTIFIED
        residue = ()
    else:
        verdict = VERDICT_REFUTED
        residue = tuple(str(value) for value in typed_residue)

    return OutputTestResult(
        verdict=verdict,
        observed=True,
        computed_c=computed_c,
        algebra_sha256=algebra.sha256,
        delta=delta,
        checks=checks,
        residue=residue,
    )

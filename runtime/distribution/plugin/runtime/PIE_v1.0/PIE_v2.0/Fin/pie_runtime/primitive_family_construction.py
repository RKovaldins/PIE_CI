"""Response-defined families with recoverable construction paths, not fake ancestry.

This finite construction checks recorded responses and their refinements. It does
not certify the responses as domain measurements or identify a universal taxonomy.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path


SCHEMA = "pie-primitive-family-construction-v0.1"
ROLE = "STRUCTURAL_CONTEXT_NOT_HISTORICAL_ANCESTRY"
PROBES = ["stability", "coverage", "minimality", "role", "domain", "recovery"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def _binding_path(binding, root):
    if not isinstance(binding, dict) or not binding.get("path") or not binding.get("sha256"):
        raise ValueError("BIND_FAMILY_SOURCE_BYTES: path and sha256 required")
    path = Path(binding["path"])
    path = path if path.is_absolute() else Path(root) / path
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != binding["sha256"]:
        raise ValueError("STALE_FAMILY_SOURCE: " + str(path))
    return path


def _key(partition):
    return tuple(sorted(tuple(sorted(group)) for group in partition))


def refinement(candidates, probes, *, parallel):
    """Keep both sides of every split, including the unselected side."""
    rows = {row["id"]: row["responses"] for row in candidates}
    classes = [list(rows)]
    steps = [{"round": 0, "classes": classes, "count": 1, "splits": []}]
    while True:
        following, splits = [], []
        for group in classes:
            chosen = None
            if parallel or not splits:
                for probe in probes:
                    values = list(dict.fromkeys((type(rows[i][probe]).__name__, rows[i][probe]) for i in group))
                    if len(values) > 1:
                        selected_value = values[0]
                        yes = [i for i in group if (type(rows[i][probe]).__name__, rows[i][probe]) == selected_value]
                        no = [i for i in group if i not in yes]
                        chosen = {"parent": group, "probe": probe, "selected_value": selected_value[1],
                                  "selected_type": selected_value[0], "selected": yes, "unselected": no}
                        break
            if chosen:
                splits.append(chosen)
                following.extend([chosen["selected"], chosen["unselected"]])
            else:
                following.append(group)
        if not splits:
            return steps
        classes = following
        steps.append({"round": len(steps), "classes": classes, "count": len(classes), "splits": splits})


def compare_histories(left, right):
    """Keep count differences separate from differences of actual partitions."""
    left_counts, right_counts = [s["count"] for s in left], [s["count"] for s in right]
    left_states, right_states = {_key(s["classes"]) for s in left}, {_key(s["classes"]) for s in right}
    def boundary(step):
        # The common boundary is a state, not either path's final transition.
        return {"classes": copy.deepcopy(step["classes"]), "count": step["count"]}
    def split_key(split):
        return digest({**split, "parent": sorted(split["parent"]),
                       "selected": sorted(split["selected"]), "unselected": sorted(split["unselected"])})
    left_splits = [split for step in left for split in step.get("splits", [])]
    right_splits = [split for step in right for split in step.get("splits", [])]
    left_keys, right_keys = {split_key(s) for s in left_splits}, {split_key(s) for s in right_splits}
    return {
        "count_coordinates": {"left": left_counts, "right": right_counts,
            "left_only": sorted(set(left_counts) - set(right_counts)),
            "right_only": sorted(set(right_counts) - set(left_counts))},
        "shared_boundaries": {
            "start": boundary(left[0]) if _key(left[0]["classes"]) == _key(right[0]["classes"]) else None,
            "stop": boundary(left[-1]) if _key(left[-1]["classes"]) == _key(right[-1]["classes"]) else None},
        "left_only_states": [s for s in left if _key(s["classes"]) not in right_states],
        "right_only_states": [s for s in right if _key(s["classes"]) not in left_states],
        "left_only_splits": [s for s in left_splits if split_key(s) not in right_keys],
        "right_only_splits": [s for s in right_splits if split_key(s) not in left_keys],
        "same_terminal_partition": _key(left[-1]["classes"]) == _key(right[-1]["classes"]),
        "endpoint_count_difference": left_counts[-1] - right_counts[-1],
    }


def construct(*, scope, candidates, probes, schedules, source_bindings,
              historical_parent_epoch=None, interpretation=None, residue=(), constituents=None):
    """Construct from explicit responses; no target count or automatic labels."""
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError("BIND_FAMILY_SCOPE")
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 4096:
        raise ValueError("BIND_FINITE_CANDIDATES")
    ids = [c.get("id") for c in candidates if isinstance(c, dict)]
    if len(ids) != len(candidates) or any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("BIND_UNIQUE_CANDIDATE_IDENTITIES")
    if not isinstance(probes, list) or not 1 <= len(probes) <= 32 or any(not isinstance(p, str) or not p for p in probes) or len(set(probes)) != len(probes):
        raise ValueError("BIND_DISTINGUISHING_PROBES")
    for candidate in candidates:
        if not isinstance(candidate.get("family"), str) or not candidate["family"]:
            raise ValueError("BIND_GENERATOR_FAMILY")
        row = candidate.get("responses", {})
        for probe in probes:
            if probe not in row or type(row[probe]) not in (str, bool, int, float) or (type(row[probe]) is float and not math.isfinite(row[probe])):
                raise ValueError("BIND_RESPONSE: " + str(probe))
    if not isinstance(schedules, list) or not 1 <= len(schedules) <= 16:
        raise ValueError("BIND_REFINEMENT_SCHEDULES")
    names = [s.get("id") for s in schedules if isinstance(s, dict)]
    if len(names) != len(schedules) or any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
        raise ValueError("BIND_UNIQUE_SCHEDULES")
    if not isinstance(source_bindings, list) or not source_bindings:
        raise ValueError("BIND_FAMILY_SOURCE_BYTES")
    # Validate binding shape here; current bytes are checked by load_construction.
    for binding in source_bindings:
        if not isinstance(binding, dict) or not binding.get("path") or not binding.get("sha256"):
            raise ValueError("BIND_FAMILY_SOURCE_BYTES")
    histories = {}
    for schedule in schedules:
        order = schedule.get("probes")
        if schedule.get("mode") not in ("parallel", "serial") or not isinstance(order, list) or len(order) != len(probes) or set(order) != set(probes):
            raise ValueError("BIND_COMPLETE_PROBE_SCHEDULE")
        histories[schedule["id"]] = refinement(candidates, order, parallel=schedule["mode"] == "parallel")
    terminal = next(iter(histories.values()))[-1]["classes"]
    comparisons = [{"left": a, "right": b, **compare_histories(histories[a], histories[b])}
                   for a, b in itertools.combinations(histories, 2)]
    value = {"schema": SCHEMA, "relation": ROLE, "scope": scope,
        "candidates": copy.deepcopy(candidates), "probes": list(probes),
        "schedules": copy.deepcopy(schedules), "histories": histories,
        "categories": [{"id": "response-class::" + digest(sorted(group)), "members": group} for group in terminal],
        "comparisons": comparisons, "source_bindings": copy.deepcopy(source_bindings),
        "historical_parent_epoch": copy.deepcopy(historical_parent_epoch),
        "interpretation": copy.deepcopy(interpretation), "residue": list(residue),
        "certificate_scope": "RECORDED_RESPONSE_REFINEMENT_NOT_DOMAIN_TRUTH_OR_UNIVERSAL_TAXONOMY"}
    if constituents is not None:
        if not isinstance(constituents, list) or not constituents:
            raise ValueError("BIND_DESCRIPTION_CONSTITUENTS")
        value["constituents"] = copy.deepcopy(constituents)
    value["identity"] = "family-construction::" + digest(value)
    return value


def load_construction(binding, *, root):
    """Reject stale sources and forged traces by replaying the full construction."""
    path = _binding_path(binding, root)
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict) or value.get("schema") != SCHEMA or value.get("relation") != ROLE:
        raise ValueError("BIND_TYPED_FAMILY_CONSTRUCTION")
    if binding.get("scope") != value.get("scope"):
        raise ValueError("FAMILY_SCOPE_MISMATCH")
    for source in value.get("source_bindings", []):
        _binding_path(source, root)
    fields = ("scope", "candidates", "probes", "schedules", "source_bindings",
              "historical_parent_epoch", "interpretation", "residue")
    if any(key not in value for key in fields):
        raise ValueError("INCOMPLETE_FAMILY_CONSTRUCTION")
    options = {key: value[key] for key in fields}
    if "constituents" in value:
        options["constituents"] = value["constituents"]
    replay = construct(**options)
    if replay != value:
        raise ValueError("FAMILY_CONSTRUCTION_REPLAY_MISMATCH")
    _binding_path(binding, root)
    for source in value["source_bindings"]:
        _binding_path(source, root)
    return value


def from_operator(operator, request, *, source_bindings):
    """Reuse the current operator; variation selection never removes its roles."""
    if not isinstance(request, dict) or set(request) - {"scope", "output_directory", "variation_categories"}:
        raise ValueError("INVALID_PRIMITIVE_FAMILY_REQUEST")
    definitions = list(operator.canonical_primitive_families())
    families = {family.name: family for family in definitions}
    bank = list(operator.generate_primitive_paths())
    available = {path.variant for path in bank}
    selected = request.get("variation_categories", sorted(available))
    if not isinstance(selected, list) or not selected or any(not isinstance(v, str) for v in selected) or set(selected) - available:
        raise ValueError("BIND_GENERATOR_VARIATION_CATEGORY: " + ",".join(sorted(available)))
    rows = []
    for path in bank:
        if path.variant not in selected:
            continue
        measured = operator.evaluate_primitive_path(path)
        family = families[path.base_family]
        coverage = Fraction(len(set(path.descendants) & set(family.descendants)), max(1, len(family.descendants)))
        burden = max(1, len(path.allowed_variation) + len(path.descendants))
        baseline = max(1, len(family.allowed_variation) + len(family.descendants))
        rows.append({"id": path.name, "family": path.base_family, "variation": path.variant,
            "responses": {"role": measured.role_scope_typed, "domain": measured.domain_typed,
                "recovery": measured.recovery_typed, "stability": measured.turtle_stable,
                "coverage": str(min(Fraction(1), coverage)),
                "minimality": str(min(Fraction(1), Fraction(baseline, burden)))}})
    return construct(scope=request.get("scope"), candidates=rows, probes=list(PROBES),
        schedules=[{"id": mode, "mode": mode, "probes": list(PROBES)} for mode in ("serial", "parallel")],
        source_bindings=source_bindings, constituents=[dataclasses.asdict(family) for family in definitions],
        interpretation={"attribution": "USER_SUPPLIED", "mechanism": "11^dagger at a sub-slot",
            "constituent_role": "joint scaffolding of a description, not alternative ontological classes"},
        residue=["DOMAIN_RESPONSE_DISTINCTIONS_REQUIRE_THEIR_OWN_BINDINGS",
                 "RECORDED_EVALUATOR_RESPONSES_ARE_NOT_A_COMPLETE_DOMAIN_DESCRIPTION"])

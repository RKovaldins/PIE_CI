"""Project comparison join, adapted from CONTRIBUTION_COMPARE batch_002.

Parent seal: 038f396427fe41996c2fecdeb480d0d1d1bf84fcd402e325083ebb4cc1f13d6a.
Reuses forcing_map.recover and matched_chart_hessians, not a new comparator.
The native boundary checks ownership/authority; this worker separates executable
payload from writable field and returns incident hyperedges, not certification.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

SCOPE = "PROJECT_INTEGRATION_COMPARISON_NOT_CERTIFICATION"
FACE_SCHEMA = "pie-project-comparison-face-v0.1"


def source_refs(value):
    """Collect actual source records, not strings that merely look like names."""
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            yield value
        for child in value.values():
            yield from source_refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from source_refs(child)


def current_sources(value, field):
    for source in source_refs(value):
        path = Path(source["path"])
        path = path.resolve() if path.is_absolute() else (field / path).resolve()
        if not path.is_relative_to(field) or not path.is_file():
            raise ValueError("MISSING_OR_EXTERNAL_SOURCE: " + str(source["path"]))
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError("STALE_COMPARISON_SOURCE: " + str(source["path"]))


def absolute_sources(value, field):
    """Transport existing bindings only; never derive predicates or chart values."""
    if isinstance(value, list):
        return [absolute_sources(child, field) for child in value]
    if not isinstance(value, dict):
        return value
    result = {key: absolute_sources(child, field) for key, child in value.items()}
    if "path" in result and "sha256" in result:
        result["path"] = str((field / result["path"]).resolve())
    return result


def compare(payload, *, runtime, field):
    # This process imports only the configured installed executable payload.
    sys.path.insert(0, str(runtime / "Fin"))
    from pie_runtime import forcing_map
    from pie_runtime.runtime_contracts import json_pointer, source_chart

    face, record, pile = payload["face"], payload["record"], payload["pile"]
    if face.get("schema") != FACE_SCHEMA:
        raise ValueError("INVALID_COMPARISON_FACE_SCHEMA")
    for key in ("project_id", "task_id", "pile_ref", "plan_ref", "common_comparison_face"):
        if face.get(key) != record.get(key):
            raise ValueError("COMPARISON_AUTHORITY_MISMATCH: " + key)
    artifact = {key: record["built_artifact"][key] for key in ("path", "sha256")}
    if face.get("artifact_ref") != artifact:
        raise ValueError("COMPARISON_ARTIFACT_MISMATCH")
    current_sources(face, field)
    allowed = set(record["constraint_refs"])
    edges = {edge["id"]: edge for edge in pile["hyperedges"]}
    mapping = face.get("hyperedge_mapping") or {}
    if not isinstance(mapping, dict) or not mapping:
        return {"status": "NEEDS_BINDINGS", "required_relation": "BIND_COMPARISON_HYPEREDGE_MAPPING",
                "certificate_scope": SCOPE, "hyperedges": []}
    for key, ids in mapping.items():
        if not isinstance(ids, list) or not ids or any(i not in allowed or i not in edges for i in ids):
            raise ValueError("UNSEATED_HYPEREDGE_MAPPING: " + str(key))
    bound = absolute_sources(face, field)
    readouts = []
    kind = face.get("type")
    if kind == "forcing_request":
        bindings = bound.get("candidate_bindings") or []
        if not 1 <= len(bindings) <= 64:
            raise ValueError("BIND_ONE_TO_64_CURRENT_CANDIDATES")
        candidates = []
        for binding in bindings:
            source = binding["source"]
            candidates.append(json_pointer(json.loads(Path(source["path"]).read_text(encoding="utf-8")),
                                           binding.get("pointer") or ""))
        if not any(source.get("sha256") == artifact["sha256"] and
                   Path(source["path"]).resolve() == (field / artifact["path"]).resolve()
                   for source in source_refs(bound.get("candidate_bindings"))):
            raise ValueError("CANDIDATES_DO_NOT_CONSUME_CONTRIBUTION_ARTIFACT")
        identities = [candidate["identity"] for candidate in candidates]
        if len(set(identities)) != len(identities) or set(mapping) != set(identities):
            raise ValueError("BIND_EACH_ORIGINAL_CANDIDATE_TO_HYPEREDGES")
        actual = forcing_map.recover(bound["request"], candidates, source_root=field,
                                     runtime_python=Path(sys.executable))
        survivors = set(actual.get("survivors") or [])
        excluded = {row["identity"]: row for row in actual.get("excluded") or []}
        for identity in identities:
            state = "SURVIVES_DECLARED_DEMAND" if identity in survivors else "EXCLUDED" if identity in excluded else "UNRESOLVED"
            readouts.append({"coordinate": identity, "hyperedge_ids": mapping[identity],
                             "relation": state, "readout": excluded.get(identity)})
        completed = "survivor_classes" in actual
    elif kind == "chart_pair":
        pair = bound["chart_pair"]
        if len(pair.get("charts") or []) != 2:
            raise ValueError("BIND_TWO_CHART_SOURCES")
        if set(pair).difference({"charts", "parameters_source", "parameters_pointer"}) or any(
                set(binding).difference({"source", "pointer"}) for binding in pair["charts"]):
            raise ValueError("DERIVE_BOUND_CHART_ADAPTER_OR_TRANSPORT_FIRST")
        source = pair["charts"][0]["source"]
        if source["sha256"] != artifact["sha256"] or Path(source["path"]).resolve() != (field / artifact["path"]).resolve():
            raise ValueError("CONTRIBUTION_CHART_MUST_CONSUME_ARTIFACT")
        axes = [axis["id"] for axis in source_chart(pair["charts"][0], field)["axes"]]
        if set(mapping) != set(axes):
            raise ValueError("BIND_EACH_CHART_AXIS_TO_HYPEREDGES")
        # Absolute source refs stay field-bound; root selects the installed math
        # implementation, never a writable field's tools/ script.
        actual = forcing_map.matched_chart_hessians(pair, root=runtime.parent)
        completed = actual.get("verdict") == "MATCHED_SOURCE_BOUND_HESSIANS"
        if completed:
            for index, axis in enumerate(axes):
                readouts.append({"coordinate": axis, "hyperedge_ids": mapping[axis],
                                 "relation": "DECLARED_CURVATURE_DELTA", "axis_index": index,
                                 "delta_H_row": actual["delta_H"][index], "column_axes": axes})
    else:
        raise ValueError("SELECT_FORCING_REQUEST_OR_CHART_PAIR")
    # Preserve all incident outcomes, including exclusions and cross-axis terms.
    # Membership in this list is not a positive 'match' or an update authority.
    hyperedges = [{"schema": "pie-project-hyperedge-v0.1", "id": edge_id,
                   "specification": edges[edge_id],
                   "readouts": [row for row in readouts if edge_id in row["hyperedge_ids"]],
                   "comparison_verdict": actual.get("verdict"), "certificate_scope": SCOPE}
                  for edge_id in sorted({i for row in readouts for i in row["hyperedge_ids"]})]
    implementation = Path(forcing_map.__file__).resolve()
    return {"status": "COMPARED" if completed else "NEEDS_BINDINGS",
            "required_relation": None if completed else actual.get("verdict", "BIND_SUPPORTED_COMPARISON_FACE"),
            "certificate_scope": SCOPE, "comparison_kind": kind, "actual": actual,
            "hyperedges": hyperedges, "placement_performed": False, "certification_performed": False,
            "implementation": {"path": str(implementation),
                               "sha256": hashlib.sha256(implementation.read_bytes()).hexdigest()}}


if __name__ == "__main__":
    try:
        result = compare(json.load(sys.stdin), runtime=Path(sys.argv[1]).resolve(), field=Path(sys.argv[2]).resolve())
    except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
        result = {"status": "NEEDS_BINDINGS", "required_relation": "BIND_CURRENT_SUPPORTED_COMPARISON_FACE",
                  "diagnosis": str(error), "hyperedges": [], "certificate_scope": SCOPE}
    print(json.dumps(result, ensure_ascii=False))

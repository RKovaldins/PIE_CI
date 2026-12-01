from __future__ import annotations

import dataclasses
import base64
import hashlib
import importlib.util
import json
import pprint
import sys
from pathlib import Path
from typing import Any

from epoch5_z3_projection import (
    build_monitor_registry,
    build_pie_epoch5_packet,
    build_projection,
    build_z3_projection_items,
)


PIE_ROOT = Path(r"C:\FIIIIIIn\PIE_v1.0")
CORE_PATH = PIE_ROOT / "core" / "reality_invariant_intake_v0_1.py"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"
OUT_DIR = Path(__file__).parent / "generated"


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def serialize(value: Any) -> Any:
    if dataclasses.is_dataclass(value):
        return {key: serialize(item) for key, item in dataclasses.asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): serialize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [serialize(item) for item in value]
    return value


def file_record(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path),
        "relative_path": str(path.relative_to(PIE_ROOT)),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "content": data.decode("utf-8"),
    }


def model_source_files() -> list[Path]:
    core_files = sorted(
        path
        for path in (PIE_ROOT / "core").iterdir()
        if path.is_file() and path.suffix.lower() in {".py", ".txt", ".md"}
    )
    operator_files = sorted(
        path
        for path in (PIE_ROOT / "operators").iterdir()
        if path.is_file() and path.suffix.lower() == ".py"
    )
    return core_files + operator_files


def build_payload() -> dict[str, Any]:
    core = load_module("pie_v1_core_model", CORE_PATH)
    operators = load_module("pie_v1_operator_model", OPERATOR_PATH)
    operator = operators.PIEMainOperatorV22

    return {
        "schema": "pie_v1_solver_model_v0_1",
        "source": {
            "root": str(PIE_ROOT),
            "core": file_record(CORE_PATH),
            "operators": file_record(OPERATOR_PATH),
            "model_files": [file_record(path) for path in model_source_files()],
        },
        "core": {
            "status": serialize(core.STATUS),
            "reality_invariants": serialize(core.REALITY_INVARIANTS),
            "minimal_reality_intake": serialize(core.MINIMAL_REALITY_INTAKE),
            "intake_rules": serialize(core.INTAKE_RULES),
            "descendant_reads": serialize(core.DESCENDANT_READS),
            "route": serialize(core.ROUTE),
            "output": serialize(core.OUTPUT),
        },
        "operators": {
            "latest_file": str(OPERATOR_PATH),
            "latest_class": operator.__name__,
            "mro": [item.__name__ for item in operator.__mro__],
            "core_version": operator.core_version,
            "ownership": serialize(operator.operator_ownership_map()),
            "self_projection_primitive": serialize(
                operator.self_projection_primitive(11)
            ),
        },
        "indexed_readouts": [
            {
                "name": "conjugacy",
                "role": "point recovered by constrained cross-artifact search",
                "equations": [
                    "R_alpha O = O_alpha R_alpha",
                    "K_alpha R_alpha = Id",
                    "P_(a,o) S_s = S_(o s) P_(a,o)",
                ],
                "scope": (
                    "indexed readout from PIE-related artifacts; not a replacement "
                    "for the PIE model"
                ),
            }
        ],
    }


def python_literal(value: Any) -> str:
    return pprint.pformat(value, width=100, sort_dicts=False)


def build_z3_items(
    payload: dict[str, Any], projection: dict[str, Any]
) -> list[str]:
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    source_records = payload["source"]["model_files"]
    manifest_payload = {
        **payload,
        "source": {
            **payload["source"],
            "core": {key: value for key, value in payload["source"]["core"].items() if key != "content"},
            "operators": {key: value for key, value in payload["source"]["operators"].items() if key != "content"},
            "model_files": [
                {key: value for key, value in record.items() if key != "content"}
                for record in source_records
            ],
        },
        "epoch5_packet": {
            "theory_id": payload["epoch5_packet"]["theory_id"],
            "schema": payload["epoch5_packet"]["schema"],
            "status": payload["epoch5_packet"]["status"],
            "artifact": "pie_v1_epoch5_packet.json",
        },
        "z3_projection": {
            **payload["z3_projection"],
            "artifact": "pie_v1_z3_projection.json",
        },
    }

    items = [
        "\n".join(
            [
                "# PIE v1.0 model manifest; exact source bodies follow as separate items",
                f"pie_manifest = {python_literal(manifest_payload)}",
                "solver = Solver()",
                "variables = {}",
            ]
        ),
    ]

    for index, record in enumerate(source_records):
        encoded = base64.b64encode(record["content"].encode("utf-8")).decode("ascii")
        items.append(
            "\n".join(
                [
                    f"# Exact PIE source item {index}; UTF-8 encoded as base64",
                    f"pie_source_{index:03d}_path = {record['relative_path']!r}",
                    f"pie_source_{index:03d}_sha256 = {record['sha256']!r}",
                    f"pie_source_{index:03d}_base64 = {encoded!r}",
                ]
            )
        )

    items.append(
        "\n".join(
            [
                "# Source and Epoch 5 projection identity",
                "pie_payload_digest = String('pie_payload_digest')",
                f"solver.add(pie_payload_digest == StringVal('{digest}'))",
                "variables['pie_payload_digest'] = pie_payload_digest",
                "conjugacy_readout_present = Bool('conjugacy_readout_present')",
                "solver.add(conjugacy_readout_present)",
                "variables['conjugacy_readout_present'] = conjugacy_readout_present",
            ]
        )
    )
    items.extend(build_z3_projection_items(payload, projection))
    items.append(
        "\n".join(
            [
                "# Export the current externalized model state",
                "if solver.check() == sat:",
                "    export_solution(solver=solver, variables=variables)",
                "else:",
                "    export_solution(satisfiable=False, variables=variables)",
            ]
        )
    )
    return items


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload()
    epoch5_packet = build_pie_epoch5_packet(payload)
    projection = build_projection(payload, epoch5_packet)
    monitor_registry = build_monitor_registry()
    payload["epoch5_packet"] = epoch5_packet
    payload["z3_projection"] = {
        key: value
        for key, value in projection.items()
        if key != "constraint_records"
    }
    items = build_z3_items(payload, projection)
    (OUT_DIR / "pie_v1_model_payload.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUT_DIR / "pie_v1_z3_items.json").write_text(
        json.dumps(items, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUT_DIR / "pie_v1_epoch5_packet.json").write_text(
        json.dumps(epoch5_packet, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUT_DIR / "pie_v1_z3_projection.json").write_text(
        json.dumps(projection, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUT_DIR / "pie_monitor_registry.json").write_text(
        json.dumps(monitor_registry, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "payload": str(OUT_DIR / "pie_v1_model_payload.json"),
                "items": str(OUT_DIR / "pie_v1_z3_items.json"),
                "item_count": len(items),
                "invariant_count": len(payload["core"]["reality_invariants"]),
                "route_count": len(payload["core"]["route"]),
                "owner_count": len(payload["operators"]["ownership"]),
                "source_file_count": len(payload["source"]["model_files"]),
                "compiled_constraint_count": projection["compiled_count"],
                "direct_equation_count": projection["direct_equation_count"],
                "runtime_owned_route_contract_count": projection[
                    "runtime_owned_route_contract_count"
                ],
                "ownership_contract_count": projection[
                    "ownership_contract_count"
                ],
                "solver_residue_count": projection["residue_count"],
                "round_trip_accounted": projection["round_trip_accounted"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

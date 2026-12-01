from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
BASE_SORT_PATH = Path(__file__).with_name("run_pie_self_sort_v0_4.py")
CONTRACT_PATH = Path(__file__).with_name("PIE_SELF_SORT_EXECUTION_CONTRACT_v0_5.json")
SORT_TOOL_PATH = PIE_ROOT / "tools" / "run_pie_repository_sort_v0_4.py"


def stable_json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_contract(path: Path) -> dict[str, Any]:
    payload = load_json(path)
    parent = PIE_ROOT / payload["parent_contract"]
    merged = load_json(parent)
    for key, value in payload.items():
        if key not in {"schema", "parent_contract"}:
            merged[key] = value
    merged["schema"] = "pie_self_sort_execution_contract_v0_5"
    merged["parent_contract"] = payload["parent_contract"]
    return merged


def run_script(path: Path) -> None:
    subprocess.run([sys.executable, str(path)], check=True, cwd=str(PIE_ROOT))


def build_hessian_requests(
    *,
    contract: dict[str, Any],
    sort_closure: dict[str, Any],
    sort_receipt: dict[str, Any],
) -> dict[str, Any]:
    queue = list(sort_receipt.get("hessian_collision_queue", []))
    limit = int(contract.get("hessian_request_limit", 24))
    requested = []
    for index, item in enumerate(queue[:limit], start=1):
        requested.append(
            {
                "request_id": f"HREQ_{index:04d}",
                "collision_key": item["collision_key"],
                "left": item["left"],
                "right": item["right"],
                "same_same_family": item["same_same_family"],
                "compare_chart": item["compare_chart"],
                "order": item["order"],
                "null_aperture_faces": [
                    item.get("left_null_aperture_face"),
                    item.get("right_null_aperture_face"),
                ],
                "residue_modes": item.get("residue_modes", []),
                "requested_operator": "HessianIntegrate",
                "requested_surface": str((PIE_ROOT / "tools" / "run_main_hessian_tool_v0_1.py").resolve()),
            }
        )

    status = (
        "HESSIAN_COLLISIONS_REQUESTED"
        if requested
        else "NO_HESSIAN_COLLISIONS_REQUESTED"
    )

    return {
        "schema": "pie_self_sort_hessian_requests_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "self_sort_generation_id": sort_closure["generation_id"],
        "self_sort_status": sort_closure["status"],
        "source_closure_receipt": str((PIE_ROOT / "runs" / "pie_self_sort_v0_4" / "pie_self_sort_closure_v0_1.json").resolve()),
        "source_sort_receipt": str((PIE_ROOT / contract["hessian_sort_receipt"]).resolve()),
        "same_same_clusters": sort_receipt.get("same_same_clusters", []),
        "hessian_collision_queue_size": len(queue),
        "requested_collision_count": len(requested),
        "requested_collisions": requested,
        "operator_read": {
            "direct": "physical self-sort closure exports second-order same-same pairs for later Hessian interrogation",
            "law": "SelfSort -> Sort_2^H -> RequestHessian",
        },
    }


def main() -> int:
    contract = load_contract(CONTRACT_PATH)
    out_dir = PIE_ROOT / contract["output_path"]
    out_dir.mkdir(parents=True, exist_ok=True)

    run_script(BASE_SORT_PATH)
    run_script(SORT_TOOL_PATH)

    closure_path = PIE_ROOT / "runs" / "pie_self_sort_v0_4" / "pie_self_sort_closure_v0_1.json"
    sort_receipt_path = PIE_ROOT / contract["hessian_sort_receipt"]

    closure = load_json(closure_path)
    sort_receipt = load_json(sort_receipt_path)
    hessian_requests = build_hessian_requests(
        contract=contract,
        sort_closure=closure,
        sort_receipt=sort_receipt,
    )

    closure_bridge = {
        "schema": "pie_self_sort_closure_with_hessian_request_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_id": closure["generation_id"],
        "status": hessian_requests["status"],
        "base_closure_status": closure["status"],
        "same_same_cluster_count": len(hessian_requests["same_same_clusters"]),
        "hessian_collision_queue_size": hessian_requests["hessian_collision_queue_size"],
        "requested_collision_count": hessian_requests["requested_collision_count"],
        "request_receipt": contract["hessian_request_output"],
    }

    (out_dir / "pie_self_sort_hessian_requests_v0_1.json").write_text(
        stable_json(hessian_requests),
        encoding="utf-8",
    )
    (out_dir / "pie_self_sort_hessian_bridge_v0_1.json").write_text(
        stable_json(closure_bridge),
        encoding="utf-8",
    )

    print(stable_json(closure_bridge), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

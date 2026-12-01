from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_TOOL = PIE_ROOT / "tools" / "compile_ten_body_return_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "ten_body_return_core_update_package_v0_1" / "ten_body_return_core_update_package_v0_1.json"
RING_SOURCE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
CURRENT_CORE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"
OUT_DIR = PIE_ROOT / "runs" / "ten_body_return_core_update_audit_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    load_module(PACKET_TOOL, "compile_ten_body_return_core_update_package_v0_1_boot").main()
    package = load_json(PACKET_JSON)
    ring_text = RING_SOURCE.read_text(encoding="utf-8")
    current_text = CURRENT_CORE.read_text(encoding="utf-8")

    expected = {
        1: "Triad_sort",
        2: "All_split",
        3: "Face_cat",
        4: "Canon_select",
        5: "Pack_face",
        6: "Two_split",
        7: "Fer",
        8: "Close_one",
        9: "Render_face",
        10: "Transport_nonerase",
    }

    checks: dict[str, bool] = {
        "current_core_preserves_ten_operator_ring": "The ten typed ring operators" in current_text and "remain unchanged" in current_text,
        "hidden_return_seated": "hidden 11 remains closure inside L_one / Close_one" in ring_text,
        "epochclose_11_seated": "EpochClose_11" in ring_text and "Instantiate_1" in ring_text,
        "reconstruct_slot_7": bool(re.search(r"7\.\s+Fer", ring_text)),
        "close_slot_8": bool(re.search(r"8\.\s+Close_one", ring_text)),
        "render_slot_9": bool(re.search(r"9\.\s+Render_face", ring_text)),
        "carry_slot_10": bool(re.search(r"10\.\s+Transport_nonerase", ring_text)),
        "world_octet_cardinality": set(
            item.strip().strip("\\")
            for item in package["stages"][2]["equation"].split("{", 1)[1].split("}", 1)[0].split(",")
        ) == {"1", "2", "3", "4", "5", "6", "9", "10"},
        "ten_body_rule_present": any(stage["stage"] == "TenBodyCompression" for stage in package["stages"]),
        "return_rule_present": any(stage["stage"] == "ReturnSeat" for stage in package["stages"]),
    }
    for idx, name in expected.items():
        checks[f"slot_{idx}_{name}"] = bool(re.search(rf"{idx}\.\s+{re.escape(name)}", ring_text))

    verdict = "CORE_UPDATE_CANDIDATE_PASS" if all(checks.values()) else "CORE_UPDATE_CANDIDATE_FAIL"
    reason = (
        "ten-body plus hidden-return candidate closes coherently: reconstruct is slot 7, close is slot 8, carry is slot 10, and 11 remains a return seat"
        if verdict == "CORE_UPDATE_CANDIDATE_PASS"
        else "source-seated ring or hidden-return structure failed at least one required check"
    )

    receipt = {
        "schema": "pie_core_update_candidate_audit_v0_1",
        "candidate_packet_path": str(PACKET_JSON),
        "candidate_name": package["candidate_name"],
        "checks": checks,
        "verdict": verdict,
        "reason": reason,
        "direct_read": "10 = world octet + reconstruct + close; 11 = return after carry",
    }
    write_json(OUT_DIR / "ten_body_return_core_update_audit_v0_1.json", receipt)
    write_text(
        OUT_DIR / "TEN_BODY_RETURN_CORE_UPDATE_AUDIT_v0_1.md",
        "\n".join(
            [
                "# TEN_BODY_RETURN_CORE_UPDATE_AUDIT_v0_1",
                "",
                r"\[",
                r"\mathcal T_{10}=B_8\oplus R\oplus C,\qquad 11=\text{return seat}",
                r"\]",
                "",
                f"- candidate_packet_path: `{PACKET_JSON}`",
                f"- verdict: `{verdict}`",
                f"- reason: {reason}",
                f"- direct_read: {receipt['direct_read']}",
            ]
        )
        + "\n",
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()




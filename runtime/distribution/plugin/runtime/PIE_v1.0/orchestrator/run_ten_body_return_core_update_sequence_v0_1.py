from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "ten_body_return_core_update_sequence_v0_1"
JSON_OUT = RUN_DIR / "ten_body_return_core_update_sequence_v0_1.json"
MD_OUT = RUN_DIR / "TEN_BODY_RETURN_CORE_UPDATE_SEQUENCE_v0_1.md"

PACKET_TOOL = PIE_ROOT / "tools" / "compile_ten_body_return_core_update_package_v0_1.py"
AUDIT_TOOL = PIE_ROOT / "tools" / "run_ten_body_return_core_update_audit_v0_1.py"
PERTURB_TOOL = PIE_ROOT / "tools" / "run_ten_body_return_perturbation_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "ten_body_return_core_update_package_v0_1" / "ten_body_return_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "ten_body_return_core_update_audit_v0_1" / "ten_body_return_core_update_audit_v0_1.json"
PERTURB_JSON = PIE_ROOT / "runs" / "ten_body_return_perturbation_v0_1" / "ten_body_return_perturbation_v0_1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_receipt() -> dict[str, Any]:
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    perturb = load_json(PERTURB_JSON)
    return {
        "schema": "pie_ten_body_return_core_update_sequence_v0_1",
        "date": str(date.today()),
        "packet_path": str(PACKET_JSON),
        "audit_path": str(AUDIT_JSON),
        "perturbation_path": str(PERTURB_JSON),
        "candidate_name": packet["candidate_name"],
        "audit_verdict": audit["verdict"],
        "audit_reason": audit["reason"],
        "perturbation_verdict": perturb["verdict"],
        "perturbation_read": perturb["direct_read"],
        "promotion_read": "the 11 split is seated as world octet plus reconstruct plus close, with 11 carried as hidden return",
        "sequence": [
            {"step": "freeze_parent", "read": "preserve the ring order and do not overwrite the source chart"},
            {"step": "compile_second_chart", "read": "seat the physics read over the world octet instead of flattening it into the ring"},
            {"step": "self_audit", "read": "require slot 7, slot 8, slot 10, and hidden 11 to close coherently"},
            {"step": "perturb", "read": "disturb role placements and body membership to measure what is rigid and what is only chart phrasing"},
            {"step": "recoverable_promotion", "read": "promote only if the update survives audit and local perturbation without source-order collapse"},
        ],
        "verdict": "TEN_BODY_RETURN_SEQUENCE_SEATED" if audit["verdict"] == "CORE_UPDATE_CANDIDATE_PASS" else "TEN_BODY_RETURN_SEQUENCE_BLOCKED",
    }


def render_md(receipt: dict[str, Any]) -> str:
    return "\n".join([
        "# TEN_BODY_RETURN_CORE_UPDATE_SEQUENCE_v0_1",
        "",
        r"\[",
        r"10=(3_{\rm spatial}+1_{\rm time}+4_{\rm force})+1_{\rm reconstruct}+1_{\rm close},\qquad 11=\text{return after carry}",
        r"\]",
        "",
        f"- verdict: {receipt['verdict']}",
        f"- audit_verdict: {receipt['audit_verdict']}",
        f"- perturbation_verdict: {receipt['perturbation_verdict']}",
        f"- perturbation_read: {receipt['perturbation_read']}",
    ]) + "\n"


def main() -> None:
    load_module(PACKET_TOOL, "compile_ten_body_return_core_update_package_v0_1_boot_seq").main()
    load_module(AUDIT_TOOL, "run_ten_body_return_core_update_audit_v0_1_boot_seq").main()
    load_module(PERTURB_TOOL, "run_ten_body_return_perturbation_v0_1_boot_seq").main()
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

from __future__ import annotations

"""Validate physical and training separation of Fin's two Qwen adapters."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


FIN_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_canary"


def sha256_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def load_role(root: Path, role: str) -> dict[str, Any]:
    role_root = root / role
    receipt_path = role_root / "training-receipt.json"
    adapter_path = role_root / "adapter_model.safetensors"
    if not receipt_path.is_file() or not adapter_path.is_file():
        raise FileNotFoundError(f"incomplete {role} adapter at {role_root}")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("role") != role:
        raise ValueError(f"{role} directory contains another role's receipt")
    recorded = str((receipt.get("lineage") or {}).get("adapter_model_sha256") or "")
    actual = sha256_file(adapter_path)
    if recorded != actual:
        raise ValueError(f"{role} adapter weights changed after training receipt")
    manifest_path = Path(str((receipt.get("lineage") or {}).get("training_manifest") or ""))
    if not manifest_path.is_file():
        raise FileNotFoundError(f"{role} training manifest is unavailable")
    manifest_actual = sha256_file(manifest_path)
    manifest_recorded = str((receipt.get("lineage") or {}).get("training_manifest_sha256") or "")
    if manifest_actual != manifest_recorded:
        raise ValueError(f"{role} training manifest changed after training")
    return {
        "role": role,
        "adapter_path": str(adapter_path.resolve()),
        "adapter_sha256": actual,
        "manifest_path": str(manifest_path.resolve()),
        "manifest_sha256": manifest_actual,
        "base_model": (receipt.get("preflight") or {}).get("base_model"),
        "base_weight_sha256": (receipt.get("preflight") or {}).get("base_weight_sha256"),
        "run_kind": receipt.get("run_kind"),
        "deployment_eligible": bool(receipt.get("deployment_eligible")),
        "trainable_parameters": (receipt.get("parameters") or {}).get("trainable"),
        "adapter_before_sha256": (receipt.get("lineage") or {}).get("adapter_before_sha256"),
        "adapter_after_sha256": (receipt.get("lineage") or {}).get("adapter_after_sha256"),
    }


def validate_pair(root: Path) -> dict[str, Any]:
    guards = [load_role(root, role) for role in ("Q_sys", "Q_dom")]
    checks = {
        "roles_present": {row["role"] for row in guards} == {"Q_sys", "Q_dom"},
        "distinct_adapter_weights": len({row["adapter_sha256"] for row in guards}) == 2,
        "distinct_training_manifests": len({row["manifest_sha256"] for row in guards}) == 2,
        "same_declared_base": len({row["base_model"] for row in guards}) == 1,
        "same_exact_base_weights": (
            None not in {row["base_weight_sha256"] for row in guards}
            and len({row["base_weight_sha256"] for row in guards}) == 1
        ),
        "both_weights_changed": all(
            row["adapter_before_sha256"] != row["adapter_after_sha256"] for row in guards
        ),
        "different_learned_descendants": len({row["adapter_after_sha256"] for row in guards}) == 2,
    }
    structural_separation = all(checks.values())
    deployable = structural_separation and all(row["deployment_eligible"] for row in guards)
    if deployable:
        status = "PAIR_DEPLOYABLE"
    elif structural_separation and all(row["run_kind"] == "CANARY" for row in guards):
        status = "PAIR_CANARY_SEPARATE_NOT_QUALIFIED"
    elif structural_separation:
        status = "PAIR_BOOTSTRAP_SEPARATE_NOT_WORLD_QUALIFIED"
    else:
        status = "PAIR_INVALID"
    return {
        "schema": "fin-dual-qwen-pair-validation-v0.1",
        "status": status,
        "root": str(root.resolve()),
        "guards": guards,
        "checks": checks,
        "structurally_separate": structural_separation,
        "deployment_eligible": deployable,
        "next_gate": "typed-face qualification then closed Factorio world-cut qualification",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a Fin Q_sys/Q_dom checkpoint pair.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--require-deployable", action="store_true")
    args = parser.parse_args()
    receipt = validate_pair(args.root)
    output = args.out or args.root / "pair-validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    if receipt["status"] == "PAIR_INVALID" or (args.require_deployable and not receipt["deployment_eligible"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

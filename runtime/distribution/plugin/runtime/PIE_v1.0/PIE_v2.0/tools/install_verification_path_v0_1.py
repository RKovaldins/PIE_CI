"""Materialize the checked pile; install only the callable verification closure.

Client controls/state and core/operator authority are never copied or merged.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

V2 = Path(__file__).resolve().parents[1]
PILE = V2 / "piles/verification_path_v0_1"
FACTORY_SHA = "1c92e89bf90722720034e654e12d4d399e0a23859520da31f28d97fae815f68d"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def emit(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def materialize(path):
    if digest(path) != FACTORY_SHA:
        raise ValueError("native pile receipt differs from checked construction")
    receipt = json.loads(path.read_text(encoding="utf-8"))
    output = receipt["actual_results"][0]
    if output["port"] != "ConstructedPile" or output["pile_constructed"] is not True:
        raise ValueError("not the completed native pile construction")
    for name, data in (("FACTORY_RECEIPT_v0_1.json", path.read_bytes()),
                       ("PILE_SPEC_v0_1.json", (json.dumps(output["pile"], indent=2, ensure_ascii=False)+"\n").encode())):
        target = PILE / name
        if target.exists() and target.read_bytes() != data:
            raise ValueError("existing materialization differs: " + str(target))
        if not target.exists():
            target.write_bytes(data)
    emit(PILE / "MATERIALIZATION_v0_1.json", {"parent_receipt": str(path), "parent_sha256": FACTORY_SHA,
        "parent_pointer": "/actual_results/0/pile", "materialized_sha256": digest(PILE/"PILE_SPEC_v0_1.json"),
        "relation": "EXACT_NATIVE_CONSTRUCTION_OUTPUT_NOT_RECOMPILED_OR_REAUTHORED"})


def install(bundle, skill_targets):
    bundle = bundle.resolve()
    manifest_path = bundle / "BUNDLE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parent = manifest["content_set_sha256"]
    if hashlib.sha256(canonical(manifest["files"])).hexdigest() != parent:
        raise ValueError("incoherent parent manifest")
    root = V2 / "runs/verification_path_seating_v0_1/install" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    root.mkdir(parents=True, exist_ok=False)
    rows = {row["path"]: row for row in manifest["files"]}
    replacements = {
        "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/operation_catalogue.py": V2/"Fin/pie_runtime/operation_catalogue.py",
        "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/modular_operations.py": V2/"Fin/pie_runtime/modular_operations.py",
        "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/verification_path.py": V2/"Fin/pie_runtime/verification_path.py",
        "tests/test_verification_path_v0_1.py": V2/"Fin/codex_plugin_pie_host_v0_1/tests/test_verification_path_v0_1.py",
        "skills/pie-verify/SKILL.md": V2/"Fin/codex_plugin_pie_host_v0_1/skills/pie-verify/SKILL.md",
        "runtime/PIE_v1.0/PIE_v2.0/piles/compare_verify/MATCHED_HESSIAN_PARAMETERS_v0_1.json": V2/"piles/compare_verify/MATCHED_HESSIAN_PARAMETERS_v0_1.json",
    }
    for name in ("VERIFICATION_PATH_SPEC_v0_1.md", "VERIFICATION_PATH_v0_1.json", "PILE_SPEC_v0_1.json"):
        replacements["runtime/PIE_v1.0/PIE_v2.0/piles/verification_path_v0_1/"+name] = PILE/name
    catalogue = "runtime/PIE_v1.0/PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
    controls = {name: digest(bundle/name) for name in (".mcp.json", "runtime.local.json", "hooks/hooks.json")}
    changed = [*replacements, catalogue, "BUNDLE_MANIFEST.json"]
    for name in changed:
        target = (bundle/name).resolve()
        if not target.is_relative_to(bundle):
            raise ValueError("target escapes exact plugin root")
        if name in rows and target.is_file() and digest(target) != rows[name]["sha256"]:
            raise ValueError("unrecorded installed change: " + name)
        if target.exists():
            backup = root/"before"/name
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)
    old_skills = {}
    for target in skill_targets:
        old_skills[str(target)] = target.read_bytes() if target.exists() else None
    try:
        for name, source in replacements.items():
            target = bundle/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        local = json.loads((bundle/"runtime.local.json").read_text(encoding="utf-8"))
        deployed = bundle/"runtime/PIE_v1.0"
        run = subprocess.run([local["python"], "-m", "pie_runtime.operation_catalogue", "--root", str(deployed),
                              "--proxy", str(deployed/"PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py"),
                              "--output", str(bundle/catalogue)],
                             env={**os.environ,"PYTHONPATH":str(deployed/"PIE_v2.0/Fin"),"PYTHONUTF8":"1"},
                             cwd=bundle, capture_output=True, text=True, encoding="utf-8", timeout=90)
        if run.returncode:
            raise RuntimeError(run.stderr[-4000:])
        compiled = json.loads((bundle/catalogue).read_text(encoding="utf-8"))
        verify = next(row for row in compiled["operations"] if row["identity"] == "Verify")
        if len(verify["components"]) != 4 or verify["intake"]["identity"] != "pie.intake.verify":
            raise ValueError("installed Verify declaration differs")
        changes = []
        for name in [*replacements, catalogue]:
            before = rows.get(name, {}).get("sha256")
            target = bundle/name
            row = rows.get(name)
            if row is None:
                row = {"path": name, "role": "verification-path-component"}
                manifest["files"].append(row)
            row.update(sha256=digest(target), pre_verification_path_sha256=before,
                       verification_path_transform="callable-verify-four-component-path")
            if name in replacements:
                row.update(source=str(replacements[name]), source_sha256=digest(replacements[name]))
            changes.append({"path": name, "before_sha256": before, "after_sha256": row["sha256"]})
        for target in skill_targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(replacements["skills/pie-verify/SKILL.md"], target)
        if not all(digest(bundle/name) == value for name,value in controls.items()):
            raise ValueError("receiver control changed unexpectedly")
        manifest["verification_path_parent_sha256"] = parent
        manifest["content_set_sha256"] = hashlib.sha256(canonical(manifest["files"])).hexdigest()
        emit(manifest_path, manifest)
    except Exception:
        for name in changed:
            backup, target = root/"before"/name, bundle/name
            if backup.exists():
                shutil.copy2(backup, target)
            elif target.is_file():
                target.unlink()
        for name, data in old_skills.items():
            target = Path(name)
            if data is not None:
                target.write_bytes(data)
            elif target.is_file():
                target.unlink()
        raise
    for index,(name,data) in enumerate(old_skills.items()):
        if data is not None:
            (root/("skill_before_"+str(index)+".md")).write_bytes(data)
    receipt = {"schema":"pie-callable-verification-install-v0.1", "parent_bundle_sha256":parent,
        "bundle_sha256":manifest["content_set_sha256"], "changes":changes, "receiver_controls_unchanged":controls,
        "skill_targets":[{"path":str(t),"sha256":digest(t)} for t in skill_targets],
        "backup_root":str(root/"before"), "core_promoted":False,"client_state_merged":False,"services_restarted":False}
    emit(root/"receipt.json", receipt)
    print(json.dumps({"receipt":str(root/"receipt.json"),"bundle_sha256":receipt["bundle_sha256"],"changes":len(changes)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--factory-receipt", type=Path)
    parser.add_argument("--bundle-root", type=Path)
    parser.add_argument("--skill-target", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.factory_receipt:
        materialize(args.factory_receipt.resolve())
    if args.bundle_root:
        install(args.bundle_root, [p.resolve() for p in args.skill_target])


if __name__ == "__main__":
    main()

"""Install the recovery-family closure without replacing client state/config."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

V2 = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()


def method(text, class_name, name):
    cls = next(n for n in ast.parse(text).body if isinstance(n,ast.ClassDef) and n.name == class_name)
    return next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name == name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", type=Path, required=True)
    args = parser.parse_args()
    bundle = args.bundle_root.resolve()
    manifest_path = bundle/"BUNDLE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parent = manifest["content_set_sha256"]
    if hashlib.sha256(canonical(manifest["files"])).hexdigest() != parent:
        raise ValueError("incoherent parent manifest")
    rows = {row["path"]:row for row in manifest["files"]}
    prefix = "runtime/PIE_v1.0/PIE_v2.0/"
    paths = ["Fin/pie_runtime/lemma_cache.py", "Fin/pie_runtime/recovery_library.py", "Fin/pie_runtime/operation_catalogue.py",
             "Fin/spec/recovery_library_v0_1.json", "tools/compile_recovery_library_v0_1.py"]
    replacements = {prefix+p: V2/p for p in paths}
    replacements["tools/build_plugin_bundle_v0_1.py"] = V2/"Fin/codex_plugin_pie_host_v0_1/tools/build_plugin_bundle_v0_1.py"
    replacements["tests/test_recovery_library_v0_1.py"] = V2/"Fin/codex_plugin_pie_host_v0_1/tests/test_recovery_library_v0_1.py"
    library = json.loads((V2/"Fin/spec/recovery_library_v0_1.json").read_text(encoding="utf-8"))
    for source in library["parents"]:
        relative = source["path"]
        replacements["runtime/PIE_v1.0/"+relative] = V2.parent/relative
    assistant = prefix+"Fin/pie_runtime/development_assistant.py"
    catalogue = prefix+"Fin/spec/tool_operations_v0_1.json"
    changed = [*replacements, assistant, catalogue, "BUNDLE_MANIFEST.json"]
    root = V2/"runs/recovery_library_integration_v0_1/install"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    root.mkdir(parents=True,exist_ok=False)
    controls = {name:sha(bundle/name) for name in (".mcp.json","runtime.local.json","hooks/hooks.json")}
    for name in changed:
        target = (bundle/name).resolve()
        if not target.is_relative_to(bundle):
            raise ValueError("target escapes plugin root")
        if name in rows and (not target.is_file() or sha(target) != rows[name]["sha256"]):
            raise ValueError("unrecorded installed modification: "+name)
        if target.is_file():
            backup = root/"before"/name
            backup.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(target,backup)
    try:
        for name, source in replacements.items():
            target = bundle/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,target)
        # Preserve the existing deployment's code/field/status transformations.
        # Only this recovered method is replaced from its source AST span.
        target = bundle/assistant
        deployed = target.read_text(encoding="utf-8")
        source = (V2/"Fin/pie_runtime/development_assistant.py").read_text(encoding="utf-8")
        old, new = method(deployed,"PIEDevelopmentAssistant","_derive_located_gap"), method(source,"PIEDevelopmentAssistant","_derive_located_gap")
        lines, fresh = deployed.splitlines(keepends=True), source.splitlines(keepends=True)
        target.write_text("".join(lines[:old.lineno-1]+fresh[new.lineno-1:new.end_lineno]+lines[old.end_lineno:]),encoding="utf-8")
        local = json.loads((bundle/"runtime.local.json").read_text(encoding="utf-8"))
        runtime = bundle/"runtime/PIE_v1.0"
        run = subprocess.run([local["python"],"-W","ignore::SyntaxWarning","-m","pie_runtime.operation_catalogue","--root",str(runtime),
            "--proxy",str(runtime/"PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py"),"--output",str(bundle/catalogue)],
            cwd=bundle,env={**os.environ,"PYTHONPATH":str(runtime/"PIE_v2.0/Fin"),"PYTHONUTF8":"1"},capture_output=True,text=True,encoding="utf-8",timeout=90)
        if run.returncode:
            raise RuntimeError(run.stderr[-4000:])
        compiled = json.loads((bundle/catalogue).read_text(encoding="utf-8"))
        if not any(row["identity"] == "RecoverLibrary" for row in compiled["operations"]):
            raise ValueError("RecoverLibrary was not compiled")
        changes = []
        for name in changed[:-1]:
            before = rows.get(name,{}).get("sha256")
            row = rows.get(name)
            if row is None:
                row = {"path":name,"role":"recovery-library-component"}
                manifest["files"].append(row)
            row.update(sha256=sha(bundle/name),pre_recovery_library_sha256=before,recovery_library_transform="typed-recovery-knowledge-not-contract-admission")
            if name in replacements:
                row.update(source=str(replacements[name]),source_sha256=sha(replacements[name]))
            if name == assistant:
                row.update(source_sha256=sha(V2/"Fin/pie_runtime/development_assistant.py"),transform="retain-installed-root-bindings-replace-derived-gap-method")
            changes.append({"path":name,"before_sha256":before,"after_sha256":row["sha256"]})
        if not all(sha(bundle/name) == value for name,value in controls.items()):
            raise ValueError("receiver control changed")
        manifest["recovery_library_parent_sha256"] = parent
        manifest["content_set_sha256"] = hashlib.sha256(canonical(manifest["files"])).hexdigest()
        manifest_path.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    except Exception:
        for name in changed:
            backup, target = root/"before"/name, bundle/name
            if backup.is_file():
                shutil.copy2(backup,target)
            elif target.is_file():
                target.unlink()
        raise
    receipt = {"schema":"pie-recovery-library-install-v0.1","parent_bundle_sha256":parent,
        "bundle_sha256":manifest["content_set_sha256"],"changes":changes,"receiver_controls_unchanged":controls,
        "backup_root":str(root/"before"),"client_state_merged":False,"core_promoted":False,
        "new_domain_executables_from_knowledge":0,"services_restarted":False}
    path = root/"receipt.json"
    path.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"receipt":str(path),"bundle_sha256":receipt["bundle_sha256"],"changes":len(changes)}))


if __name__ == "__main__":
    main()

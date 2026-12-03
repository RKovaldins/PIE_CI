"""Expose the installed backend and all registered executable tool sources.

Model binaries retain their existing external acquisition bindings. Host state,
credentials, sessions and arbitrary research datasets are not source members.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export(plugin, repository, source_root=None):
    plugin, repository = Path(plugin).resolve(strict=True), Path(repository).resolve(strict=True)
    installed = Path(source_root).resolve(strict=True) if source_root else plugin / "runtime/PIE_v1.0"
    distribution = repository / "runtime/distribution"
    public_plugin = distribution / "plugin"
    backend = public_plugin / "runtime/PIE_v1.0"
    registry_path = installed / "PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    needed = set()

    def collect(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"implementation", "path"} and isinstance(child, str) and child.endswith(".py"):
                    path = Path(child)
                    path = path if path.is_absolute() else installed / path
                    path = path.resolve()
                    if path.is_relative_to(installed) and path.is_file():
                        needed.add(path.relative_to(installed).as_posix())
                else:
                    collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    runtime_registry=installed/'PIE_v2.0/Fin/spec/runtime_operations_v0_1.json'
    collect(registry)
    collect(json.loads(runtime_registry.read_text(encoding='utf-8-sig')))
    for folder in ("PIE_v2.0/Fin/pie_runtime", "PIE_v2.0/Fin/factorio_factory"):
        needed.update(p.relative_to(installed).as_posix() for p in (installed / folder).rglob("*.py") if "__pycache__" not in p.parts)
    copied = []
    for relative in sorted(needed):
        source, target = installed / relative, backend / relative
        if not target.is_file() or sha(target) != sha(source):
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            copied.append(relative)
    # Keep one executable registry with this exact live source copy.
    target_registry = backend / registry_path.relative_to(installed)
    target_registry.parent.mkdir(parents=True, exist_ok=True)
    if registry_path.resolve() != target_registry.resolve():
        shutil.copyfile(registry_path, target_registry)
    runtime_target=backend/runtime_registry.relative_to(installed)
    if runtime_registry.resolve()!=runtime_target.resolve():shutil.copyfile(runtime_registry,runtime_target)
    all_sources = sorted({*needed, *(p.relative_to(backend).as_posix() for p in backend.rglob("*.py")
        if "__pycache__" not in p.parts)})
    imports = {}
    for relative in all_sources:
        source = backend / relative
        try:
            tree = ast.parse(source.read_text(encoding="utf-8-sig"))
        except (SyntaxError, UnicodeError):
            continue
        for node in ast.walk(tree):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
            for name in names:
                dependency = name.split(".")[0]
                imports.setdefault(dependency, []).append({"source": relative, "line": node.lineno, "import": name})
    tools = []
    missing = []
    indexed=[(registry_path,index,operation) for index,operation in enumerate(registry['operations'])]
    indexed += [(runtime_registry,index,operation) for index,operation in enumerate(
        json.loads(runtime_registry.read_text(encoding='utf-8-sig'))['operations'])]
    for operation_registry,index, operation in indexed:
        bindings = []
        for component in operation.get("components", []):
            name = component.get("implementation")
            if name:
                path = (backend / name).resolve()
                if not path.is_relative_to(backend) or not path.is_file():
                    missing.append({"operation": operation["identity"], "implementation": name})
                else:
                    bindings.append({"path": name, "symbol": component.get("symbol"), "sha256": sha(path)})
        tools.append({"identity": operation["identity"], "intake_schema": (operation.get("intake") or {}).get("identity"),
            "registry":operation_registry.relative_to(installed).as_posix(),
            "registry_pointer": "/operations/" + str(index), "implementations": bindings,
            "script": operation.get("rebinding", {}).get("script") if isinstance(operation.get("rebinding"), dict) else None})
    if missing:
        raise ValueError("REGISTERED_EXECUTABLE_SOURCES_MISSING: " + json.dumps(missing[:8]))
    source_inventory = [{"path": n, "sha256": sha(backend / n)} for n in all_sources]
    write(repository / "backend/TOOLS.json", {"schema": "pie-public-tool-source-index-v0.1",
        "backend_root": "../runtime/distribution/plugin/runtime/PIE_v1.0", "registry": "PIE_v2.0/Fin/spec/tool_operations_v0_1.json",
        "registry_sha256": sha(target_registry), "operation_count": len(tools), "tools": tools,
        "source_files": source_inventory, "missing_executable_sources": missing})
    write(repository / "backend/DEPENDENCY_MAP.json", {"schema": "pie-backend-dependency-joins-v0.1",
        "backend_root": "../runtime/distribution/plugin/runtime/PIE_v1.0", "method": "Python AST import sites; dynamic/external processes retain explicit component documentation",
        "imports": [{"dependency": name, "standard_library": name in sys.stdlib_module_names,
            "entry_points": locations} for name, locations in sorted(imports.items())],
        "external_processes": [
            {"software": "OpenCode", "entry": "PIE_v2.0/Fin/pie_runtime/thought_gremlin/opencode.py", "role": "deterministic file/shell job executor; no model call"},
            {"software": "Codex/OpenAI subscription client", "entry": "workers/openai/subscription_frontend.py", "role": "separately invoked model session through PIE contract controller"},
            {"software": "Lean / leanexport / Nanoda", "entry": "tools/PIE_colloseum_certify_thelean.py", "role": "optional explicitly scoped formal branch"}],
        "binary_dependencies": "../SOURCE_ASSEMBLY.json#/external_binary_members"})
    # Refresh the existing overlay rather than introducing a competing loader.
    overlay_path = distribution / "OVERLAY_MANIFEST.json"
    overlay = json.loads(overlay_path.read_text(encoding="utf-8-sig"))
    overlay["files"] = [{"path": p.relative_to(distribution).as_posix(), "sha256": sha(p)} for p in sorted(distribution.rglob("*"))
        if p.is_file() and p != overlay_path and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    write(overlay_path, overlay)
    return {"operations": len(tools), "executable_sources": len(all_sources), "copied_or_updated": copied,
            "missing_executable_sources": missing}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--source-root",type=Path,help="Explicit tested backend source successor; installed default remains unchanged")
    args = parser.parse_args()
    print(json.dumps(export(args.plugin, args.repository,args.source_root)))

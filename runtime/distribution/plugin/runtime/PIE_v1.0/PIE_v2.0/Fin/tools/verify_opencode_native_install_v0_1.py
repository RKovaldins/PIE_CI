"""Record desktop-native PIE registration and installed source hashes; run no LLM."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--receipt-root", required=True, type=Path)
    args = parser.parse_args()
    source, installed = args.source.resolve(), args.installed.resolve()
    binding = json.loads((installed / "opencode.binding.json").read_text(encoding="utf-8"))
    repository = Path(binding["repository_root"]).resolve()

    def api(path: str):
        result = subprocess.run([str(args.cli), "api", "GET", path], capture_output=True,
                                text=True, encoding="utf-8", timeout=45)
        if result.returncode:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)

    locations = []
    checks = {}
    for label, directory in (("global", None), ("v1", repository),
                             ("v2", repository / "PIE_v2.0")):
        query = "" if directory is None else "?" + urllib.parse.urlencode(
            {"location[directory]": str(directory)})
        plugins = api("/api/plugin" + query)
        pie = [p for p in plugins["data"] if p.get("id") == "pie-host-runtime"]
        skills = [s for s in api("/api/skill" + query)["data"]
                  if s.get("id") == "pie-host-runtime"]
        servers = api("/api/mcp" + query)["data"]
        selected = [s for s in servers if s["name"] in
                    ("pie-plugin-solver", "pie-solver", "serena")]
        checks[label + "_single_active_installed_plugin"] = (
            len(pie) == 1 and pie[0]["state"]["status"] == "active"
            and Path(pie[0]["source"]["path"]).resolve() == installed / "index.ts")
        checks[label + "_installed_skill"] = (len(skills) == 1 and
            Path(skills[0]["path"]).resolve() ==
            installed / "skills/pie-host-runtime/SKILL.md")
        checks[label + "_three_mcp_connected"] = (len(selected) == 3 and
            all(s["status"]["status"] == "connected" for s in selected))
        locations.append({"location": plugins["location"], "plugins": pie,
                          "skills": [{k: s.get(k) for k in ("id", "name", "path")}
                                     for s in skills], "mcp": selected})
    members = [source / p for p in ("index.ts", "package.json", "opencode.binding.json")]
    for folder in ("src", "skills"):
        members.extend(p for p in (source / folder).rglob("*") if p.is_file())
    files = []
    for path in sorted(members):
        rel = path.relative_to(source)
        target = installed / rel
        files.append({"path": rel.as_posix(), "source_sha256": sha(path),
                      "installed_sha256": sha(target)})
    checks["installed_source_closure_matches"] = all(
        f["source_sha256"] == f["installed_sha256"] for f in files)
    checks["solver_registration_enabled"] = binding.get("register_solvers") is True
    config_path = installed.parents[1] / "opencode.jsonc"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    checks["global_native_registration"] = str(installed) in config.get("plugins", [])
    checks["serena_uses_existing_http_singleton"] = (
        config.get("mcp", {}).get("servers", {}).get("serena", {}).get("url")
        == "http://127.0.0.1:9121/mcp")
    checks["separate_opencode_backend"] = binding["backend"]["port"] == 27631
    services = []
    for label, port in (("opencode", 27631), ("codex", 27632)):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=10) as response:
            status = json.load(response)
        services.append({"host": label, "port": port, "state": status.get("state"),
                         "path_bindings": status.get("path_bindings")})
    bundle = Path(binding["bundle_root"]).resolve()
    manifest_path = bundle / "BUNDLE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for service in services:
        paths = service.get("path_bindings") or {}
        label = service["host"]
        checks[label + "_current_bundle_live"] = (
            service["state"] == "READY"
            and paths.get("bundle_sha256") == manifest["content_set_sha256"]
            and Path(paths.get("runtime_root", "")).resolve() == bundle / "runtime/PIE_v1.0")
        if label == "opencode":
            checks["opencode_owns_live_state"] = Path(paths.get("run_root", "")).resolve() == (
                Path(binding["data_root"]).resolve() / "backend")
    report = {"schema": "pie-opencode-native-install-witness-v0.1",
              "observed_utc": datetime.now(timezone.utc).isoformat(),
              "desktop_cli": str(args.cli.resolve()), "source": str(source),
              "installed": str(installed), "global_config": str(config_path),
              "global_config_sha256": sha(config_path), "files": files,
              "native_locations": locations, "services": services,
              "shared_bundle": str(bundle), "bundle_manifest_sha256": sha(manifest_path),
              "bundle_content_set_sha256": manifest["content_set_sha256"],
              "checks": checks, "passed": all(checks.values()),
              "scope": "Native installation/registration/connectivity, not research-path certification",
              "llm_invoked": False, "qwen_inference_requested": False,
              "serena_server_launched": False}
    args.receipt_root.mkdir(parents=True, exist_ok=True)
    output = args.receipt_root / "native_install_witness.json"
    if output.exists():
        raise FileExistsError("Retain the previous witness; choose a new receipt directory")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"receipt": str(output.resolve()), "sha256": sha(output),
                      "checks": checks, "passed": report["passed"]}, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()

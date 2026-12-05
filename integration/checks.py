"""Run software checks and retain every return under fresh author-repo authority."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--authority", type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    pile = load("check_repo_pile", ROOT / "runtime/repo_pile.py")
    if args.authority:
        authority = json.loads(args.authority.read_text(encoding="utf-8-sig"))
    else:
        adapter = load("check_adapter", ROOT / ".github/PIE/adapter.py")
        try:
            authority = adapter.GitHub(os.environ.get("GH_TOKEN"), os.environ["GITHUB_REPOSITORY"]).authority()
        except Exception as error:
            (args.out / "AUTHORITY_FAILURE.json").write_bytes(pile.canonical({
                "status":"NEEDS_BINDINGS","error":str(error),
                "repository":os.environ.get("GITHUB_REPOSITORY"),
                "tested_revision":os.environ.get("GITHUB_SHA"),
                "authority_invented":False}))
            raise
    pile.check_authority(authority)
    (args.out / "AUTHORITY.json").write_bytes(pile.canonical(authority))
    env = {k: v for k, v in os.environ.items() if k not in {
        "GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN"}}
    checks = [("adapter", ".github/tests", "test_adapter.py"), ("runtime", "runtime", "test_runtime.py"),
              ("verification", "verification", "test_verification_gate.py"),
              ("coupled", "integration", "test_coupled.py"),
              ("source_admission", "integration", "test_source_admission.py"),
              ("self_development", "integration", "test_self_development.py"),
              ("standing_pressure", "integration", "test_standing_issue.py"),
              ("constructor", "generators", "test_constructor.py"),
              ("pie_worker", "generators", "test_pie_worker.py")]
    passed, records = True, []
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10)
    tested_revision = revision.stdout.strip() if revision.returncode == 0 else None
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=normal"],
                            cwd=ROOT, capture_output=True, text=True, timeout=15)
    inputs = []
    for area in (".github/PIE", ".github/tests", ".github/workflows", "integration", "runtime", "verification", "generators"):
        for path in sorted((ROOT / area).rglob("*")):
            if path.is_file() and path.suffix in {".py", ".json", ".yml", ".yaml"} and not any(
                    part in {"distribution", "__pycache__"} for part in path.relative_to(ROOT).parts):
                inputs.append(pile.ref(path))
    tree = args.out / "TESTED_SOURCE_TREE.json"
    tree.write_bytes(pile.canonical({"revision":tested_revision, "worktree_status":status.stdout,
        "authority_matches_checkout":tested_revision == authority["revision"] and status.returncode == 0 and not status.stdout,
        "source_bindings":inputs}))
    for name, directory, pattern in checks:
        argv = [sys.executable, "-B", "-m", "unittest", "discover", "-s", directory, "-p", pattern, "-v"]
        process = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=180)
        path = args.out / (name + ".json")
        path.write_bytes(pile.canonical({"argv": argv, "returncode": process.returncode,
                                         "tested_revision": tested_revision,
                                         "tested_source_tree": pile.ref(tree),
                                         "authority_matches_checkout": tested_revision == authority["revision"] and status.returncode == 0 and not status.stdout,
                                         "stdout": process.stdout, "stderr": process.stderr}))
        records.append(pile.record(args.out / "pile", authority, "test", [pile.ref(path),pile.ref(tree)],
                                   question="Does the repository retain its declared " + name + " behavior?"))
        passed &= process.returncode == 0
        print(name, "PASS" if process.returncode == 0 else "FAIL", flush=True)
    (args.out / "RESULT.json").write_bytes(pile.canonical({"passed": passed, "authority": authority, "records": records}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

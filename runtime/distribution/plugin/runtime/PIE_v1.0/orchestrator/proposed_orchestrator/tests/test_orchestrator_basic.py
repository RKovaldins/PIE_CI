import json
from pathlib import Path
import subprocess
import sys
import tempfile

MANIFEST = Path(__file__).resolve().parent.parent / "manifest.yaml"
ORCH = Path(__file__).resolve().parent.parent / "orchestrator.py"

def test_manifest_loads():
    assert MANIFEST.exists(), "manifest.yaml is missing in proposed_orchestrator"

def test_dry_run_executes():
    # run orchestrator in dry-run mode and assert exit code 0 and expected output
    res = subprocess.run([sys.executable, str(ORCH), "--manifest", str(MANIFEST), "--dry-run"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert res.returncode == 0
    assert "Dry run" in res.stdout

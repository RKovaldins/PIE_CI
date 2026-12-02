"""Source-bound coupled candidate/core/examiner review. Host authorization required."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "PIE_v2.0/Fin"))


def execute(case_source: dict, timeout_seconds: int = 60) -> dict:
    from pie_runtime.coupled_review import run_review
    from pie_runtime.modular_operations import current_operator
    return current_operator().coupled_review(case_source, source_root=ROOT,
                                            timeout_seconds=timeout_seconds)

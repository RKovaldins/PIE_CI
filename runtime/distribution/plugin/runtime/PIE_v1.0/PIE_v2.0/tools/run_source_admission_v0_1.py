"""Consume actual PIE certification for an exact candidate; never write source."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Fin"))
from pie_runtime.source_admission import admit, bound, file_ref


def execute(case_source: dict, repo: str):
    roots = [str(Path(case_source["path"]).resolve().parent)]
    case = bound(case_source, roots)
    policy = bound(case["policy"], case["evidence_roots"])
    request = bound(case["request"], case["evidence_roots"])
    return admit(request, policy, repo=repo)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case", type=Path, required=True)
    p.add_argument("--repo", required=True)
    a = p.parse_args()
    print(json.dumps(execute(file_ref(a.case), a.repo)))

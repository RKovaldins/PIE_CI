"""Bind the shipped finite coupled-review example at this checkout's location."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
from coupled_review import file_ref


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    example = ROOT / "evidence/coupled"
    operator = ROOT / "runtime/distribution/plugin/runtime/PIE_v1.0/operators"
    case = {"schema":"pie-coupled-review-case-v0.1", "iteration_id":"shipped-coupled-repo-example",
            "undertaking":"Improve the repository candidate and its examining machinery together",
            "seats":{}, "dependencies":[file_ref(p) for p in operator.glob("pie_main_operator_v*.py")],
            "residue":["Finite executable boundary tests; arbitrary semantic recovery and general self-improvement remain open.",
                       "The native-call controller probe uses a deterministic fixture; live native trials are separate."]}
    paths = {"candidate":(example / "parent_controller.py",ROOT / "integration/controller.py"),
             "core":(operator / "pie_main_operator_v1_16.py",operator / "pie_main_operator_v1_17.py"),
             "examiner":(example / "parent_controller.py",ROOT / "runtime/coupled_review.py")}
    for seat,(before,after) in paths.items():
        case["seats"][seat] = {"before":file_ref(before),"after":file_ref(after),
            "probe":file_ref(ROOT / "integration/probe_coupled.py"),"fixture":file_ref(example / (seat+"-fixture.json"))}
    path = out / "CASE.json"
    path.write_text(json.dumps(case,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(file_ref(path)))
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    prepare(p.parse_args().out)

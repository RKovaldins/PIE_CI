"""Persist the two-resident test fixture for a native, no-Qwen gateway pilot."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil

V2 = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    tests = V2 / "Fin/codex_plugin_pie_host_v0_1/tests/test_verification_path_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_verification_pilot_fixture", tests)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    case = module.VerificationPathTests()
    case.setUp()
    try:
        value = case.payload
        for name, binding in (("authority", value["authority"]["specification_sources"][0]),
                              ("contestant", value["contestant"]["source_bindings"][0]),
                              ("action", value["parameters_source"])):
            target = folder / (name + ".json")
            if target.exists():
                raise ValueError("use a new pilot output directory: " + str(target))
            shutil.copy2(binding["path"], target)
            binding["path"] = str(target)
        (folder/"intake.json").write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({"intake": str(folder/"intake.json"), "scope": "TWO_RESIDENT_INTERFACE_PILOT_NOT_PLUGIN_SELF_CERTIFICATION"}))
    finally:
        case.tearDown()


if __name__ == "__main__":
    main()

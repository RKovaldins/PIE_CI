"""Run actual admission controls on a selected parent/successor source snapshot."""
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

CI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CI))


class ObservedTests(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.observations = {}

    def startTest(self, test):
        self.observations[test._testMethodName] = False
        super().startTest(test)

    def addSuccess(self, test):
        self.observations[test._testMethodName] = True
        super().addSuccess(test)


def main():
    packet = json.load(sys.stdin)
    snapshot = Path(packet["snapshot"]["path"])
    if snapshot.suffix == ".json":
        parent = json.loads(snapshot.read_text(encoding="utf-8-sig"))
        if parent.get("source_admission_absent") is not True:
            raise ValueError("UNBOUND_PARENT_ABSENCE")
        values = dict.fromkeys(packet["fixture"]["expected"], False)
    else:
        spec = importlib.util.spec_from_file_location("runtime.source_admission", snapshot)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        tests = unittest.defaultTestLoader.discover(str(CI / "integration"), pattern="test_source_admission.py")
        observed = unittest.TextTestRunner(stream=io.StringIO(), resultclass=ObservedTests).run(tests)
        values = observed.observations
    print(json.dumps(values, sort_keys=True))


if __name__ == "__main__":
    main()

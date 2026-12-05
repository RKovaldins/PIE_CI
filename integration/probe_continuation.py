"""Run the same retained continuation controls against each source snapshot."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'generators'), str(CI / 'integration')]


def load(name, binding):
    path = Path(binding['path']).resolve(strict=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != binding['sha256']:
        raise ValueError('CONTINUATION_PROBE_SOURCE_CHANGED')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def observations(snapshot, fixture):
    if Path(snapshot['path']).suffix == '.json':
        path=Path(snapshot['path'])
        if hashlib.sha256(path.read_bytes()).hexdigest()!=snapshot['sha256']:
            raise ValueError('CONTINUATION_PROBE_SOURCE_CHANGED')
        if not json.loads(path.read_text(encoding='utf-8-sig')).get('source_absent_at'):
            raise ValueError('PARENT_ABSENCE_UNBOUND')
        return dict.fromkeys(fixture['expected'],False)
    candidate = load('continuation_snapshot', snapshot)
    controls = load('continuation_controls', fixture['tests_source'])
    controls.pressure = candidate
    values = {}
    for name in fixture['expected']:
        case = controls.StandingIssueTests(name)
        result = unittest.TestResult()
        case.run(result)
        values[name] = result.wasSuccessful() and result.testsRun == 1 and not result.skipped
    return values


if __name__ == '__main__':
    packet = json.load(sys.stdin)
    print(json.dumps(observations(packet['snapshot'], packet['fixture']), sort_keys=True))

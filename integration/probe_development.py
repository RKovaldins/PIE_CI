"""Independent partition recovery probe for the declared finite carrier."""
import hashlib
import json
from pathlib import Path
import sys

CI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CI / 'generators'))
from repository_evaluator import contract, load, validate


def observations(snapshot, fixture):
    if Path(snapshot).suffix == '.json':
        value = json.loads(Path(snapshot).read_text(encoding='utf-8-sig'))
        if not value.get('source_absent_at'): raise ValueError('PARENT_ABSENCE_UNBOUND')
        return dict.fromkeys(fixture['expected'], False)
    data, oracle = contract(Path(fixture['contract']['path']))
    if hashlib.sha256(Path(fixture['contract']['path']).read_bytes()).hexdigest() != fixture['contract']['sha256']:
        raise ValueError('CONTRACT_CHANGED')
    result = validate(data, oracle, load(snapshot))
    program = load(snapshot)
    values = {'partition_recovery': result['passed']}
    for index, pair in enumerate(data['probe_pairs']):
        expected = oracle.signature(pair['left']) == oracle.signature(pair['right'])
        observed = program.project(pair['left']) == program.project(pair['right'])
        values['distinction_' + str(index)] = expected == observed
    return values


if __name__ == '__main__':
    packet = json.load(sys.stdin)
    source = Path(packet['snapshot']['path'])
    if hashlib.sha256(source.read_bytes()).hexdigest() != packet['snapshot']['sha256']:
        raise ValueError('SNAPSHOT_CHANGED')
    print(json.dumps(observations(source, packet['fixture']), sort_keys=True))

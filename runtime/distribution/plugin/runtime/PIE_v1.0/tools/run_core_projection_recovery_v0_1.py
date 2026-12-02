"""Invoke the development core's source-bound projection recovery entry."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'PIE_v2.0/Fin'))
from pie_runtime.modular_operations import current_operator


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True, help='JSON projection-recovery case path')
    parser.add_argument('--sha256', required=True, help='Expected whole-file case hash')
    parser.add_argument('--output', help='Optional result JSON inside this source workspace')
    args = parser.parse_args(argv)
    result = current_operator().projection_recovery(
        {'case_source': {'path': args.case, 'sha256': args.sha256}}, source_root=ROOT)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        output = Path(args.output).resolve()
        if not output.is_relative_to(ROOT):
            parser.error('--output must remain inside this source workspace')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding='utf-8')
    print(text, end='')
    return 0  # A processed typed result; inspect status/admitted separately.


if __name__ == '__main__':
    raise SystemExit(main())

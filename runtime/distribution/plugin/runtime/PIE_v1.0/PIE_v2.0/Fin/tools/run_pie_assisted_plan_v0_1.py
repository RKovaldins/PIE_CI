"""Assist one plan document: draft filled LLM scratchpad, reload, record review.

This is an authoring helper, not an arbitrary-prose parser or autonomous agent.
ENGINE may carry its returned files; executable plans still use pie_plan_update.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pie_runtime.assisted_planning import derive_planning_draft, load_context, record_review, recover_planning_inputs, save_plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Explicit declared workspace root')
    sub = parser.add_subparsers(dest='command', required=True)
    draft = sub.add_parser('draft', help='Save an already filled, attributed LLM scratchpad')
    draft.add_argument('--packet', type=Path, required=True)
    draft.add_argument('--output', required=True, help='New root-relative version directory')
    recovered = sub.add_parser('from-pile', help='Recover declared composition and derive a source-shaped draft before saving')
    recovered.add_argument('--request', type=Path, required=True)
    recovered.add_argument('--output', required=True, help='New root-relative version directory')
    load = sub.add_parser('load', help='Recover context and expose changed source bindings')
    load.add_argument('--document', required=True)
    load.add_argument('--review', type=Path, help='Optional JSON binding to a recorded review event')
    review = sub.add_parser('review', help='Record explicitly reported human acceptance, not build authority')
    review.add_argument('--document', required=True)
    review.add_argument('--mode', choices=['summary', 'full_document'], required=True)
    review.add_argument('--statement', type=Path, required=True, help='JSON path/hash binding to actual user statement')
    review.add_argument('--output', required=True, help='New root-relative review record')
    args = parser.parse_args()
    try:
        if args.command == 'draft':
            value = save_plan(json.loads(args.packet.read_text(encoding='utf-8-sig')),
                              root=args.root, output=args.output)
        elif args.command == 'from-pile':
            inputs = recover_planning_inputs(json.loads(args.request.read_text(encoding='utf-8-sig')), root=args.root)
            draft_result = derive_planning_draft(inputs, root=args.root)
            value = save_plan(draft_result['packet'], root=args.root, output=args.output)
            value['derivation_scope'] = draft_result['certificate_scope']
        elif args.command == 'load':
            value = load_context(root=args.root, document=args.document,
                review_source=json.loads(args.review.read_text(encoding='utf-8-sig')) if args.review else None)
        else:
            value = record_review(root=args.root, document=args.document, mode=args.mode,
                statement_source=json.loads(args.statement.read_text(encoding='utf-8-sig')), output=args.output)
        print(json.dumps(value, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError, IndexError) as error:
        print(json.dumps({'status': 'NEEDS_CORRECTION', 'detail': str(error), 'execution_authorized': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

"""Source expression + actual Python -> original kernels and full native trials."""
from pathlib import Path
import argparse
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'PIE_v2.0/piles/pie_math_code_write_sublime_v0_1/src'))
from math_code import parse_expression
from lean_certify import certify

def main():
 p=argparse.ArgumentParser(description=__doc__)
 g=p.add_mutually_exclusive_group(required=True);g.add_argument('--expr');g.add_argument('--specification',type=Path)
 p.add_argument('--code',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--dependencies',type=Path);p.add_argument('--lean-bin',type=Path);p.add_argument('--mathlib-root',type=Path)
 a=p.parse_args();spec=parse_expression(a.expr)[0] if a.expr is not None else json.loads(a.specification.read_text(encoding='utf-8-sig'))
 result=certify(spec,a.code.read_text(encoding='utf-8-sig'),a.out,lean_bin=a.lean_bin,mathlib_root=a.mathlib_root,
                certification_dependencies=json.loads(a.dependencies.read_text(encoding='utf-8-sig')) if a.dependencies else None)
 print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result.get('formal_status')=='ORIGINAL_THREE_KERNELS_ACCEPTED' else 2
if __name__=='__main__':raise SystemExit(main())

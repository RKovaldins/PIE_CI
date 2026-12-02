"""Score an actual mathematical Python candidate against an ordinary expression."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'PIE_v2.0/piles/pie_math_code_write_sublime_v0_1/src'))
from math_code import main
if __name__=='__main__':raise SystemExit(main(['score',*sys.argv[1:]]))

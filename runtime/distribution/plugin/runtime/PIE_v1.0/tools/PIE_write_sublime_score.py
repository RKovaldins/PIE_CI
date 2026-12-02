"""Run actual receiver diagnostics on ordinary prose, with optional reference."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'PIE_v2.0/piles/pie_math_code_write_sublime_v0_1/src'))
from write_sublime import main
if __name__=='__main__':raise SystemExit(main(['score',*sys.argv[1:]]))

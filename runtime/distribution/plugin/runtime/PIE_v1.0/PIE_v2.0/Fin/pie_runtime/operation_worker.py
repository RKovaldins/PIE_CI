"""One isolated declared invocation; stdout contains only its JSON return."""
import contextlib
import io
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pie_runtime.operation_adapters import call_target

if __name__ == "__main__":
    task=json.load(sys.stdin)
    with contextlib.redirect_stdout(io.StringIO()) as log:
        result=call_target(task["target"],task["arguments"],Path(task["root"]),
            bindings=task.get('bindings'),binding_root=Path(task.get('binding_root') or task['root']))
    result["diagnostic_output"]=log.getvalue()[-2000:]
    print(json.dumps(result,ensure_ascii=True))

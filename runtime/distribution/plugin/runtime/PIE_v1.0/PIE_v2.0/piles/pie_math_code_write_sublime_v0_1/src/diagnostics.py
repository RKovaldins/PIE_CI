"""Relevant diagnostic salvage and non-destructive legacy execution.

No model calls or shared backend actions. Native operations are catalogued with
their real contracts; they execute through the caller's owned PIE orchestration.
Only the existing local 13 grammar and 38 mechanism-tool trials run here.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import sys
import time


def source(path):
    p=Path(path).resolve()
    return {"path":str(p),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def pie_root(root=None):
    if root is not None:
        candidate=Path(root).resolve()
        if not (candidate/"PIE_v2.0/piles/executable_linguistic_composition_v0_1/test_runtime.py").is_file():
            raise ValueError("BIND_ROOT_WITH_LEGACY_DIAGNOSTICS")
        return candidate
    for candidate in Path(__file__).resolve().parents:
        if (candidate/"PIE_v2.0/piles/executable_linguistic_composition_v0_1/test_runtime.py").is_file():
            return candidate
    raise ValueError("BIND_ROOT_WITH_LEGACY_DIAGNOSTICS")


def catalog(root=None):
    root=pie_root(root)
    index=Path(__file__).resolve().parents[1]/"agent_manuscript/diagnostic_catalog.json"
    data=load(index)
    observations=[]
    for entry in data["entries"]:
        for ref in entry.get("source_refs",[]):
            path=Path(ref["path"])
            if not path.is_absolute():path=root/path
            observations.append({"diagnostic":entry["id"],"source":str(path),
                                 "current":path.is_file() and source(path)["sha256"]==ref["sha256"]})
    return {"catalog":data,"catalog_source":source(index),"source_current_observations":observations,
            "scope":"SOURCE_AVAILABILITY_NOT_EXECUTION_OR_DIAGNOSTIC_SUFFICIENCY"}


GRAMMAR_CHILD=r'''
import importlib.util,io,json,pathlib,sys,time,unittest
folder=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
sys.path.insert(0,str(folder))
spec=importlib.util.spec_from_file_location('legacy_grammar_diagnostics',folder/'test_runtime.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class RecordedResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.rows=[];self.started={}
    def startTest(self,test):self.started[str(test)]=time.perf_counter();super().startTest(test)
    def record(self,test,status,detail=None):self.rows.append({'id':test.id(),'status':status,'seconds':time.perf_counter()-self.started[str(test)],'detail':detail})
    def addSuccess(self,test):super().addSuccess(test);self.record(test,'PASS')
    def addFailure(self,test,err):super().addFailure(test,err);self.record(test,'FAIL',self._exc_info_to_string(err,test))
    def addError(self,test,err):super().addError(test,err);self.record(test,'ERROR',self._exc_info_to_string(err,test))
    def addSkip(self,test,reason):super().addSkip(test,reason);self.record(test,'SKIP',reason)
stream=io.StringIO()
suite=unittest.defaultTestLoader.loadTestsFromTestCase(module.RuntimeTests)
result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=RecordedResult).run(suite)
record={'schema':'salvaged-grammar-trials-v0.1','passed':result.wasSuccessful(),'tests_run':result.testsRun,'cases':result.rows,'main_invoked':False,'scope':'ATTRIBUTED_GRAMMAR_EXECUTION_AND_PERSISTENCE; NO_LITERARY_EFFECT_CERTIFICATION'}
(out/'GRAMMAR_TRIALS.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(out/'GRAMMAR_TEST_LOG.txt').write_text(stream.getvalue(),encoding='utf-8')
print(json.dumps({'passed':record['passed'],'tests_run':record['tests_run']}))
sys.exit(0 if record['passed'] else 1)
'''


def _run(argv,*,out,prefix,timeout=240):
    started=time.perf_counter()
    try:
        result=subprocess.run(argv,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
        receipt={"argv":argv,"exit_code":result.returncode,"seconds":time.perf_counter()-started,
                 "status":"EXECUTED","passed":result.returncode==0}
        (out/(prefix+"_STDOUT.txt")).write_text(result.stdout,encoding="utf-8")
        (out/(prefix+"_STDERR.txt")).write_text(result.stderr,encoding="utf-8")
    except (OSError,subprocess.TimeoutExpired) as exc:
        receipt={"argv":argv,"exit_code":None,"seconds":time.perf_counter()-started,
                 "status":"EXECUTION_FAILED","passed":False,"error":str(exc)}
    save(out/(prefix+"_EXECUTION.json"),receipt)
    return receipt


def run_legacy(out,*,root=None,additional=()):
    """Run actual existing suites in fresh outputs; no destructive test main.

    Additional tests may be {id,callable} records. Their actual JSON-compatible
    return is retained. PASS requires literal True or a dict containing
    passed=True; merely returning a value is never success.
    """
    root=pie_root(root)
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    grammar=root/"PIE_v2.0/piles/executable_linguistic_composition_v0_1"
    tools=root/"PIE_v2.0/piles/sublime_mechanism_tools_v0_1"
    baseline_paths=[grammar/n for n in ["composition.py","test_runtime.py","author_score.json","milton_suspension.json","attributed_phrase.json","CONTROLS.json"]]
    baseline_paths += [tools/n for n in ["run_trials.py","contracts.py","writing.py","math_codegen.py","tool_gateway.py"]]
    before=[source(p) for p in baseline_paths]
    save(out/"FROZEN_LEGACY_SOURCES.json",before)
    inventory=catalog(root)
    save(out/"DIAGNOSTIC_CATALOG_SNAPSHOT.json",inventory)

    grammar_execution=_run([sys.executable,"-I","-B","-X","utf8","-c",GRAMMAR_CHILD,str(grammar),str(out)],out=out,prefix="GRAMMAR")
    grammar_result=load(out/"GRAMMAR_TRIALS.json") if (out/"GRAMMAR_TRIALS.json").exists() else {"passed":False,"tests_run":0,"missing":"child trial receipt"}
    legacy_output=out/"mechanism_tools"
    tool_execution=_run([sys.executable,"-B","-X","utf8",str(tools/"run_trials.py"),"--out",str(legacy_output)],out=out,prefix="MECHANISM_TOOLS")
    tools_result=load(legacy_output/"SUMMARY.json") if (legacy_output/"SUMMARY.json").exists() else {"passed":False,"cases":0,"missing":"tool trial summary"}

    # These are references to actual earlier manuscript integration executions,
    # not a claim that this runner repeated the PDF trial.
    prior=Path(__file__).resolve().parents[1]/"agent_manuscript/trial_02/TRIALS.json"
    manuscript={"status":"NO_PRIOR_RECEIPT","executed_by_this_runner":False}
    if prior.is_file():
        data=load(prior)
        bound=data.get("adapter_source",{})
        adapter=Path(__file__).resolve().with_name("manuscript_adapter.py")
        manuscript={"status":"REFERENCED_ACTUAL_PRIOR_EXECUTION","source":source(prior),"executed_by_this_runner":False,
                    "passed":data.get("passed"),"count":data.get("count"),"adapter_source":bound,
                    "adapter_source_current":adapter.is_file() and source(adapter)==bound,
                    "scope":data.get("scope")}

    optional=[]
    for item in additional:
        name,call=item["id"],item["callable"]
        start=time.perf_counter()
        row={"id":name,"executor":str(getattr(call,"__module__",""))+":"+str(getattr(call,"__qualname__",repr(call)))}
        try:
            origin=inspect.getsourcefile(call)
            if origin and Path(origin).is_file():row["source"]=source(origin)
            actual=call()
            json.dumps(actual,ensure_ascii=False)
            row.update(status="EXECUTED",actual_return=actual,passed=actual is True or isinstance(actual,dict) and actual.get("passed") is True)
        except Exception as exc:
            row.update(status="EXECUTION_FAILED",passed=False,error_type=type(exc).__name__,error=str(exc))
        row["seconds"]=time.perf_counter()-start
        optional.append(row)

    unchanged=[{"source":s,"unchanged":Path(s["path"]).is_file() and source(s["path"])==s} for s in before]
    passed=bool(grammar_execution["passed"] and grammar_result["passed"] and tool_execution["passed"] and tools_result["passed"] and all(s["unchanged"] for s in unchanged) and all(t["passed"] for t in optional))
    report={"schema":"salvaged-diagnostic-execution-v0.1","passed":passed,"status":"LOCAL_DIAGNOSTICS_EXECUTED" if passed else "DIAGNOSTIC_FAILURES_RETAINED",
            "grammar":{"execution":grammar_execution,"passed":grammar_result["passed"],"cases":grammar_result["tests_run"],"receipt":source(out/"GRAMMAR_TRIALS.json") if (out/"GRAMMAR_TRIALS.json").exists() else None},
            "mechanism_tools":{"execution":tool_execution,"summary":tools_result,"receipt":source(legacy_output/"ALL_TRIALS.json") if (legacy_output/"ALL_TRIALS.json").exists() else None},
            "fresh_legacy_case_count":grammar_result["tests_run"]+tools_result.get("cases",0),
            "referenced_manuscript_trials":manuscript,"optional_tests":optional,"source_integrity":unchanged,
            "native_contracts_executed_by_this_runner":False,"human_aesthetic_score":None,
            "scope":"BOUNDED_LOCAL_DIAGNOSTIC_REUSE; NATIVE_COMPOSITION_AND_SEMANTIC_CLOSURE_REQUIRE_THEIR_ACTUAL_SEPARATE_RETURNS",
            "runner_source":source(__file__)}
    save(out/"RESULT.json",report)
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--root",type=Path)
    ap.add_argument("--catalog",action="store_true")
    args=ap.parse_args()
    if args.catalog:
        print(json.dumps(catalog(args.root),ensure_ascii=False,indent=2));return 0
    if args.out is None:ap.error("--out or --catalog required")
    result=run_legacy(args.out,root=args.root)
    print(json.dumps({k:result[k] for k in ["passed","status","fresh_legacy_case_count","referenced_manuscript_trials"]},ensure_ascii=False,indent=2))
    return 0 if result["passed"] else 1


if __name__=="__main__":raise SystemExit(main())

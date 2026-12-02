"""Callable tools with explicit source/path rebinding.

python tool_gateway.py --describe
python tool_gateway.py request.json

One request/one actual operation. No network, model calls or plugin installation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from contracts import check_source, digest, grammar, load, save, source
import math_codegen
import writing
import prose_assessment

TOOLS = {
    "writing.construct": {"required": ["output"], "one_of": [["brief_source"], ["program_source", "contract_source"]],
                          "optional": ["grammar_source", "max_variants"], "returns": "WritingResult with actual execution/render/assessment per variant"},
    "writing.assess": {"required": ["contract_source", "output"], "one_of": [["bundle_source"], ["text_source"]],
                       "optional": ["grammar_source"], "returns": "MechanismAssessment; contextual aesthetic observation remains distinct"},
    "writing.recover": {"required": ["text_source", "initial_state_source", "recovery_contract_source", "output"],
                        "optional": ["ablate"], "returns": "Finite prose assertion recovery and evaluator-side queries; missing semantic/aesthetic bindings remain explicit"},
    "math.construct": {"required": ["specification_source", "output"], "returns": "Standalone Fraction Python, build receipt and actual translation assessment"},
    "math.assess": {"required": ["specification_source", "code_source", "output"], "returns": "Restricted AST semantic/domain assessment"}
}


def invoke(request):
    identity=request["tool"]; values=request["arguments"]
    if identity not in TOOLS: raise ValueError("unknown tool")
    declaration=TOOLS[identity]
    allowed=set(declaration["required"]+declaration.get("optional",[])+sum(declaration.get("one_of",[]),[]))
    if set(values)-allowed or not set(declaration["required"])<=set(values): raise ValueError("unknown or missing tool arguments")
    alternatives=declaration.get("one_of",[])
    if alternatives and sum(set(group)<=set(values) for group in alternatives)!=1: raise ValueError("bind exactly one input alternative")
    selected=next((set(group) for group in alternatives if set(group)<=set(values)),set())
    if alternatives and (set(values)&set(sum(alternatives,[])))!=selected: raise ValueError("mixed input alternatives")
    bindings=[]
    def read(key,text=False):
        ref=values[key];data=check_source(ref);bindings.append(ref)
        return data.decode("utf-8-sig") if text else json.loads(data)
    module=None
    if identity in {"writing.construct", "writing.assess"}:
        if "grammar_source" in values:
            ref=values["grammar_source"];module=grammar(ref["path"],ref["sha256"]);bindings.append(ref)
        else: module=grammar();bindings.append(source(module.__file__))
    if identity=="writing.construct":
        if "brief_source" in values: program,contract=writing.compose(read("brief_source"))
        else: program,contract=read("program_source"),read("contract_source")
        result=writing.write(program,contract,values["output"],max_variants=values.get("max_variants",64),module=module)
        save(Path(values["output"])/"program.json",program)
    elif identity=="writing.assess":
        contract=read("contract_source")
        result=writing.score(contract,bundle=read("bundle_source") if "bundle_source" in values else None,
                             text=read("text_source",True) if "text_source" in values else None,module=module)
        save(values["output"],result)
    elif identity=="writing.recover":
        text=read("text_source",True)
        result=prose_assessment.assess(text,read("initial_state_source"),read("recovery_contract_source"),ablate=values.get("ablate",False))
        save(values["output"],result)
    elif identity=="math.construct":
        spec=read("specification_source");code,receipt=math_codegen.construct(spec)
        out=Path(values["output"]);out.mkdir(parents=True,exist_ok=False)
        (out/"generated.py").write_text(code,encoding="utf-8");save(out/"BUILD.json",receipt)
        result=math_codegen.score(spec,code);save(out/"ASSESSMENT.json",result)
    else:
        result=math_codegen.score(read("specification_source"),read("code_source",True));save(values["output"],result)
    receipt={"schema":"rebindable-tool-return-v0.1","tool":identity,"request_sha256":digest(request),
             "input_sources":bindings,"gateway_source":source(__file__),"result":result}
    destination=Path(values["output"])
    save(destination/"TOOL_RETURN.json" if destination.is_dir() else destination.with_suffix(destination.suffix+".return.json"),receipt)
    return receipt


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("request",nargs="?");parser.add_argument("--describe",action="store_true")
    args=parser.parse_args()
    if args.describe: result={"schema":"rebindable-tool-contracts-v0.1","source_binding":{"required":["path","sha256"]},"tools":TOOLS}
    elif args.request: result=invoke(load(args.request))
    else: parser.error("request or --describe required")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__": main()

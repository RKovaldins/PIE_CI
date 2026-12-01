"""Source-matched MCP pilot for cold/warm/stale/restart contract recovery.

Writes bounded evidence in the existing collision pile. No raw receipts or
Qwen generation are needed. Invoke --phase recover after a backend restart.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading

WORKSPACE=Path(__file__).resolve().parents[2]
ROOT=WORKSPACE.parent
PLUGIN=WORKSPACE / "Fin/codex_plugin_pie_host_v0_1"
EVIDENCE=WORKSPACE / "piles/same_same_coordinate_grid_v0_1/evidence/runtime_implementation_v0_1"

def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return {"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}

def ref(path):
    return {"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}

def op(name,*args): return {"op":name,"args":list(args)}
def var(name): return {"var":name}

class Client:
    def __init__(self):
        self.process=subprocess.Popen([sys.executable,str(PLUGIN / "mcp_proxy/pie_mcp_proxy_v0_1.py")],
            cwd=WORKSPACE,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=sys.stderr,text=True,encoding="utf-8",
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        self.messages=queue.Queue(); self.sequence=0
        def read():
            for line in self.process.stdout: self.messages.put(json.loads(line))
            self.messages.put(None)
        threading.Thread(target=read,daemon=True).start()
        self.rpc("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"PIE installed-source pilot","version":"1"}})
        self.process.stdin.write(json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})+"\n"); self.process.stdin.flush()
    def rpc(self,method,params):
        self.sequence+=1
        self.process.stdin.write(json.dumps({"jsonrpc":"2.0","id":self.sequence,"method":method,"params":params})+"\n"); self.process.stdin.flush()
        while True:
            message=self.messages.get(timeout=60)
            if message is None: raise RuntimeError("MCP process exited")
            if message.get("id") != self.sequence: continue
            if "error" in message: raise RuntimeError(message["error"])
            return message["result"]
    def call(self,name,arguments):
        result=self.rpc("tools/call",{"name":name,"arguments":arguments})
        if result.get("isError"): raise RuntimeError(result)
        text=next(item["text"] for item in result["content"] if item["type"]=="text")
        try: return json.loads(text)
        except json.JSONDecodeError: return text
    def close(self):
        self.process.stdin.close(); self.process.wait(timeout=5)

def packet(identity,scope,source,variables,pre,transition,goal,symbol,readout,parents):
    return {"schema":"pie-runtime-contract-v0.1","identity":identity,"description":"Source-bound actual-tool pilot",
        "scope":scope,"gauge":"exact_source_binding","invariant":"retained unaffected ancestry",
        "variables":variables,"precondition":pre,"transition":transition,"consequence":goal,
        "parents":parents,"dependencies":parents+[source],
        "trace":{"construction":["explicit admission -> existing tool -> readout -> returned certificate"],
                 "premises":[{"expression":pre,"source":parents[0]}]},
        "mechanism":{"steps":[{"identity":"run","implementation":source,"symbol":symbol,
            "input_port":"BoundedSourcePacket","output_port":"ActualToolReadout",
            "precondition":pre,"transition":transition,"consequence":goal}],"interfaces":[]},
        "readout":readout,"residue":[]}

def request(contract,source,count):
    return {"scope":contract["scope"],"gauge":contract["gauge"],"invariant":contract["invariant"],
        "variables":contract["variables"],"field":[],"formal":[{"expression":op("eq",var("inputs"),count),"source":source}],
        "context":[],"unencoded_residue":[],"goal":contract["consequence"],"alternative_ids":[contract["identity"]],
        "candidate":{"level":"process","route":"Sort_2","description_only":False,"enacts_change":False},
        "coverage":{"complete":True,"boundary":"this single declared source-bound pilot capability, not every possible tool","source":source}}

def run(client,name,context,execute=False):
    face=client.call("pie_execute_contract" if execute else "pie_route_task",{
        "question":name,"scope":context["obligation"]["scope"],"context":context})
    action=face["routed_action"]; recovery=action.get("forcing_recovery") or {}
    actual=action.get("actual_consequence")
    result={"phase":name,"cache":face["carried_residue"]["lemma_cache_verdict"],
        "recovery":recovery.get("verdict"),"survivors":recovery.get("survivors"),
        "cell":face["current_scope"]["active_cell_identity"],"actual":actual,
        "domain_memory_head":recovery.get("domain_memory_head"),"qwen_faces_generated":False,
        "activity_source":"typed branch explicitly bypasses CPU; no old transaction receipt is opened"}
    if action.get("construction_check"):
        result["construction_check"] = action["construction_check"]
    if action.get("construction_return"):
        result["construction_return"] = action["construction_return"]
    save(EVIDENCE / (name+".json"),result)
    if actual:
        if not actual["passed"]: raise RuntimeError(result)
        verdict=client.call("pie_return_result",{"active_cell_identity":result["cell"],
            "files_changed":[],"result":actual,"unexpected_residue":[]})
        if verdict!="CLOSE_CURRENT": raise RuntimeError({"return":verdict,"phase":name})
        result["return"]=verdict
        save(EVIDENCE / (name+".json"),result)
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--phase",choices=["cold","recover"],default="cold")
    args=parser.parse_args(); client=Client()
    try:
        tools=client.rpc("tools/list",{})
        if "pie_execute_contract" not in {tool["name"] for tool in tools["tools"]}: raise RuntimeError("execution tool not registered")
        if args.phase=="recover":
            context=json.loads((EVIDENCE / "recovery-context.json").read_text())
            result=run(client,"restart_recovery",context)
            assert result["cache"]=="FORCING_CACHE_HIT",result
            return
        input_ref=save(EVIDENCE / "request-inputs.json",{"inputs":1})
        interface=save(EVIDENCE / "pilot-interface.json",{"version":1,"ports":["ChangedArtifacts","AtlasDelta"]})
        pre=op("ge",var("inputs"),1); goal=op("eq",var("history_preserved"),True)
        transition=op("and",op("ge",var("affected"),0),goal)
        contract=packet("pilot::incremental_atlas","pilot_incremental_atlas",ref(WORKSPACE / "Fin/pie_runtime/derivation_atlas.py"),
            {"inputs":"Int","affected":"Int","history_preserved":"Bool"},pre,transition,goal,
            "PIEDerivationAtlas.refresh_changed",{"inputs":{"pointer":"/input_paths","measure":"length"},
                "affected":{"pointer":"/actual_results/0/affected","measure":"length"},
                "history_preserved":{"pointer":"/unaffected_history_preserved"}},[input_ref,interface,ref(Path(__file__))])
        obligation=request(contract,input_ref,1)
        context={"obligation":obligation,"runtime_contracts":[contract],"execution_authorized":True,
            "changed_artifacts":[str(EVIDENCE / "pilot-interface.json")],"primary_artifact":str(Path(__file__)),
            "admitted_files":[str(Path(__file__))]}
        cold=run(client,"cold_execution",context,True)
        assert cold["cache"]=="FORCING_CACHE_COLD",cold
        assert cold["actual"]["observed_values"]["affected"]>0,cold
        warm_context={key:value for key,value in context.items() if key!="runtime_contracts"}
        warm=run(client,"warm_reuse",warm_context); assert warm["cache"]=="FORCING_CACHE_HIT",warm
        save(EVIDENCE / "pilot-interface.json",{"version":2,"ports":["ChangedArtifacts","AtlasDelta"],"delta":"changed interface witness"})
        stale=run(client,"changed_interface",warm_context); assert stale["cache"]!="FORCING_CACHE_HIT",stale
        current=ref(EVIDENCE / "pilot-interface.json")
        for collection in (contract["parents"],contract["dependencies"]):
            for row in collection:
                if row["path"]==interface["path"]: row["sha256"]=current["sha256"]
        current_run=run(client,"current_interface_execution",context,True)
        assert current_run["actual"]["observed_values"]["affected"]>0,current_run
        save(EVIDENCE / "recovery-context.json",warm_context)
        # Gen constructs the missing composition, not either already seated primitive.
        glue=save(EVIDENCE / "composition-interface.json",{
            "from":"first_refresh","to":"second_refresh","output_port":"AtlasDelta",
            "input_port":"ChangedArtifacts", "runtime_binding":{"pointer":"/affected","target":"changed_artifacts"},
            "relation":"the observed first affected-cone path list becomes the second input; original history remains"})
        generated_input=save(EVIDENCE / "composition-input.json",{"constructed_output":"new source-bound child"})
        first=copy.deepcopy(contract); first["identity"]="part::first_refresh"
        first["mechanism"]["steps"][0].update(identity="first_refresh",output_port="AtlasDelta")
        second=copy.deepcopy(contract); second["identity"]="part::second_refresh"
        second["mechanism"]["steps"][0].update(identity="second_refresh",input_port="ChangedArtifacts")
        for part in (first,second):
            part["parents"].append(generated_input)
            part["dependencies"].append(generated_input)
        proposal={"identity":"pilot::constructed_composition","parts":[first["identity"],second["identity"]],
            "witnesses":[glue],"readout":contract["readout"],"interfaces":[{
                "from":"first_refresh","to":"second_refresh","output_port":"AtlasDelta","input_port":"ChangedArtifacts",
                "relation":True,"witness":glue,"runtime_binding":{"pointer":"/affected","target":"changed_artifacts"}}]}
        composed_request=copy.deepcopy(obligation); composed_request["alternative_ids"]=[proposal["identity"]]
        gen_context=dict(context,obligation=composed_request,runtime_contracts=[first,second],construction=proposal,
            changed_artifacts=[generated_input["path"]])
        gen=run(client,"generated_composition",gen_context,True)
        assert gen["actual"]["executed_step_count"]==2,gen
        assert gen["actual"]["observed_values"]["affected"]>0,gen
        assert gen["construction_return"]["closure"]=="CONSTRUCTION_WITNESS_BOUND",gen
        gen_warm={key:value for key,value in gen_context.items() if key not in {"construction","runtime_contracts"}}
        reused=run(client,"generated_composition_reuse",gen_warm)
        assert reused["cache"]=="FORCING_CACHE_HIT",reused
        # Existing Sort/Gen common-face incidence is the source, not an invented metric.
        collision=WORKSPACE / "piles/same_same_coordinate_grid_v0_1"
        parent=collision / "evidence/pile_collision_pass_0001/CROSS_PAIR_v0_1.json"
        original=json.loads(parent.read_text(encoding="utf-8")); chart=original["chart"]
        axes=[{"id":axis,"label":axis,"type":"Real","unit":"authored source-binding incidence",
            "value_convention":"number of explicit source bindings to this Ratio stage"} for axis in chart["basis"]]
        conjugacy=json.loads((collision / "SORT_GEN_CONJUGATE_COLLISION_v0_1.json").read_text())
        derived={"parents":[ref(parent)],"derivation":"len(chart.incidence_a/b[axis]) in retained native Ratio-stage order",
            "a":{"axes":axes,"values":[len(chart["incidence_a"].get(axis,[])) for axis in chart["basis"]],"gauge":"ratio_stage_incidence","invariant":"same declared Ratio stage"},
            "b":{"axes":axes,"values":[len(chart["incidence_b"].get(axis,[])) for axis in chart["basis"]],"gauge":"ratio_stage_incidence","invariant":"same declared Ratio stage"},
            "parameters":{"sectors":conjugacy["shared_chart_sectors"],"biases":{},"step":0.01}}
        data=save(EVIDENCE / "matched-chart-inputs.json",derived)
        source=ref(ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py")
        pre=op("eq",var("inputs"),2); goal=op("eq",var("verdict"),"MATCHED_SOURCE_BOUND_HESSIANS")
        compared=packet("pilot::matched_hessians","pilot_matched_hessians",source,{"inputs":"Int","verdict":"String"},
            pre,goal,goal,"finite_difference_hessian",{"inputs":{"pointer":"/input_paths","measure":"length"},
                "verdict":{"pointer":"/actual_results/0/verdict"}},[data,ref(parent),ref(Path(__file__))])
        compare_context={"obligation":request(compared,data,2),"runtime_contracts":[compared],"execution_authorized":True,
            "changed_artifacts":[str(parent),data["path"]],"primary_artifact":str(Path(__file__)),"admitted_files":[str(Path(__file__))],
            "chart_pair":{"charts":[{"source":data,"pointer":"/a"},{"source":data,"pointer":"/b"}],"parameters_source":data,"parameters_pointer":"/parameters"}}
        run(client,"matched_comparison",compare_context,True)
        zoo_source=ref(ROOT / "EPOCH 5/specialized tools/run_epoch_5_theory_zoo_expansion_v0_1.py")
        zoo_packets=[ref(ROOT / ("candidates/theory_import_packets_v0_11/"+name+"_v0_1.json"))
                     for name in ("P_same_same_comparator","P_null_readability_operator")]
        zoo_parameters=save(EVIDENCE / "zoo-parameters.json",{"sectors":{"native_zoo":["projection_bridge","constraint_admissibility",
            "readout_surface","carry_residue","quotient_label_control","boundary_preservation","exact_recovery_bridge","ancestry_preservation"]},"biases":{},"step":0.01})
        zoo=packet("pilot::zoo_hessians","pilot_zoo_hessians",source,{"inputs":"Int","verdict":"String"},pre,goal,goal,
            "finite_difference_hessian",compared["readout"],[zoo_parameters,zoo_source]+zoo_packets+[ref(Path(__file__))])
        zoo_context={"obligation":request(zoo,zoo_parameters,2),"runtime_contracts":[zoo],"execution_authorized":True,
            "changed_artifacts":[row["path"] for row in zoo_packets],"primary_artifact":str(Path(__file__)),"admitted_files":[str(Path(__file__))],
            "chart_pair":{"charts":[{"source":row,"adapter":"epoch5_zoo_profile","adapter_source":zoo_source} for row in zoo_packets],
                "parameters_source":zoo_parameters}}
        run(client,"zoo_matched_comparison",zoo_context,True)
    finally: client.close()

if __name__=="__main__": main()

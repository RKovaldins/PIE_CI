"""Gremlin primary coding controller: admission -> choice -> OpenCode -> revision.

The durable state here is authoritative for in-flight effects. The host gremlin
checkpoint records its head; an acknowledged newer head is recoverable after a
host crash. An unacknowledged dispatch is BLOCKED, never guessed or re-executed.
"""
import copy
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import threading
import time
import uuid
from .opencode import OpenCode, bound, confined, sha
from . import coding_domain as domain
from . import quotient_domain
from . import repository_domain
from . import pie_domain


def encoded(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def domain_for(task):
    name=task['grant']['domain']
    if name=='polynomial_observational_program_v0_1':return domain
    if name in ('quotient_transition_program_v0_1','quotient_transition_program_v0_2'):return quotient_domain
    if name == 'repository_projection_program_v0_1':return repository_domain
    if name == 'pie_mechanism_program_v0_1':return pie_domain
    raise ValueError('unknown construction domain; bind a deterministic constructor first')


def effect_key(task, operation):
    # Measured progress belongs to its declared task carrier. Preserve historical
    # polynomial counters; do not compare another domain's raw progress to them.
    return operation if task['grant']['domain']=='polynomial_observational_program_v0_1' else task['grant']['domain']+'::'+operation


class CodingController:
    VERSION = 1

    def __init__(self, directory, source_root):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.source_root = Path(source_root).resolve()
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.directory / "controller.sqlite3", check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS head (id INTEGER PRIMARY KEY, payload TEXT, sha TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, payload TEXT)")
        row = self.db.execute("SELECT payload,sha FROM head WHERE id=1").fetchone()
        if row:
            if sha(row[0].encode()) != row[1]:
                raise ValueError("coding controller checkpoint integrity mismatch")
            self.data = json.loads(row[0])
            if self.data["version"] != self.VERSION:
                raise ValueError("coding controller version mismatch")
            for task in self.data["tasks"].values():
                if (task.get("pending") or {}).get("phase") == "dispatching" and 'actual_return' not in task['pending']:
                    task["status"] = "blocked"
                    task["fault"] = "unacknowledged effect; reconcile actual executor journal before resuming"
        else:
            self.data = {"version":self.VERSION,"revision":0,"tasks":{},"active":None,
                         "decisions":0,"returns":0,"effects":{},"recent":[]}
        self.clients = {}
        self.save({"kind":"controller_recovered","pending_jobs":self.pending_jobs()})

    def save(self, event):
        self.data["revision"] += 1
        event = {"at":time.time(),"revision":self.data["revision"], **event}
        self.data["recent"] = (self.data["recent"] + [event])[-60:]
        payload = encoded(self.data)
        self.db.execute("INSERT OR REPLACE INTO head VALUES(1,?,?)", (payload,sha(payload.encode())))
        self.db.execute("INSERT INTO events(payload) VALUES(?)", (encoded(event),))
        self.db.commit()

    def pending_jobs(self):
        return [{"task":task["id"],"pending":task["pending"]} for task in self.data["tasks"].values() if task.get("pending")]

    def client(self, task):
        if task["id"] not in self.clients:
            self.clients[task["id"]] = OpenCode(task["grant"]["executor_binding"], task["grant"]["directory"],
                self.directory / (task["id"] + "_api.jsonl"))
        return self.clients[task["id"]]

    def start(self, grant):
        with self.lock:
            if grant.get("execution_authorized") is not True or not grant.get("grant_id"):
                raise ValueError("an explicit current execution grant is required")
            if grant.get("domain") not in ("polynomial_observational_program_v0_1","quotient_transition_program_v0_1","quotient_transition_program_v0_2","repository_projection_program_v0_1","pie_mechanism_program_v0_1"):
                raise ValueError("unknown construction domain; bind a deterministic constructor first")
            if any(t["status"] == "running" for t in self.data["tasks"].values()):
                raise ValueError("an admitted task is already running")
            directory = Path(grant["directory"]).resolve(strict=True)
            owned_roots = [self.source_root / ('PIE_v2.0/workspaces/relational_construction_v0_'+str(version)) for version in (4,5)]
            if not any(directory!=owned and directory.is_relative_to(owned) for owned in owned_roots):
                raise ValueError("new tasks must own a directory inside an admitted coding workspace")
            for key in ("python","evaluator","executor_binding"):
                bound(grant[key])
            for source in grant.get('model_sources',[]):bound(source)
            if grant['domain']=='polynomial_observational_program_v0_1':
                degree = grant["max_degree"]
                if not isinstance(degree,int) or not 0 <= degree <= 8:
                    raise ValueError("finite degree carrier 0..8 required")
                inputs = grant["inputs"]
                if not 1 <= len(inputs) <= 128 or len(set(map(str,inputs))) != len(inputs):
                    raise ValueError("distinct bounded probe inputs required")
                for value in inputs:
                    domain.sp.Rational(value)
            if not 1 <= grant.get("max_operations",100) <= 300:
                raise ValueError("operation budget must be 1..300")
            timeout = grant.get("timeout_ms",30000)
            if not isinstance(timeout,int) or not 100 <= timeout <= 60000:
                raise ValueError("bounded shell timeout required")
            task_id = uuid.uuid4().hex
            task = {"id":task_id,"grant":copy.deepcopy(grant),"epoch":str(grant["epoch"]),
                "status":"running","observations":[],"refutations":[],"artifacts":{},"history":[],
                "pending":None,"operations":0,"fault":None,"epochs":[]}
            constructor=domain_for(task)
            if hasattr(constructor,'reset_epoch'):constructor.reset_epoch(task)
            self.data["tasks"][task_id] = task
            self.data["active"] = task_id
            self.save({"kind":"task_admitted","task":task_id,"grant_id":grant["grant_id"],
                       "grant_sha256":sha(encoded(grant).encode())})
            return task_id

    def perturb(self, request):
        with self.lock:
            task = self.data["tasks"][request["task_id"]]
            if request.get("execution_authorized") is not True or not request.get("grant_id"):
                raise ValueError("new epoch requires an explicit execution grant")
            if task.get("pending"):
                raise ValueError("finish the pending actual operation before changing its epoch")
            bound(request["evaluator"])
            if str(request["epoch"]) == task["epoch"]:
                raise ValueError("epoch must distinguish the intervention")
            task["epochs"].append({"epoch":task["epoch"],"grant":copy.deepcopy(task["grant"]),
                "observations":task["observations"],"refutations":task["refutations"],
                "solution":task.get("solution"),"artifacts":task["artifacts"],
                "contract":copy.deepcopy(task.get('contract')),"distinctions":domain_for(task).distinctions(task)})
            task["observations"], task["refutations"] = [], []
            task["artifacts"] = {}
            task["epoch"] = str(request["epoch"])
            task["grant"]["epoch"] = task["epoch"]
            task["grant"]["evaluator"] = copy.deepcopy(request["evaluator"])
            task["grant"]["grant_id"] = request["grant_id"]
            task["status"], task["fault"] = "running", None
            task.pop("solution",None)
            constructor=domain_for(task)
            if hasattr(constructor,'reset_epoch'):constructor.reset_epoch(task)
            self.data["active"] = task["id"]
            self.save({"kind":"external_intervention","task":task["id"],"epoch":task["epoch"],
                       "grant_id":request["grant_id"]})

    def admit(self, task, action):
        # Preconditions are independently reconstructed on every selection.
        if action not in domain_for(task).candidates(task):
            raise ValueError("operation is not enabled by the present construction")
        for key in ("executor_binding","python","evaluator"):
            bound(task["grant"][key])
        for source in task['grant'].get('model_sources',[]):bound(source)
        if action["kind"] not in ("probe","write","read","compile","validate","describe","challenge_parent","pie"):
            raise ValueError("unbound operation kind")
        chosen = copy.deepcopy(action)
        if "hypothesis" in chosen:
            chosen["path"] = "candidate_" + chosen["hypothesis"]["id"] + ".py"
            confined(task["grant"]["directory"],chosen["path"])
        elif chosen['kind']=='challenge_parent':
            bound({'path':str(confined(task['grant']['directory'],chosen['path'])),
                   'sha256':task['parent_candidate']['id']})
        return chosen

    def select(self, task, salience):
        enabled = [self.admit(task,candidate) for candidate in domain_for(task).candidates(task)]
        if not enabled:
            raise ValueError("no admitted operation resolves the current construction")
        pressure = [float(value) for value in salience]
        if not pressure or not all(math.isfinite(value) for value in pressure):
            raise ValueError("finite field pressure required")
        scores = []
        for item in enabled:
            key = effect_key(task,item["kind"])
            effects = self.data["effects"].get(key,{"count":0,"progress":0.})
            slot = int(sha(encoded(item).encode())[:8],16) % len(pressure)
            score = item["gain"] + effects["progress"] / max(1,effects["count"]) + .01*pressure[slot]
            scores.append(score)
        index = max(range(len(enabled)),key=lambda i:(scores[i],-i))
        choice = {"admitted":enabled,"scores":scores,"selected":enabled[index],
                  "distinctions_before":domain_for(task).distinctions(task),"field":pressure}
        self.data["decisions"] += 1
        return choice

    def argv(self, task, action):
        grant = task["grant"]
        python = str(bound(grant["python"]))
        if action['kind']=='pie':
            return domain_for(task).argv(task,action)
        if action["kind"] == "compile":
            return [python,"-m","py_compile",str(confined(grant["directory"],action["path"]))]
        evaluator = str(bound(grant["evaluator"]))
        operation='validate' if action['kind']=='challenge_parent' else action['kind']
        args = [python,evaluator,operation,"--epoch",task["epoch"]]
        if grant['domain'] == 'repository_projection_program_v0_1':
            args += ['--contract',str(bound(grant['contract']))]
        if action["kind"] == "probe":
            if grant['domain']=='repository_projection_program_v0_1':
                args += ['--index',str(action['row']['index'])]
            else:
                args += (["--row",encoded(action['row'])] if 'row' in action else ["--x",action["x"]])
        elif action['kind']!='describe':
            args += ["--candidate",str(confined(grant["directory"],action["path"]))]
        return args

    def finish(self, task, action, result):
        pending=task.get('pending')
        if pending is None:raise ValueError('actual return has no pending admitted operation')
        if 'actual_return' not in pending:
            pending['actual_return']=copy.deepcopy(result)
            self.save({'kind':'actual_return_received_before_admission','task':task['id'],
                       'operation':action['kind'],'result':result})
        elif pending['actual_return']!=result:
            raise ValueError('a returned effect changed before typed admission')
        for key in ('python','evaluator','executor_binding'):bound(task['grant'][key])
        for source in task['grant'].get('model_sources',[]):bound(source)
        constructor=domain_for(task)
        before = constructor.distinctions(task)
        outcome = constructor.absorb(task,action,result)
        after = constructor.distinctions(task)
        progress = (constructor.progress(before,after) if hasattr(constructor,'progress')
                    else float(after["rank"]-before["rank"] + (after["status"]=="completed")))
        # Actual non-observational witnesses also discharge a concrete goal.
        if action["kind"] in ("write","read","compile"):
            progress += 1.
        effect = self.data["effects"].setdefault(effect_key(task,action["kind"]),{"count":0,"progress":0.})
        effect["count"] += 1
        effect["progress"] += progress
        task["pending"] = None
        self.data["returns"] += 1
        event = {"kind":"actual_return","task":task["id"],"operation":action["kind"],
                 "outcome":outcome,"before":before,"after":after,"result":result,
                 "source_id":action.get("hypothesis",{}).get("id")}
        task["history"].append(copy.deepcopy(event))
        self.save(event)
        return event

    def step(self, salience):
        with self.lock:
            task = self.data["tasks"].get(self.data["active"])
            if not task or task["status"] != "running":
                return None
            try:
                client = self.client(task)
                pending = task["pending"]
                if pending:
                    if 'actual_return' in pending:
                        return self.finish(task,pending['action'],pending['actual_return'])
                    if pending["phase"] != "acknowledged":
                        raise ValueError("unacknowledged dispatch must not be repeated")
                    job = client.job(pending["job_id"])
                    if job["metadata"].get("pie_operation") != pending["id"]:
                        raise ValueError("actual shell job is not the acknowledged operation")
                    if job["status"] == "running":
                        return None
                    output = client.output(job["id"])
                    if output["truncated"]:
                        raise ValueError("typed job output was truncated")
                    result = {"job_id":job["id"],"exit":job.get("exit"),"status":job["status"],
                              "output":output["output"],"output_sha256":sha(output["output"].encode())}
                    if pending["action"]["kind"] != "compile":
                        result["value"] = json.loads(output["output"])
                    return self.finish(task,pending["action"],result)
                if task["operations"] >= task["grant"].get("max_operations",100):
                    task["status"] = "budget_exhausted"
                    self.save({"kind":"bounded_stop","task":task["id"]})
                    return {"kind":"coding_budget_exhausted","task":task["id"]}
                choice = self.select(task,salience)
                action = choice["selected"]
                operation_id = uuid.uuid4().hex
                task["operations"] += 1
                task["pending"] = {"id":operation_id,"phase":"dispatching","action":action,"choice":choice}
                self.save({"kind":"operation_selected","task":task["id"],"id":operation_id,"choice":choice})
                if action["kind"] == "write":
                    result = client.write(action["path"],action["hypothesis"]["source"].encode())
                    return self.finish(task,action,{"api":"experimental.fs.write","return":result})
                if action["kind"] == "read":
                    content = client.read(action["path"])
                    return self.finish(task,action,{"api":"fs.read","sha256":sha(content),"bytes":len(content)})
                job = client.launch(self.argv(task,action),operation_id,
                                    timeout=task["grant"].get("timeout_ms",30000))
                task["pending"].update({"phase":"acknowledged","job_id":job["id"]})
                self.save({"kind":"executor_acknowledged","task":task["id"],"id":operation_id,
                           "job_id":job["id"],"operation":action["kind"]})
                return {"kind":"coding_dispatched","task":task["id"],"job_id":job["id"],
                        "operation":action["kind"]}
            except Exception as exc:
                task["status"] = "blocked" if task.get("pending",{} ) else "fault"
                task["fault"] = type(exc).__name__ + ": " + str(exc)
                event = {"kind":"coding_fault","task":task["id"],"error":task["fault"],
                         "required_relation":getattr(exc,'required_relation','RECONCILE_BOUND_CONSTRUCTION_OR_EFFECT'),
                         "pending_preserved":task.get("pending")}
                self.save(event)
                return event

    def view(self):
        with self.lock:
            return {"schema":"gremlin-primary-coding-controller-v0.1","revision":self.data["revision"],
                "decisions":self.data["decisions"],"returns":self.data["returns"],
                "effects":copy.deepcopy(self.data["effects"]),"active":self.data["active"],
                "tasks":{key:{"id":key,"status":task["status"],"epoch":task["epoch"],
                    "domain":task['grant']['domain'],"distinctions":domain_for(task).distinctions(task),"pending":copy.deepcopy(task["pending"]),
                    "solution":task.get("solution"),"operations":task["operations"],"fault":task["fault"],
                    "history":copy.deepcopy(task["history"][-12:]),"previous_epochs":len(task["epochs"])}
                    for key,task in self.data["tasks"].items()},"recent":copy.deepcopy(self.data["recent"][-20:]),
                "active_effects":{kind:copy.deepcopy(self.data['effects'].get(effect_key(self.data['tasks'][self.data['active']],kind),{'count':0,'progress':0.}))
                                  for kind in ('describe','challenge_parent','probe','write','read','compile','validate')} if self.data.get('active') else {},
                "available_domains":['polynomial_observational_program_v0_1','quotient_transition_program_v0_1','quotient_transition_program_v0_2','repository_projection_program_v0_1','pie_mechanism_program_v0_1'],
                "generation_routes_admitted":[],"authority":"source-bound task grants; native OpenCode coding APIs"}

    def head(self):
        with self.lock:
            row = self.db.execute("SELECT sha FROM head WHERE id=1").fetchone()
            return {"path":str(self.directory / "controller.sqlite3"),"revision":self.data["revision"],
                    "payload_sha256":row[0],"version":self.VERSION}

    def close(self):
        with self.lock:
            self.db.close()

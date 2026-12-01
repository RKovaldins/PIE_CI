"""Durable situation, field-conditioned selection and bounded read-only executor."""
import ast
import copy
from collections import deque
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import threading
import time
import uuid
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from .field import Field, CHANNELS
from .recovery import InteractionRecovery
from .context import ContextRecovery
from .packets import PacketManager, STATE_SCHEMA as PACKET_STATE_SCHEMA

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))

class Habitat:
    """A dimensionless engineering world, coupled to the existing field.

    Six actuators address the six field coordinates in this declared order.
    Selection uses Field.salience, not a hidden care script. Body deficits and
    completed consequences supply pressure; the original learning law is intact.
    Energy/water bounds represent finite storage, with overflow accounted for.
    """
    ACTIONS = ("charge", "heat", "vent", "pump", "repair", "rest")
    PERIOD = 3.

    def __init__(self):
        self.t = 0.
        self.energy, self.temperature, self.water = 62., 21., 64.
        self.leak = .08
        self.active = "rest"
        self.remaining = 0.
        self.paused = False
        self.feedback_enabled = True
        self.disturbances = {"cold_until": 0., "hot_until": 0., "cloud_until": 0.}
        self.pending = None
        self.returns, self.history, self.interventions = [], [], []
        self.decisions = 0
        self.energy_used = self.energy_harvested = self.energy_spilled = 0.
        self.water_pumped = self.water_lost = self.water_spilled = 0.
        self.power_fraction = 1.
        self.scores = [0.] * 6

    def environment(self):
        ambient = 18 + 8 * math.sin(self.t / 85 + .1)
        if self.t < self.disturbances["cold_until"]: ambient -= 16
        if self.t < self.disturbances["hot_until"]: ambient += 16
        sun = .55 + .45 * math.sin(self.t / 55 + .8)
        if self.t < self.disturbances["cloud_until"]: sun *= .15
        return ambient, sun

    def vector(self):
        return [self.energy, self.temperature, self.water, self.leak]

    def demands(self):
        bound = lambda v: max(0., min(1.5, v))
        needs = [bound((68-self.energy)/45), bound((22-self.temperature)/8),
                 bound((self.temperature-24)/8), bound((65-self.water)/45),
                 bound(self.leak/.6)]
        return needs + [.3 if max(needs) < .12 else .04]

    def sensation(self):
        return [.18*(d-.16) for d in self.demands()]

    def cost(self):
        e, cold, hot, w, leak, _ = self.demands()
        return e*e + cold*cold + hot*hot + w*w + .4*leak*leak

    def advance(self, seconds, record=True):
        if not math.isfinite(seconds) or not 0 <= seconds <= 3600:
            raise ValueError("invalid habitat interval")
        count = max(1, math.ceil(seconds/.05))
        dt = seconds/count
        for _ in range(count):
            ambient, sun = self.environment()
            harvested = ((5.5 if self.active == "charge" else .12)*sun)*dt
            self.energy_harvested += harvested
            spilled = max(0., self.energy+harvested-100)
            self.energy_spilled += spilled
            self.energy = min(100., self.energy+harvested)
            device = {"heat":2.4,"vent":.12,"pump":1.6,"repair":.8}.get(self.active,0.)
            idle = min(self.energy,.06*dt)
            self.energy -= idle
            wanted = device*dt
            used = min(self.energy,wanted)
            self.energy -= used
            self.energy_used += idle+used
            self.power_fraction = used/wanted if wanted else 1.
            heat = 1.2*self.power_fraction if self.active == "heat" else 0.
            vent = .13*self.power_fraction*(ambient-self.temperature) if self.active == "vent" else 0.
            self.temperature += dt*(.035*(ambient-self.temperature)+heat+vent)
            pumped = 2.5*self.power_fraction*dt if self.active == "pump" else 0.
            self.water_pumped += pumped
            overflow = max(0.,self.water+pumped-100)
            self.water_spilled += overflow
            self.water = min(100.,self.water+pumped)
            lost = min(self.water,(.08+self.leak)*dt)
            self.water -= lost
            self.water_lost += lost
            if self.active == "repair": self.leak = max(0.,self.leak-.12*self.power_fraction*dt)
            self.t += dt
            self.remaining = max(0.,self.remaining-dt)
        if record:
            self.history.append({"t":self.t,"energy":self.energy,"temperature":self.temperature,
                                 "water":self.water,"leak":self.leak,"action":self.active})
            self.history = self.history[-600:]

    def begin(self, scores, field_t, recovered_choice=None):
        if len(scores)!=6 or not all(math.isfinite(v) for v in scores):
            raise ValueError("habitat requires six finite field scores")
        self.scores = list(scores)
        index = recovered_choice["port"] if recovered_choice is not None else max(range(6),key=lambda i:(scores[i],-i))
        self.active = self.ACTIONS[index]
        self.remaining = self.PERIOD
        self.decisions += 1
        if recovered_choice is None:
            prediction = copy.deepcopy(self)
            prediction.advance(self.PERIOD,record=False)
            predicted = prediction.vector()
        else:
            predicted = recovered_choice["prediction"]["next"]
        self.pending = {"decision":self.decisions,"action":self.active,"channel":index,
                        "field_t":field_t,"started":self.t,"before":self.vector(),
                        "cost_before":self.cost(),"predicted":predicted,"scores":list(scores)}
        if recovered_choice is not None:
            self.pending["recovery_decision"]=copy.deepcopy(recovered_choice)

    def finish(self, field_t):
        if self.pending is None: return None
        p = self.pending
        after = self.vector()
        delta = [b-a for a,b in zip(p["before"],after)]
        residual = [a-b for a,b in zip(after,p["predicted"])] if p["predicted"] is not None else None
        reward = p["cost_before"]-self.cost()
        returned = {**p,"finished":self.t,"returned_field_t":field_t,"after":after,
                    "delta":delta,"prediction_residual":residual,"outcome":reward}
        self.returns.append(returned)
        self.returns = self.returns[-200:]
        self.pending = None
        feedback = [0.]*6
        if "recovery_decision" not in p:
            feedback[p["channel"]] = .12*max(-1.,min(1.,reward))
            feedback[3] += .04*min(1.,sum(abs(v)/s for v,s in zip(residual,[100,20,100,1])))
        return returned,feedback

    def disturb(self, name):
        if name not in ("cold","hot","clouds","leak","clear","pause","resume"):
            raise ValueError("unknown habitat intervention")
        if name == "pause": self.paused = True
        elif name == "resume": self.paused = False
        elif name == "leak": self.leak = min(1.5,self.leak+.65)
        elif name == "clear":
            self.disturbances = {k:self.t for k in self.disturbances}
        else:
            key = {"cold":"cold_until","hot":"hot_until","clouds":"cloud_until"}[name]
            self.disturbances[key] = self.t+60
        self.interventions.append({"t":self.t,"name":name})
        self.interventions = self.interventions[-100:]

    def state(self):
        return copy.deepcopy(self.__dict__)

    def view(self):
        ambient,sun = self.environment()
        # Full hypotheses remain in SQLite and checkpoints. Do not serialize
        # hundreds of full beam/candidate records on every dashboard poll.
        public={k:copy.deepcopy(v) for k,v in self.__dict__.items() if k!="returns"}
        public["returns"]=[{k:copy.deepcopy(v) for k,v in r.items() if k!="recovery_decision"}
                           for r in self.returns[-60:]]
        for value,original in zip(public["returns"],self.returns[-60:]):
            value["selection_reason"]=original.get("recovery_decision",{}).get("reason")
        return {**public,"ambient":ambient,"sun":sun,"demands":self.demands(),
                "return_scope":"Last 60 compact returns; full new decision evidence persists in interaction_returns.",
                "actions":list(self.ACTIONS),"decision_period":self.PERIOD}

    @classmethod
    def restore(cls, state):
        h = cls()
        if set(state)!=set(h.__dict__): raise ValueError("invalid habitat checkpoint keys")
        h.__dict__.update(copy.deepcopy(state))
        if h.active not in h.ACTIONS or not all(math.isfinite(v) for v in h.vector()+[h.t,h.remaining]):
            raise ValueError("invalid habitat checkpoint")
        if not 0<=h.energy<=100 or not 0<=h.water<=100 or not 0<=h.leak<=1.5:
            raise ValueError("invalid habitat storage")
        return h

class Gremlin:
    VERSION = 5
    def __init__(self, directory, source_root, *, packet_bridge=None,
                 packet_bridge_url=None, packet_bridge_token_file=None):
        self.directory = Path(directory).resolve()
        self.root = Path(source_root).resolve()
        self.directory.mkdir(parents=True,exist_ok=True)
        self.lock = threading.RLock()
        self.implementation = {p.name:digest(p.read_bytes()) for p in
                               (Path(__file__),Path(__file__).with_name("field.py"),Path(__file__).with_name("server.py"),Path(__file__).with_name("recovery.py"),Path(__file__).with_name("context.py"),Path(__file__).with_name("packets.py"))}
        self.db = sqlite3.connect(self.directory/"state.sqlite3",check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT, sha TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, at REAL, kind TEXT, payload TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS interaction_returns (seq INTEGER PRIMARY KEY, at REAL, payload TEXT)")
        row = self.db.execute("SELECT payload,sha FROM checkpoint WHERE id=1").fetchone()
        if row:
            if digest(row[0].encode()) != row[1]:
                raise ValueError("checkpoint integrity mismatch")
            state = json.loads(row[0])
            if state["version"] != self.VERSION or state["source_root"] != str(self.root):
                raise ValueError("checkpoint version/source root mismatch")
            if state["implementation"] != self.implementation:
                raise ValueError("checkpoint implementation changed; explicit state migration required")
            if state.get("packet_protocol") != PACKET_STATE_SCHEMA:
                raise ValueError("checkpoint packet protocol changed; explicit migration required")
            self.identity = state["identity"]
            self.generation = state["generation"]+1
            self.field = Field.restore(state["field"])
            self.tasks = state["tasks"]
            self.observations = state["observations"]
            self.history = deque(state["history"],maxlen=600)
            self.error = state["error"]
            self.feedback = state["feedback"]
            self.last_selection = state["last_selection"]
            self.habitat = Habitat.restore(state["habitat"]) if state.get("habitat") else None
            self.recovery = (ContextRecovery.restore(state["recovery"]) if state["recovery"].get("schema_version")==2
                             else InteractionRecovery.restore(state["recovery"])) if state.get("recovery") else None
        else:
            self.identity = uuid.uuid4().hex
            self.generation = 1
            self.field = Field()
            self.tasks, self.observations = {}, []
            self.history = deque(maxlen=600)
            self.error = None
            self.feedback = []
            self.last_selection = None
            self.habitat = None
            self.recovery = None
        self.packet_bridge = packet_bridge
        self.packet_bridge_url = packet_bridge_url
        self.packet_bridge_token_file = Path(packet_bridge_token_file).resolve() if packet_bridge_token_file else None
        if packet_bridge_url:
            target = urlsplit(packet_bridge_url)
            if (target.scheme != "http" or target.hostname not in ("127.0.0.1", "localhost")
                    or target.path != "/packet-worker" or target.username or target.password or target.query or target.fragment):
                raise ValueError("packet bridge must be an explicit loopback /packet-worker endpoint")
        self.packet_events = deque(maxlen=6)
        self.packet_window_started = time.time()
        self.packets = PacketManager(self.directory/"packets", self.root, identity=self.identity,
                                     admitted_source_roots=(self.directory,),
                                     operations={"observe_recovery":self._observe_packet_recovery})
        self.stop = threading.Event()
        self.worker = None
        self.checkpoint()

    def event(self, kind, value):
        at = time.time()
        body = encoded(value)
        row = self.db.execute("INSERT INTO events(at,kind,payload) VALUES(?,?,?)",(at,kind,body))
        if hasattr(self,"packet_events") and kind in ("task_admitted","observation","habitat_return","source_return","pressure","habitat_intervention"):
            observed = value if len(body.encode()) <= 4000 else {
                key:value[key] for key in ("before","after","field_t","action","task_id","retained_activity","status","label","scope","vector","origin","command") if key in value}
            self.packet_events.append({"at":at,"kind":kind,"event_seq":row.lastrowid,
                "payload_sha256":digest(body.encode()),"value":copy.deepcopy(observed),
                "captured_payload_complete":len(body.encode())<=4000,
                "complete_payload_in_gremlin_journal":True})

    def checkpoint(self):
        with self.lock:
            state = {"version":self.VERSION,"source_root":str(self.root),"identity":self.identity,
                     "implementation":self.implementation,
                     "generation":self.generation,"field":self.field.state(),"tasks":self.tasks,
                     "observations":self.observations,"history":list(self.history),"error":self.error}
            state["feedback"] = self.feedback
            state["last_selection"] = self.last_selection
            state["habitat"] = self.habitat.state() if self.habitat else None
            state["recovery"] = self.recovery.state() if self.recovery else None
            state["packet_protocol"] = PACKET_STATE_SCHEMA
            body = encoded(state)
            self.db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?,?)",(body,digest(body.encode())))
            # Bounded operational journal; accepted tasks and evidence remain in checkpoint.
            self.db.execute("DELETE FROM events WHERE seq < (SELECT COALESCE(MAX(seq),0)-4095 FROM events)")
            self.db.commit()

    def record_packet_activity(self):
        """Take a measured snapshot; source/model generation runs after this lock."""
        with self.lock:
            now = time.time()
            observations = [{"kind":"numeric_sample","field_t":self.field.t,
                "sufficient_state":self.field.state(),"salience":self.field.salience(),
                "habitat_vector":self.habitat.vector() if self.habitat else None}]
            observations.extend(copy.deepcopy(list(self.packet_events)))
            self.packet_events.clear()
            window = {"window_id":"gremlin-window::"+uuid.uuid4().hex,
                "started_at":self.packet_window_started,"ended_at":now,"observations":observations}
            self.packet_window_started = now
        self.packets.record_activity(window)
        return window["window_id"]

    def _send_packet(self, packet, *, authorization):
        if self.packet_bridge is not None:
            return self.packet_bridge(packet,authorization=authorization)
        if not self.packet_bridge_url or not self.packet_bridge_token_file:
            raise ValueError("configure the owned packet worker endpoint and its explicit token file")
        token = self.packet_bridge_token_file.read_text(encoding="utf-8").strip()
        if not token or len(token)>512:
            raise ValueError("invalid owned worker capability file")
        request = Request(self.packet_bridge_url,data=json.dumps({"packet":packet,"authorization":authorization},allow_nan=False).encode(),
                          headers={"Content-Type":"application/json","X-PIE-Worker-Token":token})
        with urlopen(request,timeout=150) as response:
            body = response.read(1_000_001)
        if len(body)>1_000_000:
            raise ValueError("packet worker response exceeds return envelope")
        return json.loads(body)

    def generate_packet(self, request):
        if (request.get("generation_authorized") is not True
                or not isinstance(request.get("request_id"),str) or not request["request_id"]):
            raise ValueError("current explicit generation_authorized and request_id required")
        if self.packet_bridge is None and (not self.packet_bridge_url or not self.packet_bridge_token_file):
            raise ValueError("packet worker bridge is not configured")
        if request.get("packet_id"):
            packet = self.packets.snapshot()["jobs"][request["packet_id"]]["packet"]
        else:
            with self.lock:
                task = copy.deepcopy(self.tasks[request["task_id"]])
            if len(task["sources"])>16:
                raise ValueError("semantic packets admit at most sixteen individually bound sources")
            sources = [{"source_id":"task-source::"+digest(path.encode())[:20],"path":path,"sha256":binding["sha256"]}
                       for path,binding in task["sources"].items()]
            receiving_task = {"task_id":task["id"],"role":task["activity"],"family":"thought_gremlin_source_understanding",
                "required_channels":["synthesis","source_evidence"],"allowed_operations":["observe_recovery"],
                "subject":task["subject"]}
            self.record_packet_activity()
            self.packets.bind_task(receiving_task,sources,channels={"requested_activity":task["activity"],"coverage":task["coverage"]})
            packet = self.packets.prepare_packet(task["id"],parent_candidate_id=request.get("parent_candidate_id"),
                                                 max_age_seconds=request.get("max_age_seconds",180))
        authorization = {"generation_authorized":True,"packet_id":packet["packet_id"],"request_id":request["request_id"]}
        if "expires_at" in request:
            authorization["expires_at"] = request["expires_at"]
        job = self.packets.dispatch(packet["packet_id"],self._send_packet,authorization=authorization)
        return {"packet_id":packet["packet_id"],"status":job["status"],"generation_invoked":"WORKER_RETURN_DETERMINES_THIS",
                "task":packet["task"],"parent_candidate_id":packet["parent_candidate_id"]}

    def _observe_packet_recovery(self, recovery):
        """An actual bounded receiver effect, without promoting semantic truth."""
        task_id = recovery["task"]["task_id"]
        with self.lock:
            before = self.field.t
        self.observe({"task_id":task_id,"scope":"semantic_packet_continuation",
            "label":"RECOVERED_CANDIDATE_NOT_VERIFIED","candidate_digest":recovery["candidate_digest"],
            "channel_statuses":{name:value["status"] for name,value in recovery["values"].items()}})
        with self.lock:
            return {"observed":True,"task_id":task_id,"retained_activity":self.tasks[task_id]["activity"],
                "field_t_before":before,"field_t_after":self.field.t,"recovered":recovery["values"],
                "semantic_claims_verified":False,"observation_count":len(self.observations)}

    def continue_packet(self, request):
        return self.packets.continue_candidate(request["candidate_id"],request["receiver"],feedback=request.get("feedback",()))

    def packet_status(self):
        return self.packets.snapshot()

    def bound_path(self, value):
        path = Path(value).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("source outside admitted root")
        return path

    def pressure(self, vector, origin):
        with self.lock:
            self.field.push(vector)
            self.event("pressure",{"vector":vector,"origin":str(origin)[:500]})
            self.checkpoint()

    def habitat_command(self, name):
        with self.lock:
            if name == "start":
                if self.habitat is not None: raise ValueError("habitat already exists; no silent reset")
                self.habitat = Habitat()
                self.recovery = ContextRecovery()
            else:
                if self.habitat is None: raise ValueError("start the habitat first")
                self.habitat.disturb(name)
            self.event("habitat_intervention",{"command":name,"field_t":self.field.t,
                                                "habitat_t":self.habitat.t})
            self.checkpoint()

    def habitat_tick(self, dt):
        h = self.habitat
        if h is None or h.paused: return
        left = dt
        while left > 1e-10:
            if h.remaining <= 1e-9:
                if self.recovery is not None:
                    # Only measured observations and scalar readout cross here.
                    # Device names, environment and intervention records do not.
                    choice=self.recovery.choose(h.vector(),h.cost(),self.field.salience())
                    if h.feedback_enabled:
                        self.feed([.06*math.tanh(c["score"]) for c in choice["candidates"]])
                    h.begin(self.field.salience(),self.field.t,choice)
                else:
                    if h.feedback_enabled: self.feed(h.sensation())
                    h.begin(self.field.salience(),self.field.t)
                self.event("habitat_action",{"action":h.active,"field_t":self.field.t,
                                              "scores":h.scores,"habitat_t":h.t,
                                              "recovery":self.recovery.last_choice if self.recovery else None})
            interval = min(left,h.remaining)
            h.advance(interval)
            left -= interval
            if h.remaining <= 1e-9:
                returned,feedback = h.finish(self.field.t)
                if self.recovery is not None:
                    if "recovery_decision" in returned:
                        observed=self.recovery.observe(returned["recovery_decision"],returned["after"],h.cost())
                        returned["recovery"]=observed
                        self.db.execute("INSERT INTO interaction_returns(at,payload) VALUES(?,?)",
                                        (time.time(),encoded({"return":returned,"recovery":observed})))
                        # Unexplained innovation prompts investigation; it is not
                        # a negative reinforcement assigned to the chosen port.
                        if h.feedback_enabled and observed["status"]=="UNEXPLAINED_INNOVATION":
                            self.feed([.02]*6)
                    else:
                        returned["recovery_boundary"]="legacy in-flight action retained; oracle prediction not admitted as learner evidence"
                elif h.feedback_enabled:
                    self.feed(feedback)
                self.event("habitat_return",returned)

    def feed(self, vector):
        """Consequence pressure can wait for reservoir capacity without losing the return."""
        try:
            self.field.push(vector)
        except ValueError:
            if len(self.feedback)>=256:
                raise RuntimeError("feedback capacity exhausted; consequence pressure needs recovery")
            self.feedback.append(vector)

    def observe(self, observation):
        """A diagnostic is evidence, not permission to replace the task."""
        with self.lock:
            task = self.tasks.get(observation.get("task_id"))
            if task is None:
                raise ValueError("unknown task")
            self.observations.append({**observation,"retained_activity":task["activity"]})
            self.observations = self.observations[-256:]
            self.feed([0,.05,0,0,.05,0])
            self.event("observation",self.observations[-1])
            self.checkpoint()

    def add_task(self, request):
        with self.lock:
            if request.get("activity") != "reference":
                raise ValueError("first executor admits reference activity only")
            ident = str(request["id"])
            if not ident or len(ident)>160:
                raise ValueError("invalid task identity")
            if ident in self.tasks:
                raise ValueError("task already exists; no silent overwrite")
            if len(self.tasks)>=128:
                raise ValueError("task store full")
            sources = request["sources"]
            if not 1 <= len(sources) <= 64:
                raise ValueError("task needs 1..64 explicitly bound sources")
            bound = {}
            for source in sources:
                path = self.bound_path(source["path"])
                sha = source["sha256"]
                if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
                    raise ValueError("invalid SHA256")
                bound[str(path)] = {"sha256":sha,"status":"pending"}
            self.tasks[ident] = {"id":ident,"activity":"reference","subject":str(request["subject"])[:1000],
                                 "coverage":"admitted source AST/assignments/dependencies",
                                 "sources":bound,"graph":[],"gaps":[],"status":"pending"}
            self.feed([.05,.05,.05,0,0,0])
            self.event("task_admitted",{"id":ident,"sources":len(bound)})
            self.checkpoint()
            return ident

    def candidates(self):
        scores = self.field.salience()
        choices = []
        for task in self.tasks.values():
            for name, source in task["sources"].items():
                if source["status"] == "pending":
                    # Fixed addressing only breaks symmetry between source modes.
                    # It does not infer semantic meaning from a filename/hash.
                    channel = int(digest(name.encode())[:8],16)%len(CHANNELS)
                    choices.append({"task":task["id"],"path":name,"channel":CHANNELS[channel],
                                    "score":scores[channel],"effect":"read_bound_source"})
        return sorted(choices,key=lambda x:(-x["score"],x["task"],x["path"]))

    def inspect_one(self):
        choices = self.candidates()
        if not choices:
            self.propose_next()
            return
        chosen = choices[0]
        self.last_selection = {"eligible":choices,"selected":chosen,"field_t":self.field.t}
        task = self.tasks[chosen["task"]]
        path = Path(chosen["path"])
        source = task["sources"][str(path)]
        try:
            self.bound_path(path)
            if path.stat().st_size > 2_000_000:
                raise ValueError("source exceeds 2MB read envelope")
            data = path.read_bytes()
            actual = digest(data)
            if actual != source["sha256"]:
                raise ValueError("source hash mismatch; explicit new binding required")
            text = data.decode("utf-8-sig")
            graph = {"path":str(path),"sha256":actual,"assignments":[],"definitions":[],
                     "imports":[],"explicit_file_references":[],"read_bytes":len(data)}
            if path.suffix == ".py":
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                        graph["definitions"].append({"name":node.name,"line":node.lineno})
                    elif isinstance(node,(ast.Assign,ast.AnnAssign)):
                        graph["assignments"].append({"line":node.lineno,"expression":ast.unparse(node)[:1200],
                            "reads":sorted({n.id for n in ast.walk(node.value) if isinstance(n,ast.Name)}) if node.value else []})
                    elif isinstance(node,(ast.Import,ast.ImportFrom)):
                        graph["imports"].append({"line":node.lineno,"expression":ast.unparse(node)})
                    elif isinstance(node,ast.Constant) and isinstance(node.value,str) and node.value.endswith((".py",".json",".md")):
                        graph["explicit_file_references"].append(node.value[:1000])
                for key in ("assignments","definitions","imports","explicit_file_references"):
                    if len(graph[key])>512:
                        graph[key]=graph[key][:512]
                        task["gaps"].append({"path":str(path),"kind":"graph_limit","section":key})
                for ref in graph["explicit_file_references"]:
                    candidate = str((path.parent/ref).resolve())
                    if candidate not in task["sources"]:
                        task["gaps"].append({"path":str(path),"kind":"unbound_reference","reference":ref})
            elif path.suffix == ".json":
                value = json.loads(text)
                graph["json_top_level"] = list(value)[:512] if isinstance(value,dict) else {"type":type(value).__name__}
            else:
                graph["headings"] = [s[:250] for s in text.splitlines() if s.startswith("#")][:100]
            task["graph"].append(graph)
            source["status"] = "inspected"
            self.feed([0,0,-.02,0,.03,.02 if task["gaps"] else 0])
            self.event("source_return",{"task":task["id"],"path":str(path),"sha256":actual,"status":"inspected"})
        except (OSError,UnicodeError,ValueError,SyntaxError) as exc:
            source["status"] = "blocked"
            task["gaps"].append({"path":str(path),"kind":"source_gap","reason":str(exc)})
            self.feed([0,0,0,.02,0,.03])
            self.event("source_return",{"task":task["id"],"path":str(path),"status":"blocked","reason":str(exc)})
        statuses = [s["status"] for s in task["sources"].values()]
        task["status"] = "pending" if "pending" in statuses else ("returned_with_gaps" if task["gaps"] else "returned")
        self.checkpoint()

    def obligations(self):
        """Located relation repairs are proposals; they cannot authorize their execution."""
        scores=self.field.salience()
        found={}
        for task in self.tasks.values():
            for gap in task["gaps"]:
                key=digest(encoded({"task":task["id"],"gap":gap}).encode())
                channel=int(key[:8],16)%len(CHANNELS)
                found[key]={"identity":key,"task":task["id"],"activity":task["activity"],
                            "gap":gap,"score":scores[channel],"channel":CHANNELS[channel],
                            "prescription":"bind referenced source and its current hash" if gap["kind"]=="unbound_reference" else "recover the specified source/coverage relation",
                            "effect":"proposal_only","authority":"UNEXECUTED_CONSTRUCTION_OBLIGATION"}
        return sorted(found.values(),key=lambda x:(-x["score"],x["identity"]))

    def propose_next(self):
        options=self.obligations()
        if not options:
            return
        selected=options[0]
        previous=self.last_selection or {}
        if previous.get("selected",{}).get("identity")==selected["identity"]:
            return
        self.last_selection={"eligible":[],"selected":selected,"field_t":self.field.t}
        self.event("construction_proposal",self.last_selection)
        self.checkpoint()

    def tick(self, dt, execute=False):
        with self.lock:
            if self.error:
                return
            if self.habitat and not self.habitat.paused:
                count = max(1,math.ceil(dt/.05))
                for _ in range(count):
                    self.field.advance(dt/count)
                    self.habitat_tick(dt/count)
            else:
                self.field.advance(dt)
            if self.feedback:
                try:
                    self.field.push(self.feedback[0])
                    self.feedback.pop(0)
                except ValueError:
                    pass
            self.history.append({"t":self.field.t,"activity":self.field.y[0].tolist(),
                                 "connectivity":self.field.y[3].tolist(),"salience":self.field.salience()})
            if execute:
                self.inspect_one()

    def snapshot(self):
        with self.lock:
            return {"identity":self.identity,"generation":self.generation,"error":self.error,
                    "channels":CHANNELS,"field":self.field.state(),"salience":self.field.salience(),
                    "tasks":self.tasks,"observations":self.observations,"last_selection":self.last_selection,
                    "history":list(self.history),"authority":"read-only bound source inspections",
                    "deferred_feedback":self.feedback,
                    "construction_obligations":self.obligations(),
                    "habitat":self.habitat.view() if self.habitat else None,
                    "recovery":self.recovery.view() if self.recovery else None,
                    "semantic_packets":{"identity":self.packets.state["identity"],"revision":self.packets.state["revision"],
                        "jobs":len(self.packets.state["jobs"]),"candidates":len(self.packets.state["candidates"])},
                    "meaning":"Ongoing numeric state plus explicit situation; no generated inner speech."}

    def start(self):
        if self.worker:
            raise RuntimeError("already started")
        def run():
            previous=time.monotonic()
            saved=worked=previous
            while not self.stop.wait(.05):
                now=time.monotonic()
                elapsed=now-previous
                previous=now
                try:
                    # Pause model time while PC sleeps; never fabricate unobserved activity.
                    dt=min(elapsed,.25)
                    self.tick(dt,execute=(now-worked>=.5))
                    if now-worked>=.5:
                        worked=now
                    if elapsed>.25:
                        with self.lock:
                            self.event("clock_gap",{"wall_seconds":elapsed,"integrated_seconds":dt})
                    if now-saved>=2:
                        self.checkpoint()
                        try:
                            self.record_packet_activity()
                        except Exception as exc:
                            with self.lock:
                                self.event("packet_activity_error",{"type":type(exc).__name__,"message":str(exc)})
                        saved=now
                except Exception as exc:
                    with self.lock:
                        self.error=type(exc).__name__+": "+str(exc)
                        self.event("resident_fault",{"error":self.error})
                        self.checkpoint()
        self.worker=threading.Thread(target=run,name="pie-thought-gremlin",daemon=True)
        self.worker.start()

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join(timeout=5)
            if self.worker.is_alive():
                raise RuntimeError("resident failed to stop")
        self.checkpoint()
        for worker in list(self.packets.threads.values()):
            worker.join(timeout=150)
        self.packets.close()
        self.db.close()

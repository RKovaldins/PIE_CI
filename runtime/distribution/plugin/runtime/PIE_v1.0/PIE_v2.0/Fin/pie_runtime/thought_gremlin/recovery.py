"""Interaction-only recovery on opaque numeric ports.

PIE_development bindings: active null probes; input/state-return separation;
joint relabeling; update-sufficient predecessor history; retained innovations.
Finite affine transition hypotheses and a quadratic scalar-readout hypothesis
are new engineering realizations. They are conditional models, not privileged
world equations. No actuator names, disturbance labels or simulator imports.
"""
import copy
from fractions import Fraction
import math
import numpy as np


class InteractionRecovery:
    VERSION = 1

    def __init__(self, ports=6, dimensions=4):
        if not 2 <= ports <= 16 or not 1 <= dimensions <= 8:
            raise ValueError("bounded ports and observation basis required")
        self.ports, self.dimensions = ports, dimensions
        self.samples, self.readouts, self.residue = [], [], []
        self.last_delta = [0.]*dimensions
        self.decisions = self.updates = 0
        self.learning = True
        self.last_choice = self.last_return = None
        self.probe_queue, self.probe_trace, self.contrasts = [], [], []
        self.revisions = []

    def vector(self, value):
        x=np.asarray(value,dtype=float)
        if x.shape!=(self.dimensions,) or not np.isfinite(x).all():
            raise ValueError("finite observation on declared axes required")
        return x

    def units(self):
        if not self.readouts: return np.ones(self.dimensions)
        x=np.array([r["x"] for r in self.readouts])
        return np.maximum(1.,np.percentile(np.abs(x),75,axis=0))

    def features(self, x, lag, units):
        return np.r_[1.,self.vector(x)/units,self.vector(lag)/units]

    @staticmethod
    def fit(X,Y):
        """Robust finite regression; singular directions remain explicit."""
        X,Y=np.asarray(X),np.asarray(Y)
        w=np.ones(len(X));ridge=np.eye(X.shape[1])*1e-4;ridge[0,0]=1e-7
        for _ in range(4):
            gram=X.T@(w[:,None]*X)+ridge
            coef=np.linalg.solve(gram,X.T@(w[:,None]*Y))
            errors=Y-X@coef
            sigma=np.maximum(.003,1.4826*np.median(np.abs(errors-np.median(errors,axis=0)),axis=0))
            distance=np.sqrt(np.mean((errors/sigma)**2,axis=1))
            w=np.minimum(1.,2.5/np.maximum(distance,1e-12))
        _,sv,vt=np.linalg.svd(X,full_matrices=True)
        rank=int(np.sum(sv>max(1e-8,sv[0]*1e-5)))
        null=vt[rank:]
        return coef,sigma,np.linalg.pinv(gram),rank,null

    def predict(self, port, x, lag=None):
        if type(port) is not int or not 0<=port<self.ports: raise ValueError("unknown port")
        x=self.vector(x);lag=self.last_delta if lag is None else lag
        rows=[r for r in self.samples if r["port"]==port]
        if len(rows)<3:
            return {"port":port,"status":"UNREAD","count":len(rows),"next":None,
                    "delta":None,"uncertainty":None,"rank":0,"nullity":1+2*self.dimensions}
        units=self.units();f=self.features(x,lag,units)
        # A local chart is selected by measured state/history, never device names.
        X=np.array([self.features(r["before"],r["lag"],units) for r in rows])
        distances=np.sum((X[:,1:]-f[1:])**2,axis=1)
        selected=np.argsort(distances,kind="stable")[:96]
        X=X[selected];rows=[rows[i] for i in selected]
        Y=np.array([(np.array(r["after"])-r["before"])/units for r in rows])
        coef,sigma,inverse,rank,null=self.fit(X,Y)
        delta=f@coef
        unsupported=float(np.linalg.norm(null@f)) if len(null) else 0.
        spread=np.sqrt(max(1.,1+float(f@inverse@f)))
        # Unobserved directions widen the prediction; they are not measured zero.
        uncertainty=(sigma*min(30.,spread)+.01*unsupported)*units
        return {"port":port,"status":"SUPPORTED" if len(rows)>=8 and unsupported<.2 else "PROVISIONAL",
                "count":len(rows),"next":(x+delta*units).tolist(),"delta":(delta*units).tolist(),
                "uncertainty":uncertainty.tolist(),"rank":rank,"nullity":X.shape[1]-rank,
                "unread_query_component":unsupported}

    def readout_prediction(self,x):
        """Learn the supplied scalar readout from observed states, not its formula."""
        if len(self.readouts)<12: return None
        units=self.units();z=self.vector(x)/units
        def basis(v): return np.r_[1.,v,v*v,[v[i]*v[j] for i in range(len(v)) for j in range(i)]]
        states=np.array([np.array(r["x"])/units for r in self.readouts])
        nearest=np.argsort(np.sum((states-z)**2,axis=1),kind="stable")[:96]
        X=np.array([basis(states[i]) for i in nearest])
        Y=np.array([[self.readouts[i]["cost"]] for i in nearest])
        coef,sigma,inverse,rank,null=self.fit(X,Y)
        f=basis(z);value=float((f@coef)[0])
        return {"value":value,"uncertainty":float(sigma[0]*math.sqrt(max(1.,1+f@inverse@f))),"rank":rank}

    def choose(self,x,cost,salience):
        x=self.vector(x).tolist()
        if not math.isfinite(cost) or len(salience)!=self.ports or not all(math.isfinite(v) for v in salience):
            raise ValueError("finite readout and field scores required")
        if self.learning:
            self.readouts.append({"x":x,"cost":float(cost)})
            self.readouts=self.readouts[-1200:]
        self.decisions+=1
        models=[self.predict(i,x) for i in range(self.ports)]
        scale=max(.1,float(np.median([abs(r["cost"]) for r in self.readouts])) if self.readouts else .1)
        candidates=[]
        for i,p in enumerate(models):
            read=self.readout_prediction(p["next"]) if p["next"] is not None else None
            gain=(cost-read["value"])/scale if read else None
            uncertainty=float(np.linalg.norm(np.array(p["uncertainty"])/self.units())) if p["uncertainty"] else None
            score=(max(-4.,min(4.,gain)) if gain is not None else 0.)+.06*math.tanh(salience[i])+.08/math.sqrt(1+p["count"])
            candidates.append({"port":i,"model":p,"predicted_cost":read["value"] if read else None,
                               "gain":gain,"uncertainty":uncertainty,"score":score})
        counts=[p["count"] for p in models]
        reason="learned_response"
        if self.probe_queue:
            port,reason=self.probe_queue.pop(0)
        elif min(counts)<8:
            # Generic intervention coverage, independent of caretaker semantics.
            port=min(range(self.ports),key=lambda i:(counts[i],-math.tanh(salience[i]),i))
            reason="recover_unread_port"
        elif self.decisions%10==0 or (self.residue and self.decisions%4==0):
            target=self.residue[-1]["port"] if self.residue else min(range(self.ports),key=lambda i:counts[i])
            alternatives=[i for i in range(self.ports) if i!=target]
            reference=max(alternatives,key=lambda i:candidates[i]["score"])
            port,reason=reference,"probe_reference_before"
            self.probe_queue=[(target,"probe_target"),(reference,"probe_reference_after")]
            self.probe_trace=[]
        else:
            port=max(range(self.ports),key=lambda i:(candidates[i]["score"],-i))
        chosen=candidates[port]
        # Effects are compared at a common measured context; reference is a gauge,
        # not a claim that opaque port zero does nothing.
        ref=next((c for c in candidates if c["port"]!=port and c["model"]["next"] is not None),None)
        contrast=None
        if ref is not None and chosen["model"]["next"] is not None:
            contrast={"reference_port":ref["port"],"delta":(np.array(chosen["model"]["delta"])-ref["model"]["delta"]).tolist(),
                      "scope":"conditional learned contrast; absolute background is not identified"}
        choice={"port":port,"reason":reason,"before":x,"cost_before":float(cost),
                "lag":list(self.last_delta),"prediction":chosen["model"],"contrast":contrast,
                "predicted_cost":chosen["predicted_cost"],"candidates":candidates,
                "field_scores":list(salience),"decision":self.decisions}
        self.last_choice=copy.deepcopy(choice)
        return choice

    def observe(self,choice,after,cost_after):
        after=self.vector(after).tolist()
        if not math.isfinite(cost_after): raise ValueError("finite measured readout required")
        before=choice["before"];p=choice["prediction"]
        innovation=(np.array(after)-p["next"]).tolist() if p["next"] is not None else None
        surprise=None
        if innovation is not None:
            noise=np.maximum(np.array(p["uncertainty"]),.01*self.units())
            surprise=float(np.max(np.abs(innovation)/noise))
        unexplained=surprise is not None and p["count"]>=8 and surprise>6
        sample={"port":choice["port"],"before":before,"after":after,"lag":choice["lag"],
                "cost_before":choice["cost_before"],"cost_after":float(cost_after),
                "prediction_before_update":copy.deepcopy(p),"innovation":innovation,"decision":choice["decision"]}
        write="FROZEN" if not self.learning else "ADMITTED_OBSERVATION"
        if self.learning:
            self.readouts.append({"x":after,"cost":float(cost_after)});self.readouts=self.readouts[-1200:]
            if unexplained:
                write="WITHHELD_UNEXPLAINED"
                self.residue.append(copy.deepcopy(sample));self.residue=self.residue[-128:]
                # A repeated changed relation can revise the model. One surprise
                # never silently becomes an actuator effect, nor gets deleted.
                recent=[r for r in self.residue if r["port"]==sample["port"] and
                        np.linalg.norm((np.array(r["before"])-before)/self.units())<.5][-3:]
                if len(recent)==3:
                    a=np.array([r["innovation"] for r in recent])/self.units()
                    spread=float(np.max(np.linalg.norm(a-a.mean(axis=0),axis=1)))
                    magnitude=float(np.linalg.norm(a.mean(axis=0)))
                    if magnitude>.03 and spread<max(.03,magnitude*.35):
                        # Reopen this port's relation, retaining the previous
                        # hypothesis/evidence rather than mixing incompatible laws.
                        prior=[r for r in self.samples if r["port"]==sample["port"]]
                        self.revisions.append({"port":sample["port"],"at_decision":sample["decision"],
                            "prior_samples":copy.deepcopy(prior),"trigger_decisions":[r["decision"] for r in recent],
                            "scope":"repeated local innovation; revised port model remains provisional outside support"})
                        self.revisions=self.revisions[-32:]
                        self.samples=[r for r in self.samples if r["port"]!=sample["port"]]
                        self.samples.extend(copy.deepcopy(recent));self.updates+=3
                        self.residue=[r for r in self.residue if r["decision"] not in {v["decision"] for v in recent}]
                        write="ADMITTED_REPEATED_CHANGED_RELATION"
            else:
                self.samples.append(copy.deepcopy(sample));self.updates+=1
            self.samples=self.samples[-1200:]
        self.last_delta=(np.array(after)-before).tolist()
        if choice["reason"].startswith("probe_"):
            self.probe_trace.append(copy.deepcopy(sample))
            if choice["reason"]=="probe_reference_after" and len(self.probe_trace)==3:
                a,b,c=self.probe_trace
                if a["port"]==c["port"] and a["port"]!=b["port"]:
                    da=np.array(a["after"])-a["before"];db=np.array(b["after"])-b["before"];dc=np.array(c["after"])-c["before"]
                    self.contrasts.append({"ports":[a["port"],b["port"],c["port"]],
                        "decisions":[a["decision"],b["decision"],c["decision"]],
                        "contrast":(db-(da+dc)/2).tolist(),"reference_change":(dc-da).tolist(),
                        "scope":"actual A-B-A intervention; reference drift and context changes remain carried"})
                    self.contrasts=self.contrasts[-100:]
                self.probe_trace=[]
        # Raw total outcome is retained, not misrepresented as action credit.
        actual_outcome=choice["cost_before"]-cost_after
        credit=None
        if not unexplained and choice["predicted_cost"] is not None:
            credit=choice["cost_before"]-choice["predicted_cost"]
        returned={"port":choice["port"],"decision":choice["decision"],"innovation":innovation,
                  "prediction_before_update":copy.deepcopy(p),
                  "surprise":surprise,"status":"UNEXPLAINED_INNOVATION" if unexplained else "PREDICTED_RETURN" if innovation is not None else "UNREAD_RETURN",
                  "model_write":write,"actual_outcome":actual_outcome,"conditional_expected_gain":credit,
                  "credit_scope":"conditional learned prediction; not isolated absolute causal credit",
                  "obligation":"repeat an intervention/comparison; do not assign the unexplained change to this port" if unexplained else None}
        self.last_return=copy.deepcopy(returned)
        return returned

    def null_witness(self):
        """Existing PIE exact kernel machinery, on an actually retained return."""
        if self.last_return is None or self.last_return["innovation"] is None or self.dimensions>4:
            return {"status":"UNREAD","reason":"No bound predicted/observed return on a <=4-axis face"}
        from ..readout_transport import transport_case, sp
        if sp is None:
            return {"status":"UNREAD","reason":"BIND_EXACT_ALGEBRA_RUNTIME: sympy is unavailable"}
        sample=self.last_return
        pred=sample["prediction_before_update"]["delta"];res=sample["innovation"];n=self.dimensions
        axes=[f"prediction_{i}" for i in range(n)]+[f"innovation_{i}" for i in range(n)]
        output=[f"net_{i}" for i in range(n)]+[f"retained_{i}" for i in range(n)]
        mat=[[int(j==i or j==i+n) for j in range(2*n)] for i in range(n)]
        mat += [[int(j==i+n) for j in range(2*n)] for i in range(n)]
        rational=lambda v:str(Fraction(str(float(v))).limit_denominator(1000000))
        pp=[rational(v) for v in pred];rr=[rational(v) for v in res]
        net=[str(Fraction(a)+Fraction(b)) for a,b in zip(pp,rr)]
        case={"scope":{"domain":"retained_interaction_prediction_and_innovation","basis":axes,"units":"declared sensor increments"},
              "input_axes":axes,"stages":[{"id":"net_and_retained_innovation","input_axes":axes,"output_axes":output,"matrix":mat}],
              "visible_rows":list(range(n)),"residue_rows":list(range(n,2*n)),
              "states":[{"id":"prequential_prediction_plus_innovation","values":pp+rr},
                        {"id":"same_net_alternate_decomposition","values":net+[0]*n}]}
        result=transport_case(case)
        result["decision"]=sample["decision"]
        result["attribution_boundary"]="Preserves decomposition and exact kernel; does not identify the source of an unexplained innovation."
        result["quantization_residue"]=[float(v)-float(Fraction(q)) for v,q in zip(pred+res,pp+rr)]
        return result

    def state(self):
        result=copy.deepcopy(self.__dict__)
        result["probe_queue"]=[list(v) for v in result["probe_queue"]]
        return result

    @classmethod
    def restore(cls,state):
        obj=cls(state["ports"],state["dimensions"])
        if set(obj.__dict__)!=set(state): raise ValueError("recovery checkpoint schema mismatch")
        obj.__dict__.update(copy.deepcopy(state))
        return obj

    def view(self):
        return {"version":self.VERSION,"ports":self.ports,"dimensions":self.dimensions,
                "decisions":self.decisions,"admitted_updates":self.updates,"learning":self.learning,
                "samples":len(self.samples),"readout_samples":len(self.readouts),"unexplained":len(self.residue),
                "support":[sum(r["port"]==i for r in self.samples) for i in range(self.ports)],
                "revisions":[{k:v for k,v in r.items() if k!="prior_samples"} for r in self.revisions[-8:]],
                "last_choice":self.last_choice,"last_return":self.last_return,
                "recent_contrasts":self.contrasts[-8:],"recent_residue":self.residue[-8:],
                "meaning":"Conditional relations recovered from measured interventions; unknown remains unread."}

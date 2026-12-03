"""Measured value/jet/interaction quotients and consequential probe selection.

No habitat import, actuator names, environment state, language model or answer table.
The finite dictionaries and numerical thresholds are engineering hypotheses, not laws.
"""
import copy
import math
from collections import deque
import numpy as np
from .context import ContextRecovery

class ConstructiveRecovery:
    VERSION=3
    FAMILIES=("value","jet","interaction")
    MAX_REVISIT=ContextRecovery.MAX_REVISIT
    HORIZON=ContextRecovery.HORIZON
    BEAM=ContextRecovery.BEAM

    def __init__(self,ports=6,dimensions=4,parent=None):
        self.schema_version=3;self.ports=ports;self.dimensions=dimensions
        self.parent=copy.deepcopy(parent)
        self.samples=[];self.readouts=[];self.frames=[];self.interventions=[]
        self.rejected=[];self.revisions=[];self.errors={str(i):{f:[] for f in self.FAMILIES} for i in range(ports)}
        self.selected=["value"]*ports;self.visits=[0]*ports
        self.decisions=0;self.updates=0;self.learning=True
        self.last_choice=None;self.last_return=None;self.interrupted=False
        self._cache={};self._units_cache=None

    @classmethod
    def from_legacy(cls,state):
        return cls(state["ports"],state["dimensions"],state)

    def frame(self,t,x):
        x=np.asarray(x,dtype=float)
        if x.shape!=(self.dimensions,) or not np.isfinite(x).all():raise ValueError("finite measured vector required")
        if self.frames and t-self.frames[-1]["t"]<1e-6:return
        self.frames.append({"t":float(t),"x":x.tolist()});self.frames=self.frames[-4:]

    def jets(self):
        v=np.zeros(self.dimensions);a=v.copy()
        if len(self.frames)>=2:
            p,q=self.frames[-2:];dt=q["t"]-p["t"];v=(np.array(q["x"])-p["x"])/dt
        if len(self.frames)>=3:
            p,q,r=self.frames[-3:];d0=q["t"]-p["t"];d1=r["t"]-q["t"]
            prior=(np.array(q["x"])-p["x"])/d0
            a=2*(v-prior)/(d0+d1)
        return {"velocity":v.tolist(),"curvature":a.tolist(),"frame_count":len(self.frames)}

    def external(self,t,before,after):
        self.interventions.append({"t":float(t),"before":list(before),"after":list(after)})
        self.interventions=self.interventions[-128:]
        self.interrupted=True
        # A directly imposed jump is retained, not misread as a smooth derivative.
        self.frames=[];self.frame(t,after)

    def units(self):
        if self._units_cache is not None:return self._units_cache
        rows=[s["before"] for s in self.samples[-256:]]
        if not rows and self.parent:rows=[s["before"] for s in self.parent.get("samples",[])[-256:]]
        self._units_cache=np.maximum(1.,np.median(np.abs(rows),axis=0)) if rows else np.ones(self.dimensions)
        return self._units_cache

    def basis(self,family,x,jets,units):
        x=np.asarray(x)/units
        row=[1.,*x]
        if family!="value":row.extend(np.asarray(jets["velocity"])/units);row.extend(np.asarray(jets["curvature"])/units)
        if family=="interaction":row.extend(x[i]*x[j] for i in range(self.dimensions) for j in range(i+1))
        return np.asarray(row)

    def rows(self,port,family):
        rows=[s for s in self.samples if s["port"]==port and not s.get("interrupted")]
        if family=="value" and self.parent:
            rows=self.parent.get("samples",[])[-768:]+rows
            rows=[s for s in rows if s["port"]==port]
        return rows[-384:]

    def model(self,port,family,x,jets):
        units=self.units();rows=self.rows(port,family);q=self.basis(family,x,jets,units)
        if len(rows)<3:return None
        key=(port,family,len(self.samples))
        if key not in self._cache:
            B=np.array([self.basis(family,s["before"],s.get("jets",{}),units) for s in rows])
            Y=np.array([(np.array(s["after"])-s["before"])/units for s in rows])
            U,S,V=np.linalg.svd(B,full_matrices=B.shape[0]<B.shape[1])
            tol=max(B.shape)*max(float(S[0]),1.)*1e-9
            rank=int((S>tol).sum())
            coef=np.linalg.lstsq(B,Y,rcond=tol/max(float(S[0]),1.))[0]
            residual=np.sqrt(np.mean((B@coef-Y)**2,axis=0))
            states=np.array([s["before"] for s in rows])/units
            self._cache[key]=(coef,V[rank:],rank,residual,len(rows),states.min(axis=0),states.max(axis=0))
        coef,null,rank,residual,count,low,high=self._cache[key]
        unread=float(np.linalg.norm(null@q)/max(1.,np.linalg.norm(q))) if len(null) else 0.
        delta=(q@coef)*units
        state=np.asarray(x)/units
        distance=float(np.linalg.norm(np.maximum(low-state,0)+np.maximum(state-high,0)))
        uncertainty=(residual+.01+unread+distance)*units
        next_jets=None
        joint=[s for s in rows if s.get("after_jets")]
        if len(joint)>=3:
            joint_key=(port,family,"joint",len(self.samples))
            if joint_key not in self._cache:
                B=np.array([self.basis(family,s["before"],s["jets"],units) for s in joint])
                Y=np.array([np.r_[np.array(s["after_jets"]["velocity"])/units,np.array(s["after_jets"]["curvature"])/units] for s in joint])
                _,singular,right=np.linalg.svd(B,full_matrices=B.shape[0]<B.shape[1])
                rank_joint=int((singular>max(B.shape)*max(float(singular[0]),1.)*1e-9).sum())
                self._cache[joint_key]=(np.linalg.lstsq(B,Y,rcond=1e-9)[0],right[rank_joint:])
            coefficient,unread_joint=self._cache[joint_key]
            if not len(unread_joint) or np.linalg.norm(unread_joint@q)/max(1.,np.linalg.norm(q))<1e-5:
                j=q@coefficient
                next_jets={"velocity":(j[:self.dimensions]*units).tolist(),"curvature":(j[self.dimensions:]*units).tolist(),"frame_count":3}
        return {"family":family,"next":(np.asarray(x)+delta).tolist(),"delta":delta.tolist(),
                "uncertainty":uncertainty.tolist(),"rank":rank,"nullity":len(q)-rank,
                "unread_query_component":unread,"count":count,
                "status":"OUTSIDE_OBSERVED_SUPPORT" if distance>.2 else "SUPPORTED" if unread<1e-5 and count>=8 else "PROVISIONAL",
                "context_distance":distance,
                "coefficient_identified":rank==len(q),
                "next_jets":next_jets,
                "meaning":"Query support can be adequate while model coefficients remain unidentified."}

    def predict(self,port,x,jets=None):
        jets=jets or self.jets()
        family=self.selected[port]
        prediction=self.model(port,family,x,jets)
        if prediction is None:
            return {"family":family,"next":None,"delta":None,"uncertainty":None,
                    "rank":0,"nullity":len(self.basis(family,x,jets,self.units())),"count":0,"status":"UNREAD"}
        return prediction

    def value(self,x):
        rows=(self.parent or {}).get("readouts",[])[-384:]+self.readouts[-384:]
        if len(rows)<6:return None
        units=self.units()
        def feature(v):
            v=np.asarray(v)/units
            return np.array([1.,*v,*[v[i]*v[j] for i in range(self.dimensions) for j in range(i+1)]])
        key=("scalar_readout",self.decisions,len(self.samples))
        if key not in self._cache:
            B=np.array([feature(r["x"]) for r in rows]);Y=np.array([r["cost"] for r in rows])
            self._cache[key]=np.linalg.lstsq(B,Y,rcond=1e-9)[0]
        return float(feature(x)@self._cache[key])

    def choose(self,x,cost,salience):
        if len(x)!=self.dimensions or len(salience)!=self.ports:raise ValueError("incompatible measured ports")
        self.decisions+=1;self.interrupted=False
        self.readouts.append({"x":list(x),"cost":float(cost)});self.readouts=self.readouts[-1200:]
        jets=self.jets();units=self.units();candidates=[]
        counts=[sum(s["port"]==i and not s.get("interrupted") for s in self.samples) for i in range(self.ports)]
        for i in range(self.ports):
            p=self.predict(i,x,jets)
            value=self.value(p["next"]) if p["next"] is not None else None
            plan=self.plan(i,p,cost)
            value=plan["cost"] if plan["cost"] is not None else value
            gain=cost-value if value is not None else None
            scale=max(.1,abs(cost))
            uncertainty=float(np.linalg.norm(np.array(p["uncertainty"])/units)) if p["uncertainty"] is not None else 1.
            information=math.sqrt(math.log(self.decisions+2)/(counts[i]+1))
            score=(max(-4.,min(4.,gain/scale)) if gain is not None else 0.)+.12*information+.04*min(3.,uncertainty)+.02*math.tanh(salience[i])
            candidates.append({"port":i,"model":p,"score":score,"gain":gain,"predicted_cost":value,
                               "information_pressure":information,"novelty":uncertainty,"count":counts[i],"plan":plan})
        overdue=[i for i in range(self.ports) if self.decisions-self.visits[i]>=self.MAX_REVISIT]
        if overdue:
            port=max(overdue,key=lambda i:(self.decisions-self.visits[i],-i));reason="revisit_unchecked_relation"
        elif min(counts)<3:
            port=min(range(self.ports),key=lambda i:(counts[i],self.visits[i],i));reason="measure_unread_relation"
        else:
            port=max(range(self.ports),key=lambda i:(candidates[i]["score"],-i));reason="constructed_response_and_information"
        self.visits[port]=self.decisions
        selected=candidates[port]
        choice={"port":port,"reason":reason,"before":list(x),"cost_before":float(cost),"jets":jets,
                "prediction":selected["model"],"predicted_cost":selected["predicted_cost"],
                "decision":self.decisions,"candidates":candidates,"model_version":3,
                "family_predictions":{f:self.model(port,f,x,jets) for f in self.FAMILIES},
                "probe_scope":"Measured conditional response; no command semantics or simulator predictor"}
        self.last_choice=copy.deepcopy(choice)
        return choice

    def plan(self,port,p,cost):
        best={"sequence":[port],"cost":self.value(p["next"]) if p["next"] is not None else None,"merit":-float("inf")}
        if p["next"] is None:return {**best,"merit":None}
        beam=[([port],p)]
        for depth in range(self.HORIZON):
            expanded=[]
            for sequence,prediction in beam:
                value=self.value(prediction["next"])
                if value is not None:
                    u=float(np.linalg.norm(np.asarray(prediction["uncertainty"])/self.units()))
                    merit=(.92**depth)*(cost-value)/max(.1,abs(cost))-.1*u
                    if merit>best["merit"]:best={"sequence":sequence,"cost":value,"merit":merit}
                if depth+1>=self.HORIZON or prediction.get("next_jets") is None:continue
                for nxt in range(self.ports):
                    candidate=self.predict(nxt,prediction["next"],prediction["next_jets"])
                    if candidate["next"] is None or candidate.get("unread_query_component",1)>1e-4 or candidate.get("context_distance",1)>.2:continue
                    val=self.value(candidate["next"])
                    if val is not None:expanded.append((val,[*sequence,nxt],candidate))
            beam=[(sequence,prediction) for _,sequence,prediction in sorted(expanded,key=lambda r:(r[0],r[1]))[:self.BEAM]]
            if not beam:break
        if not math.isfinite(best["merit"]):best["merit"]=None
        return best

    def observe(self,choice,after,cost_after):
        if choice.get("model_version")!=3:
            returned={"status":"LEGACY_RETURN_RETAINED","model_write":"NOT_NEW_LEARNER_EVIDENCE","actual_outcome":choice["cost_before"]-cost_after,"conditional_expected_gain":None}
            self.last_return=returned;return returned
        port=choice["port"];units=self.units();prediction=choice["prediction"]
        innovation=(np.array(after)-prediction["next"]).tolist() if prediction["next"] is not None else None
        sample={"port":port,"before":choice["before"],"after":list(after),"jets":choice["jets"],
                "after_jets":self.jets(),
                "decision":choice["decision"],"interrupted":self.interrupted}
        revised=None
        if self.learning:
            if self.interrupted:self.rejected.append(copy.deepcopy(sample));self.rejected=self.rejected[-256:]
            else:
                for family,p in choice["family_predictions"].items():
                    if p is not None:
                        error=float(np.mean(((np.asarray(after)-p["next"])/units)**2))
                        self.errors[str(port)][family].append(error)
                        self.errors[str(port)][family]=self.errors[str(port)][family][-32:]
                # Consequences are scored before the new observation enters training.
                scores={}
                for family,errors in self.errors[str(port)].items():
                    if len(errors)>=6:
                        width=len(self.basis(family,choice["before"],choice["jets"],units))
                        scores[family]=float(np.mean(errors))+.0001*width
                if scores:
                    selected=min(scores,key=lambda f:(scores[f],self.FAMILIES.index(f)))
                    if selected!=self.selected[port]:
                        revised={"decision":choice["decision"],"port":port,"from":self.selected[port],"to":selected,
                                 "prequential_scores":scores,"reason":"Measured out-of-sample consequences require different retained distinctions"}
                        self.revisions.append(revised);self.revisions=self.revisions[-128:]
                        self.selected[port]=selected
                self.samples.append(sample);self.samples=self.samples[-2400:];self.updates+=1;self._cache={};self._units_cache=None
            self.readouts.append({"x":list(after),"cost":float(cost_after)});self.readouts=self.readouts[-1200:]
        returned={"port":port,"decision":choice["decision"],"innovation":innovation,
                  "status":"INTERRUPTED_COMPARISON" if self.interrupted else "MEASURED_RETURN",
                  "model_write":"RETAINED_WITHOUT_ACTION_FIT" if self.interrupted else "ADMITTED_MEASUREMENT",
                  "actual_outcome":choice["cost_before"]-cost_after,
                  "conditional_expected_gain":None if self.interrupted or choice["predicted_cost"] is None else choice["cost_before"]-choice["predicted_cost"],
                  "selected_distinction":self.selected[port],"revision":revised,
                  "credit_scope":"Conditional empirical association; not isolated causal credit"}
        self.last_return=copy.deepcopy(returned)
        return returned

    def state(self):
        return copy.deepcopy({k:v for k,v in self.__dict__.items() if not k.startswith("_")})

    @classmethod
    def restore(cls,state):
        if state.get("schema_version")!=3:raise ValueError("Constructive recovery schema mismatch")
        obj=cls(state["ports"],state["dimensions"])
        obj.__dict__.update(copy.deepcopy(state));obj._cache={};obj._units_cache=None
        return obj

    def view(self):
        return {"version":3,"samples":len(self.samples),"parent_samples":len((self.parent or {}).get("samples",[])),
                "unexplained":len(self.rejected),"recent_contrasts":[],"recent_residue":self.rejected[-4:],
                "revisions":self.revisions[-8:],"last_choice":self.last_choice,"last_return":self.last_return,
                "distinctions":list(self.selected),"measured_jets":self.jets(),
                "predictive_errors":{p:{f:float(np.mean(e)) if e else None for f,e in families.items()} for p,families in self.errors.items()},
                "llm_calls":0,"meaning":"Evidence selects value, temporal-jet or interaction distinctions; source mechanics can remain unidentified."}

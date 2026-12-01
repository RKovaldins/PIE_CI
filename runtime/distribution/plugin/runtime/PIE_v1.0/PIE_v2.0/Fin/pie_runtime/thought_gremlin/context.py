"""Measured-context models, active comparisons, and learned sequence hypotheses.

No world import, device vocabulary, environment state or copied-world predictor.
Context partitions, range guards and beam budgets are engineering choices.
The original exact PIE transport witness is inherited, not reimplemented.
"""
import copy
import math
import numpy as np
from .recovery import InteractionRecovery


class _ContextModel:
    """A bounded numerical partition with robust local response models.

    Partitions belong to this evaluation epoch. All observations remain in the
    retained carrier; a leaf is neither a permanent identity nor a world law.
    Cached matrices are recomputable, not learning state.
    """
    def __init__(self, X, Y, polynomial=False):
        self.X=np.asarray(X);self.Y=np.asarray(Y);self.polynomial=polynomial
        self.nodes=0
        self.polynomial_closed=False
        if polynomial:
            center=self.X.mean(axis=0)
            B=np.array([self.basis(v-center) for v in self.X])
            coef,_,_,_,_=InteractionRecovery.fit(B,self.Y)
            relative=float(np.sqrt(np.mean((B@coef-self.Y)**2)))/max(.1,float(np.ptp(self.Y)))
            self.polynomial_closed=relative<.005
        self.root=self._build(np.arange(len(X)),0)

    def basis(self, x):
        if not self.polynomial:return np.r_[1.,x]
        return np.r_[1.,x,x*x,[x[i]*x[j] for i in range(len(x)) for j in range(i)]]

    def _build(self, indices, depth):
        X,Y=self.X[indices],self.Y[indices]
        minimum=12 if self.polynomial else 4
        best=None
        if len(indices)>=2*minimum and depth<4 and not self.polynomial_closed:
            scale=np.maximum(.02,np.std(Y,axis=0))
            Z=Y/scale
            loss=float(np.sum((Z-Z.mean(axis=0))**2))
            for axis in range(X.shape[1]):
                if np.ptp(X[:,axis])<1e-8:continue
                for cut in np.unique(np.quantile(X[:,axis],[.2,.4,.6,.8])):
                    mask=X[:,axis]<=cut
                    if min(int(mask.sum()),int((~mask).sum()))<minimum:continue
                    left,right=Z[mask],Z[~mask]
                    residual=float(np.sum((left-left.mean(axis=0))**2)+np.sum((right-right.mean(axis=0))**2))
                    if best is None or residual<best[0]-1e-10:
                        best=(residual,axis,float(cut),mask)
            if best is not None and best[0]<loss*.72:
                _,axis,cut,mask=best
                return {"axis":axis,"cut":cut,"left":self._build(indices[mask],depth+1),
                        "right":self._build(indices[~mask],depth+1)}
        # The normalized query is centered before fitting; the whole observation
        # carrier survives even when this local fit has unread directions.
        center=X.mean(axis=0)
        B=np.array([self.basis(v-center) for v in X])
        coef,sigma,inverse,rank,null=InteractionRecovery.fit(B,Y)
        self.nodes+=1
        return {"id":self.nodes,"indices":indices,"center":center,"low":X.min(axis=0),
                "high":X.max(axis=0),"coef":coef,"sigma":sigma,"inverse":inverse,
                "rank":rank,"null":null,"columns":B.shape[1]}

    def query(self,x):
        node=self.root
        while "axis" in node:
            node=node["left"] if x[node["axis"]]<=node["cut"] else node["right"]
        f=self.basis(x-node["center"])
        value=f@node["coef"]
        unread=float(np.linalg.norm(node["null"]@f)) if len(node["null"]) else 0.
        outside=np.maximum(node["low"]-x,0)+np.maximum(x-node["high"],0)
        distance=float(np.linalg.norm(outside))
        spread=math.sqrt(max(1.,1+float(f@node["inverse"]@f)))
        uncertainty=node["sigma"]*min(20.,spread)+.025*(unread+distance)
        return value,uncertainty,{"context":node["id"],"count":len(node["indices"]),
            "rank":node["rank"],"nullity":node["columns"]-node["rank"],
            "unread_query_component":unread,"context_distance":distance,
            "lower_context":node["low"].tolist(),"upper_context":node["high"].tolist()}


class ContextRecovery(InteractionRecovery):
    VERSION=2
    MAX_REVISIT=24
    HORIZON=3
    BEAM=4

    def __init__(self, ports=6, dimensions=4):
        super().__init__(ports,dimensions)
        self.schema_version=2
        self.visits=[0]*ports
        self.predictive_obligations=[]
        self.context_returns=[]
        self.last_plan=None
        self.import_record=None
        self._clear_cache()

    def _clear_cache(self):
        self._models={};self._readout_model=None;self._units_cache=None;self._bounds=None

    def units(self):
        if self._units_cache is None:self._units_cache=super().units()
        return self._units_cache

    def _ranges(self):
        if self._bounds is None:
            values=[r["x"] for r in self.readouts]
            if not values:
                values=[r["before"] for r in self.samples]+[r["after"] for r in self.samples]
            if not values:return None
            values=np.array(values)
            self._bounds=(values.min(axis=0),values.max(axis=0))
        return self._bounds

    def predict(self,port,x,lag=None):
        if type(port) is not int or not 0<=port<self.ports:raise ValueError("unknown port")
        x=self.vector(x);lag=self.last_delta if lag is None else self.vector(lag)
        rows=[r for r in self.samples if r["port"]==port]
        if len(rows)<3:
            return {"port":port,"status":"UNREAD","count":len(rows),"next":None,"raw_next":None,
                "delta":None,"uncertainty":None,"rank":0,"nullity":1+2*self.dimensions,
                "context":None,"context_distance":None,"range_projection":None}
        units=self.units()
        if port not in self._models:
            X=[np.r_[np.array(r["before"])/units,np.array(r["lag"])/units] for r in rows]
            Y=[(np.array(r["after"])-r["before"])/units for r in rows]
            self._models[port]=_ContextModel(X,Y)
        model=self._models[port]
        delta,uncertainty,metadata=model.query(np.r_[x/units,np.array(lag)/units])
        raw=x+delta*units
        bounds=self._ranges()
        projected=np.clip(raw,*bounds) if bounds is not None else raw
        projection=raw-projected
        outside=float(np.linalg.norm(projection/units))
        status="SUPPORTED" if metadata["count"]>=8 and metadata["unread_query_component"]<.15 and metadata["context_distance"]<.2 else "PROVISIONAL"
        if outside>.005:status="OUTSIDE_OBSERVED_SUPPORT"
        uncertainty=uncertainty*units+np.abs(projection)
        return {"port":port,"status":status,"next":projected.tolist(),"raw_next":raw.tolist(),
            "delta":(projected-x).tolist(),"uncertainty":uncertainty.tolist(),
            "range_projection":projection.tolist(),"range_scope":"learned observed range, not a physical impossibility claim",
            "contexts":model.nodes,**metadata}

    def readout_prediction(self,x):
        if len(self.readouts)<12:return None
        if self._readout_model is None:
            # Distinct retained states matter; duplicate idle readings must not
            # erase sparse earlier contexts from this value carrier.
            unique={tuple(r["x"]):r for r in self.readouts}
            rows=list(unique.values())
            if len(rows)<6:return None
            units=self.units()
            self._readout_model=_ContextModel([np.array(r["x"])/units for r in rows],
                [[r["cost"]] for r in rows],polynomial=True)
        z=self.vector(x)/self.units()
        v,u,meta=self._readout_model.query(z)
        raw=float(v[0]);value=raw;uncertainty=float(u[0]);fallback=False
        if meta["context_distance"]>.1 or meta["unread_query_component"]>.1:
            # An unsupported polynomial continuation is not an observed value.
            # Recover a measured-neighbor read, keeping the disagreement.
            distances=np.linalg.norm(self._readout_model.X-z,axis=1)
            indices=np.argsort(distances,kind="stable")[:8]
            weights=1./np.maximum(1e-8,distances[indices])**2;weights/=weights.sum()
            reads=self._readout_model.Y[indices,0]
            value=float(weights@reads)
            uncertainty=max(uncertainty,abs(value-raw),float(np.sqrt(weights@((reads-value)**2))))
            fallback=True
        low=float(self._readout_model.Y.min());high=float(self._readout_model.Y.max())
        projected=max(low,min(high,value))
        uncertainty=max(uncertainty,abs(value-projected))
        return {"value":projected,"raw_value":raw,"uncertainty":uncertainty,
            "range_projection":value-projected,"measured_neighbor_fallback":fallback,
            "support_scope":"observed scalar range and local fit, not a declared physical bound",**meta}

    def _plans(self,x,cost,models,scale):
        """Finite hypothetical trajectories through measured transition models.

        The next lag is the predicted transition. Neither a world clone nor
        actuator meaning enters. Missing predictions stay missing.
        """
        plans=[]
        for port,p in enumerate(models):
            if p["next"] is None:
                plans.append({"port":port,"sequence":[port],"cost":None,"uncertainty":None,"path":[],"gain":None})
                continue
            beam=[{"sequence":[port],"state":p["next"],"lag":p["delta"],"path":[p["next"]],
                   "uncertainty":float(np.linalg.norm(np.array(p["uncertainty"])/self.units()))}]
            best=None
            for depth in range(self.HORIZON):
                expanded=[]
                for b in beam:
                    value=self.readout_prediction(b["state"])
                    if value is not None:
                        gain=(cost-value["value"])/scale
                        merit=(.92**depth)*gain-.10*b["uncertainty"]-.02*value["uncertainty"]/scale
                        record={"port":port,"sequence":b["sequence"],"cost":value["value"],
                            "uncertainty":b["uncertainty"],"path":b["path"],"gain":gain,"merit":merit}
                        if best is None or merit>best["merit"]:best=record
                    if depth+1>=self.HORIZON:continue
                    for nxt in range(self.ports):
                        q=self.predict(nxt,b["state"],b["lag"])
                        if q["next"] is None:continue
                        u=b["uncertainty"]+float(np.linalg.norm(np.array(q["uncertainty"])/self.units()))
                        val=self.readout_prediction(q["next"])
                        ordering=(val["value"]/scale if val else cost/scale)+.10*u
                        expanded.append({"sequence":b["sequence"]+[nxt],"state":q["next"],"lag":q["delta"],
                            "path":b["path"]+[q["next"]],"uncertainty":u,"ordering":ordering})
                beam=sorted(expanded,key=lambda b:(b["ordering"],b["sequence"]))[:self.BEAM]
                if not beam:break
            plans.append(best or {"port":port,"sequence":[port],"cost":None,"uncertainty":None,"path":[],"gain":None})
        return plans

    def choose(self,x,cost,salience):
        x=self.vector(x).tolist()
        if not math.isfinite(cost) or len(salience)!=self.ports or not all(math.isfinite(v) for v in salience):
            raise ValueError("finite readout and field scores required")
        if self.learning:
            self.readouts.append({"x":x,"cost":float(cost)});self.readouts=self.readouts[-2400:]
            self._clear_cache()
        self.decisions+=1
        models=[self.predict(i,x) for i in range(self.ports)]
        scale=max(.1,float(np.median([abs(r["cost"]) for r in self.readouts])) if self.readouts else .1)
        plans=self._plans(x,cost,models,scale)
        candidates=[]
        for i,(p,plan) in enumerate(zip(models,plans)):
            gain=plan["gain"]
            uncertainty=float(np.linalg.norm(np.array(p["uncertainty"])/self.units())) if p["uncertainty"] is not None else None
            age=self.decisions-self.visits[i]
            novelty=(uncertainty if uncertainty is not None else 1.)+float(p.get("context_distance") or 0.)
            if p["status"]!="SUPPORTED":novelty+=.3
            merit=plan.get("merit",0.) if gain is not None else 0.
            score=max(-4.,min(4.,merit))+.06*math.tanh(salience[i])+.02*min(age,self.MAX_REVISIT)/self.MAX_REVISIT
            candidates.append({"port":i,"model":p,"predicted_cost":plan["cost"],"gain":gain,
                "uncertainty":uncertainty,"score":score,"novelty":novelty,"age":age,"plan":plan})
        counts=[sum(r["port"]==i for r in self.samples) for i in range(self.ports)]
        overdue=[i for i in range(self.ports) if candidates[i]["age"]>=self.MAX_REVISIT]
        if overdue:
            port=max(overdue,key=lambda i:(candidates[i]["age"],-i));reason="probe_revisit_unchecked_relation"
        elif min(counts)<4:
            port=min(range(self.ports),key=lambda i:(counts[i],self.visits[i],i));reason="recover_unread_port"
        elif self.decisions%5==0:
            port=max(range(self.ports),key=lambda i:(candidates[i]["novelty"]+.02*candidates[i]["age"],-i))
            reason="probe_context_distinction"
        else:
            port=max(range(self.ports),key=lambda i:(candidates[i]["score"],-i));reason="learned_response"
        chosen=candidates[port]
        self.visits[port]=self.decisions
        self.last_plan=copy.deepcopy(chosen["plan"])
        reference=next((c for c in candidates if c["port"]!=port and c["model"]["delta"] is not None),None)
        contrast=None
        if reference and chosen["model"]["delta"] is not None:
            contrast={"reference_port":reference["port"],"delta":(np.array(chosen["model"]["delta"])-reference["model"]["delta"]).tolist(),
                "scope":"same measured query, retained predecessor, distinct conditional hypotheses"}
        choice={"port":port,"reason":reason,"before":x,"cost_before":float(cost),"lag":list(self.last_delta),
                "prediction":chosen["model"],"predicted_cost":chosen["plan"]["cost"],"contrast":contrast,
                "candidates":candidates,"field_scores":list(salience),"decision":self.decisions,"model_version":2,
                "probe_scope":"actual single intervention; its predecessor/context are retained, not silently frozen"}
        self.last_choice=copy.deepcopy(choice)
        return choice

    def observe(self,choice,after,cost_after):
        after=self.vector(after).tolist()
        if not math.isfinite(cost_after):raise ValueError("finite measured readout required")
        p=choice["prediction"];before=choice["before"]
        innovation=(np.array(after)-p["next"]).tolist() if p["next"] is not None else None
        noise=np.maximum(np.array(p["uncertainty"]),.01*self.units()) if innovation is not None else None
        surprise=float(np.max(np.abs(innovation)/noise)) if innovation is not None else None
        unexplained=surprise is not None and p["count"]>=8 and surprise>6
        sample={"port":choice["port"],"before":before,"after":after,"lag":choice["lag"],
            "cost_before":choice["cost_before"],"cost_after":float(cost_after),
            "prediction_before_update":copy.deepcopy(p),"innovation":innovation,"decision":choice["decision"]}
        write="FROZEN"
        if self.learning:
            self.readouts.append({"x":after,"cost":float(cost_after)});self.readouts=self.readouts[-2400:]
            if unexplained:
                self.residue.append(copy.deepcopy(sample));self.residue=self.residue[-256:]
                self.predictive_obligations.append({"decision":choice["decision"],"port":choice["port"],
                    "before":before,"status":"needs_comparison"})
                recent=[r for r in self.residue if r["port"]==choice["port"] and
                    np.linalg.norm((np.array(r["before"])-before)/self.units())<.5 and
                    not any(s["decision"]==r["decision"] for s in self.samples)][-3:]
                write="WITHHELD_UNEXPLAINED"
                if len(recent)==3:
                    errors=np.array([r["innovation"] for r in recent])/self.units()
                    magnitude=float(np.linalg.norm(errors.mean(axis=0)))
                    spread=float(np.max(np.linalg.norm(errors-errors.mean(axis=0),axis=1)))
                    if magnitude>.03 and spread<max(.03,magnitude*.5):
                        self.samples.extend(copy.deepcopy(recent));self.updates+=3
                        self.context_returns.append({"decision":choice["decision"],"port":choice["port"],
                            "kind":"retained_local_alternative","samples":[r["decision"] for r in recent],
                            "meaning":"additional context evidence; no prior context or causal alternative deleted"})
                        write="ADMITTED_LOCAL_ALTERNATIVE"
            else:
                self.samples.append(copy.deepcopy(sample));self.updates+=1;write="ADMITTED_CONTEXT_OBSERVATION"
                for obligation in self.predictive_obligations:
                    if obligation["status"]=="needs_comparison" and obligation["port"]==choice["port"] and \
                       np.linalg.norm((np.array(obligation["before"])-before)/self.units())<.3 and p["count"]>=3:
                        obligation.update(status="predictively_accounted",resolved_by=choice["decision"])
            self.samples=self.samples[-4096:]
            self.predictive_obligations=self.predictive_obligations[-256:]
            self.context_returns=self.context_returns[-128:]
            self._clear_cache()
        self.last_delta=(np.array(after)-before).tolist()
        plans=choice.get("candidates",[])
        selected=next((c.get("plan") for c in plans if c["port"]==choice["port"]),None)
        horizon=len(selected["sequence"]) if selected else 1
        returned={"port":choice["port"],"decision":choice["decision"],"innovation":innovation,
            "prediction_before_update":copy.deepcopy(p),"surprise":surprise,
            "status":"UNEXPLAINED_INNOVATION" if unexplained else "PREDICTED_RETURN" if innovation is not None else "UNREAD_RETURN",
            "model_write":write,"actual_outcome":choice["cost_before"]-cost_after,
            "conditional_expected_gain":None if unexplained or choice["predicted_cost"] is None else choice["cost_before"]-choice["predicted_cost"],
            "credit_scope":"hypothetical sequence value; not isolated causal credit for this action",
            "value_horizon_actions":horizon,
            "obligation":"compare context and retained alternatives; do not globally replace this port" if unexplained else None,
            "retained_contexts":len(self.context_returns),"range_projection":p.get("range_projection")}
        self.last_return=copy.deepcopy(returned)
        return returned

    def state(self):
        return copy.deepcopy({k:v for k,v in self.__dict__.items() if not k.startswith("_")})

    @classmethod
    def restore(cls,state):
        obj=cls(state["ports"],state["dimensions"])
        if set(state)!=set(obj.state()) or state.get("schema_version")!=2:
            raise ValueError("context recovery checkpoint schema mismatch")
        obj.__dict__.update(copy.deepcopy(state));obj._clear_cache()
        return obj

    @classmethod
    def from_legacy(cls,state):
        obj=cls(state["ports"],state["dimensions"])
        original=copy.deepcopy(state)
        for k in ("readouts","residue","last_delta","decisions","updates","learning","last_choice","last_return","contrasts","revisions"):
            setattr(obj,k,copy.deepcopy(state[k]))
        # Rejoin actually measured rows demoted by the old global-port rewrite.
        # Old forecast values are not converted into observations.
        rows=state["samples"]+[r for revision in state["revisions"] for r in revision["prior_samples"]]
        unique={}
        for r in rows:
            if r["decision"] in unique and unique[r["decision"]]!=r:
                raise ValueError("conflicting legacy observation at decision "+str(r["decision"]))
            unique[r["decision"]]=copy.deepcopy(r)
        obj.samples=[unique[d] for d in sorted(unique)]
        for r in obj.samples:
            obj.visits[r["port"]]=max(obj.visits[r["port"]],r["decision"])
        if obj.last_choice is not None:
            obj.visits[obj.last_choice["port"]]=max(obj.visits[obj.last_choice["port"]],obj.last_choice["decision"])
        obj.predictive_obligations=[{"decision":r["decision"],"port":r["port"],"before":r["before"],
            "status":"needs_comparison"} for r in obj.residue]
        obj.import_record={"source_version":1,"active_rows":len(state["samples"]),"recovered_rows":len(obj.samples),
            "legacy_probe_queue":copy.deepcopy(state["probe_queue"]),
            "boundary":"actual before/after/readout evidence only; previous contexts restored without importing world predictions"}
        # Provenance remains recoverable; transient old scheduling is not a new
        # observation and does not override the successor's fair probe policy.
        assert original==state
        return obj

    def view(self):
        v=super().view()
        v.update(version=2,unexplained=sum(o["status"]=="needs_comparison" for o in self.predictive_obligations),
            context_returns=self.context_returns[-8:],last_plan=self.last_plan,
            coverage_age=[self.decisions-i for i in self.visits],max_revisit=self.MAX_REVISIT,
            retained_innovation_count=len(self.residue),predictive_obligations=self.predictive_obligations[-12:],
            import_record=self.import_record,
            meaning="Retained conditional relations, actual comparison probes, and bounded learned sequence hypotheses")
        return v

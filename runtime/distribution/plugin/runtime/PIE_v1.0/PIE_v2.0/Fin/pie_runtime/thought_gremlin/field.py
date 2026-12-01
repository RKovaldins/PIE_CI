"""Resident realization of the batch-019 linear mode and complete paired traces.

Six independent modes are engineering coordinates, not anatomical identities.
Pressure relaxation, channel phases and action readout are new domain bindings.
"""
from dataclasses import dataclass, asdict
import math
import numpy as np

CHANNELS = ("source_context", "activity_role", "dependency_pressure",
            "prediction_residue", "witness_pressure", "unresolved_relations")

@dataclass(frozen=True)
class Parameters:
    tau: float = .1
    tau_prime: float = 100.
    trace_tau: float = 1.
    leak: float = .001
    omega: float = 2.
    learning: float = 1.
    pressure_tau: float = 3.

    def __post_init__(self):
        if not all(math.isfinite(v) for v in asdict(self).values()):
            raise ValueError("nonfinite parameter")
        if min(self.tau, self.tau_prime, self.trace_tau, self.pressure_tau) <= 0:
            raise ValueError("nonpositive clock")
        if self.learning < 0 or self.leak < 0:
            raise ValueError("negative learning or decay")

Q0 = 1 / (1 + math.exp(-.26 * (-58 + 45)))
QP = .26 * Q0 * (1-Q0)
ALPHA = 1 - QP * (.129 - 1.08 * .136)

class Field:
    def __init__(self, parameters=None, channels=6):
        self.p = parameters or Parameters()
        self.t = 0.
        self.steps = 0
        self.phases = np.arange(channels) * 2 * math.pi / channels
        self.y = np.zeros((5, channels))  # U, zA, zU, S, external pressure
        self.y[3] = .2
        self.stationary_history()

    def stationary_history(self):
        """Explicit intervention; never used to reconstruct a saved history."""
        w = self.p.omega
        u0 = Q0 + self.y[3] * QP * .5 / ALPHA
        uc = self.y[3] * QP * .25 * ALPHA / (ALPHA**2 + (self.p.tau*w)**2)
        us = self.y[3] * QP * .25 * self.p.tau*w / (ALPHA**2 + (self.p.tau*w)**2)
        angle = w*self.t + self.phases
        c, s = np.cos(angle), np.sin(angle)
        x = w*self.p.trace_tau
        self.y[0] = u0 + uc*c + us*s
        self.y[1] = .5 + (.25*c + .25*x*s)/(1+x*x)
        self.y[2] = u0 + ((uc-x*us)*c+(us+x*uc)*s)/(1+x*x)

    def rates(self, t, y):
        u, za, zu, conn, pressure = y
        a = .5 + .25*np.cos(self.p.omega*t+self.phases) + pressure
        return np.array([(-ALPHA*(u-Q0)+QP*conn*a)/self.p.tau,
                         (a-za)/self.p.trace_tau,
                         (u-zu)/self.p.trace_tau,
                         self.p.learning*(self.p.trace_tau*(u*za-a*zu)-self.p.leak*conn)/self.p.tau_prime,
                         -pressure/self.p.pressure_tau])

    def advance(self, seconds):
        if not math.isfinite(seconds) or not 0 <= seconds <= 3600:
            raise ValueError("invalid model-time interval")
        count = max(1, math.ceil(seconds/.02))
        dt = seconds/count
        for _ in range(count):
            y, t = self.y, self.t
            k1 = self.rates(t,y)
            k2 = self.rates(t+dt/2,y+dt*k1/2)
            k3 = self.rates(t+dt/2,y+dt*k2/2)
            k4 = self.rates(t+dt,y+dt*k3)
            proposed = y+dt*(k1+2*k2+2*k3+k4)/6
            if not np.isfinite(proposed).all() or np.max(np.abs(proposed)) > 100:
                raise ArithmeticError("field outside declared numerical envelope; no clipping applied")
            self.y = proposed
            self.t += dt
            self.steps += 1

    def push(self, vector):
        v = np.asarray(vector, dtype=float)
        if v.shape != self.y[4].shape or not np.isfinite(v).all() or np.max(np.abs(v)) > 2:
            raise ValueError("pressure requires finite channel vector with absolute values <=2")
        proposed = self.y[4]+v
        if np.max(np.abs(proposed)) > 4:
            raise ValueError("pressure reservoir full; let it relax")
        self.y[4] = proposed

    def salience(self):
        """Engineering action readout: current, lagged and learned state."""
        u, za, zu, conn, pressure = self.y
        return ((u-Q0)/QP + .5*(zu-u)/QP + conn*za + pressure).tolist()

    def state(self):
        return {"parameters":asdict(self.p), "t":self.t, "steps":self.steps,
                "phases":self.phases.tolist(), "y":self.y.tolist()}

    @classmethod
    def restore(cls, state):
        f = cls(Parameters(**state["parameters"]), len(state["phases"]))
        f.t, f.steps = state["t"], state["steps"]
        f.phases = np.array(state["phases"], dtype=float)
        f.y = np.array(state["y"], dtype=float)
        if f.y.shape != (5,len(f.phases)) or not np.isfinite(f.y).all():
            raise ValueError("invalid checkpoint field")
        return f

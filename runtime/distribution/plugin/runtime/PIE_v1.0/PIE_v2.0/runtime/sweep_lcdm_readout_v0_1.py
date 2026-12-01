from __future__ import annotations

"""One non-unique Lambda-CDM readout of the sweep advance subgroup.

The chart uses the exact spherical/top-hat ansatz

    delta_c(t,x) = delta(t)
    v_c(t,x)     = b(t) x
    Phi(t,x)     = phi(t) |x|^2 / 2

inside the supplied continuity--Euler--Poisson grammar.  It is one concrete
field chart, not a derivation or privileged ontology of dark matter.
"""

from dataclasses import dataclass
from math import pi
from typing import Callable


@dataclass(frozen=True)
class DustState:
    t: float
    delta: float
    b: float


@dataclass(frozen=True)
class ReadoutParameters:
    dt: float = 0.02
    gravitational_constant: float = 1.0


def scale_factor(t: float) -> float:
    return t ** (2.0 / 3.0)


def hubble(t: float) -> float:
    return 2.0 / (3.0 * t)


def background_density(t: float, gravitational_constant: float = 1.0) -> float:
    # Einstein--de Sitter background in units with a(1)=1.
    return 1.0 / (6.0 * pi * gravitational_constant * t * t)


def potential_coefficient(state: DustState, gravitational_constant: float = 1.0) -> float:
    a = scale_factor(state.t)
    rho = background_density(state.t, gravitational_constant)
    return (4.0 * pi * gravitational_constant / 3.0) * a * a * rho * state.delta


def rhs(state: DustState, gravitational_constant: float = 1.0) -> tuple[float, float]:
    a = scale_factor(state.t)
    h = hubble(state.t)
    rho = background_density(state.t, gravitational_constant)
    delta_dot = -3.0 * (1.0 + state.delta) * state.b / a
    b_dot = (
        -h * state.b
        - state.b * state.b / a
        - (4.0 * pi * gravitational_constant / 3.0) * a * rho * state.delta
    )
    return delta_dot, b_dot


def rk4_step(state: DustState, dt: float, gravitational_constant: float = 1.0) -> DustState:
    def derivative(t: float, delta: float, b: float) -> tuple[float, float]:
        return rhs(DustState(t, delta, b), gravitational_constant)

    k1d, k1b = derivative(state.t, state.delta, state.b)
    k2d, k2b = derivative(
        state.t + dt / 2.0,
        state.delta + dt * k1d / 2.0,
        state.b + dt * k1b / 2.0,
    )
    k3d, k3b = derivative(
        state.t + dt / 2.0,
        state.delta + dt * k2d / 2.0,
        state.b + dt * k2b / 2.0,
    )
    k4d, k4b = derivative(
        state.t + dt,
        state.delta + dt * k3d,
        state.b + dt * k3b,
    )
    return DustState(
        t=state.t + dt,
        delta=state.delta + dt * (k1d + 2.0 * k2d + 2.0 * k3d + k4d) / 6.0,
        b=state.b + dt * (k1b + 2.0 * k2b + 2.0 * k3b + k4b) / 6.0,
    )


def evolve(initial: DustState, steps: int, parameters: ReadoutParameters) -> DustState:
    if steps < 0:
        raise ValueError("this chart is bound only to the forward advance subgroup n>=0")
    state = initial
    for _ in range(steps):
        state = rk4_step(state, parameters.dt, parameters.gravitational_constant)
    return state


def readout(
    carrier_coordinate: int,
    initial: DustState,
    parameters: ReadoutParameters,
) -> dict[str, float | int]:
    """J(carrier coordinate) on the orientation-preserving advance branch."""

    state = evolve(initial, carrier_coordinate, parameters)
    g = parameters.gravitational_constant
    return {
        "carrier_coordinate": carrier_coordinate,
        "t": state.t,
        "a": scale_factor(state.t),
        "H": hubble(state.t),
        "rho_bar": background_density(state.t, g),
        "delta_c": state.delta,
        "velocity_gradient_b": state.b,
        "potential_coefficient_phi": potential_coefficient(state, g),
    }


def field_equation_residuals(
    state: DustState,
    gravitational_constant: float = 1.0,
) -> dict[str, float]:
    """Evaluate the full nonlinear equations on the top-hat ansatz.

    The Euler vector residual is its coefficient multiplying x.  The Poisson
    residual is scalar because laplacian(phi |x|^2/2)=3 phi in three spatial
    dimensions.
    """

    a = scale_factor(state.t)
    h = hubble(state.t)
    rho = background_density(state.t, gravitational_constant)
    phi = potential_coefficient(state, gravitational_constant)
    delta_dot, b_dot = rhs(state, gravitational_constant)
    return {
        "continuity": delta_dot + 3.0 * (1.0 + state.delta) * state.b / a,
        "euler_coefficient": b_dot + h * state.b + state.b * state.b / a + phi / a,
        "poisson": 3.0 * phi - 4.0 * pi * gravitational_constant * a * a * rho * state.delta,
    }


def max_abs(values: dict[str, float]) -> float:
    return max(abs(value) for value in values.values())


def is_nonconstant(readouts: list[dict[str, float | int]]) -> bool:
    return (
        len({round(float(row["delta_c"]), 14) for row in readouts}) > 1
        and len({round(float(row["velocity_gradient_b"]), 14) for row in readouts}) > 1
        and len({round(float(row["potential_coefficient_phi"]), 14) for row in readouts}) > 1
    )


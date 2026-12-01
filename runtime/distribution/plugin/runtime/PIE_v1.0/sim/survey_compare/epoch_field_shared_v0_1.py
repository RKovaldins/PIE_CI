from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[2]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_0.py"

GRID = 48
STEPS_PER_EPOCH = 18
EPOCHS = 10


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_0", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def make_grid(fill: float = 0.0) -> list[list[float]]:
    return [[fill for _ in range(GRID)] for _ in range(GRID)]


def neighborhood_mean(field: list[list[float]], y: int, x: int) -> float:
    acc = 0.0
    count = 0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny = (y + dy) % GRID
            nx = (x + dx) % GRID
            acc += field[ny][nx]
            count += 1
    return acc / count


def local_gradient(field: list[list[float]], y: int, x: int) -> float:
    center = field[y][x]
    vertical = abs(field[(y - 1) % GRID][x] - field[(y + 1) % GRID][x])
    horizontal = abs(field[y][(x - 1) % GRID] - field[y][(x + 1) % GRID])
    return abs(center - neighborhood_mean(field, y, x)) + 0.5 * (vertical + horizontal)


def seed_fields() -> tuple[list[list[float]], list[list[float]], list[list[float]]]:
    selected = make_grid()
    interface = make_grid()
    reservoir = make_grid()
    cy = GRID // 2
    cx = GRID // 2
    for y in range(GRID):
        for x in range(GRID):
            r2 = ((x - cx) ** 2 + (y - cy) ** 2) / float(GRID * GRID)
            spiral = 0.5 + 0.5 * __import__("math").sin((x + 2 * y) / 6.0)
            selected[y][x] = clamp(0.10 + 0.35 * __import__("math").exp(-8.0 * r2) + 0.08 * spiral)
            interface[y][x] = clamp(0.02 + 0.04 * __import__("math").cos((x - y) / 7.0) ** 2)
            reservoir[y][x] = clamp(0.06 + 0.10 * __import__("math").sin((x * y + 3) / 37.0) ** 2)
    return selected, interface, reservoir


def evolve_epoch(
    operator: Any,
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
) -> tuple[list[list[float]], list[list[float]], list[list[float]]]:
    for _ in range(STEPS_PER_EPOCH):
        next_selected = make_grid()
        next_interface = make_grid()
        next_reservoir = make_grid()
        for y in range(GRID):
            for x in range(GRID):
                mean_selected = neighborhood_mean(selected, y, x)
                grad_selected = local_gradient(selected, y, x)
                grad_interface = local_gradient(interface, y, x)
                next_interface[y][x] = clamp(
                    0.70 * interface[y][x]
                    + 0.18 * grad_selected
                    + 0.08 * abs(selected[y][x] - mean_selected)
                    + 0.04 * reservoir[y][x]
                )
                next_reservoir[y][x] = clamp(
                    0.88 * reservoir[y][x]
                    + 0.07 * max(0.0, next_interface[y][x] - 0.5 * grad_interface)
                    + 0.05 * interface[y][x]
                )
                lam_pack = operator.effective_lambda_pack(next_interface[y][x], next_reservoir[y][x])
                next_selected[y][x] = clamp(
                    0.60 * selected[y][x]
                    + 0.26 * mean_selected
                    + 0.10 * (1.0 / lam_pack.lam_eff_read)
                    - 0.10 * next_interface[y][x]
                    + 0.08 * next_reservoir[y][x]
                )
        selected, interface, reservoir = next_selected, next_interface, next_reservoir
    return selected, interface, reservoir


def carry_epoch(
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
) -> tuple[list[list[float]], list[list[float]], list[list[float]]]:
    next_selected = make_grid()
    next_interface = make_grid()
    next_reservoir = make_grid()
    for y in range(GRID):
        for x in range(GRID):
            mean_selected = neighborhood_mean(selected, y, x)
            grad_selected = local_gradient(selected, y, x)
            grad_reservoir = local_gradient(reservoir, y, x)
            residue = abs(selected[y][x] - mean_selected) + interface[y][x] + reservoir[y][x] + 0.25 * grad_reservoir
            next_selected[y][x] = clamp(
                0.82 * selected[y][x]
                + 0.08 * reservoir[y][x]
                + 0.06 * interface[y][x]
                - 0.04 * grad_selected
            )
            next_interface[y][x] = clamp(0.78 * interface[y][x] + 0.14 * residue + 0.04 * reservoir[y][x])
            next_reservoir[y][x] = clamp(0.86 * reservoir[y][x] + 0.08 * interface[y][x] + 0.03 * residue)
    return next_selected, next_interface, next_reservoir


def simulate_epoch_family() -> tuple[Any, list[list[float]], list[list[float]], list[list[float]]]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV10()
    selected, interface, reservoir = seed_fields()
    for _ in range(EPOCHS):
        selected, interface, reservoir = evolve_epoch(operator, selected, interface, reservoir)
        selected, interface, reservoir = carry_epoch(selected, interface, reservoir)
    return operator, selected, interface, reservoir

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .recipe_flow import vector_with_recipe_flow


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
STATE_PATH = RUN_DIR / "curvature-metabolism-state.json"
TRACE_PATH = RUN_DIR / "curvature-metabolism.jsonl"
DASHBOARD_PATH = RUN_DIR / "curvature-metabolism.html"

HESSIAN_AXES = (
    "machine_residual", "family_residual", "module_residual", "factory_residual",
    "generation_delta", "closure", "latency", "realization_residual",
)

RECOVERY_MAP = {
    "IDLE_MACHINE": {"invariant": "I_cons(work)", "axis": "realization_residual"},
    "DISCONNECTED_STRUCTURE": {"invariant": "I_caus", "axis": "realization_residual"},
    "DANGLING_OUTPUT": {"invariant": "I_caus", "axis": "realization_residual"},
    "MATERIAL_BACKUP": {"invariant": "I_cons(item)", "axis": "realization_residual"},
    "MATERIAL_DROUGHT": {"invariant": "I_cons(item)", "axis": "realization_residual"},
    "FLUID_BACKUP": {"invariant": "I_cons(fluid)", "axis": "realization_residual"},
    "FLUID_DROUGHT": {"invariant": "I_cons(fluid)", "axis": "realization_residual"},
    "POWER_DEFICIT": {"invariant": "I_caus(electric)", "axis": "realization_residual"},
    "STRUCTURAL_CHURN": {"invariant": "I_diss", "axis": "generation_delta"},
    "UNCLOSED_PROPOSAL": {"invariant": "I_close", "axis": "closure"},
    "MATERIALIZATION_LAG": {"invariant": "I_caus(time)", "axis": "latency"},
    "FLOW_VOLATILITY": {"invariant": "I_diss(flow)", "axis": "realization_residual"},
}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _append(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(_canonical(value) + "\n")


def _contents_total(entity: dict[str, Any], key: str) -> float:
    return sum(float(value) for value in (entity.get(key) or {}).values())


def _tear(
    unit: str,
    entity: dict[str, Any],
    kind: str,
    signed_residual: float,
) -> dict[str, Any]:
    recovery = RECOVERY_MAP[kind]
    return {
        "unit_number": int(unit),
        "entity_name": entity.get("name"),
        "entity_type": entity.get("type"),
        "position": entity.get("position"),
        "owner_proposal_id": entity.get("owner_proposal_id"),
        "kind": kind,
        "invariant": recovery["invariant"],
        "axis": recovery["axis"],
        "signed_residual": signed_residual,
        "curvature": abs(signed_residual),
    }


def spatial_tears(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    """Recover spatial stress from state change; never ask an entity if it is full."""
    seconds = max(1.0 / 60.0, (int(after["tick"]) - int(before["tick"])) / 60.0)
    tears: list[dict[str, Any]] = []
    machine_types = {"assembling-machine", "furnace", "mining-drill", "lab"}
    for unit, current in (after.get("entities") or {}).items():
        previous = (before.get("entities") or {}).get(unit) or {}
        item_before = _contents_total(previous, "inventory_contents") + _contents_total(previous, "belt_contents")
        item_after = _contents_total(current, "inventory_contents") + _contents_total(current, "belt_contents")
        fluid_before = _contents_total(previous, "fluid_contents")
        fluid_after = _contents_total(current, "fluid_contents")
        item_rate = (item_after - item_before) / seconds
        fluid_rate = (fluid_after - fluid_before) / (100.0 * seconds)
        if abs(item_rate) > 1e-9:
            tears.append(_tear(unit, current, "MATERIAL_BACKUP" if item_rate > 0 else "MATERIAL_DROUGHT", item_rate))
        if abs(fluid_rate) > 1e-9:
            tears.append(_tear(unit, current, "FLUID_BACKUP" if fluid_rate > 0 else "FLUID_DROUGHT", fluid_rate))

        product_delta = max(
            0.0,
            float(current.get("products_finished") or 0.0)
            - float(previous.get("products_finished") or 0.0),
        )
        if current.get("type") in machine_types and (current.get("recipe") or current.get("source_resource")) and product_delta == 0:
            tears.append(_tear(unit, current, "IDLE_MACHINE", -1.0))
        held_products = sum(
            float((current.get("inventory_contents") or {}).get(name, 0.0))
            for name in current.get("recipe_products") or []
        )
        if held_products > 0 and product_delta == 0:
            tears.append(_tear(unit, current, "DANGLING_OUTPUT", min(1.0, held_products)))
        if str(current.get("status_name") or "") in {"no_power", "low_power"}:
            tears.append(_tear(unit, current, "POWER_DEFICIT", -1.0))
    tears.sort(key=lambda row: (-float(row["curvature"]), int(row["unit_number"]), str(row["kind"])))
    return tears


def curvature_energy(vector: list[float], matrix: list[list[float]]) -> float:
    if len(vector) != len(HESSIAN_AXES) or len(matrix) != len(HESSIAN_AXES):
        raise ValueError("curvature vector and Hessian must share the eight-axis chart")
    numerator = sum(vector[i] * matrix[i][j] * vector[j] for i in range(len(vector)) for j in range(len(vector)))
    denominator = sum(matrix[i][j] for i in range(len(vector)) for j in range(len(vector)))
    if abs(denominator) < 1e-12:
        raise ValueError("Hessian normalization is singular")
    return max(0.0, numerator / denominator)


def sample_from_transition(
    terminal: int,
    transition: dict[str, Any],
    matrix: list[list[float]],
    recipe_flow_plan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tears = list(transition.get("spatial_tears") or [])
    entity_count = max(1, int(transition.get("entity_count_after") or 0))
    machine_count = max(1, int(transition.get("machine_count_after") or 0))
    structure_count = int(transition.get("structure_count_after") or 0)
    dangling = sum(float(row["curvature"]) for row in tears if row.get("kind") == "DANGLING_OUTPUT")
    idle = sum(float(row["curvature"]) for row in tears if row.get("kind") == "IDLE_MACHINE")
    carrier = sum(
        float(row["curvature"]) for row in tears
        if row.get("axis") == "realization_residual"
    )
    power = sum(float(row["curvature"]) for row in tears if row.get("kind") == "POWER_DEFICIT")
    flow_before = float(transition.get("flow_before") or 0.0)
    flow_after = float(transition.get("flow_after") or 0.0)
    realization = max(
        min(1.0, idle / machine_count),
        min(1.0, max(0, structure_count - 1) / max(1, structure_count)),
        min(1.0, dangling / machine_count),
        min(1.0, carrier / entity_count),
        min(1.0, abs(flow_after - flow_before) / (abs(flow_before) + abs(flow_after) + 1.0) + power / machine_count),
    )
    physical_vector = [
        0.0,
        0.0,
        0.0,
        0.0,
        min(1.0, abs(float(transition.get("generation_after") or 0) - float(transition.get("generation_before") or 0)) / entity_count),
        1.0 if transition.get("world_close_decision") == "PULLED_BACK" else 0.0,
        min(1.0, float(transition.get("pending_structures_after") or 0) * float(transition.get("elapsed_ticks") or 0) / 300.0),
        realization,
    ]
    vector = vector_with_recipe_flow(physical_vector, recipe_flow_plan)
    proposal_contributions: dict[str, float] = {}
    axis_index = {name: index for index, name in enumerate(HESSIAN_AXES)}
    denominator = sum(matrix[i][j] for i in range(len(vector)) for j in range(len(vector)))
    gradient = [
        2.0 * sum(matrix[i][j] * vector[j] for j in range(len(vector))) / denominator
        for i in range(len(vector))
    ]
    legacy_axis = {
        "entity_delta": "realization_residual",
        "structure_delta": "realization_residual",
        "edge_delta": "realization_residual",
        "carrier_flux": "realization_residual",
        "flow_delta": "realization_residual",
    }
    for row in tears:
        axis = legacy_axis.get(str(row.get("axis")), str(row.get("axis")))
        row["axis"] = axis
        index = axis_index[axis]
        row["F_gradient"] = gradient[index]
        row["F_contribution"] = abs(float(row["curvature"]) * gradient[index])
        owner = row.get("owner_proposal_id")
        if not owner:
            continue
        proposal_contributions[str(owner)] = proposal_contributions.get(str(owner), 0.0) + row["F_contribution"]
    plan_tears = list((recipe_flow_plan or {}).get("tears") or [])
    all_tears = sorted(
        plan_tears + tears,
        key=lambda row: (-float(row.get("curvature") or 0.0), str(row.get("kind") or "")),
    )
    flow_metrics = (recipe_flow_plan or {}).get("metrics") or {}
    return {
        "schema": "fin-factorio-curvature-sample-v0.1",
        "terminal_unit": terminal,
        "tick": int(transition.get("tick_after") or 0),
        "axes": list(HESSIAN_AXES),
        "vector": vector,
        "F": curvature_energy(vector, matrix),
        "credited_throughput": float(
            transition.get("owned_depth_weighted_progress_per_second")
            or transition.get("owned_depth_weighted_crafts_per_second")
            or 0.0
        ),
        "world_throughput": float(transition.get("depth_weighted_crafts_per_second") or 0.0),
        "tear": all_tears[0] if all_tears else None,
        "tears": all_tears,
        "spatial_tears": tears,
        "recipe_flow": recipe_flow_plan,
        "frontier_demand_rate": float(flow_metrics.get("frontier_demand_rate") or 0.0),
        "satisfied_demand_rate": float(flow_metrics.get("satisfied_demand_rate") or 0.0),
        "proposal_contributions": proposal_contributions,
        "recovery_map": RECOVERY_MAP,
    }


class CurvatureMetabolism:
    """Persistent F reader and the experiment's two-line readout."""

    def __init__(
        self,
        *,
        state_path: Path = STATE_PATH,
        trace_path: Path = TRACE_PATH,
        dashboard_path: Path = DASHBOARD_PATH,
    ) -> None:
        self.state_path = state_path
        self.trace_path = trace_path
        self.dashboard_path = dashboard_path
        self.latest: dict[str, dict[str, Any]] = {}
        self.history: list[dict[str, Any]] = []
        if state_path.exists():
            raw = json.loads(state_path.read_text(encoding="utf-8"))
            self.latest = raw.get("latest") or {}
            self.history = list(raw.get("history") or [])[-512:]

    def observe(
        self,
        terminal: int,
        transition: dict[str, Any],
        matrix: list[list[float]],
        recipe_flow_plan: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        sample = sample_from_transition(terminal, transition, matrix, recipe_flow_plan)
        self.latest[str(terminal)] = sample
        self.history.append({
            "tick": sample["tick"],
            "terminal_unit": terminal,
            "F": sample["F"],
            "throughput": sample["credited_throughput"],
        })
        self.history = self.history[-512:]
        _append(self.trace_path, sample)
        self._save()
        self._dashboard()
        return sample

    def reconcile_timebase(self, terminal: int, restored_tick: int) -> bool:
        """Pull back a curvature baseline sampled in the restored save's future."""
        key = str(terminal)
        latest = self.latest.get(key)
        if not latest or int(latest.get("tick") or 0) <= int(restored_tick):
            return False
        _append(self.trace_path, {
            "schema": "fin-factorio-curvature-timebase-reset-v0.1",
            "terminal_unit": terminal,
            "previous_tick": int(latest.get("tick") or 0),
            "restored_tick": int(restored_tick),
            "observer_close": "FUTURE_CURVATURE_BASELINE_PULLED_BACK",
        })
        del self.latest[key]
        self._save()
        self._dashboard()
        return True

    def _save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps({
            "schema": "fin-factorio-curvature-metabolism-state-v0.1",
            "latest": self.latest,
            "history": self.history,
        }, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def _polyline(rows: list[dict[str, Any]], key: str, top: float, height: float) -> str:
        values = [float(row.get(key) or 0.0) for row in rows]
        maximum = max(values, default=1.0) or 1.0
        width = 1100.0
        points = []
        for index, value in enumerate(values):
            x = 40.0 + (width * index / max(1, len(values) - 1))
            y = top + height - height * value / maximum
            points.append(f"{x:.2f},{y:.2f}")
        return " ".join(points)

    def _dashboard(self) -> None:
        rows = self.history[-240:]
        latest = rows[-1] if rows else {"tick": 0, "F": 0, "throughput": 0}
        f_points = self._polyline(rows, "F", 45.0, 230.0)
        t_points = self._polyline(rows, "throughput", 330.0, 230.0)
        body = f"""<!doctype html>
<html><head><meta charset=\"utf-8\"><title>Fin curvature metabolism</title>
<style>body{{background:#111;color:#ddd;font:16px system-ui;margin:28px}}svg{{background:#191919;border:1px solid #444}}.grid{{stroke:#333}}.f{{fill:none;stroke:#ff9b38;stroke-width:3}}.t{{fill:none;stroke:#55d6be;stroke-width:3}}text{{fill:#ddd}}</style></head>
<body><h1>Fin curvature metabolism</h1><p>tick {int(latest['tick'])} · F {float(latest['F']):.6f} · credited throughput {float(latest['throughput']):.6f}</p>
<svg viewBox=\"0 0 1180 620\" width=\"100%\" role=\"img\" aria-label=\"Curvature and throughput over game time\">
<text x=\"40\" y=\"28\">F(t) — geometric stress</text><polyline class=\"f\" points=\"{html.escape(f_points)}\"/>
<line class=\"grid\" x1=\"40\" y1=\"275\" x2=\"1140\" y2=\"275\"/>
<text x=\"40\" y=\"313\">credited throughput(t) — proposal-owned production</text><polyline class=\"t\" points=\"{html.escape(t_points)}\"/>
<line class=\"grid\" x1=\"40\" y1=\"560\" x2=\"1140\" y2=\"560\"/>
</svg><p>Reward is −ΔF only when credited throughput does not fall.</p></body></html>"""
        self.dashboard_path.write_text(body, encoding="utf-8")

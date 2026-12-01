from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any

from PIL import Image

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from render_recoverability_tool_v0_1 import RenderPacketSpec, save_render_packet
from render_style_v0_1 import build_grid_montage, render_composite, render_quad_panel


PIE_ROOT = Path(__file__).resolve().parents[2]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v1_1_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_recurrent_epoch_family_v1_1_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_CYCLE_1_RECURRENT_EPOCH_FAMILY_v0_1.md"
MONTAGE_OUT = OUT_DIR / "cycle_1_recurrent_epoch_family_v1_1_v0_1.png"
GIF_OUT = OUT_DIR / "cycle_1_recurrent_epoch_family_v1_1_v0_1.gif"
EPOCHS_DIR = OUT_DIR / "epochs"

GRID = 48
STEPS_PER_EPOCH = 18
EPOCHS = 10
SCALE = 5
TOL_FULL = 1e-10
LATE_WINDOW = 4


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_1", path)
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


def copy_field(field: list[list[float]]) -> list[list[float]]:
    return [row[:] for row in field]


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
            spiral = 0.5 + 0.5 * math.sin((x + 2 * y) / 6.0)
            selected[y][x] = clamp(0.10 + 0.35 * math.exp(-8.0 * r2) + 0.08 * spiral)
            interface[y][x] = clamp(0.02 + 0.04 * math.cos((x - y) / 7.0) ** 2)
            reservoir[y][x] = clamp(0.06 + 0.10 * math.sin((x * y + 3) / 37.0) ** 2)
    return selected, interface, reservoir


def evolve_epoch(
    operator: Any,
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
) -> tuple[list[list[float]], list[list[float]], list[list[float]], dict[str, float]]:
    q_history: list[float] = []
    lambda_history: list[float] = []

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
                q_history.append(lam_pack.q_q)
                lambda_history.append(lam_pack.lam_eff_read)

                next_selected[y][x] = clamp(
                    0.60 * selected[y][x]
                    + 0.26 * mean_selected
                    + 0.10 * (1.0 / lam_pack.lam_eff_read)
                    - 0.10 * next_interface[y][x]
                    + 0.08 * next_reservoir[y][x]
                )

        selected, interface, reservoir = next_selected, next_interface, next_reservoir

    return selected, interface, reservoir, {
        "q_q_mean": sum(q_history) / len(q_history),
        "lambda_eff_mean": sum(lambda_history) / len(lambda_history),
    }


def carry_epoch(
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
) -> tuple[list[list[float]], list[list[float]], list[list[float]], float]:
    next_selected = make_grid()
    next_interface = make_grid()
    next_reservoir = make_grid()
    residue_mass = 0.0

    for y in range(GRID):
        for x in range(GRID):
            mean_selected = neighborhood_mean(selected, y, x)
            grad_selected = local_gradient(selected, y, x)
            grad_reservoir = local_gradient(reservoir, y, x)
            residue = abs(selected[y][x] - mean_selected) + interface[y][x] + reservoir[y][x] + 0.25 * grad_reservoir
            residue_mass += residue

            next_selected[y][x] = clamp(
                0.82 * selected[y][x]
                + 0.08 * reservoir[y][x]
                + 0.06 * interface[y][x]
                - 0.04 * grad_selected
            )
            next_interface[y][x] = clamp(
                0.78 * interface[y][x]
                + 0.14 * residue
                + 0.04 * reservoir[y][x]
            )
            next_reservoir[y][x] = clamp(
                0.86 * reservoir[y][x]
                + 0.08 * interface[y][x]
                + 0.03 * residue
            )

    residue_mass /= float(GRID * GRID)
    return next_selected, next_interface, next_reservoir, residue_mass


def summarize(field: list[list[float]]) -> tuple[float, float, float]:
    values = [value for row in field for value in row]
    return min(values), sum(values) / len(values), max(values)


def full_state_distance(
    left: tuple[list[list[float]], list[list[float]], list[list[float]]],
    right: tuple[list[list[float]], list[list[float]], list[list[float]]],
) -> float:
    total = 0.0
    count = 0
    for left_field, right_field in zip(left, right):
        for y in range(GRID):
            for x in range(GRID):
                total += abs(left_field[y][x] - right_field[y][x])
                count += 1
    return total / count


def pick_representative_epoch(epoch_records: list[dict[str, Any]]) -> int:
    late_records = epoch_records[-LATE_WINDOW:]
    mean_selected = sum(record["selected_mean"] for record in late_records) / len(late_records)
    mean_q = sum(record["q_q_mean"] for record in late_records) / len(late_records)
    mean_lambda = sum(record["lambda_eff_mean"] for record in late_records) / len(late_records)
    best_epoch = late_records[0]["epoch"]
    best_distance = float("inf")
    for record in late_records:
        distance = (
            (record["selected_mean"] - mean_selected) ** 2
            + (record["q_q_mean"] - mean_q) ** 2
            + (record["lambda_eff_mean"] - mean_lambda) ** 2
        ) ** 0.5
        if distance < best_distance:
            best_distance = distance
            best_epoch = record["epoch"]
    return best_epoch


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV11()
    selected, interface, reservoir = seed_fields()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    EPOCHS_DIR.mkdir(parents=True, exist_ok=True)

    epoch_records: list[dict[str, Any]] = []
    panel_images: list[Image.Image] = []
    gif_images: list[Image.Image] = []
    previous_state: tuple[list[list[float]], list[list[float]], list[list[float]]] | None = None
    observable_means: list[float] = []
    q_means: list[float] = []
    epoch_states: list[dict[str, Any]] = []

    for epoch_idx in range(1, EPOCHS + 1):
        selected, interface, reservoir, dynamic_stats = evolve_epoch(operator, selected, interface, reservoir)
        _, sel_mean, _ = summarize(selected)
        _, int_mean, _ = summarize(interface)
        _, res_mean, _ = summarize(reservoir)
        current_state = (selected, interface, reservoir)
        full_distance = None if previous_state is None else full_state_distance(previous_state, current_state)
        observable_means.append(sel_mean)
        q_means.append(dynamic_stats["q_q_mean"])

        composite_image = render_composite(selected, interface, reservoir, SCALE, f"epoch {epoch_idx}")
        panel_image = render_quad_panel(selected, interface, reservoir, SCALE, f"epoch {epoch_idx}")
        composite_path = EPOCHS_DIR / f"epoch_{epoch_idx:02d}_composite.png"
        panel_path = EPOCHS_DIR / f"epoch_{epoch_idx:02d}_panel.png"
        composite_image.save(composite_path)
        panel_image.save(panel_path)
        panel_images.append(panel_image)
        gif_images.append(composite_image)
        epoch_states.append(
            {
                "epoch": epoch_idx,
                "label": f"epoch {epoch_idx}",
                "selected": copy_field(selected),
                "interface": copy_field(interface),
                "reservoir": copy_field(reservoir),
            }
        )

        epoch_records.append(
            {
                "epoch": epoch_idx,
                "selected_mean": sel_mean,
                "interface_mean": int_mean,
                "reservoir_mean": res_mean,
                "q_q_mean": dynamic_stats["q_q_mean"],
                "lambda_eff_mean": dynamic_stats["lambda_eff_mean"],
                "full_distance_from_prev": full_distance,
                "observable_signature": [
                    round(sel_mean, 6),
                    round(dynamic_stats["q_q_mean"], 6),
                    round(dynamic_stats["lambda_eff_mean"], 6),
                ],
                "composite_png": str(composite_path),
                "panel_png": str(panel_path),
            }
        )

        previous_state = current_state
        selected, interface, reservoir, residue_mass = carry_epoch(selected, interface, reservoir)
        epoch_records[-1]["carried_residue_mass"] = residue_mass

    build_grid_montage(panel_images, columns=5).save(MONTAGE_OUT)
    if gif_images:
        gif_images[0].save(
            GIF_OUT,
            save_all=True,
            append_images=gif_images[1:],
            duration=260,
            loop=0,
            optimize=False,
        )

    full_distances = [record["full_distance_from_prev"] for record in epoch_records if record["full_distance_from_prev"] is not None]
    observable_band = max(observable_means) - min(observable_means)
    q_q_band = max(q_means) - min(q_means)
    exact_identity_found = any(distance is not None and distance <= TOL_FULL for distance in full_distances)
    nonidentity_supported = (not exact_identity_found) and bool(full_distances) and min(full_distances) > 0.0

    late_records = epoch_records[-LATE_WINDOW:]
    late_selected = [record["selected_mean"] for record in late_records]
    late_q = [record["q_q_mean"] for record in late_records]
    late_distances = [record["full_distance_from_prev"] for record in late_records if record["full_distance_from_prev"] is not None]
    late_observable_band = max(late_selected) - min(late_selected)
    late_q_band = max(late_q) - min(late_q)
    late_family_recurrence = late_observable_band <= 0.01 and late_q_band <= 0.08
    tail_contraction = all(late_distances[i] > late_distances[i + 1] for i in range(len(late_distances) - 1)) if len(late_distances) >= 2 else False
    representative_epoch = pick_representative_epoch(epoch_records)
    representative_record = next(record for record in epoch_records if record["epoch"] == representative_epoch)
    representative_state = next(state for state in epoch_states if state["epoch"] == representative_epoch)

    montage_packet = save_render_packet(
        OUT_DIR / "visual_packets" / "cycle_1_recurrent_epoch_family_montage_packet",
        RenderPacketSpec(
            packet_id="cycle_1_recurrent_epoch_family_montage_packet",
            question="Does the recurrent epoch family show nonidentity with late-family recurrence, and how do the selected/interface/reservoir faces persist across epochs?",
            visual_object_class="render-only diagnostic",
            representative_rule="All 10 deterministic epoch states are shown; the montage is representative because it is regenerated from the exact epoch payloads and the late-family bands determine recurrence rather than exact identity.",
            operator_name="PIE_v1_1_recurrent_epoch_family",
            operator_path=str(Path(__file__).resolve()),
            operator_equations=(
                "I_{t+1}=0.70I_t+0.18ā‡_{loc}S_t+0.08|S_t-SĢ„_t|+0.04R_t",
                "R_{t+1}=0.88R_t+0.07 max(0,I_{t+1}-0.5ā‡_{loc}I_t)+0.05I_t",
                "S'_{epoch}=0.82S+0.08R+0.06I-0.04ā‡_{loc}S",
                "I'_{epoch}=0.78I+0.14Ļ+0.04R,  R'_{epoch}=0.86R+0.08I+0.03Ļ",
            ),
            wrong_faces=(
                "Montage treated as accepted state",
                "Late-family recurrence collapsed into exact identity",
                "Representative epoch mistaken for the whole family",
                "Diagnostic render treated as proof without payload and audit",
            ),
            source_refs=(
                str(Path(__file__).resolve()),
                str(OPERATOR_PATH),
                str(THIS_DIR / "render_style_v0_1.py"),
                str(THIS_DIR / "render_recoverability_tool_v0_1.py"),
                str(PIE_ROOT.parent / "PIE_0.2" / "updates" / "VISUAL_RECOVERABILITY_PACKET_UPDATE_2026_06_28.md"),
                str(PIE_ROOT.parent / "PIE_0.2" / "QUARANTINE" / "18_triad_face_renders" / "README.md"),
            ),
            next_pressure=(
                "compare late-family recurrence against survey-facing lanes",
                "test whether representative epoch survives added anomaly pressure",
            ),
            render_kind="grid_montage",
            payload={
                "items": epoch_states,
                "scale": SCALE,
                "columns": 5,
                "late_window": LATE_WINDOW,
                "late_observable_band": late_observable_band,
                "late_q_q_band": late_q_band,
                "representative_epoch": representative_epoch,
            },
            visible_lines=(
                "Q: nonidentity with late-family recurrence across epochs?",
                f"repr: all 10 epochs; late-family window={LATE_WINDOW}; representative epoch={representative_epoch}",
                f"late bands: obs={late_observable_band:.6f}; q_Q={late_q_band:.6f}",
                "wrong face: montage != state; recurrence != exact replay",
            ),
        ),
    )

    representative_packet = save_render_packet(
        OUT_DIR / "visual_packets" / "cycle_1_representative_epoch_panel_packet",
        RenderPacketSpec(
            packet_id="cycle_1_representative_epoch_panel_packet",
            question="Which epoch best represents the stabilized late recurrent family under the current CA dynamics?",
            visual_object_class="recovery-face image",
            representative_rule="Choose the late epoch minimizing Euclidean distance to the late-family centroid in (selected_mean, q_Q_mean, Lambda_eff_mean).",
            operator_name="PIE_v1_1_representative_epoch_selector",
            operator_path=str(Path(__file__).resolve()),
            operator_equations=(
                "d(e)=||(S_e,q_e,Lambda_e)-(SĢ„_late,qĢ„_late,LambdaĢ„_late)||_2",
                "e_rep=argmin_{e in late} d(e)",
            ),
            wrong_faces=(
                "Representative epoch promoted to exact identity",
                "Panel treated as payload",
                "Late-family centroid criterion omitted from interpretation",
            ),
            source_refs=(
                str(Path(__file__).resolve()),
                str(OPERATOR_PATH),
                str(THIS_DIR / "render_style_v0_1.py"),
                str(THIS_DIR / "render_recoverability_tool_v0_1.py"),
                str(PIE_ROOT.parent / "PIE_0.2" / "updates" / "VISUAL_RECOVERABILITY_PACKET_UPDATE_2026_06_28.md"),
            ),
            next_pressure=(
                "place representative epoch against H0 / S8 / baryon survey compares",
            ),
            render_kind="quad_panel",
            payload={
                "selected": representative_state["selected"],
                "interface": representative_state["interface"],
                "reservoir": representative_state["reservoir"],
                "scale": SCALE,
                "label": f"representative epoch {representative_epoch}",
                "representative_epoch": representative_epoch,
                "selected_mean": representative_record["selected_mean"],
                "q_q_mean": representative_record["q_q_mean"],
                "lambda_eff_mean": representative_record["lambda_eff_mean"],
            },
            visible_lines=(
                "Q: which epoch best represents the late recurrent family?",
                f"repr: epoch {representative_epoch} by late-family centroid in (selected_mean,q_Q,Lambda_eff)",
                f"selected_mean={representative_record['selected_mean']:.6f}; q_Q={representative_record['q_q_mean']:.6f}; Lambda_eff={representative_record['lambda_eff_mean']:.6f}",
                "wrong face: representative epoch != exact replay",
            ),
        ),
    )

    return {
        "schema": "pie_v1_1_cycle_1_recurrent_epoch_family_v0_1",
        "core_version": operator.core_version,
        "epochs": EPOCHS,
        "steps_per_epoch": STEPS_PER_EPOCH,
        "observable_band": observable_band,
        "q_q_band": q_q_band,
        "late_window": LATE_WINDOW,
        "late_observable_band": late_observable_band,
        "late_q_q_band": late_q_band,
        "exact_identity_found": exact_identity_found,
        "late_family_recurrence": late_family_recurrence,
        "tail_contraction": tail_contraction,
        "nonidentity_supported": nonidentity_supported,
        "min_full_distance": min(full_distances) if full_distances else None,
        "max_full_distance": max(full_distances) if full_distances else None,
        "representative_epoch": representative_epoch,
        "epoch_records": epoch_records,
        "montage_png": str(MONTAGE_OUT),
        "gif": str(GIF_OUT),
        "render_packets": {
            "montage_packet": montage_packet,
            "representative_epoch_packet": representative_packet,
        },
        "resolved_statement": "The recurrent epoch family now exports readable per-epoch panels inside recoverability packets under PIE_v1.1 while preserving nonidentity with late-family recurrence.",
    }


def render_md(receipt: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# PIE_V1_1_CYCLE_1_RECURRENT_EPOCH_FAMILY_v0_1",
            "",
            r"\[",
            rf"\operatorname{{ObsBand}}={receipt['observable_band']:.6f},\qquad \operatorname{{q_QBand}}={receipt['q_q_band']:.6f}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{LateObsBand}}={receipt['late_observable_band']:.6f},\qquad \operatorname{{Lateq_QBand}}={receipt['late_q_q_band']:.6f}",
            r"\]",
            "",
            f"- representative_epoch: {receipt['representative_epoch']}",
            f"- montage_png: `{receipt['montage_png']}`",
            f"- gif: `{receipt['gif']}`",
            f"- montage_packet: `{receipt['render_packets']['montage_packet']['packet_root']}`",
            f"- representative_epoch_packet: `{receipt['render_packets']['representative_epoch_packet']['packet_root']}`",
            f"- resolved_statement: {receipt['resolved_statement']}",
        ]
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()



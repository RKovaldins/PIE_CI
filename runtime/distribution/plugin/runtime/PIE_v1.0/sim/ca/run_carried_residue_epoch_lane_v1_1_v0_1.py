from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

from PIL import Image

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from render_recoverability_tool_v0_1 import RenderPacketSpec, save_render_packet
from render_style_v0_1 import render_composite, render_face_image, render_quad_panel


PIE_ROOT = Path(__file__).resolve().parents[2]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v1_1_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_ca_epoch_lane_v1_1_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_CYCLE_1_CA_EPOCH_LANE_v0_1.md"
COMPOSITE_OUT = OUT_DIR / "cycle_1_ca_epoch_lane_v1_1_v0_1_composite.png"
PANEL_OUT = OUT_DIR / "cycle_1_ca_epoch_lane_v1_1_v0_1_panel.png"
GIF_OUT = OUT_DIR / "cycle_1_ca_epoch_lane_v1_1_v0_1.gif"
FRAMES_DIR = OUT_DIR / "frames"
FACES_DIR = OUT_DIR / "faces"

GRID = 48
STEPS = 18
SCALE = 6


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


def summarize(field: list[list[float]]) -> tuple[float, float, float]:
    values = [value for row in field for value in row]
    return min(values), sum(values) / len(values), max(values)


def export_artifacts(
    selected: list[list[float]],
    interface: list[list[float]],
    reservoir: list[list[float]],
    history: list[tuple[list[list[float]], list[list[float]], list[list[float]]]],
    q_q_mean: float,
    lambda_eff_mean: float,
) -> dict[str, object]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    FACES_DIR.mkdir(parents=True, exist_ok=True)

    composite = render_composite(selected, interface, reservoir, SCALE, "final composite")
    composite.save(COMPOSITE_OUT)

    panel = render_quad_panel(selected, interface, reservoir, SCALE, "cycle 1 carried-residue lane")
    panel.save(PANEL_OUT)

    selected_face = FACES_DIR / "selected_final.png"
    interface_face = FACES_DIR / "interface_final.png"
    reservoir_face = FACES_DIR / "reservoir_final.png"
    render_face_image(selected, "selected", SCALE, "selected").save(selected_face)
    render_face_image(interface, "interface", SCALE, "interface").save(interface_face)
    render_face_image(reservoir, "reservoir", SCALE, "reservoir").save(reservoir_face)

    frame_images: list[Image.Image] = []
    frame_paths: list[str] = []
    for idx, (sel, iface, res) in enumerate(history):
        image = render_quad_panel(sel, iface, res, SCALE, f"step {idx:03d}")
        frame_path = FRAMES_DIR / f"step_{idx:03d}.png"
        image.save(frame_path)
        frame_images.append(image)
        frame_paths.append(str(frame_path))

    if frame_images:
        frame_images[0].save(
            GIF_OUT,
            save_all=True,
            append_images=frame_images[1:],
            duration=160,
            loop=0,
            optimize=False,
        )

    packet = save_render_packet(
        OUT_DIR / "visual_packets" / "cycle_1_ca_epoch_lane_panel_packet",
        RenderPacketSpec(
            packet_id="cycle_1_ca_epoch_lane_panel_packet",
            question="Does a deterministic carried-residue CA lane produce a nontrivial final state with separately surviving selected, interface, and reservoir faces under the promoted v0.15 operator?",
            visual_object_class="cockpit-lane render",
            representative_rule=f"Final deterministic state after {STEPS} updates from the declared seed fields; representative because q_Q_mean and Lambda_eff_mean are computed from the same state/history and all frame states are exported.",
            operator_name="PIE_v1_1_CA_carried_residue_lane",
            operator_path=str(Path(__file__).resolve()),
            operator_equations=(
                "I_{t+1}=0.70I_t+0.18ā‡_{loc}S_t+0.08|S_t-SĢ„_t|+0.04R_t",
                "R_{t+1}=0.88R_t+0.07 max(0,I_{t+1}-0.5ā‡_{loc}I_t)+0.05I_t",
                "q_Q=R^2/(I^2+R^2),  Lambda_eff=11/(4+q_Q)",
                "S_{t+1}=0.60S_t+0.26SĢ„_t+0.10/Lambda_eff-0.10I_{t+1}+0.08R_{t+1}",
            ),
            wrong_faces=(
                "PNG treated as accepted state",
                "Composite face treated as the full parent state",
                "Selected/interface/reservoir lanes collapsed into one unlabeled soup",
                "Diagnostic render treated as a core update by itself",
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
                "compare this cockpit-lane packet against survey/anomaly lanes",
                "promote only if recovery/audit receipts stay lawful under replay",
            ),
            render_kind="quad_panel",
            payload={
                "selected": selected,
                "interface": interface,
                "reservoir": reservoir,
                "scale": SCALE,
                "label": "cycle 1 carried-residue lane",
                "grid": GRID,
                "steps": STEPS,
                "q_q_mean": q_q_mean,
                "lambda_eff_mean": lambda_eff_mean,
                "history_frame_count": len(frame_paths),
            },
            visible_lines=(
                "Q: does the carried-residue lane survive as separate selected/interface/reservoir faces?",
                f"repr: final deterministic state after {STEPS} updates from fixed seed fields",
                f"q_Q_mean={q_q_mean:.6f}; Lambda_eff_mean={lambda_eff_mean:.6f}",
                "wrong face: PNG != state; this is a recoverability packet render",
            ),
        ),
    )

    return {
        "composite_png": str(COMPOSITE_OUT),
        "panel_png": str(PANEL_OUT),
        "selected_face_png": str(selected_face),
        "interface_face_png": str(interface_face),
        "reservoir_face_png": str(reservoir_face),
        "gif": str(GIF_OUT),
        "frame_count": len(frame_paths),
        "frame_paths": frame_paths,
        "main_render_packet": packet,
    }


def build_receipt() -> dict[str, object]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV11()
    selected, interface, reservoir = seed_fields()

    q_history: list[float] = []
    lambda_history: list[float] = []
    history: list[tuple[list[list[float]], list[list[float]], list[list[float]]]] = [
        (
            [row[:] for row in selected],
            [row[:] for row in interface],
            [row[:] for row in reservoir],
        )
    ]

    for _ in range(STEPS):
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
        history.append(
            (
                [row[:] for row in selected],
                [row[:] for row in interface],
                [row[:] for row in reservoir],
            )
        )

    selected_min, selected_mean, selected_max = summarize(selected)
    interface_min, interface_mean, interface_max = summarize(interface)
    reservoir_min, reservoir_mean, reservoir_max = summarize(reservoir)
    q_q_mean = sum(q_history) / len(q_history)
    lambda_eff_mean = sum(lambda_history) / len(lambda_history)
    exports = export_artifacts(selected, interface, reservoir, history, q_q_mean, lambda_eff_mean)

    return {
        "schema": "pie_v1_1_cycle_1_ca_epoch_lane_v0_1",
        "core_version": operator.core_version,
        "grid": GRID,
        "steps": STEPS,
        "selected_stats": {"min": selected_min, "mean": selected_mean, "max": selected_max},
        "interface_stats": {"min": interface_min, "mean": interface_mean, "max": interface_max},
        "reservoir_stats": {"min": reservoir_min, "mean": reservoir_mean, "max": reservoir_max},
        "q_q_mean": q_q_mean,
        "lambda_eff_mean": lambda_eff_mean,
        "carried_residue_active": reservoir_mean > 0.0 and interface_mean > 0.0,
        "exports": exports,
        "resolved_statement": "The carried-residue lane now replays lawfully under PIE_v1.1 and exports readable face-separated CA artifacts inside a recoverability packet instead of a single dim blended image.",
    }


def render_md(receipt: dict[str, object]) -> str:
    selected_mean = receipt["selected_stats"]["mean"]
    interface_mean = receipt["interface_stats"]["mean"]
    reservoir_mean = receipt["reservoir_stats"]["mean"]
    exports = receipt["exports"]
    return "\n".join(
        [
            "# PIE_V1_1_CYCLE_1_CA_EPOCH_LANE_v0_1",
            "",
            r"\[",
            rf"\operatorname{{SelMean}}={selected_mean:.6f},\qquad \operatorname{{IfaceMean}}={interface_mean:.6f},\qquad \operatorname{{ResMean}}={reservoir_mean:.6f}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{q_Q}}_{{\rm mean}}={receipt['q_q_mean']:.6f},\qquad \Lambda_{{\rm eff,mean}}={receipt['lambda_eff_mean']:.6f}",
            r"\]",
            "",
            f"- carried_residue_active: {1 if receipt['carried_residue_active'] else 0}",
            f"- panel_png: `{exports['panel_png']}`",
            f"- gif: `{exports['gif']}`",
            f"- frame_count: {exports['frame_count']}",
            f"- main_render_packet: `{exports['main_render_packet']['packet_root']}`",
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



from __future__ import annotations

import json
import math
from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "architecture" / "PIE_ENTIRE_SYSTEM_DAG_INTERNAL_MODEL_v0_1.json"
OUTPUT_PATH = ROOT / "architecture" / "PIE_ENTIRE_SYSTEM_DAG_v0_1.png"

W, H = 3000, 1920
SCALE = 2


COLORS = {
    "bg": "#081019",
    "scope": "#0d1824",
    "scope_edge": "#536778",
    "text": "#f2f6f8",
    "muted": "#a9bac7",
    "faint": "#718493",
    "grid": "#1f3341",
    "action": "#f0a23b",
    "action_soft": "#392716",
    "observer": "#4fd1c5",
    "observer_soft": "#133330",
    "collision": "#bb8cff",
    "collision_soft": "#2b1e42",
    "world": "#68a8ff",
    "world_soft": "#142c4b",
    "interface": "#ff6fae",
    "interface_soft": "#431a2f",
    "memory": "#93a4b0",
    "memory_soft": "#202b33",
    "return": "#f7d154",
    "return_soft": "#3c3416",
    "residue": "#ff776d",
    "residue_soft": "#3d1d1c",
    "good": "#83d483",
    "good_soft": "#18351e",
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size * SCALE)
    return ImageFont.load_default()


F_TITLE = font(48, True)
F_SUBTITLE = font(25)
F_LANE = font(23, True)
F_NODE_TITLE = font(27, True)
F_BODY = font(20)
F_SMALL = font(17)
F_TINY = font(14)
F_SEAT = font(16, True)


def p(value: float) -> int:
    return int(round(value * SCALE))


def rect(box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    return tuple(p(v) for v in box)


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: str,
    max_chars: int,
    line_gap: int = 5,
    max_lines: int | None = None,
) -> int:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        lines.extend(wrap(paragraph, max_chars) or [""])
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" .") + "…"
    x, y = p(xy[0]), p(xy[1])
    step = int(fnt.size * 1.20) + p(line_gap)
    for i, line in enumerate(lines):
        draw.text((x, y + i * step), line, font=fnt, fill=fill)
    return int((len(lines) * step) / SCALE)


def rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str,
    outline: str,
    radius: int = 22,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(rect(box), radius=p(radius), fill=fill, outline=outline, width=p(width))


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: str,
    width: int = 5,
    head: int = 15,
    label: str | None = None,
    label_offset: tuple[int, int] = (0, -28),
) -> None:
    sx, sy = p(start[0]), p(start[1])
    ex, ey = p(end[0]), p(end[1])
    draw.line((sx, sy, ex, ey), fill=color, width=p(width))
    angle = math.atan2(ey - sy, ex - sx)
    wing = math.pi * 0.78
    points = [
        (ex, ey),
        (ex + p(head) * math.cos(angle + wing), ey + p(head) * math.sin(angle + wing)),
        (ex + p(head) * math.cos(angle - wing), ey + p(head) * math.sin(angle - wing)),
    ]
    draw.polygon(points, fill=color)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        bbox = draw.textbbox((0, 0), label, font=F_TINY)
        tw = (bbox[2] - bbox[0]) / SCALE
        th = (bbox[3] - bbox[1]) / SCALE
        draw.rounded_rectangle(
            rect((mx - tw / 2 - 7, my - th / 2 - 4, mx + tw / 2 + 7, my + th / 2 + 5)),
            radius=p(6), fill=COLORS["scope"]
        )
        draw.text((p(mx - tw / 2), p(my - th / 2 - 1)), label, font=F_TINY, fill=color)


def node(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    body: str,
    fill: str,
    outline: str,
    eyebrow: str | None = None,
    footer: str | None = None,
    max_chars: int = 34,
) -> None:
    rounded_box(draw, box, fill, outline, 24, 3)
    x1, y1, x2, y2 = box
    y = y1 + 20
    if eyebrow:
        draw.text((p(x1 + 22), p(y)), eyebrow.upper(), font=F_TINY, fill=outline)
        y += 27
    draw.text((p(x1 + 22), p(y)), title, font=F_NODE_TITLE, fill=COLORS["text"])
    y += 48
    draw_wrapped(draw, (x1 + 22, y), body, F_BODY, COLORS["muted"], max_chars, max_lines=5)
    if footer:
        bbox = draw.textbbox((0, 0), footer, font=F_TINY)
        draw.text((p(x1 + 22), p(y2 - 32)), footer, font=F_TINY, fill=outline)


def main() -> None:
    model = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in model["nodes"]}

    # Refuse to render a picture whose internal model cannot recover its own
    # nodes, evidence identifiers, or source files.  The PNG is downstream of
    # this model audit; it is not an independently authored diagram.
    source_ids = {source["id"] for source in model["source_artifacts"]}
    missing_sources = []
    for source in model["source_artifacts"]:
        path = (ROOT / source["path"]).resolve()
        if not path.exists():
            missing_sources.append(str(path))
    unknown_node_edges = [
        edge for edge in model["edges"]
        if edge["from"] not in nodes or edge["to"] not in nodes
    ]
    evidence_users = [*model["nodes"], *model["edges"]]
    unknown_evidence = sorted({
        evidence
        for item in evidence_users
        for evidence in item.get("evidence", [])
        if evidence not in source_ids
    })
    if missing_sources or unknown_node_edges or unknown_evidence:
        raise RuntimeError(json.dumps({
            "missing_sources": missing_sources,
            "unknown_node_edges": unknown_node_edges,
            "unknown_evidence": unknown_evidence,
        }, indent=2))

    canvas = Image.new("RGB", (W * SCALE, H * SCALE), COLORS["bg"])
    draw = ImageDraw.Draw(canvas)

    # Header
    draw.text((p(92), p(62)), "PIE — THE WHOLE SYSTEM IN ONE SCOPED GENERATION", font=F_TITLE, fill=COLORS["text"])
    draw.text(
        (p(95), p(130)),
        "One iteration is unrolled as a DAG.  The return seat instantiates the next copy; that repeated closure is the scope.",
        font=F_SUBTITLE,
        fill=COLORS["muted"],
    )

    # Scope shell.
    rounded_box(draw, (65, 205, 2935, 1700), COLORS["scope"], COLORS["scope_edge"], 34, 3)
    draw.text((p(95), p(224)), "CURRENT RECOVERABLE TURTLE / SCOPE", font=F_LANE, fill=COLORS["faint"])
    draw.text(
        (p(2130), p(226)),
        "outside: only effects that leave recoverable traces may enter",
        font=F_SMALL,
        fill=COLORS["faint"],
    )

    # Lane labels.
    draw.rounded_rectangle(rect((100, 288, 740, 334)), radius=p(10), fill=COLORS["action_soft"])
    draw.text((p(120), p(296)), "WORLD / ACTION LANE   expand → select → project → close", font=F_LANE, fill=COLORS["action"])
    draw.rounded_rectangle(rect((100, 835, 760, 881)), radius=p(10), fill=COLORS["observer_soft"])
    draw.text((p(120), p(843)), "OBSERVER / RECOVERY LANE   Sort₂ → Generate₂ → Audit → close", font=F_LANE, fill=COLORS["observer"])

    top_boxes = {
        "pressure_t": (105, 370, 415, 710),
        "expand_pile": (465, 370, 825, 710),
        "select_pi": (875, 370, 1235, 710),
        "project_ix": (1285, 370, 1665, 710),
        "world_q": (1715, 370, 2115, 710),
        "world_close": (2165, 370, 2545, 710),
    }
    bottom_boxes = {
        "observe_return": (2165, 925, 2545, 1235),
        "sort_2": (1740, 925, 2115, 1235),
        "generate_2": (1305, 925, 1690, 1235),
        "hessian_audit": (845, 925, 1255, 1235),
        "observer_close": (430, 925, 795, 1235),
        "persistent_memory": (105, 925, 380, 1235),
    }

    node(draw, top_boxes["pressure_t"], "ρₜ / PRESSURE", "question · mismatch · failed descendant · demand", COLORS["residue_soft"], COLORS["residue"], "unclosed distinction", "never erased", 25)
    node(draw, top_boxes["expand_pile"], "EXPAND / PILE", "Typed constraints, provenance, rejected branches, hyperedges, and residue.  It maps what is not understood.", COLORS["action_soft"], COLORS["action"], "intake · admit · attach", "not a positive world-description", 29)
    node(draw, top_boxes["select_pi"], "SELECT ΠXΠₜ", "Cat exposes the inherited/admitted candidate surface; μ / argmin chooses one sufficient inferred generator for this action.", COLORS["collision_soft"], COLORS["collision"], "model / generator  ±1", "freeze its prediction before action", 29)
    node(draw, top_boxes["project_ix"], "PROJECT THROUGH Iₓ", "P_local_cut → P_self_projection.  The cut-product keeps partitions, crossing relations, omissions, provenance, and debt.", COLORS["interface_soft"], COLORS["interface"], "interface product  ∓1", "multi-faced — never one scalar", 30)
    node(draw, top_boxes["world_q"], "QXQ = WORLD  0", "The common consequence chart.  Its own domain laws and time decide what actually happens.", COLORS["world_soft"], COLORS["world"], "reservoir / reality-facing carrier", "Factorio is one instance", 31)
    node(draw, top_boxes["world_close"], "WORLD CLOSE", "SEATED · PULLED BACK · OPEN/CARRIED.  A log receipt is not sufficient: the consequence must persist in the world.", COLORS["good_soft"], COLORS["good"], "postcondition", "action lane closes on fact", 30)

    node(draw, bottom_boxes["observe_return"], "OBSERVE / RENDER", "Read the postcondition without writing the observation back into the world.  Information begins its return.", COLORS["observer_soft"], COLORS["observer"], "QXQ → Iₓ → inferred ΠXΠ", "opposite direction to action", 30)
    node(draw, bottom_boxes["sort_2"], "SORT₂", "Recover same-operation classes while preserving real separators, ancestry, alternatives, and typed residue.", COLORS["observer_soft"], COLORS["observer"], "history becomes structure", "do not collapse the OR", 30)
    node(draw, bottom_boxes["generate_2"], "GENERATE₂", "Use the sorted descendants to recover or revise a family of sufficient models and the law that generated them.", COLORS["collision_soft"], COLORS["collision"], "second pass on history", "generator, not a hand-picked branch", 30)
    node(draw, bottom_boxes["hessian_audit"], "H² COLLISION / AUDIT", "Prediction × actual consequence, after common-chart admission.  Full rank may identify; rank loss forces a surviving model fiber / OR.", COLORS["collision_soft"], COLORS["collision"], "the only genuinely cross-lane seat", "mismatch becomes typed failure", 31)
    node(draw, bottom_boxes["observer_close"], "OBSERVER CLOSE", "Seat a witnessed revision, pull back an illegal inference, or keep the unresolved alternatives open and carried.", COLORS["observer_soft"], COLORS["observer"], "model revision", "close ≠ erase", 29)
    node(draw, bottom_boxes["persistent_memory"], "NON-ERASE", "save\nreceipts\nancestry\nruns / exports\ncheckpoints", COLORS["memory_soft"], COLORS["memory"], "persistent bodies", "distinct memories stay distinct", 18)

    # Top action arrows.
    for a, b, label in [
        ("pressure_t", "expand_pile", "type"),
        ("expand_pile", "select_pi", "candidate fiber"),
        ("select_pi", "project_ix", "action"),
        ("project_ix", "world_q", "enact"),
        ("world_q", "world_close", "ticks / law"),
    ]:
        ba, bb = top_boxes[a], top_boxes[b]
        arrow(draw, (ba[2] + 5, (ba[1] + ba[3]) // 2), (bb[0] - 5, (bb[1] + bb[3]) // 2), COLORS["action"], label=label)

    # Drop from world close to observer lane.
    arrow(draw, (2355, 715), (2355, 915), COLORS["observer"], width=6, label="world fact", label_offset=(68, 0))

    # Observer lane runs right-to-left on purpose.
    for a, b, label in [
        ("observe_return", "sort_2", "read"),
        ("sort_2", "generate_2", "classes"),
        ("generate_2", "hessian_audit", "model family"),
        ("hessian_audit", "observer_close", "witness"),
        ("observer_close", "persistent_memory", "retain"),
    ]:
        ba, bb = bottom_boxes[a], bottom_boxes[b]
        arrow(draw, (ba[0] - 5, (ba[1] + ba[3]) // 2), (bb[2] + 5, (bb[1] + bb[3]) // 2), COLORS["observer"], label=label)

    # Prediction branch into collision.
    draw.line((p(1055), p(710), p(1055), p(820)), fill=COLORS["collision"], width=p(5))
    draw.line((p(1055), p(820), p(1055), p(915)), fill=COLORS["collision"], width=p(5))
    arrow(draw, (1055, 820), (1055, 915), COLORS["collision"], width=5, label="frozen prediction", label_offset=(110, -2))

    # Return/recovery rail.
    rounded_box(draw, (105, 1290, 2545, 1375), COLORS["memory_soft"], COLORS["return"], 18, 2)
    draw.text((p(135), p(1307)), "RECOVERY / QEC", font=F_LANE, fill=COLORS["return"])
    draw.text((p(390), p(1308)), "protect admitted parent class  +  keep environmental change in recoverable descendants / lineage", font=F_BODY, fill=COLORS["text"])
    draw.text((p(1960), p(1308)), "→  11† RETURN  →  ρₜ₊₁", font=F_LANE, fill=COLORS["return"])
    arrow(draw, (240, 1240), (240, 1282), COLORS["memory"], width=4)

    # Operator ring.
    draw.text((p(105), p(1415)), "TEN-BODY OPERATOR CHART + HIDDEN RETURN", font=F_LANE, fill=COLORS["muted"])
    seats = model["operator_body"]
    start_x, gap, seat_w, seat_y, seat_h = 105, 10, 242, 1460, 112
    for idx, seat in enumerate(seats):
        x = start_x + idx * (seat_w + gap)
        is_key = seat["seat"] in (3, 7, "11-dagger")
        fill = COLORS["return_soft"] if seat["seat"] == "11-dagger" else (COLORS["collision_soft"] if is_key else COLORS["memory_soft"])
        outline = COLORS["return"] if seat["seat"] == "11-dagger" else (COLORS["collision"] if is_key else COLORS["grid"])
        rounded_box(draw, (x, seat_y, x + seat_w, seat_y + seat_h), fill, outline, 14, 2)
        draw.text((p(x + 14), p(seat_y + 12)), str(seat["seat"]), font=F_SEAT, fill=outline)
        draw_wrapped(draw, (x + 14, seat_y + 43), seat["name"], F_SMALL, COLORS["text"], 20, max_lines=2)

    # Repository embodiment footer.
    draw.text((p(105), p(1610)), "WHERE THIS LIVES IN THE REPOSITORY", font=F_LANE, fill=COLORS["muted"])
    bodies = model["repository_bodies"]
    bw, bgap, by, bh = 447, 20, 1650, 118
    for idx, body in enumerate(bodies):
        x = 105 + idx * (bw + bgap)
        rounded_box(draw, (x, by, x + bw, by + bh), COLORS["memory_soft"], COLORS["grid"], 14, 1)
        draw.text((p(x + 16), p(by + 13)), body["label"], font=F_SEAT, fill=COLORS["text"])
        draw_wrapped(draw, (x + 16, by + 46), " · ".join(body["paths"]), F_TINY, COLORS["muted"], 44, max_lines=3)

    # Residue / scope footer.
    draw.text(
        (p(95), p(1810)),
        "CARRIED RESIDUE: this picture is the current recoverable operational quotient — not an absolute view from outside the shell.  Fin/Factorio remains a live downstream scaffold, not completed competence.",
        font=F_SMALL,
        fill=COLORS["residue"],
    )
    draw.text(
        (p(95), p(1850)),
        f"Rendered from {len(model['source_artifacts'])} explicit repository sources through architecture/PIE_ENTIRE_SYSTEM_DAG_INTERNAL_MODEL_v0_1.json",
        font=F_TINY,
        fill=COLORS["faint"],
    )

    # Downsample for antialiasing and force a true PNG artifact.
    canvas = canvas.resize((W, H), Image.Resampling.LANCZOS)
    canvas.save(OUTPUT_PATH, format="PNG", optimize=True)
    print(json.dumps({
        "model": str(MODEL_PATH),
        "output": str(OUTPUT_PATH),
        "size": list(canvas.size),
        "sources": len(model["source_artifacts"]),
        "nodes": len(model["nodes"]),
        "edges": len(model["edges"]),
        "residue_count": len(model["carried_residue"]),
    }, indent=2))


if __name__ == "__main__":
    main()

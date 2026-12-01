from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any


RUN_DATE = "2026-08-04"


def load_module(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def stable_json_text(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, data: dict[str, Any]) -> None:
    write_text(path, stable_json_text(data))


def stage_1_deep_abstraction_event() -> dict[str, Any]:
    return {
        "width": 1760,
        "height": 1080,
        "title": "01 deep abstraction: local perturbation event",
        "subtitle": "The strict event is already seated at the abstract level: one residue class, one threshold, one organizer seat, one local field reorganization.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1640, "height": 820, "title": "abstract event chain", "state": "open"},
            {"kind": "panel", "x": 150, "y": 320, "width": 240, "height": 140, "title": "same residue class", "state": "open"},
            {"kind": "closed_mark", "cx": 270, "cy": 395, "r": 24, "state": "forced", "label": "rho"},
            {"kind": "panel", "x": 480, "y": 320, "width": 260, "height": 140, "title": "mobility / pinning threshold", "state": "open"},
            {"kind": "closed_mark", "cx": 610, "cy": 395, "r": 24, "state": "candidate", "label": "tau*"},
            {"kind": "panel", "x": 830, "y": 320, "width": 250, "height": 140, "title": "fixed organizer seat", "state": "open"},
            {"kind": "closed_mark", "cx": 955, "cy": 395, "r": 24, "state": "forced", "label": "seat"},
            {"kind": "panel", "x": 1170, "y": 320, "width": 330, "height": 140, "title": "local field reorganization", "state": "open"},
            {"kind": "closed_mark", "cx": 1335, "cy": 395, "r": 24, "state": "forced", "label": "reorg"},
            {"kind": "line", "x1": 294, "y1": 395, "x2": 456, "y2": 395, "state": "forced"},
            {"kind": "line", "x1": 634, "y1": 395, "x2": 806, "y2": 395, "state": "forced"},
            {"kind": "line", "x1": 979, "y1": 395, "x2": 1146, "y2": 395, "state": "forced"},
            {"kind": "panel", "x": 260, "y": 630, "width": 1240, "height": 100, "title": "event claim", "state": "open"},
            {"kind": "note", "x": 315, "y": 685, "text": "perturbation becomes a local reorg when the carried wound defines one privileged organizer seat inside the carrier", "cls": "label", "max_chars": 132, "line_height": 22},
            {"kind": "panel", "x": 290, "y": 810, "width": 1180, "height": 70, "title": "backtrace question", "state": "open"},
            {"kind": "band", "x1": 360, "x2": 1400, "y_top": 843, "y_bottom": 860, "state": "forced", "label": "what physical/conservation machinery must already exist for this abstraction to be legal?"},
        ],
    }


def stage_2_conservation_floor() -> dict[str, Any]:
    return {
        "width": 1760,
        "height": 1120,
        "title": "02 conservation floor under the event",
        "subtitle": "The abstract event is only legal if the carrier closes locally: residue is carried, transport reroutes, and the field does not fake-zero the wound.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1640, "height": 860, "title": "local plus interface closure", "state": "open"},
            {"kind": "path", "d": "M 220 560 C 200 360, 360 240, 770 240 C 1170 240, 1430 310, 1510 560 C 1430 800, 1170 870, 770 870 C 360 870, 200 750, 220 560 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "band", "x1": 330, "x2": 1360, "y_top": 400, "y_bottom": 730, "state": "forced", "label": "carrier survives"},
            {"kind": "circle", "cx": 860, "cy": 560, "r": 94, "state": "candidate", "fill": "none"},
            {"kind": "closed_mark", "cx": 860, "cy": 560, "r": 30, "state": "forced", "label": "rho!=0"},
            {"kind": "circle", "cx": 580, "cy": 500, "r": 78, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 1140, "cy": 500, "r": 78, "state": "candidate", "fill": "none"},
            {"kind": "path", "d": "M 760 560 C 720 495, 670 470, 620 468", "state": "candidate"},
            {"kind": "path", "d": "M 960 560 C 1000 495, 1050 470, 1100 468", "state": "candidate"},
            {"kind": "path", "d": "M 620 468 C 660 510, 665 615, 620 662", "state": "candidate"},
            {"kind": "path", "d": "M 1100 468 C 1060 510, 1055 615, 1100 662", "state": "candidate"},
            {"kind": "note", "x": 470, "y": 420, "text": "bypass basin", "cls": "small"},
            {"kind": "note", "x": 1080, "y": 420, "text": "bypass basin", "cls": "small"},
            {"kind": "panel", "x": 300, "y": 785, "width": 1160, "height": 130, "title": "conservation trace", "state": "open"},
            {"kind": "note", "x": 355, "y": 840, "text": "discrete: Delta q_local + interface compensator = 0", "cls": "label"},
            {"kind": "note", "x": 355, "y": 878, "text": "continuum: partial_t rho + div J = 0", "cls": "label"},
            {"kind": "note", "x": 355, "y": 916, "text": "reading: inflow = outflow; transport goes around the wound rather than pretending the wound vanished", "cls": "label", "max_chars": 134, "line_height": 22},
        ],
    }


def stage_3_law_of_two_opening() -> dict[str, Any]:
    return {
        "width": 1760,
        "height": 1120,
        "title": "03 law of two opens pair plus residue",
        "subtitle": "Before any domain label, the perturbation trace already needs a paired compensator branch and a surviving residue branch.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1640, "height": 860, "title": "pair / residue read", "state": "open"},
            {"kind": "path", "d": "M 240 560 C 220 360, 380 250, 780 250 C 1180 250, 1390 320, 1490 560 C 1410 790, 1170 860, 780 860 C 360 860, 220 750, 240 560 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "circle", "cx": 560, "cy": 520, "r": 96, "state": "forced", "fill": "none"},
            {"kind": "circle", "cx": 1190, "cy": 520, "r": 96, "state": "forced", "fill": "none"},
            {"kind": "closed_mark", "cx": 875, "cy": 560, "r": 30, "state": "candidate", "label": "residue"},
            {"kind": "path", "d": "M 775 560 C 730 500, 675 475, 630 472", "state": "forced"},
            {"kind": "path", "d": "M 975 560 C 1020 500, 1075 475, 1120 472", "state": "forced"},
            {"kind": "note", "x": 488, "y": 420, "text": "paired branch", "cls": "small"},
            {"kind": "note", "x": 1120, "y": 420, "text": "paired branch", "cls": "small"},
            {"kind": "note", "x": 820, "y": 630, "text": "residual branch", "cls": "small"},
            {"kind": "panel", "x": 310, "y": 770, "width": 1140, "height": 150, "title": "core law read", "state": "open"},
            {"kind": "note", "x": 365, "y": 830, "text": "Law of Two: d2(Y) = (Y_minus, Y_plus)", "cls": "label"},
            {"kind": "note", "x": 365, "y": 868, "text": "Pair_2(Y) = (Y_minus + Y_plus) / 2", "cls": "label"},
            {"kind": "note", "x": 365, "y": 906, "text": "Residue_2(Y) = (Y_plus - Y_minus) / 2", "cls": "label"},
            {"kind": "note", "x": 915, "y": 830, "text": "2 C_T + C_L = 0", "cls": "label"},
            {"kind": "note", "x": 915, "y": 868, "text": "D_clean = (beta, beta, -2 beta)", "cls": "label"},
            {"kind": "note", "x": 915, "y": 906, "text": "reading: two compensator sides plus one surviving center branch", "cls": "label", "max_chars": 54, "line_height": 22},
        ],
    }


def stage_4_projector_body_generator() -> dict[str, Any]:
    return {
        "width": 1760,
        "height": 1120,
        "title": "04 moving split generates the physical body",
        "subtitle": "Once conservation and pair/residue are available, one fixed carrier plus one moving lawful split can already generate the center and side-basin morphology.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1640, "height": 860, "title": "toy generator", "state": "open"},
            {"kind": "path", "d": "M 220 560 C 190 350, 350 220, 780 220 C 1190 220, 1460 300, 1520 560 C 1460 810, 1180 900, 780 900 C 350 900, 190 770, 220 560 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "line", "x1": 820, "y1": 250, "x2": 910, "y2": 870, "state": "candidate"},
            {"kind": "line", "x1": 960, "y1": 250, "x2": 865, "y2": 870, "state": "forced"},
            {"kind": "circle", "cx": 540, "cy": 520, "r": 116, "state": "open", "fill": "none"},
            {"kind": "circle", "cx": 1225, "cy": 520, "r": 116, "state": "open", "fill": "none"},
            {"kind": "circle", "cx": 865, "cy": 560, "r": 34, "state": "forced", "fill": "none"},
            {"kind": "circle", "cx": 865, "cy": 560, "r": 18, "state": "forced", "fill": "none"},
            {"kind": "path", "d": "M 865 560 C 770 420, 670 372, 580 360", "state": "candidate"},
            {"kind": "path", "d": "M 865 560 C 945 420, 1055 372, 1185 360", "state": "candidate"},
            {"kind": "path", "d": "M 865 560 C 770 690, 680 738, 580 760", "state": "candidate"},
            {"kind": "path", "d": "M 865 560 C 945 690, 1055 738, 1185 760", "state": "candidate"},
            {"kind": "note", "x": 465, "y": 350, "text": "side basin", "cls": "small"},
            {"kind": "note", "x": 1160, "y": 350, "text": "side basin", "cls": "small"},
            {"kind": "note", "x": 905, "y": 360, "text": "moving split fan", "cls": "small"},
            {"kind": "panel", "x": 280, "y": 805, "width": 1180, "height": 110, "title": "generator statement", "state": "open"},
            {"kind": "note", "x": 335, "y": 860, "text": "X fixed, Pi(t) moves, Q(t)=I-Pi(t)", "cls": "label"},
            {"kind": "note", "x": 335, "y": 898, "text": "A=Pi X Pi, I=Pi X Q + Q X Pi, R=Q X Q", "cls": "label"},
            {"kind": "note", "x": 980, "y": 879, "text": "same carrier, changing readable faces", "cls": "label"},
        ],
    }


def stage_5_rank_family_source_readout() -> dict[str, Any]:
    return {
        "width": 1800,
        "height": 1160,
        "title": "05 physical readout family that forced the abstraction",
        "subtitle": "The abstraction did not come first. The old rank family already kept redrawing the same body-plan with different interference density.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 520, "height": 760, "title": "rank 1 seed", "state": "open"},
            {"kind": "path", "d": "M 170 520 C 170 350, 285 250, 455 250 C 585 250, 690 340, 690 520 C 690 690, 580 770, 455 770 C 285 770, 170 680, 170 520 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "path", "d": "M 455 520 C 485 485, 505 455, 520 425", "state": "candidate"},
            {"kind": "note", "x": 250, "y": 820, "text": "single carrier body + hinge seed", "cls": "small"},

            {"kind": "panel", "x": 640, "y": 120, "width": 520, "height": 760, "title": "ranks 2 to 4", "state": "open"},
            {"kind": "path", "d": "M 730 520 C 720 350, 840 250, 1035 250 C 1195 250, 1285 340, 1285 520 C 1285 690, 1185 770, 1035 770 C 840 770, 720 680, 730 520 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "circle", "cx": 845, "cy": 520, "r": 86, "state": "open", "fill": "none"},
            {"kind": "circle", "cx": 1190, "cy": 520, "r": 86, "state": "open", "fill": "none"},
            {"kind": "closed_mark", "cx": 1035, "cy": 520, "r": 24, "state": "candidate", "label": "pinch"},
            {"kind": "note", "x": 830, "y": 820, "text": "side lobes emerge + center pinch appears", "cls": "small"},

            {"kind": "panel", "x": 1220, "y": 120, "width": 520, "height": 760, "title": "ranks 5 to 10", "state": "open"},
            {"kind": "path", "d": "M 1310 520 C 1290 350, 1410 250, 1610 250 C 1770 250, 1860 340, 1860 520 C 1860 690, 1755 770, 1610 770 C 1410 770, 1295 680, 1310 520 Z", "state": "forced", "fill": "#fafafa"},
            {"kind": "circle", "cx": 1425, "cy": 500, "r": 100, "state": "open", "fill": "none"},
            {"kind": "circle", "cx": 1780, "cy": 500, "r": 100, "state": "open", "fill": "none"},
            {"kind": "closed_mark", "cx": 1605, "cy": 545, "r": 28, "state": "forced", "label": "fan"},
            {"kind": "path", "d": "M 1605 545 C 1545 455, 1490 400, 1450 378", "state": "candidate"},
            {"kind": "path", "d": "M 1605 545 C 1670 455, 1720 400, 1755 378", "state": "candidate"},
            {"kind": "note", "x": 1360, "y": 820, "text": "stable three-part morphology; density changes, topology stays", "cls": "small"},

            {"kind": "panel", "x": 270, "y": 930, "width": 1260, "height": 120, "title": "backward closure", "state": "open"},
            {"kind": "note", "x": 330, "y": 985, "text": "deep abstraction <- conservation floor <- pair plus residue <- moving split body <- rank-family readout", "cls": "label"},
            {"kind": "note", "x": 330, "y": 1023, "text": "the physical readout family forced the abstraction; Epoch 6 only separated the hidden joints", "cls": "label", "max_chars": 128, "line_height": 22},
        ],
    }


STAGES = [
    ("01_deep_abstraction_event", "comparison_face", stage_1_deep_abstraction_event),
    ("02_conservation_floor", "direct_state_representation", stage_2_conservation_floor),
    ("03_law_of_two_opening", "comparison_face", stage_3_law_of_two_opening),
    ("04_projector_body_generator", "direct_state_representation", stage_4_projector_body_generator),
    ("05_rank_family_source_readout", "comparison_face", stage_5_rank_family_source_readout),
]


def main() -> None:
    route_path = Path(__file__).resolve()
    pie_root = route_path.parents[1]
    repo_root = pie_root.parent
    run_root = pie_root / "EPOCH 6" / "runs" / "epoch_6_local_perturbation_backtrace_to_conservation_v0_1"

    generator_path = repo_root / "doodling conservation laws" / "lawful_doodle_generator_v0_1.py"
    route_helper_path = pie_root / "tools" / "run_epoch_6_doodle_render_route_v0_1.py"
    render_rule_path = pie_root / "docs" / "architecture" / "PIE_DIRECT_STATE_RENDER_RULE_v0_1.json"
    conservation_path = repo_root / "doodling conservation laws" / "CONSERVATION_COLLAPSE_REPORT.md"
    ratio_path = repo_root / "doodling conservation laws" / "ratio_and_landscape.md"
    core_path = pie_root / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
    perturbation_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_residue_mobility_perturbation_v0_1" / "epoch_6_residue_mobility_perturbation_v0_1.json"
    projector_handoff_path = pie_root / "EINSTEIN_RESERVOIR_TO_RECOVERABLE_PROJECTOR_PATHS_HANDOFF_v0_1.md"
    toy_projector_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_toy_moving_projector_doodle_v0_1" / "epoch_6_toy_moving_projector_doodle_v0_1.json"
    rank_family_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_rank_family_conflation_read_v0_1" / "epoch_6_rank_family_conflation_read_v0_1.json"

    generator = load_module(generator_path)
    route_helper = load_module(route_helper_path)
    save_svg_visual_packet = route_helper.save_svg_visual_packet

    common_sources = [
        conservation_path,
        ratio_path,
        core_path,
        perturbation_path,
        projector_handoff_path,
        toy_projector_path,
        rank_family_path,
    ]

    packets: dict[str, Any] = {}
    stage_specs: dict[str, Any] = {}
    image_dir = run_root / "images"
    image_dir.mkdir(parents=True, exist_ok=True)

    for stage_name, mode, factory in STAGES:
        spec = factory()
        svg_text = generator.render_from_spec(spec)
        packet = save_svg_visual_packet(
            packet_root=run_root / "visual_packets" / f"epoch_6_{stage_name}_packet_v0_1",
            packet_id=f"epoch_6_{stage_name}_packet_v0_1",
            preset_name=stage_name,
            mode=mode,
            spec=spec,
            svg_text=svg_text,
            generator_path=generator_path,
            route_path=route_path,
            source_docs=common_sources,
            render_rule_path=render_rule_path,
        )
        packets[stage_name] = packet
        stage_specs[stage_name] = {
            "title": spec["title"],
            "subtitle": spec["subtitle"],
            "render_mode": mode,
            "packet_root": packet["packet_root"],
            "render_path": packet["render_path"],
        }
        copied_path = image_dir / f"{stage_name}.svg"
        shutil.copyfile(packet["render_path"], copied_path)
        stage_specs[stage_name]["copy_path"] = str(copied_path)

    backward_trace = [
        "local perturbation abstraction",
        "carrier-preserving conservation floor",
        "Law-of-Two pair plus residue opening",
        "moving projector body generator",
        "rank-family physical readout source",
    ]

    receipt = {
        "schema": "epoch_6_local_perturbation_backtrace_to_conservation_v0_1",
        "date": RUN_DATE,
        "generator_path": str(generator_path),
        "route_helper_path": str(route_helper_path),
        "render_rule_path": str(render_rule_path),
        "inputs": {
            "conservation_report": str(conservation_path),
            "ratio_landscape": str(ratio_path),
            "core_law_two_wording": str(core_path),
            "local_perturbation_receipt": str(perturbation_path),
            "projector_handoff": str(projector_handoff_path),
            "toy_projector_receipt": str(toy_projector_path),
            "rank_family_receipt": str(rank_family_path),
        },
        "backward_trace": backward_trace,
        "closure_claim": {
            "deep_event": "mobility-to-pinning local reorganization",
            "conservation_floor": "Delta q_local + interface compensator = 0 -> partial_t rho + div J = 0",
            "law_two_face": "paired branch plus residual branch before domain label",
            "body_generator": "fixed carrier plus moving lawful split",
            "physical_source": "rank-family attractor readout",
        },
        "stages": stage_specs,
        "packets": packets,
        "verdict": "LOCAL_PERTURBATION_BACKTRACE_TO_CONSERVATION_SEATED",
    }
    write_json(run_root / "epoch_6_local_perturbation_backtrace_to_conservation_v0_1.json", receipt)
    write_text(
        run_root / "EPOCH_6_LOCAL_PERTURBATION_BACKTRACE_TO_CONSERVATION_v0_1.md",
        "\n".join(
            [
                "# EPOCH 6 local perturbation backtrace to conservation v0.1",
                "",
                "Status: seated.",
                "",
                "Backward trace:",
                "- local perturbation abstraction",
                "- conservation floor under the event",
                "- Law-of-Two pair plus residue opening",
                "- moving projector body generator",
                "- rank-family physical readout source",
                "",
                "Main claim:",
                "- the local perturbation event is not primary",
                "- it is an abstract read of a carrier-preserving conservation structure",
                "- that conservation structure is already opened by pair/residue grammar",
                "- the old moving-split / rank-family bodies are the physical readouts that forced the abstraction",
            ]
        )
        + "\n",
    )


if __name__ == "__main__":
    main()

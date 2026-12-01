from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Any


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


def stage_1_mobile_residue() -> dict[str, Any]:
    return {
        "width": 1640,
        "height": 980,
        "title": "01 mobile residue in a field",
        "subtitle": "The wound remains lawful and nonzero, but it is not yet seated to one carrier location strongly enough to act as a fixed organizer.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1520, "height": 700, "title": "mobile carried residue", "state": "open"},
            {"kind": "band", "x1": 150, "x2": 1490, "y_top": 310, "y_bottom": 570, "state": "forced", "label": "field carrier"},
            {"kind": "crossing", "x": 260, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 560, "y_top": 220, "y_bottom": 690, "tilt": 0.10, "state": "candidate"},
            {"kind": "crossing", "x": 840, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 1120, "y_top": 220, "y_bottom": 690, "tilt": -0.10, "state": "candidate"},
            {"kind": "crossing", "x": 1400, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "circle", "cx": 700, "cy": 430, "r": 82, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 860, "cy": 450, "r": 82, "state": "candidate", "fill": "none"},
            {"kind": "closed_mark", "cx": 780, "cy": 440, "r": 28, "state": "forced", "label": "residue mass"},
            {"kind": "lambda_contact", "x": 985, "y": 440, "orientation": "left", "variant": "hook", "state": "candidate", "label": "drifting edge"},
            {"kind": "path", "d": "M 660 392 C 705 360, 760 352, 815 368", "state": "candidate"},
            {"kind": "path", "d": "M 665 490 C 715 520, 770 528, 825 510", "state": "candidate"},
            {"kind": "placeholder", "x": 220, "y": 710, "width": 250, "height": 50, "note": "lawful but not pinned"},
            {"kind": "placeholder", "x": 1110, "y": 710, "width": 250, "height": 50, "note": "position still negotiable"},
            {"kind": "note", "x": 120, "y": 890, "text": "Mobile residue means the carrier still holds the wound, but the wound does not yet define one privileged local organizer seat.", "cls": "label", "max_chars": 132, "line_height": 22},
        ],
    }


def stage_2_pinned_residue() -> dict[str, Any]:
    return {
        "width": 1640,
        "height": 1000,
        "title": "02 stable pinned residue in a field",
        "subtitle": "The same kind of wound is now fixed strongly enough to act as a local organizer without dissolving the field.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1520, "height": 720, "title": "pinned carried residue", "state": "open"},
            {"kind": "band", "x1": 150, "x2": 1490, "y_top": 310, "y_bottom": 570, "state": "forced", "label": "field carrier"},
            {"kind": "crossing", "x": 260, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 560, "y_top": 220, "y_bottom": 690, "tilt": 0.08, "state": "candidate"},
            {"kind": "crossing", "x": 840, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 1120, "y_top": 220, "y_bottom": 690, "tilt": -0.08, "state": "candidate"},
            {"kind": "crossing", "x": 1400, "y_top": 220, "y_bottom": 690, "tilt": 0.0, "state": "forced"},
            {"kind": "circle", "cx": 830, "cy": 440, "r": 110, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 830, "cy": 440, "r": 68, "state": "open", "fill": "none"},
            {"kind": "closed_mark", "cx": 830, "cy": 440, "r": 32, "state": "forced", "label": "residue core"},
            {"kind": "lambda_contact", "x": 1040, "y": 440, "orientation": "left", "variant": "hook", "state": "forced", "label": "pinned edge"},
            {"kind": "path", "d": "M 720 440 C 750 382, 790 350, 838 338", "state": "candidate"},
            {"kind": "path", "d": "M 720 440 C 750 498, 790 530, 838 542", "state": "candidate"},
            {"kind": "line", "x1": 830, "y1": 472, "x2": 830, "y2": 760, "state": "forced"},
            {"kind": "panel", "x": 620, "y": 760, "width": 420, "height": 60, "title": "pin witness", "state": "open"},
            {"kind": "band", "x1": 680, "x2": 980, "y_top": 790, "y_bottom": 805, "state": "forced", "label": "fixed local organizer seat"},
            {"kind": "note", "x": 110, "y": 900, "text": "Pinned residue means the same lawful wound now anchors a stable local organization without pretending the residue vanished.", "cls": "label", "max_chars": 128, "line_height": 22},
        ],
    }


def stage_3_mobility_vs_pinning() -> dict[str, Any]:
    return {
        "width": 1700,
        "height": 1020,
        "title": "03 mobility versus pinning",
        "subtitle": "The perturbation question is not whether the residue exists, but whether it reorganizes the field weakly or strongly enough to define a local seat.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 130, "width": 720, "height": 700, "title": "mobile branch", "state": "open"},
            {"kind": "band", "x1": 150, "x2": 690, "y_top": 330, "y_bottom": 565, "state": "forced"},
            {"kind": "circle", "cx": 365, "cy": 450, "r": 88, "state": "candidate", "fill": "none"},
            {"kind": "closed_mark", "cx": 365, "cy": 450, "r": 28, "state": "forced", "label": "mobile"},
            {"kind": "lambda_contact", "x": 545, "y": 450, "orientation": "left", "variant": "hook", "state": "candidate", "label": "weak seat"},
            {"kind": "placeholder", "x": 240, "y": 710, "width": 220, "height": 50, "note": "field reorganizes softly"},

            {"kind": "panel", "x": 920, "y": 130, "width": 720, "height": 700, "title": "pinned branch", "state": "open"},
            {"kind": "band", "x1": 1010, "x2": 1550, "y_top": 330, "y_bottom": 565, "state": "forced"},
            {"kind": "circle", "cx": 1225, "cy": 450, "r": 108, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 1225, "cy": 450, "r": 68, "state": "open", "fill": "none"},
            {"kind": "closed_mark", "cx": 1225, "cy": 450, "r": 32, "state": "forced", "label": "pinned"},
            {"kind": "lambda_contact", "x": 1445, "y": 450, "orientation": "left", "variant": "hook", "state": "forced", "label": "strong seat"},
            {"kind": "placeholder", "x": 1100, "y": 710, "width": 220, "height": 50, "note": "field reorganizes around it"},

            {"kind": "panel", "x": 250, "y": 860, "width": 1180, "height": 90, "title": "comparison floor", "state": "open"},
            {"kind": "band", "x1": 330, "x2": 1350, "y_top": 902, "y_bottom": 928, "state": "forced", "label": "same residue kind, different reorganization strength"},
            {"kind": "note", "x": 100, "y": 995, "text": "This is the local perturbation fork: one branch carries a wound that drifts, the other carries a wound that compels a local world-order around itself.", "cls": "label", "max_chars": 142, "line_height": 22},
        ],
    }


def stage_4_local_epoch6_reorg() -> dict[str, Any]:
    return {
        "width": 1720,
        "height": 1100,
        "title": "04 local epoch 6 perturbation reorg",
        "subtitle": "The event is the mobility-to-pinning transition: the same residue kind crosses a threshold and starts organizing the local field more strongly.",
        "elements": [
            {"kind": "panel", "x": 60, "y": 120, "width": 1600, "height": 900, "title": "local reorganization", "state": "open"},
            {"kind": "band", "x1": 180, "x2": 1540, "y_top": 330, "y_bottom": 600, "state": "forced", "label": "field carrier"},
            {"kind": "crossing", "x": 240, "y_top": 220, "y_bottom": 740, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 520, "y_top": 220, "y_bottom": 740, "tilt": 0.08, "state": "candidate"},
            {"kind": "crossing", "x": 860, "y_top": 220, "y_bottom": 740, "tilt": 0.0, "state": "forced"},
            {"kind": "crossing", "x": 1200, "y_top": 220, "y_bottom": 740, "tilt": -0.08, "state": "candidate"},
            {"kind": "crossing", "x": 1480, "y_top": 220, "y_bottom": 740, "tilt": 0.0, "state": "forced"},

            {"kind": "circle", "cx": 820, "cy": 470, "r": 92, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 940, "cy": 470, "r": 118, "state": "candidate", "fill": "none"},
            {"kind": "circle", "cx": 940, "cy": 470, "r": 72, "state": "open", "fill": "none"},
            {"kind": "closed_mark", "cx": 880, "cy": 470, "r": 28, "state": "forced", "label": "mobile -> pinned"},
            {"kind": "lambda_contact", "x": 1160, "y": 470, "orientation": "left", "variant": "hook", "state": "forced", "label": "reorg edge"},
            {"kind": "path", "d": "M 765 470 C 790 410, 840 372, 900 360", "state": "candidate"},
            {"kind": "path", "d": "M 765 470 C 790 530, 840 568, 900 580", "state": "candidate"},
            {"kind": "path", "d": "M 900 360 C 980 364, 1050 392, 1115 448", "state": "forced"},
            {"kind": "path", "d": "M 900 580 C 980 576, 1050 548, 1115 492", "state": "forced"},

            {"kind": "line", "x1": 940, "y1": 542, "x2": 940, "y2": 870, "state": "forced"},
            {"kind": "panel", "x": 730, "y": 870, "width": 420, "height": 60, "title": "local seat after perturbation", "state": "open"},
            {"kind": "band", "x1": 790, "x2": 1090, "y_top": 900, "y_bottom": 915, "state": "forced", "label": "reorganized support"},

            {"kind": "panel", "x": 320, "y": 950, "width": 1080, "height": 90, "title": "epoch 6 carry floor", "state": "open"},
            {"kind": "band", "x1": 390, "x2": 1330, "y_top": 992, "y_bottom": 1018, "state": "forced", "label": "carry / do not fake-zero / allow local reorg"},
        ],
    }


STAGES = [
    ("01_mobile_residue", "comparison_face", stage_1_mobile_residue),
    ("02_pinned_residue", "direct_state_representation", stage_2_pinned_residue),
    ("03_mobility_vs_pinning", "comparison_face", stage_3_mobility_vs_pinning),
    ("04_local_epoch6_reorg", "direct_state_representation", stage_4_local_epoch6_reorg),
]


def main() -> None:
    route_path = Path(__file__).resolve()
    pie_root = route_path.parents[1]
    repo_root = pie_root.parent
    run_root = pie_root / "EPOCH 6" / "runs" / "epoch_6_residue_mobility_perturbation_v0_1"

    generator_path = repo_root / "doodling conservation laws" / "lawful_doodle_generator_v0_1.py"
    route_helper_path = pie_root / "tools" / "run_epoch_6_doodle_render_route_v0_1.py"
    render_rule_path = pie_root / "docs" / "architecture" / "PIE_DIRECT_STATE_RENDER_RULE_v0_1.json"

    instructions_path = repo_root / "doodling conservation laws" / "lawful_doodle_instructions_v0_1.md"
    ratio_md_path = repo_root / "doodling conservation laws" / "ratio_and_landscape.md"
    ratio_py_path = repo_root / "doodling conservation laws" / "ratio_incidence_landscape_test_v0_1.py"
    conservation_md_path = repo_root / "doodling conservation laws" / "CONSERVATION_COLLAPSE_REPORT.md"
    conservation_py_path = repo_root / "doodling conservation laws" / "conservation_collapse_test_v0_1.py"
    world_floor_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_doodle_world_floor_v0_1" / "epoch_6_doodle_world_floor_v0_1.json"
    residue_field_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_residue_field_doodle_v0_1" / "epoch_6_residue_field_doodle_v0_1.json"

    generator = load_module(generator_path)
    route_helper = load_module(route_helper_path)
    save_svg_visual_packet = route_helper.save_svg_visual_packet

    common_sources = [
        instructions_path,
        ratio_md_path,
        ratio_py_path,
        conservation_md_path,
        conservation_py_path,
        world_floor_path,
        residue_field_path,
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

    perturbation_event = {
        "name": "epoch6_residue_mobility_threshold",
        "input_kind": "same residue class",
        "branch_a": "mobile_reorganization",
        "branch_b": "pinned_reorganization",
        "event_claim": "perturbation becomes a local reorg when the residue starts defining a privileged organizer seat inside the field",
    }

    receipt = {
        "schema": "epoch_6_residue_mobility_perturbation_v0_1",
        "date": str(date.today()),
        "generator_path": str(generator_path),
        "route_helper_path": str(route_helper_path),
        "render_rule_path": str(render_rule_path),
        "inputs": {
            "world_floor": str(world_floor_path),
            "residue_field": str(residue_field_path),
        },
        "perturbation_event": perturbation_event,
        "stages": stage_specs,
        "packets": packets,
        "verdict": "LOCAL_EPOCH6_PERTURBATION_REORG_SEATED",
    }
    write_json(run_root / "epoch_6_residue_mobility_perturbation_v0_1.json", receipt)
    write_text(
        run_root / "EPOCH_6_RESIDUE_MOBILITY_PERTURBATION_v0_1.md",
        "\n".join(
            [
                "# EPOCH 6 residue mobility perturbation v0.1",
                "",
                "Status: seated.",
                "",
                "Chain:",
                "- mobile residue in a field",
                "- pinned residue in a field",
                "- same residue kind, different reorganization strength",
                "- mobility-to-pinning threshold as local Epoch 6 perturbation event",
                "",
                "Claim:",
                "- the perturbation is not the wound appearing from nowhere",
                "- the perturbation is the wound crossing into organizer strength",
            ]
        )
        + "\n",
    )


if __name__ == "__main__":
    main()

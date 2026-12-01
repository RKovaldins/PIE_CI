from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "triad_tensor_compiler_v0_1"
JSON_OUT = RUN_DIR / "triad_tensor_compiler_v0_1.json"
MD_OUT = RUN_DIR / "TRIAD_TENSOR_COMPILER_v0_1.md"

CORE_PACKET = (
    PIE_ROOT
    / "candidates"
    / "description_action_law_core_update_package_v0_1"
    / "description_action_law_core_update_package_v0_1.json"
)
TRANSLATION_THEORY = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "theory"
    / "ON_UNIVERSAL_TRANSLATION_AS_OPERATION_RECOVERY_UNDER_HIGHER_ORDER_TOPOLOGY_v0_1.md"
)
NEURAL_THEORY = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "theory"
    / "ON_PIE_AS_A_TYPED_RECURRENT_NEURAL_NETWORK_v0_1.md"
)
TRIAD_THEORY = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "theory"
    / "ON_THE_TRIAD_TENSOR_TRANSLATOR_AND_VISIBLE_RECEIPT_LOOP_v0_1.md"
)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def block_layout() -> list[dict[str, Any]]:
    specs = [
        ("eng_lane", 2),
        ("lat_lane", 2),
        ("description", 3),
        ("action_field", 3),
        ("law", 3),
        ("residue", 6),
        ("receipt", 6),
        ("control", 3),
    ]
    cursor = 0
    rows: list[dict[str, Any]] = []
    for name, width in specs:
        rows.append(
            {
                "name": name,
                "start": cursor,
                "stop": cursor + width - 1,
                "width": width,
            }
        )
        cursor += width
    return rows


def block_index(layout: list[dict[str, Any]], name: str) -> dict[str, Any]:
    for row in layout:
        if row["name"] == name:
            return row
    raise KeyError(name)


def dense_matrix(rows: int, cols: int, fill: float = 0.0) -> list[list[float]]:
    return [[fill for _ in range(cols)] for _ in range(rows)]


def identity_like(size: int, scale: float = 1.0) -> list[list[float]]:
    out = dense_matrix(size, size, 0.0)
    for i in range(size):
        out[i][i] = scale
    return out


def diagonal(values: list[float]) -> list[list[float]]:
    out = dense_matrix(len(values), len(values), 0.0)
    for i, value in enumerate(values):
        out[i][i] = value
    return out


def make_channel(name: str, src: dict[str, Any], dst: dict[str, Any], matrix: list[list[float]], read: str) -> dict[str, Any]:
    return {
        "name": name,
        "from": src["name"],
        "to": dst["name"],
        "shape": [len(matrix), len(matrix[0]) if matrix else 0],
        "matrix": matrix,
        "read": read,
    }


def build_receipt() -> dict[str, Any]:
    packet = load_json(CORE_PACKET)
    layout = block_layout()

    eng = block_index(layout, "eng_lane")
    lat = block_index(layout, "lat_lane")
    desc = block_index(layout, "description")
    field = block_index(layout, "action_field")
    law = block_index(layout, "law")
    residue = block_index(layout, "residue")
    receipt = block_index(layout, "receipt")
    control = block_index(layout, "control")

    channels = [
        make_channel(
            "W_eng_desc",
            eng,
            desc,
            [[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]],
            "English lane enters the description seat through symbol scrub and owner-localization pressure.",
        ),
        make_channel(
            "W_lat_desc",
            lat,
            desc,
            [[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]],
            "Latin lane enters the same description seat independently; coherence is checked later, not assumed.",
        ),
        make_channel(
            "W_desc_field",
            desc,
            field,
            identity_like(field["width"], 1.0),
            "Description localizes the active generator field.",
        ),
        make_channel(
            "W_field_law",
            field,
            law,
            identity_like(law["width"], 1.0),
            "Field action exports the law-preservation face.",
        ),
        make_channel(
            "W_law_field",
            law,
            field,
            [[0.75, 0.0, 0.0], [0.0, 0.75, 0.0], [0.0, 0.0, 0.75]],
            "Law feeds back into field generation as recoverability constraint.",
        ),
        make_channel(
            "W_field_residue",
            field,
            residue,
            [
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.5, 0.5, 0.0],
                [0.0, 0.5, 0.5],
                [0.5, 0.0, 0.5],
            ],
            "Field mismatch exports structured residue rather than scalar error only.",
        ),
        make_channel(
            "W_law_residue",
            law,
            residue,
            [
                [0.4, 0.0, 0.0],
                [0.0, 0.4, 0.0],
                [0.0, 0.0, 0.4],
                [0.2, 0.2, 0.0],
                [0.0, 0.2, 0.2],
                [0.2, 0.0, 0.2],
            ],
            "Law violations also export residue classes.",
        ),
        make_channel(
            "W_residue_receipt",
            residue,
            receipt,
            identity_like(receipt["width"], 1.0),
            "Each residue class is surfaced into a saved receipt coordinate.",
        ),
        make_channel(
            "W_receipt_desc",
            receipt,
            desc,
            [
                [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 1.0, 0.0, 0.0],
            ],
            "Saved receipts feed later owner-localization and re-description.",
        ),
        make_channel(
            "W_receipt_field",
            receipt,
            field,
            [
                [0.0, 0.0, 1.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0, 0.0, 1.0],
                [0.0, 0.0, 0.5, 0.5, 0.5, 0.5],
            ],
            "Saved receipts also re-enter the field as structured replay pressure.",
        ),
        make_channel(
            "W_residue_control",
            residue,
            control,
            [
                [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0, 1.0, 1.0],
            ],
            "Residue drives governance, replay, and promotion controls.",
        ),
    ]

    warped_brane_metric = {
        "coordinates": ["action_field", "law", "residue"],
        "matrix": [
            [1.0, -0.5, 0.0],
            [-0.5, 1.0, -0.25],
            [0.0, -0.25, 1.0],
        ],
        "read": "Curvature bridge between field generation and law-preserving deformation with residue retention.",
    }

    receipt_loop = {
        "coordinates": [
            "xi_in",
            "xi_route",
            "xi_exec",
            "xi_fail",
            "xi_replay",
            "xi_promote",
        ],
        "read": [
            "what was asked",
            "which lawful support was admitted",
            "what actually ran",
            "what residue geometry survived",
            "what the shadow replay learned",
            "what changed or was rejected",
        ],
    }

    equations = {
        "description_state": r"h_t^{\rm desc}=\phi_{\rm desc}(W_{\rm eng\to desc}x_t^{\rm eng}+W_{\rm lat\to desc}x_t^{\rm lat}+W_{\Xi\to desc}\Xi_{t-1})",
        "field_state": r"h_t^{\rm field}=\phi_{\rm field}(W_{\rm desc\to field}h_t^{\rm desc}+W_{\rm law\to field}h_{t-1}^{\rm law})",
        "law_state": r"h_t^{\rm law}=\phi_{\rm law}(W_{\rm field\to law}h_t^{\rm field})",
        "residue_state": r"\rho_t=\Psi(h_t^{\rm field},h_t^{\rm law};g_t^{\rm wb})",
        "receipt_state": r"\Xi_t=\operatorname{Receipt}(x_t,h_t^{\rm desc},h_t^{\rm field},h_t^{\rm law},\rho_t)",
        "update_proposal": r"\Delta\Theta_t=U(\rho_t,\Xi_t,g_t^{\rm wb})",
        "promotion_gate": r"\Theta_{t+1}=\begin{cases}\Theta_t+\Delta\Theta_t,&\operatorname{ReplayPass}\land\operatorname{GovernPass}\\ \Theta_t,&\text{otherwise}\end{cases}",
    }

    return {
        "schema": "pie_triad_tensor_compiler_v0_1",
        "date": str(date.today()),
        "source_packet": str(CORE_PACKET),
        "supporting_sources": [
            str(TRANSLATION_THEORY),
            str(NEURAL_THEORY),
            str(TRIAD_THEORY),
        ],
        "triad": {
            "A1": packet["stages"][0:3],
            "A2": packet["stages"][3:6],
            "A3": packet["stages"][6:9],
        },
        "read": {
            "A1": "description / owner-localization face",
            "A2": "action / field / generator face",
            "A3": "law / recovery / preservation face",
        },
        "state_layout": {
            "blocks": layout,
            "total_width": sum(block["width"] for block in layout),
        },
        "channels": channels,
        "warped_brane_metric": warped_brane_metric,
        "receipt_loop": receipt_loop,
        "equations": equations,
        "compiler_target": {
            "tensor_state": r"\Theta_t",
            "action_support": r"\mathcal A_t",
            "update_operator": r"U_t",
            "receipt_field": r"\Xi_t",
        },
        "verdict": "TRIAD_TENSOR_COMPILER_COMPILED",
    }


def render_md(receipt: dict[str, Any]) -> str:
    block_rows = "\n".join(
        f"- `{row['name']}`: indices `{row['start']}..{row['stop']}` (width `{row['width']}`)"
        for row in receipt["state_layout"]["blocks"]
    )
    channel_rows = "\n".join(
        f"- `{row['name']}`: `{row['from']}` -> `{row['to']}`"
        for row in receipt["channels"]
    )
    lines = [
        "# TRIAD_TENSOR_COMPILER_v0_1",
        "",
        r"\[",
        r"\mathcal T_{\rm PIE\to tensor}:\bigl(A_\star^{(1)},A_\star^{(2)},A_\star^{(3)},\Xi_t\bigr)\to(\Theta_t,g_t^{\rm wb},\mathcal A_t,U_t)",
        r"\]",
        "",
        r"\[",
        r"A_\star^{(1)}\to A_\star^{(2)}\to A_\star^{(3)}",
        r"\]",
        "",
        "## State layout",
        "",
        block_rows,
        "",
        "## Channels",
        "",
        channel_rows,
        "",
        "## Warped brane metric",
        "",
        r"\[",
        r"g_t^{\rm wb}=\nabla^2\mathcal A_t",
        r"\]",
        "",
        "## Visible receipt loop",
        "",
        r"\[",
        r"\Xi_t=(\xi_t^{\rm in},\xi_t^{\rm route},\xi_t^{\rm exec},\xi_t^{\rm fail},\xi_t^{\rm replay},\xi_t^{\rm promote})",
        r"\]",
        "",
        "## Update equations",
        "",
    ]
    for key, equation in receipt["equations"].items():
        lines.extend([f"- `{key}`", r"\[", equation, r"\]", ""])
    lines.extend(
        [
            f"- verdict: `{receipt['verdict']}`",
            f"- total state width: `{receipt['state_layout']['total_width']}`",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

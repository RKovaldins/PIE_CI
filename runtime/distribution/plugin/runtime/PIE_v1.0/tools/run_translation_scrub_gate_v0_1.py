"""Scrub gate over the translation correction ledger.

    Scrub -- typed intake legality gate for symbols before core admission

A markdown ledger fixes nothing. A split is enforced only when a site-keyed map
in executable code carries the face, so this gate measures enforcement rather
than restating the splits: every entry declares where it is enforced, the gate
opens the file and checks the symbol is actually there, and an entry with no
enforcement site is emitted as residue instead of counted as done.

The receipt entry is enforced here, by aspect:

    agendum  what is to be done     candidates/
    apocha   the acknowledgment
    actum    what was done          runs/

`runs/` is typed as acta. A hand-seated receipt written into it is an agendum
wearing the wrong aspect, and it disappears into the directory unless it says so.
So any receipt under runs/ that carries hand-authored content without declaring
`hand_seated` is an aspect violation -- the same shape as an action class with a
dispatch target and no face.

Nothing here rewrites a token. Dispatch keys stay byte-identical; the gate only
reports where the face is missing.
"""

from __future__ import annotations

import io
import json
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
LEDGER = PIE_ROOT / "instructions" / "translation_correction_ledger_v0_1.json"
RUNS = PIE_ROOT / "runs"
RUN_DIR = PIE_ROOT / "runs" / "translation_scrub_gate_v0_1"
JSON_OUT = RUN_DIR / "translation_scrub_gate_v0_1.json"
MD_OUT = RUN_DIR / "TRANSLATION_SCRUB_GATE_v0_1.md"

# Marks of hand authorship in a receipt. Any of these means a person or a model
# wrote the content rather than a runner emitting it.
HAND_MARKS = ("hand_seated", "hand-seated", "hand_authored", "measured_from")

# Tokens whose faces are already present in receipts as enum values. The field
# is the site; the value picks the face. This is SURFACE_INTERNAL_FACES one
# level out -- there the site was an action class, here it is a receipt field --
# and it enforces four ledger entries with one map because the distinctions
# were already being written down, just never checked.
VALUE_FACES: dict[str, dict[str, dict[str, Any]]] = {
    # residue: what is owed, what is carried, what is settled
    "closure": {
        "OPEN_CARRIED": {"token": "residue", "latin": "debitum", "tau": 1},
        "ACCEPTED_WITH_RESIDUE": {"token": "residue", "latin": "residuum", "tau": 0},
        "ACCEPTED": {"token": "residue", "latin": "reliquum", "tau": -1},
    },
    # promote: every stage value is a rung. The advancing and the collapsing are
    # the other two faces and neither is a value this field may hold.
    "governor_stage": {
        "BLOCKED": {"token": "promote", "latin": "gradus", "tau": 0},
        "OBSERVE_ONLY": {"token": "promote", "latin": "gradus", "tau": 0},
        "PROPOSAL_ONLY": {"token": "promote", "latin": "gradus", "tau": 0},
        "SHADOW_COMPARE": {"token": "promote", "latin": "gradus", "tau": 0},
        "RECEIPTED_CANDIDATE": {"token": "promote", "latin": "gradus", "tau": 0},
    },
    # seat: to be placed, the place, sitting
    "state": {
        "REQUIRED_UNSEATED": {"token": "seat", "latin": "collocare", "tau": 1},
        "EXTERNALLY_SEATED": {"token": "seat", "latin": "sedes", "tau": 0},
        "SEATED": {"token": "seat", "latin": "sedere", "tau": -1},
        "PARTIAL_REQUIRES_CONFIRMATION": {"token": "seat", "latin": "sedes", "tau": 0},
        "OPEN": {"token": "seat", "latin": "collocare", "tau": 1},
    },
    # failure: the sign, the deficiency, the falling short
    "failure_kind": {
        "wrong_face": {"token": "failure", "latin": "indicium", "tau": 1},
        "zero_illusion": {"token": "failure", "latin": "defectus", "tau": 0},
        "label_collapse": {"token": "failure", "latin": "deficere", "tau": -1},
    },
}


def scan_value_faces() -> dict[str, Any]:
    """Every occurrence of a faced field under runs/, checked against the map.

    A value outside the map is a typed field holding an untyped value: the
    field claims a face and the value does not carry one. Reported by distinct
    value with a count, never as one line per occurrence.
    """
    foreign: dict[str, dict[str, dict[str, Any]]] = {}
    empty: dict[str, int] = {}
    faced: dict[str, int] = {}

    def walk(node: Any, path: Path) -> None:
        if isinstance(node, dict):
            for field, value in node.items():
                if field in VALUE_FACES and isinstance(value, str):
                    if not value.strip():
                        empty[field] = empty.get(field, 0) + 1
                    elif value in VALUE_FACES[field]:
                        faced[field] = faced.get(field, 0) + 1
                    else:
                        row = foreign.setdefault(field, {}).setdefault(
                            value, {"count": 0, "first_seen": str(path)}
                        )
                        row["count"] += 1
                walk(value, path)
        elif isinstance(node, list):
            for item in node:
                walk(item, path)

    for path in sorted(RUNS.rglob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        walk(payload, path.relative_to(PIE_ROOT))

    return {"faced": faced, "empty": empty, "foreign": foreign}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def enforcement_holds(claim: str) -> tuple[bool, str]:
    """Open the declared file and confirm the declared symbol is in it."""
    if "::" not in claim:
        return False, "malformed enforcement claim"
    rel, symbol = claim.split("::", 1)
    path = PIE_ROOT / rel
    if not path.exists():
        return False, f"{rel} does not exist"
    try:
        text = io.open(path, encoding="utf-8-sig", errors="replace").read()
    except OSError as exc:
        return False, f"{rel} unreadable: {exc}"
    return (symbol in text), ("" if symbol in text else f"{symbol} not found in {rel}")


def face_gaps(entry: dict[str, Any]) -> list[str]:
    """Faces the entry leaves unwritten. Named, never filled."""
    return sorted(
        f"{entry['token']}_tau_{tau}_unwritten"
        for tau, name in entry.get("faces", {}).items()
        if name is None
    )


def aspect_violations() -> list[dict[str, str]]:
    """Receipts under runs/ carrying hand-authored content without the aspect.

    runs/ is acta. Content written by hand is agendum. An agendum that does not
    declare itself reads as an actum to every tool that loads the directory.
    """
    violations: list[dict[str, str]] = []
    for path in sorted(RUNS.rglob("*.json")):
        try:
            text = io.open(path, encoding="utf-8-sig", errors="replace").read()
        except OSError:
            continue
        marks = [mark for mark in HAND_MARKS if mark in text]
        if not marks:
            continue
        if "hand_seated" not in text:
            violations.append({
                "path": str(path.relative_to(PIE_ROOT)),
                "found": ",".join(marks),
                "read": "hand-authored content in acta without declared aspect",
            })
    return violations


def main() -> None:
    ledger = read_json(LEDGER)
    entries = ledger["entries"]

    enforced: list[str] = []
    unenforced: list[str] = []
    broken: list[dict[str, str]] = []
    gaps: list[str] = []

    for entry in entries:
        gaps.extend(face_gaps(entry))
        claim = entry.get("enforcement")
        if not claim:
            unenforced.append(entry["token"])
            continue
        holds, why = enforcement_holds(claim)
        if holds:
            enforced.append(f"{entry['token']} -> {claim}")
        else:
            broken.append({"token": entry["token"], "claim": claim, "reason": why})

    violations = aspect_violations()
    values = scan_value_faces()

    foreign_residue = [
        f"unfaced_value_{field}={value}_x{row['count']}"
        for field, rows in sorted(values["foreign"].items())
        for value, row in sorted(rows.items())
    ]
    empty_residue = [
        f"empty_faced_field_{field}_x{count}"
        for field, count in sorted(values["empty"].items())
    ]

    residue = (
        [f"split_unenforced_for_{token}" for token in sorted(unenforced)]
        + [f"enforcement_claim_broken_for_{row['token']}" for row in broken]
        + [f"aspect_undeclared_in_{row['path']}" for row in violations]
        + foreign_residue
        + empty_residue
        + sorted(gaps)
    )

    verdict = (
        "TRANSLATION_SCRUB_CLOSED" if not residue
        else "TRANSLATION_SCRUB_OPEN_CARRIED"
    )

    receipt: dict[str, Any] = {
        "schema": "pie_translation_scrub_gate_v0_1",
        "date": str(date.today()),
        "tool_surface": "Scrub",
        "direct_read": "typed intake legality gate for symbols before core admission",
        "ledger": str(LEDGER.relative_to(PIE_ROOT)),
        "entry_count": len(entries),
        "enforced": enforced,
        "enforced_count": len(enforced),
        "unenforced": sorted(unenforced),
        "unenforced_count": len(unenforced),
        "broken_enforcement_claims": broken,
        "aspect_violations": violations,
        "value_face_scan": values,
        "unwritten_faces": sorted(gaps),
        "typed_read": (
            "a split written only in prose does not gate anything; the token still quotients its "
            "faces at every occurrence until a site-keyed map in code carries the face"
        ),
        "next_action_class": "symbol_scrub_rerun" if residue else "",
        "closure": "OPEN_CARRIED" if residue else "ACCEPTED",
        "carried_residue": residue,
        "verdict": verdict,
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(
        "\n".join(
            ["# TRANSLATION_SCRUB_GATE_v0_1", "",
             f"- verdict: `{verdict}`",
             f"- ledger entries: {len(entries)}",
             f"- enforced: {len(enforced)}",
             f"- unenforced: {len(unenforced)}",
             f"- aspect violations: {len(violations)}",
             f"- unwritten faces: {len(gaps)}", "",
             "## Enforced", ""]
            + ([f"- `{row}`" for row in enforced] or ["- none"])
            + ["", "## Unenforced", ""]
            + [f"- `{token}`" for token in sorted(unenforced)]
            + ["", "## Aspect violations", ""]
            + ([f"- `{row['path']}` — {row['read']}" for row in violations] or ["- none"])
            + [""]
        ),
        encoding="utf-8",
    )

    print(json.dumps({
        "verdict": verdict,
        "entries": len(entries),
        "enforced": len(enforced),
        "unenforced": len(unenforced),
        "broken_claims": broken,
        "aspect_violations": violations,
        "value_face_scan": values,
        "unwritten_faces": sorted(gaps),
        "next_action_class": receipt["next_action_class"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

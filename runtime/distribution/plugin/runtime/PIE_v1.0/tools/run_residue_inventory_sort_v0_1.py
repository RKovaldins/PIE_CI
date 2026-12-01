"""Sort the carried-residue inventory by seat.

    Sort_2 -- same-operation classes + real separators + carried residue

The discarded block is not formless. All_split emits siblings of equal rank, so
Q X Q carries the structure of Pi X Pi complemented, and if that holds then the
residue already written across runs/ should partition into the same seats the
built side uses rather than into a pile.

This sorts on the seated vocabulary only. Every key below is a word the core or
a seated role text already uses; nothing is classified by resemblance, and a
string matching no seat is reported unclassified instead of being pushed into
the nearest one. A forced classification would manufacture the symmetry the sort
is supposed to test.

Two coordinates, the same pair Vertere reads:

    seat   which of the seated seats the residue names
    tau    +1 forcing / 0 interface / -1 discarded

tau is read from the verb, not the noun. A residue that names something absent
and demanded is +1; one that names a relation held open is 0; one that names
something lost or carried is -1.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUNS = PIE_ROOT / "runs"
RUN_DIR = PIE_ROOT / "runs" / "residue_inventory_sort_v0_1"
JSON_OUT = RUN_DIR / "residue_inventory_sort_v0_1.json"
MD_OUT = RUN_DIR / "RESIDUE_INVENTORY_SORT_v0_1.md"

RESIDUE_KEYS = ("carried_residue", "residue", "carried_debt", "residue_ledger")

# Seat vocabulary. Every term is taken from a seated role text, a core operator
# name, or a receipt field the scrub gate already enforces.
SEAT_TERMS: dict[str, tuple[str, ...]] = {
    "seat": ("seat", "unseated", "occupan", "occupied", "empty", "fiber", "cell", "slot"),
    "operation": ("operator", "separator", "split", "sort", "select", "pack",
                  "render", "transport", "compile", "route"),
    "class": ("class", "identity", "quotient", "same-same", "same_same",
              "compare", "face", "shape"),
    "witness": ("witness", "evidence", "observ", "measure", "probe"),
    "residue": ("rho_", "residue", "carry", "carried", "debt", "ledger"),
    "promote": ("promot", "stage", "admit", "candidate", "seated_for"),
    "failure": ("fail", "wound", "insufficient", "not_recovered", "lost",
                "overclaim", "unrouted"),
    "receipt": ("receipt", "contract", "record", "provenance", "replay"),
}

# tau read from the verb. Demanded and absent forces the next move; a relation
# held open sits at the interface; something lost or carried is discarded.
TAU_TERMS: dict[int, tuple[str, ...]] = {
    1: ("missing", "unseated", "absent", "required", "needs", "must", "demand", "empty"),
    0: ("open", "partial", "unrouted", "not_yet", "still", "pending", "boundary", "between"),
    -1: ("lost", "carried", "changed", "not_recovered", "discard", "erase", "dropped", "residue"),
}


def classify_seat(text: str) -> list[str]:
    low = text.lower()
    return sorted(seat for seat, terms in SEAT_TERMS.items() if any(t in low for t in terms))


def classify_tau(text: str) -> int | None:
    low = text.lower()
    hits = [tau for tau, terms in TAU_TERMS.items() if any(t in low for t in terms)]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return None
    # More than one verb class present: the interface reading wins, because a
    # residue carrying both a demand and a loss is the relation between them.
    return 0 if 0 in hits else sorted(hits)[0]


def collect() -> Counter:
    found: Counter = Counter()
    for path in RUNS.rglob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                for key, value in node.items():
                    if key in RESIDUE_KEYS and isinstance(value, list):
                        for item in value:
                            if isinstance(item, str) and item.strip():
                                found[item.strip()] += 1
                            elif isinstance(item, dict):
                                for field in ("residue_id", "name", "id", "text", "read"):
                                    if isinstance(item.get(field), str):
                                        found[item[field].strip()] += 1
                                        break
                    walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(payload)
    return found


def main() -> None:
    inventory = collect()

    by_seat: dict[str, Counter] = defaultdict(Counter)
    by_tau: dict[str, Counter] = defaultdict(Counter)
    multi_seat: list[dict[str, Any]] = []
    unclassified: list[dict[str, Any]] = []
    distinct_by_seat: dict[str, int] = defaultdict(int)

    for text, count in inventory.items():
        seats = classify_seat(text)
        tau = classify_tau(text)
        if not seats:
            unclassified.append({"residue": text[:160], "count": count})
            continue
        if len(seats) > 1:
            multi_seat.append({"residue": text[:120], "count": count, "seats": seats})
        for seat in seats:
            by_seat[seat][text] = count
            distinct_by_seat[seat] += 1
            by_tau[seat][str(tau)] += count

    seat_totals = {seat: sum(rows.values()) for seat, rows in by_seat.items()}
    total = sum(inventory.values())
    unclassified_total = sum(row["count"] for row in unclassified)

    receipt: dict[str, Any] = {
        "schema": "pie_residue_inventory_sort_v0_1",
        "date": str(date.today()),
        "tool_surface": "Sort_2",
        "question": "does the discarded block partition into the same seats as the built one",
        "files_scanned": sum(1 for _ in RUNS.rglob("*.json")),
        "distinct_residue_strings": len(inventory),
        "total_occurrences": total,
        "seat_totals_by_occurrence": dict(sorted(seat_totals.items(), key=lambda r: -r[1])),
        "seat_totals_by_distinct_string": dict(sorted(distinct_by_seat.items(), key=lambda r: -r[1])),
        "tau_by_seat": {seat: dict(counts) for seat, counts in sorted(by_tau.items())},
        "multi_seat_strings": sorted(multi_seat, key=lambda r: -r["count"])[:20],
        "unclassified": sorted(unclassified, key=lambda r: -r["count"])[:20],
        "unclassified_total": unclassified_total,
        "top_by_seat": {
            seat: [{"residue": t[:110], "count": c} for t, c in rows.most_common(5)]
            for seat, rows in sorted(by_seat.items(), key=lambda r: -sum(r[1].values()))
        },
        "typed_read": (
            "a residue string names a seat and a face; if the discarded block mirrors the built one "
            "the inventory partitions into the seated seats rather than into a pile"
        ),
        "closure": "ACCEPTED_WITH_RESIDUE" if unclassified else "ACCEPTED",
        "carried_residue": [f"unclassified_residue_x{unclassified_total}"] if unclassified else [],
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(
        "\n".join(
            ["# RESIDUE_INVENTORY_SORT_v0_1", "",
             f"- distinct strings: {len(inventory)}",
             f"- total occurrences: {total}",
             f"- unclassified: {unclassified_total}", "",
             "## By seat (occurrences)", ""]
            + [f"- `{seat}`: {n}" for seat, n in sorted(seat_totals.items(), key=lambda r: -r[1])]
            + ["", "## tau by seat", ""]
            + [f"- `{seat}`: {dict(c)}" for seat, c in sorted(by_tau.items())]
            + [""]
        ),
        encoding="utf-8",
    )

    print(json.dumps({
        "distinct": len(inventory),
        "total": total,
        "seat_totals_by_occurrence": receipt["seat_totals_by_occurrence"],
        "seat_totals_by_distinct_string": receipt["seat_totals_by_distinct_string"],
        "tau_by_seat": receipt["tau_by_seat"],
        "unclassified_total": unclassified_total,
        "unclassified_head": receipt["unclassified"][:6],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

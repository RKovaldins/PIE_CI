"""Offline, deterministic 5W -> reviewable CBRN 1 draft (GTA 03-06-008, 2011).

This is a formatter, not an agent identifier, hazard assessment or transmission tool.
See README.md for the controlled composition vocabulary and deliberate limits.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys


REFERENCE = {
    "document": "GTA 03-06-008",
    "edition": "October 2011",
    "sha256": "2298a0b57f3b3ccfb0b42f1d04082a5913ae7788a2f21e995fda258b5086757a",
    "pages": [2, 9, 10, 12, 13],
}
EVENTS = {
    "CLOUD", "ESD", "EXFIRE", "EXS", "FIRE", "INWAT", "LEAK", "LIQUID",
    "NARDD", "POOL", "RUP", "SPILL",
}
CONTAINERS = {
    "BML", "BMP", "BOM", "BTL", "BUK", "CMP", "CON", "DRM", "GEN", "IBC",
    "ISO", "MNE", "NKN", "NWH", "PIP", "RCT", "RKT", "SHL", "SMP", "SPR",
    "STK", "TNK", "TOR", "WST",
}
DELIVERIES = {
    "AIR", "BOM", "CAN", "DEV", "FFF", "FMS", "FRF", "MLR", "MOR", "NKN",
    "PLT", "RLD", "RNP", "RNR", "RWS", "SHP", "TIR", "TPT",
}
DETECTIONS = {"OTR", "MPDS", "MSDS", "MSVY", "UMPDS", "UMSDS", "UMSVY", "NKN"}
AGENTS = {
    "BL", "BLOD", "CHOK", "G", "H", "INCP", "IRT", "NERV", "NKN", "OTR",
    "PENT", "T", "V", "VMT", "BIO",
}
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
UNKNOWN = {"", "-", "?", "UNKNOWN", "NOT KNOWN", "NKN"}
FIVE_W = ("who", "what", "when", "where", "why")
FIELDS = set(FIVE_W) | {
    "hazard", "radiation", "observer", "bearing", "location_qualifier", "end",
    "basis", "delivery", "delivery_count", "container", "container_count", "event",
    "release", "agent", "persistence", "detection", "un_number", "release_type",
    "radiation_fields", "incident_serial", "terrain", "wind", "weather", "quantity",
    "notes", "actions", "raw_message", "interpretation_notes",
}
ALIASES = {
    "rad": "radiation", "type": "hazard", "incident_type": "hazard",
    "observer_location": "observer", "incident_location": "where", "start": "when",
    "incident_start": "when", "incident_end": "end", "observation": "basis",
    "container_type": "container", "event_description": "event", "ir": "radiation_fields",
}
WORD_CODES = {
    "event": {
        "visible cloud": "CLOUD", "site disruption": "ESD", "explosions and fire": "EXFIRE",
        "exposed source": "EXS", "burning fire": "FIRE", "spill into water": "INWAT",
        "continuous leak": "LEAK", "still liquid pool": "POOL",
        "ruptured tank": "RUP", "small still liquid spill": "SPILL",
    },
    "container": {
        "pressurized gas bottle": "BTL", "generic storage container": "CON",
        "200 l drum": "DRM", "200-l drum": "DRM", "200 litre drum": "DRM",
        "intermediate bulk container": "IBC", "iso container": "ISO",
        "pipe": "PIP", "pipeline": "PIP", "storage tank": "TNK",
    },
    "delivery": {"road transport": "TPT", "plant": "PLT", "aircraft": "AIR", "ship": "SHP"},
    "basis": {"observed": "OBS", "suspected": "SUS"},
    "location_qualifier": {"actual": "AA", "estimated": "EE"},
    "release": {"surface": "SURF", "air": "AIR"},
}


class InputError(ValueError):
    """The input is ambiguous or cannot be represented by this converter."""


def key_name(key: str) -> str:
    key = re.sub(r"[\s-]+", "_", key.strip().lower())
    return ALIASES.get(key, key)


def normalize(data: dict) -> dict[str, str]:
    if not isinstance(data, dict):
        raise InputError("Input must be a JSON object or labelled 5W text.")
    result = {}
    for raw_key, value in data.items():
        key = key_name(raw_key)
        if key not in FIELDS:
            raise InputError(f"Unknown field {raw_key!r}; see README.md for accepted labels.")
        if key in result:
            raise InputError(f"Duplicate field: {key}")
        if key == "radiation" and isinstance(value, bool):
            value = "yes" if value else "no"
        if value is None:
            value = ""
        if not isinstance(value, str):
            raise InputError(f"{key} must be text (radiation also accepts a JSON boolean).")
        if any(ord(c) < 32 and c not in "\r\n\t" for c in value):
            raise InputError(f"Control character in {key}.")
        result[key] = value if key == "raw_message" else " ".join(value.split())
    if not result.get("what") or result["what"].upper() in UNKNOWN:
        raise InputError("What: describe the actual observation; it must not be empty.")
    return result


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_input(text: str) -> dict[str, str]:
    text = text.lstrip("\ufeff")
    if text.lstrip().startswith("{"):
        return normalize(json.loads(text, object_pairs_hook=unique_object))
    meaningful = [line.strip() for line in text.splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
    if meaningful and not re.match(r"^[A-Za-z][A-Za-z _-]*:\s*", meaningful[0]):
        return parse_scene_message(text, meaningful)
    values = {}
    current = None
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.match(r"^([A-Za-z][A-Za-z _-]*):\s*(.*)$", line)
        if match:
            current = key_name(match[1])
            if current not in FIELDS:
                raise InputError(f"Line {number}: unknown label {match[1]!r}.")
            if current in values:
                raise InputError(f"Line {number}: duplicate label {current!r}.")
            values[current] = match[2]
        elif current:
            values[current] += " " + line.strip()
        else:
            raise InputError(f"Line {number}: start with Who:, What:, When:, Where: or Why:.")
    return normalize(values)


def parse_scene_message(text: str, lines: list[str]) -> dict[str, str]:
    """Compact input: sender; scene position; time; incident; actions/status.

    The composer's on-scene convention supplies the observer/incident relation
    and direct observation. Interpretation rules stay inspectable in the result.
    """
    if len(lines) < 4:
        raise InputError("Compact 5W needs sender, scene location, time and event (four lines minimum).")
    description = " ".join(lines[3:])
    data = {
        "who": lines[0], "where": lines[1], "when": lines[2], "what": lines[3],
        "actions": " ".join(lines[4:]),
        "observer": lines[1], "location_qualifier": "AA", "basis": "OBS",
        "raw_message": text,
    }
    notes = ["Compact on-scene convention: position is the scene and observer location; "
             "unqualified incident statements are observed; location is actual, not estimated."]
    if re.search(r"\b(?:estimated|approximately|approx\.?|suspected|possibly|possible|unconfirmed)\b", description, re.I):
        data["basis"] = "SUS"
        notes.append("Qualified incident statement retained as suspected, not observed.")
    if re.search(r"\b(?:estimated|approximately|approx\.?)\b", lines[1], re.I):
        data["location_qualifier"] = "EE"
    clauses = re.split(r"[.;!?\n]+", description)

    def mentions(pattern):
        found = []
        for clause in clauses:
            for match in re.finditer(pattern, clause, re.I):
                prefix = clause[:match.start()]
                if re.search(r"\b(?:no|not|without|negative for|ruled out)\b[^,;.!?]*$", prefix, re.I):
                    continue
                if re.match(r"\s+(?:(?:was|is|has been)\s+)?(?:not detected|ruled out|absent|negative)\b",
                            clause[match.end():], re.I):
                    continue
                found.append((clause, match))
        return found

    numbers = {word: str(i) for i, word in enumerate(
        "zero one two three four five six seven eight nine ten".split())}

    def extract_count(found):
        counts = set()
        for clause, match in found:
            count_match = re.search(
                r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
                r"(?:(?:ruptured|damaged|overturned|derailed|parked|burning|leaking|nominal)\s+)*$",
                clause[:match.start()], re.I)
            if count_match:
                number = numbers.get(count_match[1].lower(), count_match[1])
                if int(number) > 0:
                    counts.add(number)
        return next(iter(counts)) if len(counts) == 1 else ""

    un_numbers = {m[1][1] for m in mentions(r"\bUN[ -]?(\d{4})\b")}
    if len(un_numbers) == 1:
        data["un_number"] = next(iter(un_numbers))
    elif len(un_numbers) > 1:
        notes.append("Multiple UN numbers: retained in narrative, not collapsed into one substance.")
    rail = mentions(r"\b(?:rail(?:way|road)?[ -]?(?:tank[ -]?)?cars?|railcars?)\b")
    truck = mentions(r"\b(?:trucks?|lorries|road transport)\b")
    if rail and not truck:
        data["delivery"], data["delivery_count"] = "RLD", extract_count(rail)
    elif truck and not rail:
        data["delivery"], data["delivery_count"] = "TPT", extract_count(truck)
    elif rail and truck:
        notes.append("Multiple delivery groups: split the report; no single group selected.")
    container_matches = {
        "DRM": mentions(r"\b(?:nominal\s+)?200\s*[- ]?\s*(?:l|litres?|liters?)\s+drums?\b"),
        "BTL": mentions(r"\b(?:pressuri[sz]ed\s+gas|gas\s+pressure)\s+bottles?\b"),
        "IBC": mentions(r"\b(?:intermediate bulk containers?|IBCs?)\b"),
        "CON": mentions(r"\b(?:generic\s+)?storage containers?\b"),
        "TNK": mentions(r"\b(?:storage\s+)?tanks?\b"),
        "PIP": mentions(r"\b(?:pipes?|pipelines?)\b"),
    }
    containers = [name for name, matches in container_matches.items() if matches]
    if len(containers) == 1:
        data["container"] = containers[0]
        data["container_count"] = extract_count(container_matches[containers[0]])
    elif len(containers) > 1:
        notes.append("Multiple container groups: retained in narrative; no single type selected.")
    pool = mentions(r"\b(?:liquid pools?|pools? of liquid|pooled liquid)\b")
    rupture = mentions(r"\bruptur(?:ed|e)\b")
    # Recovered from the composer's stated domain convention, not a demand for
    # a new Container field: rail commodity containment is the tank in this case.
    rail_tank = bool(rail and rupture and pool and data.get("un_number") and not containers)
    if rail_tank:
        data["container"] = "TNK"
        data["container_count"] = data.get("delivery_count", "")
        data["event"] = "RUP"
        notes.append("Composer convention: ruptured rail car + liquid pool + UN identifier "
                     "denotes tank containment (TNK/RUP); pool remains in narrative.")
    else:
        events = {
            "POOL": pool,
            "RUP": mentions(r"\b(?:ruptured (?:storage )?tank|tank (?:has )?ruptured)\b"),
            "LEAK": mentions(r"\b(?:continuous(?:ly)? (?:leak(?:ing)?|flow(?:ing)?)|leak(?:ing)? continuously)\b"),
            "CLOUD": mentions(r"\bvisible cloud\b"),
            "EXS": mentions(r"\bexposed source\b"),
            "ESD": mentions(r"\bsite disruption\b"),
            "INWAT": mentions(r"\bspill(?:ed)? into (?:the )?water\b"),
            "FIRE": mentions(r"\b(?:burning fire|flames)\b"),
        }
        selected = [event for event, matches in events.items() if matches]
        if "RUP" in selected:
            data["event"] = "RUP"
        elif len(selected) == 1:
            data["event"] = selected[0]
        elif selected:
            notes.append("Multiple event descriptions: retained in narrative; no arbitrary primary selected.")
    if pool:
        data["release"] = "SURF"
        notes.append("Liquid pool supplies a surface-release interpretation, not airborne measurements.")
    if mentions(r"\b(?:continuous(?:ly)? (?:leak(?:ing)?|flow(?:ing)?)|leak(?:ing)? continuously)\b"):
        data["release_type"] = "CONT"
    if mentions(r"\b(?:radiological|radioactive|radiation|RAD)\b"):
        data["radiation"] = "yes"
        data.pop("un_number", None)
        data.pop("release", None)
        notes.append("Radiation mention selects RAD; UN text remains narrative, not a fabricated IR field.")
    data["interpretation_notes"] = " ".join(notes)
    return normalize(data)


def atom(value: str, field: str) -> str:
    if "/" in value or any(c in value for c in "\r\n"):
        raise InputError(f"{field}: slash/newline would change report field boundaries.")
    return value


def code(data: dict, field: str, choices: set[str]) -> str:
    raw = data.get(field, "")
    value = WORD_CODES.get(field, {}).get(raw.lower(), raw.upper())
    if value in UNKNOWN:
        return "-"
    if value not in choices:
        raise InputError(f"{field}: {raw!r} is not supported; use {', '.join(sorted(choices))}.")
    return value


def count(data: dict, field: str) -> str:
    value = data.get(field, "")
    if value.upper() in UNKNOWN:
        return "-"
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise InputError(f"{field}: use a positive integer or unknown; never use volume as a count.")
    return value


def dtg(raw: str, field: str, issues: list[str]) -> str:
    if raw.upper() in UNKNOWN:
        issues.append(f"{field}: not recorded")
        return "-"
    match = re.fullmatch(r"(\d{2})(\d{2})(\d{2})([A-IK-Z])([A-Z]{3})(\d{4}|\d{2})", raw.upper())
    try:
        if match:
            day, hour, minute, zone, month, year = match.groups()
            validation_year = int(year) if len(year) == 4 else 2000 + int(year)
            datetime(validation_year, MONTHS.index(month) + 1, int(day), int(hour), int(minute))
            if len(year) == 2:
                issues.append(f"{field}: supplied two-digit year retained; century not expanded")
            return raw.upper()  # Explicit military zone is retained, never assumed.
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if value.tzinfo is None:
            issues.append(f"{field}: timezone absent; raw time retained in input, not guessed")
            return "-"
        value = value.astimezone(timezone.utc)
        if value.second or value.microsecond:
            issues.append(f"{field}: DTG has minute precision; seconds retained in input")
        return f"{value.day:02}{value.hour:02}{value.minute:02}Z{MONTHS[value.month-1]}{value.year:04}"
    except (ValueError, OverflowError):
        issues.append(f"{field}: invalid date/time; use a DTG or ISO 8601 with timezone")
        return "-"


def slash_fields(raw: str, field: str, size: int) -> list[str]:
    parts = raw.split("/")
    if len(parts) != size or any(not p or p != p.strip() for p in parts):
        raise InputError(f"{field}: supply exactly {size} slash-separated fields; use '-' for unknown.")
    for part in parts:
        atom(part, field)
    return parts


def profile(data: dict, issues: list[str]) -> tuple[str, str]:
    hazard = data.get("hazard", "").upper()
    hazard = {"C": "CHEM", "CHEMICAL": "CHEM", "B": "BIO", "BIOLOGICAL": "BIO",
              "R": "RAD", "RADIOLOGICAL": "RAD", "C/B": "CB", "CHEM/BIO": "CB"}.get(hazard, hazard)
    if hazard in UNKNOWN:
        hazard = "CB"
    if hazard not in {"CB", "CHEM", "BIO", "RAD"}:
        raise InputError("Hazard: use CHEM, BIO, RAD or C/B. Nuclear/mixed reports are outside this script.")
    radiation = data.get("radiation", "").upper()
    if radiation not in UNKNOWN | {"YES", "TRUE", "RAD", "RADIOLOGICAL", "NO", "FALSE"}:
        raise InputError("Radiation: use yes, no or unknown.")
    positive = radiation in {"YES", "TRUE", "RAD", "RADIOLOGICAL"}
    negative = radiation in {"NO", "FALSE"}
    if (hazard == "RAD" and negative) or (positive and hazard in {"CHEM", "BIO"}):
        raise InputError("Conflicting hazard/radiation markers; split mixed events into separately reviewed reports.")
    if positive:
        hazard = "RAD"
    if hazard != "RAD" and data.get("radiation_fields"):
        raise InputError("Radiation fields were supplied without a RAD selection; set Hazard: RAD or Rad: yes.")
    if hazard == "RAD":
        if any(data.get(k) for k in ("release", "agent", "persistence", "detection", "un_number")):
            raise InputError("RAD uses IR, not chemical/biological I fields; do not silently discard mixed inputs.")
        return "RAD", "RAD"
    if hazard == "CB":
        issues.append("incident_type: C/B layout selected by default; CHEM versus BIO remains unspecified")
    if re.search(r"\b(radiation|radiological|radioactive)\b", data["what"], re.I) and radiation in UNKNOWN:
        issues.append("What mentions radiation: explicitly select Rad: yes or Hazard: RAD if applicable")
    return "C/B", hazard if hazard != "CB" else "NKN"


def convert(data: dict) -> dict:
    data = normalize(data)
    issues = []
    layout, report_type = profile(data, issues)
    lines = {}
    for field in FIVE_W:
        if field == "why" and data.get("raw_message"):
            continue  # this message's fifth W carries actions/status, not an invented cause
        if data.get(field, "").upper() in UNKNOWN:
            issues.append(f"5W.{field}: not recorded")

    def put(label, parts, fields):
        lines[label] = {"fields": parts, "source_fields": fields}
        for part, field in zip(parts, fields):
            if part == "-" and field != "end":
                issues.append(f"{label}.{field}: unknown")

    if data.get("incident_serial"):
        serial = slash_fields(data["incident_serial"], "incident_serial", 4)
        expected = {"CHEM": {"C"}, "BIO": {"B"}, "RAD": {"R"}, "NKN": {"C", "B", "U"}}
        if serial[-1].upper() not in expected[report_type]:
            raise InputError("incident_serial: incident-type suffix contradicts selected report type.")
        put("A", serial, ["incident_serial"] * 4)

    observer = atom(data.get("observer", ""), "observer") or "-"
    bearing = data.get("bearing", "").replace(" ", "").upper()
    if bearing and bearing not in UNKNOWN:
        match = re.fullmatch(r"(\d{1,4})(DGM|DGT|DGG|MLM|MLT|MLG)", bearing)
        if not match or int(match[1]) > (360 if match[2].startswith("D") else 6400):
            raise InputError("bearing: include the direction AND reference/unit, e.g. 235DGG or 2500MLG.")
    else:
        bearing = "-"
    if observer.upper() in UNKNOWN:
        observer = "-"
    put("B", [observer, bearing], ["observer", "bearing"])
    if data.get("raw_message") and bearing == "-":
        issues.remove("B.bearing: unknown")
    start = dtg(data.get("when", ""), "when", issues)
    end = dtg(data["end"], "end", issues) if data.get("end", "").upper() not in UNKNOWN else "-"
    put("D", [start, end], ["when", "end"])
    location = atom(data.get("where", ""), "where")
    if location.upper() not in UNKNOWN:
        put("F", [location, code(data, "location_qualifier", {"AA", "EE", "NKN"})],
            ["where", "location_qualifier"])
    put("G", [code(data, "basis", {"OBS", "SUS"}), code(data, "delivery", DELIVERIES),
              count(data, "delivery_count"), code(data, "container", CONTAINERS),
              count(data, "container_count")],
        ["basis", "delivery", "delivery_count", "container", "container_count"])
    if layout == "RAD":
        ir = slash_fields(data["radiation_fields"], "radiation_fields", 5) if data.get("radiation_fields") else ["-"] * 5
        put("IR", ir, [f"radiation_fields[{i}]" for i in range(5)])
        issues.append("IR: caller-supplied fields need radiological specialist review; vocabulary is not inferred")
    else:
        agent = code(data, "agent", AGENTS)
        if (report_type == "CHEM" and agent == "BIO") or (report_type == "BIO" and agent not in {"BIO", "NKN", "OTR", "-"}):
            raise InputError("agent: contradicts CHEM/BIO selection; put unclassified substance details in What.")
        un = data.get("un_number", "")
        if un.upper() in UNKNOWN:
            un = "-"
        elif not re.fullmatch(r"\d{4}", un):
            raise InputError("un_number: exactly four digits, or unknown.")
        put("I", [code(data, "release", {"AIR", "SURF", "NKN"}), agent,
                  code(data, "persistence", {"P", "NP", "T", "NKN"}),
                  code(data, "detection", DETECTIONS), un],
            ["release", "agent", "persistence", "detection", "un_number"])
    put("MR", [code(data, "event", EVENTS), code(data, "release_type", {"CONT", "PUFF"})],
        ["event", "release_type"])
    for field, label, size in (("terrain", "T", 2), ("wind", "Y", 2), ("weather", "Z", 5)):
        if data.get(field):
            put(label, slash_fields(data[field], field, size), [field] * size)
            issues.append(f"{label}: explicit field order retained; values need reviewer validation")
    # Narrative is preserved as data. Delimiters cannot inject extra report lines.
    narrative = "; ".join(f"{key.upper()}: {value}" for key, value in data.items()
                          if key in FIVE_W or key in {"quantity", "notes", "actions"})
    escaped = narrative.replace("/", " (slash) ")
    if escaped != narrative:
        issues.append("GENTEXT: narrative slashes escaped; original text retained in source_input")
    lines["GENTEXT"] = {"fields": ["CBRNINFO", escaped], "source_fields": ["source_input"]}
    return {
        "schema": "fivew-cbrn1-draft-v0.1", "status": "DRAFT_REVIEW_REQUIRED",
        "layout": layout, "report_type": report_type, "reference": REFERENCE.copy(),
        "source_input": data, "lines": lines, "review_items": list(dict.fromkeys(issues)),
        "interpretation_notes": data.get("interpretation_notes", ""),
        "limits": ["No chemical/biological agent identification or radiation exclusion is inferred.",
                   "Coordinates/places are copied, not geocoded or independently validated.",
                   "Compact input uses documented on-scene reporting conventions, not unrestricted NLP.",
                   "One event/container group per report; split multiple distinct groups.",
                   "2011 reference-based draft, not current-standard certification or an approved transmission."],
    }


def render(report: dict) -> str:
    output = ["DRAFT - HUMAN REVIEW REQUIRED", f"CBRN 1 {report['report_type']}",
              f"# Layout: {report['layout']}; source: GTA 03-06-008 (October 2011)"]
    output.extend(label + "/" + "/".join(line["fields"]) + "//"
                  for label, line in report["lines"].items())
    output += ["", "REVIEW ITEMS (not report lines):"]
    output.extend("- " + issue for issue in report["review_items"])
    if report.get("interpretation_notes"):
        output += ["", "INTERPRETATION:", report["interpretation_notes"]]
    return "\n".join(output) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Labelled UTF-8 text or JSON input; '-' reads stdin")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("-o", "--output", type=Path, help="New output file (never overwrites an existing file)")
    args = parser.parse_args(argv)
    try:
        text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        result = convert(parse_input(text))
        output = render(result) if args.format == "text" else json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            if args.input != "-" and args.output.resolve() == Path(args.input).resolve():
                raise InputError("Output must not replace the input.")
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(output)
        else:
            sys.stdout.write(output)
    except (InputError, OSError, ValueError) as exc:
        print(f"Input/output error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

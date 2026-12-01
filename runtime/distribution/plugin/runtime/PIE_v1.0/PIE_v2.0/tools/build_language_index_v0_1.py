"""Import the actual English/Latin cabbage ledger; preserve its candidate roles."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import shutil

from pie_language_index_v0_1 import SCHEMA, TOKEN_PATTERN, canonical, digest, normalize

V2 = Path(__file__).resolve().parents[1]
OUTPUT = V2 / "piles/serena_nl_translation_v0_1/LANGUAGE_INDEX_v0_1.json"
LEDGERS = ("english_ledger", "latin_ledger", "operators", "gists", "mirrors", "failures")


def build(ledger, output=OUTPUT):
    ledger, output = Path(ledger).resolve(), Path(output).resolve()
    sources, corpus = [], {}
    archive = output.parent / "language_sources/valodas_kaposti"
    archive.mkdir(parents=True, exist_ok=True)
    for name in LEDGERS:
        source = ledger / (name + ".jsonl")
        target = archive / source.name
        if source != target:
            shutil.copyfile(source, target)
        raw = target.read_bytes()
        rows = [json.loads(line) for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
        corpus[name] = rows
        sources.append({"id": name, "path": target.relative_to(output.parent).as_posix(),
                        "sha256": hashlib.sha256(raw).hexdigest(), "records": len(rows)})
    # Preserve interpretive rules alongside their exact archived corpus.
    for name in ("README.md", "continuity/LOAD_BEARING_WORD_PROTOCOL.md", "continuity/TRANSLATION_LAYER.md"):
        source = ledger / name
        if source.is_file() and not source.is_relative_to(archive):
            target = archive / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    seed = V2 / "piles/natural_language_operator_index_v0_1/SEED_INDEX.json"
    seed_target = output.parent / "language_sources/NATURAL_LANGUAGE_SEED.json"
    shutil.copyfile(seed, seed_target)
    sources.append({"id": "natural_language_seed", "path": seed_target.relative_to(output.parent).as_posix(),
                    "sha256": hashlib.sha256(seed_target.read_bytes()).hexdigest()})
    senses, by_surface, by_operator = {}, defaultdict(list), defaultdict(list)

    def add(row):
        if row["id"] in senses:
            raise ValueError("duplicate sense: " + row["id"])
        senses[row["id"]] = row
        for surface in dict.fromkeys(normalize(s) for s in row["surfaces"] if str(s).strip()):
            by_surface[surface].append(row["id"])
        for op in row.get("operator_family", []):
            by_operator[op].append(row["id"])

    for name, language in (("english_ledger", "en"), ("latin_ledger", "la")):
        for line, row in enumerate(corpus[name], 1):
            add({"id": row["id"], "language": language,
                "surfaces": [row["lemma"], *[f for f in row.get("forms", []) if isinstance(f, str)]],
                "meaning": row["operational_gist"], "formal_shape": row["formal_shape"],
                "operator_family": row["operator_family"], "status": row["status"],
                "role": "CABBAGE_WORD_SENSE_CANDIDATE", "source": {
                    "source_id": name, "line": line, "record_sha256": digest(row)}})
    for i, row in enumerate(json.loads(seed.read_text(encoding="utf-8"))["entries"]):
        add({"id": row["sense_id"], "language": row["language"], "surfaces": row["surfaces"],
            "meaning": row["carrier"], "formal_shape": row["formalization"],
            "operator_family": [], "role": row["role"], "status": row["status"],
            "source": {"source_id": "natural_language_seed", "pointer": "/entries/" + str(i),
                       "record_sha256": digest(row)}})
    operators = {}
    for line, row in enumerate(corpus["operators"], 1):
        operators[row["id"]] = {"id": row["id"], "definition": row["explicit_operator"],
            "gist": row["gist"], "primitive_stack": row["primitive_stack"], "status": row["status"],
            "failure_modes": row["failure_modes"], "source": {
                "source_id": "operators", "line": line, "record_sha256": digest(row)}}
    mirrors = [{**{k: row[k] for k in ("id", "operator", "relation", "status", "receipt")},
                "source": {"source_id": "mirrors", "line": line, "record_sha256": digest(row)}}
               for line, row in enumerate(corpus["mirrors"], 1)]
    for row in senses.values():
        if not set(row["operator_family"]) <= set(operators):
            raise ValueError("sense names an absent operator family")
    data = {"schema": SCHEMA, "authority": "SOURCE_BOUND_INDEX_NOT_UNIVERSAL_DICTIONARY_OR_EXECUTOR",
        "sources": sources, "senses": senses, "operators": operators, "mirrors": mirrors,
        "by_surface": dict(sorted(by_surface.items())), "by_operator": dict(sorted(by_operator.items())),
        "max_surface_tokens": max(len(TOKEN_PATTERN.findall(s)) for s in by_surface),
        "counts": {"senses": len(senses), "languages": dict(Counter(r["language"] for r in senses.values())),
                   "surfaces": len(by_surface), "operator_families": len(operators), "mirrors": len(mirrors)},
        "open_residue": ["Ledger senses and language mirrors retain their source candidate status.",
                         "General sentence interpretation and contract construction require further bindings."]}
    data["index_sha256"] = digest(data)
    output.write_bytes(canonical(data) + b"\n")
    return {"path": str(output), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(), **data["counts"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=V2.parent.parent / "Valodas Kāposti/language_ledger")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(build(args.ledger, args.output), ensure_ascii=False))

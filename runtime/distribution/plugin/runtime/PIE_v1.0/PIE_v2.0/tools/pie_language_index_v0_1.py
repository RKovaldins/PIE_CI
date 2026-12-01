"""Recoverable lexical candidates. A lexical hit never admits an operation.

The source ledger's RELATED_OPERATION mirrors are deliberately not equality.
Indexes are portable: source paths are relative to the index, never sender paths.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

SCHEMA = "pie-recoverable-language-index-v0.1"
DEFAULT_INDEX = Path(__file__).resolve().parents[1] / "piles/serena_nl_translation_v0_1/LANGUAGE_INDEX_v0_1.json"
TOKEN_PATTERN = re.compile(r"(?:\w|[\u0300-\u036f])+(?:['’-](?:\w|[\u0300-\u036f])+)*|[^\w\s]", re.UNICODE)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def normalize(value):
    """Keep accents, word boundaries and punctuation; normalize equivalent Unicode."""
    return " ".join(unicodedata.normalize("NFC", str(value)).casefold().split())


def language_code(value):
    return {"en": "en", "english": "en", "la": "la", "latin": "la",
            "lv": "lv", "latvian": "lv"}.get(normalize(value or ""))


def load_index(path=DEFAULT_INDEX):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError("wrong language index schema")
    content = {k: v for k, v in data.items() if k != "index_sha256"}
    if digest(content) != data.get("index_sha256"):
        raise ValueError("language index content digest mismatch")
    for source in data["sources"]:
        relative = Path(source["path"])
        target = (path.parent / relative).resolve()
        if relative.is_absolute() or not target.is_relative_to(path.parent):
            raise ValueError("language source escapes index root")
        if not target.is_file():
            raise ValueError("MISSING_SOURCE: " + source["id"])
        if hashlib.sha256(target.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError("STALE_SOURCE: " + source["id"])
    data["_location"] = str(path)
    return data


def source_binding(index, reference):
    source = next(s for s in index["sources"] if s["id"] == reference["source_id"])
    return {**reference, "path": str((Path(index["_location"]).parent / source["path"]).resolve()),
            "sha256": source["sha256"]}


def compact_sense(row, index=None):
    result = {key: row[key] for key in ("id", "language", "surfaces", "meaning",
            "formal_shape", "operator_family", "status", "role", "source") if key in row}
    if index:
        result["source"] = source_binding(index, row["source"])
    return result


def lookup(index, query, source_language=None, target_language=None, limit=32):
    """Return competing senses and source-declared related-language candidates."""
    if not 1 <= limit <= 128:
        raise ValueError("lookup limit must be between 1 and 128")
    lang, target = language_code(source_language), language_code(target_language)
    key = normalize(query)
    ids = index["by_surface"].get(key, [])
    if query in index["senses"]:
        ids = [query]
    rows = [index["senses"][sid] for sid in ids
            if not lang or index["senses"][sid]["language"] == lang]
    families = sorted({op for row in rows for op in row.get("operator_family", [])})
    related = []
    if target:
        for mirror in index["mirrors"]:
            if mirror["operator"] not in families:
                continue
            targets = [sid for sid in index["by_operator"].get(mirror["operator"], [])
                       if index["senses"][sid]["language"] == target]
            related.append({"mirror_id": mirror["id"], "relation": mirror["relation"],
                "status": mirror["status"], "source": source_binding(index, mirror["source"]),
                "sense_ids": targets[:limit], "total": len(targets),
                "truncated": len(targets) > limit, "translation_equality_established": False})
    return {"schema": "pie-lexical-recovery-v0.1", "query": query,
        "index_sha256": index["index_sha256"],
        "verdict": "LEXICAL_OR" if len(rows) > 1 else "LEXICAL_CANDIDATE" if rows else "UNRESOLVED_LEXEME",
        "senses": [compact_sense(row, index) for row in rows[:limit]], "total_senses": len(rows),
        "truncated": len(rows) > limit, "related_language_candidates": related,
        "operator_definitions": [{**index["operators"][op], "source": source_binding(index, index["operators"][op]["source"])} for op in families if op in index["operators"]],
        "authority": "SOURCE_BOUND_CANDIDATES_NOT_OPERATION_ADMISSION"}


def document_lattice(index, text, source_language=None, max_matches=128):
    """Index occurrences without erasing overlap, polysemy, or original offsets."""
    lang = language_code(source_language)
    tokens = list(TOKEN_PATTERN.finditer(text))
    max_width = index["max_surface_tokens"]
    matches, total = [], 0
    for i, first in enumerate(tokens):
        for width in range(1, min(max_width, len(tokens) - i) + 1):
            last = tokens[i + width - 1]
            surface = text[first.start():last.end()]
            ids = index["by_surface"].get(normalize(surface), [])
            ids = [sid for sid in ids if not lang or index["senses"][sid]["language"] == lang]
            if not ids:
                continue
            total += 1
            if len(matches) < max_matches:
                matches.append({"surface": surface, "start": first.start(), "end": last.end(),
                    "sense_ids": ids, "verdict": "LEXICAL_OR" if len(ids) > 1 else "LEXICAL_CANDIDATE"})
    used = {sid for match in matches for sid in match["sense_ids"]}
    return {"schema": "pie-language-occurrence-lattice-v0.1", "index_sha256": index["index_sha256"],
        "matches": matches, "total_matches": total, "truncated": total > len(matches),
        "senses": {sid: compact_sense(index["senses"][sid], index) for sid in sorted(used)},
        "authority": "LEXICAL_OCCURRENCES_NOT_SENTENCE_ENTAILMENT_OR_EXECUTION",
        "sentence_composition": "OPEN_BEYOND_SOURCE_RECORDED_CONTROLS"}


def recover_record(index_path, sense_id):
    """Recover the actual complete source row, checking corpus and row identities."""
    path = Path(index_path).resolve()
    data = load_index(path)
    row = data["senses"][sense_id]
    ref = row["source"]
    source = next(s for s in data["sources"] if s["id"] == ref["source_id"])
    text = (path.parent / source["path"]).read_text(encoding="utf-8-sig")
    if ref.get("line"):
        original = json.loads(text.splitlines()[ref["line"] - 1])
    else:
        original = json.loads(text)
        for part in ref["pointer"].strip("/").split("/"):
            original = original[int(part)] if isinstance(original, list) else original[part]
    if digest(original) != ref["record_sha256"]:
        raise ValueError("source row does not match indexed sense")
    return {"sense": compact_sense(row), "record": original, "source_verified": True}

#!/usr/bin/env python3
"""Typed invariant-preserving translation for PIE operation grammars."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import importlib.util
from pathlib import Path
from typing import Any, Iterable


CONTRACT_ID = "PIE.UNIVERSAL_TRANSLATION.v0_1"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = (
    ROOT
    / "piles"
    / "serena_nl_translation_v0_1"
    / "OPERATION_GLOSSARY_TYPED_v0_1.json"
)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def normalize(value: str) -> str:
    folded = unicodedata.normalize("NFC", value.strip()).casefold()
    alphanumeric = "".join(character for character in folded if character.isalnum())
    # Punctuation-only operators are lawful symbols, not empty language.
    return alphanumeric if alphanumeric else folded


def load_registry(path: Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_registry(data)
    return data


def validate_registry(data: dict[str, Any]) -> None:
    if data.get("schema") != "pie_typed_operation_glossary_v0_1":
        raise ValueError("wrong registry schema")
    if data.get("contract_id") != CONTRACT_ID:
        raise ValueError("wrong translation contract")
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("registry has no entries")
    required = {
        "id",
        "domain",
        "name",
        "symbols",
        "arity",
        "family",
        "invariant",
        "carrier",
        "effect",
        "properties",
        "boundary",
    }
    ids = [entry.get("id") for entry in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate operation id")
    known = set(ids)
    for entry in entries:
        missing = sorted(required - set(entry))
        if missing:
            raise ValueError(f"{entry.get('id')}: missing {missing}")
        conjugate = entry.get("conjugate")
        if conjugate is not None and conjugate not in known:
            raise ValueError(f"{entry['id']}: unknown conjugate {conjugate}")


def operation_h(entry: dict[str, Any]) -> dict[str, Any]:
    """Epoch-7 turtle criterion: stable operation shape, not its label."""
    return {
        "arity": entry["arity"],
        "invariant": entry["invariant"],
    }


def operation_turtle(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "preserved_criterion": operation_h(entry),
        "allowed_variation": {
            "domain": entry["domain"],
            "name": entry["name"],
            "symbols": entry["symbols"],
            "carrier": entry["carrier"],
            "effect_rendering": entry["effect"],
            "local_properties": entry["properties"],
        },
        "exclusion_boundary": entry["boundary"],
    }


def aliases(entry: dict[str, Any]) -> set[str]:
    values = {entry["id"], entry["name"], *entry["symbols"]}
    values.update(entry.get("aliases", []))
    return {normalize(str(value)) for value in values if normalize(str(value))}


def raw_aliases(entry: dict[str, Any]) -> set[str]:
    values = {entry["id"], entry["name"], *entry["symbols"]}
    values.update(entry.get("aliases", []))
    return {str(value).strip() for value in values if str(value).strip()}


def surface_tokens(text: str) -> list[dict[str, Any]]:
    pattern = re.compile(r"<<|>>|->|:=|\*\*|(?:\w|[\u0300-\u036f])+(?:['’-](?:\w|[\u0300-\u036f])+)*|[^\w\s]", re.UNICODE)
    return [
        {
            "surface": match.group(0),
            "start": match.start(),
            "end": match.end(),
            "normalized": normalize(match.group(0)),
        }
        for match in pattern.finditer(text)
    ]


def _alias_matches(text: str, alias: str) -> Iterable[tuple[int, int]]:
    escaped_parts = [re.escape(part) for part in alias.split()]
    body = r"\s+".join(escaped_parts)
    if any(character.isalnum() for character in alias):
        pattern = re.compile(r"(?<!\w)" + body + r"(?!\w)", re.IGNORECASE)
    else:
        pattern = re.compile(body)
    for match in pattern.finditer(text):
        yield match.start(), match.end()


def tokenize_document(
    registry: dict[str, Any],
    text: str,
    source_domain: str | None = None,
    target_domain: str | None = None,
) -> dict[str, Any]:
    """Epoch-10 lossless token lattice with typed operation-face matches."""
    entries = registry["entries"]
    if source_domain:
        entries = [
            entry
            for entry in entries
            if normalize(entry["domain"]) == normalize(source_domain)
        ]
    grouped: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for entry in entries:
        for alias in raw_aliases(entry):
            for start, end in _alias_matches(text, alias):
                bucket = grouped.setdefault((start, end), [])
                if all(existing["id"] != entry["id"] for existing in bucket):
                    bucket.append(entry)

    # Longest match wins only against an overlapping shorter span. Equal spans
    # retain all candidate identities and therefore preserve a forced OR.
    ordered = sorted(grouped, key=lambda span: (span[0], -(span[1] - span[0])))
    selected: list[tuple[int, int]] = []
    for span in ordered:
        if any(span[0] < old_end and old_start < span[1] for old_start, old_end in selected):
            continue
        selected.append(span)
    selected.sort()

    packets: list[dict[str, Any]] = []
    for start, end in selected:
        candidates = grouped[(start, end)]
        surface = text[start:end]
        # A punctuation glyph can be an operator or ordinary prose punctuation.
        # Epoch 10 has no syntax parser yet, so even a single registry match must
        # retain that lexical OR instead of fabricating an operation face.
        lexical_or = not any(character.isalnum() for character in surface)
        packet: dict[str, Any] = {
            "surface": surface,
            "start": start,
            "end": end,
            "verdict": (
                "TOKEN_FACE"
                if len(candidates) == 1 and not lexical_or
                else "TOKEN_OR"
            ),
            "candidates": [compact_face(entry) for entry in candidates],
        }
        if lexical_or:
            packet["lexical_residue"] = (
                "bare punctuation may be prose rather than an operation"
            )
        if len(candidates) == 1 and not lexical_or:
            source = candidates[0]
            packet["typed_translation"] = translate(
                registry,
                source["id"],
                source_domain=source["domain"],
                target_domain=target_domain,
            )
        packets.append(packet)

    atomic = surface_tokens(text)
    residue = [
        token
        for token in atomic
        if not any(
            start <= token["start"] and token["end"] <= end
            for start, end in selected
        )
    ]
    if not packets:
        verdict = "TOKENIZED_NO_OPERATION_FACE"
    elif any(packet["verdict"] == "TOKEN_OR" for packet in packets):
        verdict = "TOKENIZED_WITH_OR"
    else:
        verdict = "TOKENIZED_TYPED"
    result = {
        "schema": "pie_epoch10_token_lattice_v0_1",
        "contract_id": CONTRACT_ID,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "registry_sha256": digest(registry),
        "source_domain": source_domain,
        "target_domain": target_domain,
        "verdict": verdict,
        "atomic_tokens": atomic,
        "operation_packets": packets,
        "unbound_token_residue": residue,
        "lossless": "".join(
            text[token["start"] : token["end"]]
            for token in atomic
        ) == re.sub(r"\s+", "", text),
        "arbitrary_document_invariant_forced": False,
    }
    result["language_lattice"] = lexical_recovery(text, source_domain, document=True)
    result["receipt_sha256"] = digest(result)
    return result


def lexical_recovery(text, source_domain=None, target_domain=None, *, document=False):
    """Expose the recovered ledger separately from typed operation equality."""
    path = Path(__file__).with_name("pie_language_index_v0_1.py")
    spec = importlib.util.spec_from_file_location("_pie_language_index", path)
    if spec is None or spec.loader is None:
        return {"status": "MISSING_LANGUAGE_INDEX_IMPLEMENTATION"}
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        index = module.load_index()
        if document:
            return module.document_lattice(index, text, source_domain)
        return module.lookup(index, text, source_domain, target_domain)
    except (OSError, ValueError, KeyError) as error:
        return {"status": "LANGUAGE_INDEX_UNAVAILABLE", "residue": str(error),
                "authority": "NO_LEXICAL_CONCLUSION"}


def resolve(
    entries: Iterable[dict[str, Any]], query: str, source_domain: str | None = None
) -> list[dict[str, Any]]:
    needle = normalize(query)
    candidates = [entry for entry in entries if needle in aliases(entry)]
    if source_domain:
        candidates = [
            entry
            for entry in candidates
            if normalize(entry["domain"]) == normalize(source_domain)
        ]
    return candidates


def compact_face(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": entry["id"],
        "domain": entry["domain"],
        "name": entry["name"],
        "symbols": entry["symbols"],
        "H": operation_h(entry),
        "carrier": entry["carrier"],
        "boundary": entry["boundary"],
    }


def translate(
    registry: dict[str, Any],
    query: str,
    source_domain: str | None = None,
    target_domain: str | None = None,
) -> dict[str, Any]:
    entries = registry["entries"]
    sources = resolve(entries, query, source_domain)
    base = {
        "schema": "pie_universal_translation_receipt_v0_1",
        "contract_id": CONTRACT_ID,
        "registry_sha256": digest(registry),
        "query": query,
        "source_domain": source_domain,
        "target_domain": target_domain,
    }
    if not sources:
        return {
            **base,
            "verdict": "UNRESOLVED_SOURCE",
            "residue": ["no admitted operation face matches the query"],
            "lexical_candidates": lexical_recovery(query, source_domain, target_domain),
        }
    if len(sources) > 1:
        return {
            **base,
            "verdict": "SOURCE_OR",
            "candidates": [compact_face(entry) for entry in sources],
            "residue": ["source grammar does not select a unique operation face"],
        }

    source = sources[0]
    pool = [entry for entry in entries if entry["id"] != source["id"]]
    if target_domain:
        pool = [
            entry
            for entry in pool
            if normalize(entry["domain"]) == normalize(target_domain)
        ]
    exact = [
        entry
        for entry in pool
        if entry["invariant"] == source["invariant"]
        and entry["arity"] == source["arity"]
        and entry["id"] != source.get("conjugate")
    ]
    conjugates = [
        entry for entry in entries if entry["id"] == source.get("conjugate")
    ]
    neighbours = [
        entry
        for entry in pool
        if entry["family"] == source["family"] and entry not in exact
    ]

    residue: list[str] = []
    if len(exact) == 1:
        target = exact[0]
        bridge_required = (
            source["carrier"] != target["carrier"]
            or source["boundary"] != target["boundary"]
        )
        verdict = (
            "TRANSLATED_WITH_TYPED_BRIDGE"
            if bridge_required
            else "TRANSLATED_EXACT"
        )
        if bridge_required:
            residue.append("carrier or exclusion boundary differs; bridge is explicit")
    elif len(exact) > 1:
        verdict = "CARRY_OR"
        residue.append("multiple target faces preserve the selected invariant")
    else:
        verdict = "RECORDED_NOT_GRADED"
        residue.append("no target face with the same typed invariant")

    source_h = operation_h(source)
    receipt = {
        **base,
        "verdict": verdict,
        "source": compact_face(source),
        "turtle": operation_turtle(source),
        "positive_face": {
            "required": source_h,
            "representation": source["id"],
        },
        "negative_face": {
            "forbidden": "promotion of name, glyph, carrier, or neighbour relation into H",
            "boundary": source["boundary"],
        },
        "fixed_interface": source_h,
        "J_H": {
            "involutive": True,
            "preserves_H": True,
            "maps": [source["id"], *[entry["id"] for entry in exact]],
        },
        "exact_targets": [compact_face(entry) for entry in exact],
        "conjugate_faces": [compact_face(entry) for entry in conjugates],
        "structural_neighbours_not_translations": [
            compact_face(entry) for entry in neighbours
        ],
        "epoch6_pullback": {
            "may_retype_prior_absence": bool(exact),
            "requires_same_family_H_bridge_no_retuning": True,
            "reverses_causal_order": False,
        },
        "residue": residue + ([source["source_residue"]] if source.get("source_residue") else []),
    }
    receipt["receipt_sha256"] = digest(receipt)
    return receipt


def catalog(registry: dict[str, Any]) -> dict[str, Any]:
    domains: dict[str, int] = {}
    for entry in registry["entries"]:
        domains[entry["domain"]] = domains.get(entry["domain"], 0) + 1
    return {
        "schema": registry["schema"],
        "contract_id": registry["contract_id"],
        "registry_sha256": digest(registry),
        "entry_count": len(registry["entries"]),
        "domains": domains,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--operation")
    parser.add_argument("--text")
    parser.add_argument("--source-domain")
    parser.add_argument("--target-domain")
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--output", type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    registry = load_registry(args.registry)
    if args.catalog:
        result = catalog(registry)
    elif args.operation:
        result = translate(
            registry,
            args.operation,
            source_domain=args.source_domain,
            target_domain=args.target_domain,
        )
    elif args.text is not None:
        result = tokenize_document(
            registry,
            args.text,
            source_domain=args.source_domain,
            target_domain=args.target_domain,
        )
    else:
        raise SystemExit("provide --catalog, --operation, or --text")
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        sys.stdout.buffer.write((rendered + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


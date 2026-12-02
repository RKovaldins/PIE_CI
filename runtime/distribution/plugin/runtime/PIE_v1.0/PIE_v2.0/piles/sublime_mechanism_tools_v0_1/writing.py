"""Construct and assess writing through the existing attributed grammar.

The external contract owns required distinctions. Text alone supplies textual
observations; supplied dependency/delivery annotations remain attributed inputs.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import json
from pathlib import Path
import re

from contracts import DEFAULT_GRAMMAR, DEFAULT_GRAMMAR_SHA256, assess, digest, gate, grammar, load, save, source


def normalize(text):
    return " ".join(text.split())


def compose(brief):
    """A new brief defines content, relations and role-specific delivery rules.

    Three constructions share words: argument-coupled, uniform and words-only.
    The existing generator admits/rejects the actual programs. No LLM call or
    semantic synonym oracle participates.
    """
    if brief.get("schema") != "writing-brief-v0.1":
        raise ValueError("expected writing-brief-v0.1")
    segments = brief["segments"]
    if not 1 <= len(segments) <= 64:
        raise ValueError("segment bound 1..64")
    ids = [s["id"] for s in segments]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate segment id")
    dependencies = brief.get("dependencies", [])
    if any(d["from"] not in ids or d["to"] not in ids or ids.index(d["from"]) >= ids.index(d["to"]) for d in dependencies):
        raise ValueError("dependency endpoints/order are not admitted")
    all_words, rules, focus_requirements, role_requirements = [], {}, [], []
    options = {}
    for style in ("argument", "uniform", "words_only"):
        sequence = []
        for index, segment in enumerate(segments):
            clauses = segment["clauses"]
            if not clauses or any(not isinstance(c, str) or not c.strip() for c in clauses):
                raise ValueError("each segment needs nonempty literal clauses")
            items = []
            if style != "words_only":
                for dep in dependencies:
                    if dep["from"] == segment["id"]:
                        items.append({"op": "open", "key": dep["id"], "relation": dep["relation"],
                                      "target": dep["target"], "max_pause_ms": dep.get("max_pause_ms", 500)})
            for n, clause in enumerate(clauses):
                emission = {"op": "say", "text": (" " if index or n else "") + clause}
                focus = segment.get("focus", {})
                if style != "words_only" and str(n) in focus:
                    emission = {"op": "focus", "id": segment["id"] + "_focus_" + str(n),
                                "distinction": focus[str(n)], "body": emission}
                items.append(emission)
            body = {"op": "seq", "items": items}
            if style != "words_only":
                cadence = segment.get("cadence", False)
                # Each group must contain words; dependency events stay outside.
                if cadence:
                    prefix = [e for e in items if e["op"] == "open"]
                    groups = [e for e in items if e["op"] != "open"]
                    body = {"op": "seq", "items": prefix + [{"op": "cadence", "id": segment["id"] + "_cadence",
                                                              "count": len(groups), "items": groups}]}
                delivery = brief["role_contours"][segment["role"]] if style == "argument" else ["normal", "normal"]
                body = {"op": "contour", "id": segment["id"] + "_contour", "start": delivery[0], "end": delivery[1], "body": body}
                for dep in dependencies:
                    if dep["to"] == segment["id"]:
                        body = {"op": "resolve", "key": dep["id"], "body": body}
            rule_name = style + "_" + segment["id"]
            rules[rule_name] = body
            sequence.extend([{"op": "call", "rule": rule_name}, {"op": "line"}])
        options[style] = {"op": "seq", "items": sequence}
    for segment in segments:
        all_words.extend(segment["clauses"])
        role_requirements.append({"id": segment["id"] + "_contour", "role": segment["role"],
                                  "start": brief["role_contours"][segment["role"]][0],
                                  "end": brief["role_contours"][segment["role"]][1]})
        for n, distinction in segment.get("focus", {}).items():
            focus_requirements.append({"id": segment["id"] + "_focus_" + n, "distinction": distinction,
                                       "text": segment["clauses"][int(n)]})
    program = {"schema": "linguistic-composition-v0.1", "name": brief["title"], "sources": brief.get("sources", []),
               "profile": brief["profile"], "rules": rules, "requirements": [], "protected_text": all_words,
               "root": {"op": "choice", "id": "composition", "options": options}}
    contract = {"schema": "writing-contract-v0.1", "undertaking": brief["undertaking"], "sources": brief.get("sources", []),
                "protected_text": all_words, "ordered_text": all_words,
                "dependencies": [{"key": d["id"], "target": d["target"]} for d in dependencies],
                "focus": focus_requirements, "contours": role_requirements,
                "cadences": [{"id": s["id"] + "_cadence", "count": len(s["clauses"])} for s in segments if s.get("cadence")],
                "weights": {"dependency_coverage": 2, "focus_coverage": 2, "role_delivery": 2, "content_order": 2, "cadence_coverage": 1},
                "binding": {"brief_sha256": digest(brief)}, "word_budget": brief.get("word_budget")}
    return program, contract


def _events(bundle, module):
    actual = module.compile_program(bundle["program"], bundle["choices"])
    if digest(actual) != digest(bundle):
        raise ValueError("bundle differs from its actual compiled program")
    return actual["events"]


def score(contract, *, bundle=None, text=None, module=None):
    if contract.get("schema") != "writing-contract-v0.1":
        raise ValueError("expected writing-contract-v0.1")
    if (bundle is None) == (text is None):
        raise ValueError("supply exactly one of bundle or text")
    if not contract.get("undertaking"):
        raise ValueError("the assessment undertaking must be explicit")
    module = module or grammar()
    for ref in contract.get("sources", []):
        from contracts import check_source
        check_source(ref)
    events, error = None, None
    if bundle is not None:
        text = bundle.get("text", "")
        try:
            events = _events(bundle, module)
        except (ValueError, KeyError, TypeError) as exc:
            error = str(exc)
    normalized = normalize(text)
    protected = contract.get("protected_text", [])
    protected_ok = all(normalize(t) in normalized for t in protected) if protected else None
    order, cursor = contract.get("ordered_text", []), 0
    ordering = bool(order)
    for literal in order:
        position = normalized.find(normalize(literal), cursor)
        if position < 0:
            ordering = False
            break
        cursor = position + len(normalize(literal))
    begins = {e["id"]: e for e in events or [] if e["op"] == "begin"}
    opened = {e["key"]: e for e in events or [] if e["op"] == "open"}
    resolved = {e["key"] for e in events or [] if e["op"] == "resolve_end"}
    deps = contract.get("dependencies", [])
    focuses = contract.get("focus", [])
    contours = contract.get("contours", [])
    cadences = contract.get("cadences", [])
    def ratio(items, predicate):
        return None if events is None and items else sum(bool(predicate(i)) for i in items)/len(items) if items else 1.0
    dependency = ratio(deps, lambda d: d["key"] in resolved and opened.get(d["key"], {}).get("target") == d["target"])
    def focus_ok(f):
        start = next((i for i,e in enumerate(events or []) if e.get("op") == "begin" and e.get("id") == f["id"]), None)
        if start is None or begins[f["id"]].get("distinction") != f["distinction"]:
            return False
        end = next(i for i in range(start+1, len(events)) if events[i].get("op") == "end" and events[i].get("id") == f["id"])
        return normalize(f["text"]) in normalize("".join(e["text"] for e in events[start:end] if e["op"] == "say"))
    focus = ratio(focuses, focus_ok)
    delivery = ratio(contours, lambda c: all(begins.get(c["id"], {}).get(k) == c[k] for k in ("start", "end")))
    cadence = ratio(cadences, lambda c: begins.get(c["id"], {}).get("kind") == "cadence" and begins[c["id"]].get("count") == c["count"])
    words = re.findall(r"\b[\w'’]+\b", text)
    counts = Counter(w.lower() for w in words)
    gates = [gate("grammar_execution", None if bundle is None else error is None, error or "actual compiler replay", mandatory=bundle is not None),
             gate("protected_content", protected_ok, "exact normalized spans; semantic paraphrase remains separate"),
             gate("dependency_contract", None if dependency is None else dependency == 1),
             gate("focus_contract", None if focus is None else focus == 1),
             gate("cadence_contract", None if cadence is None else cadence == 1),
             gate("ordered_argument", ordering if order else None)]
    features = {"dependency_coverage": dependency, "focus_coverage": focus, "role_delivery": delivery,
                "content_order": float(ordering) if order else None, "cadence_coverage": cadence}
    residue = ["Human aesthetic response is unobserved unless supplied separately.",
               "Thought, passion, diction and figurative appropriateness require contextual evidence beyond this rubric.",
               "Protected spans/order are a bounded content witness; additions and unrestricted paraphrases can escape this witness."]
    if events is None:
        residue.append("Word projection does not expose the delivery/dependency trace.")
    report = assess("linguistic_composition", bundle if bundle is not None else {"text": text}, contract, gates,
                    features, contract["weights"], residue,
                    {"words": len(words), "characters": len(text), "events": len(events) if events is not None else None,
                     "word_budget": contract.get("word_budget"), "excess_words": max(0, len(words)-contract["word_budget"]) if contract.get("word_budget") is not None else None})
    report.update({"sublime_score": report["mechanism_score"], "sublime_score_kind": "LONGINUS_INSPIRED_CONTRACT_RUBRIC",
                   "human_aesthetic_score": None, "human_aesthetic_status": "NEEDS_OBSERVATIONS",
                   "evidence_scope": "ACTUAL_GRAMMAR_REPLAY_AND_DECLARED_TEXTUAL_DELIVERY_OBLIGATIONS",
                   "diagnostics": {"unique_words": len(counts), "most_repeated": counts.most_common(5), "compiler_error": error},
                   "scorer_source": source(__file__), "grammar_source": source(module.__file__)})
    return report


def write(program, contract, out, *, max_variants=64, module=None):
    module = module or grammar()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    save(out/"authority.json", contract)
    results = []
    for n, variant in enumerate(module.generate(program, max_variants=max_variants)):
        row = {"index": n, "choices": variant["choices"], "grammar_status": variant["status"]}
        if variant["status"] == "REJECTED":
            row["reason"] = variant["reason"]
        else:
            bundle = variant["bundle"]
            folder = out / str(n)
            row["execution"] = module.execute(bundle, folder/"state.sqlite")
            row["render"] = module.render(bundle, folder)
            row["assessment"] = score(contract, bundle=bundle, module=module)
            save(folder/"assessment.json", row["assessment"])
        results.append(row)
    admitted = [r for r in results if r.get("assessment", {}).get("status") == "ADMITTED"]
    maximum = max((r["assessment"]["sublime_score"] for r in admitted), default=None)
    result = {"schema": "writing-result-v0.1", "program_sha256": digest(program), "authority_sha256": digest(contract),
              "variants": results, "selected_indices": [r["index"] for r in admitted if r["assessment"]["sublime_score"] == maximum],
              "selection": "ALL_TIED_MAXIMA_OF_DECLARED_RUBRIC", "human_preference": "UNOBSERVED"}
    save(out/"RESULT.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grammar", default=str(DEFAULT_GRAMMAR))
    parser.add_argument("--grammar-sha256", default=DEFAULT_GRAMMAR_SHA256)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("compose"); p.add_argument("brief"); p.add_argument("out")
    p = sub.add_parser("write"); p.add_argument("program"); p.add_argument("contract"); p.add_argument("out"); p.add_argument("--max-variants", type=int, default=64)
    p = sub.add_parser("score"); p.add_argument("contract"); group=p.add_mutually_exclusive_group(required=True); group.add_argument("--bundle"); group.add_argument("--text"); p.add_argument("--out", required=True)
    args = parser.parse_args()
    module = grammar(args.grammar, args.grammar_sha256)
    if args.command == "compose":
        program, contract = compose(load(args.brief))
        result = write(program, contract, args.out, module=module)
        save(Path(args.out)/"program.json", program)
    elif args.command == "write":
        result = write(load(args.program), load(args.contract), args.out, max_variants=args.max_variants, module=module)
    else:
        result = score(load(args.contract), bundle=load(args.bundle) if args.bundle else None,
                       text=Path(args.text).read_text(encoding="utf-8") if args.text else None, module=module)
        save(args.out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

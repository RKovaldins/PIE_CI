"""Finite text -> scoped assertion receiver. Stdlib only; no evaluator imports.

stdin accepts exactly {text, initial_state}. The subprocess can read no files,
open no network connection, create no process, or import arbitrary modules.
It is a bounded authored decoder, not a general English entailment engine.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def project(text):
    """Mask non-prose, preserving character offsets in the original input.

    Display/inline mathematics, tables, code, comments, headings, citation keys
    and TeX preamble are not assertions. Formatting arguments retain their words.
    This is a declared partial TeX projection, not a full TeX interpreter.
    """
    chars = list(text)
    excluded = []

    def mask(start, end, reason):
        excluded.append({"start": start, "end": end, "reason": reason})
        for i in range(start, end):
            if chars[i] not in "\r\n":
                chars[i] = " "

    begin = re.search(r"\\begin\{document\}", text)
    if begin:
        mask(0, begin.end(), "preamble")
    # Comments cannot be executed or scored, including forged answer annotations.
    for m in re.finditer(r"(?<!\\)%[^\r\n]*", text):
        mask(*m.span(), "comment")
    current = "".join(chars)
    for pattern in [r"\\begin\{(verbatim|lstlisting|minted|tabular|longtable|equation\*?|align\*?|gather\*?|displaymath)\}[\s\S]*?\\end\{\1\}",
                    r"\\\[[\s\S]*?\\\]", r"\\\([\s\S]*?\\\)",
                    r"(?<!\\)\$\$[\s\S]*?(?<!\\)\$\$", r"(?<!\\)\$[^$]*?(?<!\\)\$"]:
        for m in re.finditer(pattern, current):
            mask(*m.span(), "math_or_code_or_table")
        current = "".join(chars)
    # Balanced arguments, including nested formatting inside a heading.
    command = re.compile(r"\\(?:section|subsection|subsubsection|chapter|title|author|date|label|ref|eqref|cite|citep|citet|bibliography|bibliographystyle|url|includegraphics|input|include)\*?(?:\[[^\]]*\])?\s*\{")
    for m in command.finditer(current):
        depth, end = 1, m.end()
        while end < len(text) and depth:
            if text[end] == "{" and (end == 0 or text[end - 1] != "\\"):
                depth += 1
            elif text[end] == "}" and text[end - 1] != "\\":
                depth -= 1
            end += 1
        mask(m.start(), end, "metadata_or_reference")
    current = "".join(chars)
    for m in re.finditer(r"\\[A-Za-z]+\*?|[{}]", current):
        mask(*m.span(), "formatting")
    projected = "".join(chars)
    # TeX source wrapping is whitespace. Keep blank paragraphs as boundaries.
    projected = re.sub(r"(?<!\n)\n(?!\n)", " ", projected)
    return projected, excluded


def sentences(projected):
    # A paragraph break is an independent boundary, not a causal inference.
    for m in re.finditer(r"[^.!?\n]*(?:[.!?]|\n|$)", projected):
        s = m.group()
        if not s.strip():
            continue
        left, right = len(s) - len(s.lstrip()), len(s.rstrip())
        yield m.start() + left, m.start() + right, s[left:right]


def mentions(text, vocabulary):
    found = []
    for term, pattern in vocabulary.items():
        for m in re.finditer(pattern, text, re.I):
            found.append({"term": term, "start": m.start(), "end": m.end(), "words": m.group()})
    # Prefer the longer explicitly bound lexical unit at overlapping positions.
    chosen = []
    for item in sorted(found, key=lambda x: (-(x["end"] - x["start"]), x["start"], x["term"])):
        if not any(item["start"] < p["end"] and item["end"] > p["start"] for p in chosen):
            chosen.append(item)
    return sorted(chosen, key=lambda x: x["start"])


def receive(payload):
    if set(payload) != {"text", "initial_state"}:
        raise ValueError("receiver input is exactly text and initial_state")
    text, state = payload["text"], payload["initial_state"]
    if state.get("schema") != "finite-prose-state-v0.2":
        raise ValueError("unrecognized initial state")
    if set(state) != {"schema", "entity", "max_input_bytes", "max_sentences", "max_assertions", "authorship", "vocabulary", "relations"}:
        raise ValueError("initial_state has undeclared inputs")
    if any(type(state[k]) is not int or state[k] < 0 for k in ("max_input_bytes", "max_sentences", "max_assertions")):
        raise ValueError("resource bounds are nonnegative integers")
    if not isinstance(text, str) or len(text.encode("utf-8")) > state["max_input_bytes"]:
        raise ValueError("input capacity exceeded")
    projected, exclusions = project(text)
    assertions, unresolved, sentence_records = [], [], []
    steps = 0
    exhausted = False
    for start, end, raw in sentences(projected):
        # A newline in TeX source is whitespace. Paragraph breaks were retained
        # by a preprocessing pass below; line-wrap alone must not end a claim.
        if steps >= state["max_sentences"]:
            exhausted = True
            break
        steps += 1
        sid = len(sentence_records)
        sentence_records.append({"id": sid, "start": start, "end": end, "text": raw})
        ms = mentions(raw, state["vocabulary"])
        verbs = []
        for relation, pattern in state["relations"].items():
            for m in re.finditer(pattern, raw, re.I):
                verbs.append((m.start(), m.end(), relation, m.group()))
        verbs.sort()
        accepted = 0
        previous_subject = None
        previous_scope = None
        for vi, (a, b, relation, verb) in enumerate(verbs):
            previous_end = verbs[vi-1][1] if vi else 0
            next_start = verbs[vi+1][0] if vi+1 < len(verbs) else len(raw)
            # Clauses joined by semicolon / but / while / because have separate
            # subjects. Missing local subjects are retained, never silently pooled.
            boundaries = [m.end() for m in re.finditer(r";|\b(?:but|while|whereas|because|then)\b", raw[:a], re.I)]
            left_bound = max([previous_end] + boundaries)
            left = [x for x in ms if left_bound <= x["start"] and x["end"] <= a]
            inherited = False
            # Coordinated predicates can share their subject and auxiliary:
            # "a decoder does not recover X or preserve Y". A fresh explicit
            # subject starts a fresh clause. No cross-sentence entity is pooled.
            conjunctions = list(re.finditer(r"\b(?:and|or)\b", raw[left_bound:a], re.I))
            if conjunctions:
                after_coord = left_bound + conjunctions[-1].end()
                local = [x for x in left if x["start"] >= after_coord]
                tail = raw[after_coord:a]
                if not local and previous_subject is not None and re.fullmatch(r"\s*(?:(?:does|do|can|may|not|never)\s+)*", tail, re.I):
                    left = [previous_subject]
                    inherited = True
            right_bound = next_start
            boundary = re.search(r";|\b(?:but|while|whereas|because|then)\b", raw[b:right_bound], re.I)
            if boundary:
                right_bound = b + boundary.start()
            right = [x for x in ms if b <= x["start"] < right_bound]
            # A coordinated NP followed by its own finite auxiliary belongs to
            # another clause, even if that clause's predicate is unsupported.
            right = [x for x in right if not re.match(r"\s+(?:must|can|will|should|may|does|is|are)\b", raw[x["end"]:right_bound], re.I)]
            if vi+1 < len(verbs):
                # The final noun immediately before the next finite predicate
                # belongs to that clause, not to this verb's comma-separated list.
                right = [x for x in right if not re.fullmatch(r"\s*", raw[x["end"]:next_start])]
            if not left or not right:
                unresolved.append({"sentence": sid, "relation": relation, "status": "NEEDS_BINDINGS", "missing": "local subject" if not left else "local object", "verb_span": [start+a, start+b]})
                continue
            subject = left[-1]
            objects = [right[0]]
            for candidate in right[1:]:
                between = raw[objects[-1]["end"]:candidate["start"]]
                if re.fullmatch(r"\s*(?:,\s*(?:and\s+)?|and\s+)(?:(?:an?|the)\s+)?", between, re.I):
                    objects.append(candidate)
                else:
                    break
            prefix = raw[left_bound:a]
            # Scope attaches to this assertion; it is not erased by export.
            negative = bool(re.search(r"\b(?:not|never|cannot|can't|without)\b|\bno\b", prefix, re.I))
            modal = "conditional" if re.search(r"\b(?:if|assuming|provided|suppose|when|whenever)\b", raw[:b], re.I) else "possible" if re.search(r"\b(?:can|may|might|could|need)\b", prefix, re.I) else "asserted"
            # Questions and quoted language stay attributed, never factual rules.
            if raw.rstrip().endswith("?"):
                modal = "question"
            if re.search(r"\basks?\s+(?:how|whether|which|what)\b", raw, re.I):
                modal = "question"
            if '"' in raw or "``" in raw or "''" in raw:
                modal = "quoted_or_mixed"
            scope = {"mode": modal, "polarity": -1 if negative else 1}
            if inherited and previous_scope is not None:
                scope = dict(previous_scope)
                if re.search(r"\b(?:not|never)\b", tail, re.I):
                    scope["polarity"] = -1
                elif re.search(r"\b(?:does|do|can|may)\b", tail, re.I):
                    scope["polarity"] = 1
                if re.search(r"\b(?:can|may)\b", tail, re.I) and scope["mode"] != "conditional":
                    scope["mode"] = "possible"
            previous_subject, previous_scope = subject, scope
            clause = raw[subject["start"]:right_bound]
            proof = ["project_nonprose", "segment", "match_lexical_units", "match_relation", "bind_local_arguments", "retain_scope"]
            for obj in objects:
                record = {"subject": subject["term"], "relation": relation, "object": obj["term"], "scope": scope,
                          "sentence": sid, "source_span": [start+subject["start"], start+right_bound], "clause": clause,
                          "argument_spans": [[start+subject["start"], start+subject["end"]], [start+obj["start"], start+obj["end"]]],
                          "route": proof, "authority": "TEXTUAL_ASSERTION_NOT_VERIFIED_WORLD_RELATION"}
                if len(assertions) >= state["max_assertions"]:
                    exhausted = True
                    break
                assertions.append(record)
                accepted += 1
        if not accepted and len(raw.split()) >= 4:
            unresolved.append({"sentence": sid, "status": "NEEDS_BINDINGS", "missing": "no complete admitted relation construction"})
        if exhausted:
            break
    export = {"assertions": assertions, "sentences": sentence_records}
    storage = canonical(export)
    return {"schema": "finite-prose-receiver-return-v0.2", "initial_state_sha256": hashlib.sha256(canonical(state)).hexdigest(),
            "input_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "export": export,
            "projection_sha256": hashlib.sha256(projected.encode("utf-8")).hexdigest(), "excluded": exclusions,
            "missing_bindings": unresolved, "exhausted": exhausted,
            "cost": {"input_utf8_bytes": len(text.encode("utf-8")), "sentences_executed": steps,
                     "retained_assertions": len(assertions), "retained_export_utf8_bytes": len(storage),
                     "retained_export_bits": 8*len(storage), "assertion_capacity": state["max_assertions"]},
            "access": {"retrieval_calls": [], "entity": state["entity"], "pooling": "NONE", "expected_answers_received": False},
            "Abstract_Y": {"status": "NEEDS_BINDINGS", "implemented": "prose projection -> lexical assertion export",
                           "missing": ["binding to source/history descendant export", "Sort_2 owner-class semantics", "Recover_Y task-complete decoder correctness"]}}


def install_guard():
    # Imports above are complete. No filesystem/network/process operation is an
    # admitted interaction; Python audit hooks make attempted access observable.
    def guard(event, args):
        if event == "open" or event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn")) or event == "import":
            raise PermissionError("receiver interaction not admitted: " + event)
    sys.addaudithook(guard)


def main():
    payload = json.loads(sys.stdin.read())
    install_guard()
    print(json.dumps(receive(payload), ensure_ascii=False))


if __name__ == "__main__":
    main()

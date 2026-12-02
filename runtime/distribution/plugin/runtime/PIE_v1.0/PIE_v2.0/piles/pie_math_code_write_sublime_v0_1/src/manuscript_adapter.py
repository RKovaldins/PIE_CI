"""Guarded manuscript polish between PIE PrepareManuscript and CompileManuscript.

Generic callers supply a manuscript and rewrite executor, not a manuscript case.
The adapter constructs the document-transformation commitment case internally.
Existing scientific cases can be supplied and remain unchanged. Literal guards
preserve formal material; semantic prose adequacy is a separate receiver result.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
from pathlib import Path
import re
import sys


class ProtectionError(ValueError):
    pass


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    p = Path(path).resolve()
    return {"path": str(p), "sha256": sha_bytes(p.read_bytes())}


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def _balanced(text, start, opening="{", closing="}"):
    if start >= len(text) or text[start] != opening:
        raise ProtectionError("EXPECTED_BALANCED_ARGUMENT")
    depth = 1
    cursor = start+1
    while cursor < len(text):
        if text[cursor] == "\\":
            cursor += 2
            continue
        if text[cursor] == opening:
            depth += 1
        elif text[cursor] == closing:
            depth -= 1
            if not depth:
                return cursor+1
        cursor += 1
    raise ProtectionError("UNCLOSED_BALANCED_ARGUMENT")


def extract_protected(tex, protected_spans=()):
    """Export exact ordered formal spans with source offsets and literal hashes.

    Covers preamble, document boundaries, TeX math, theorem-like declarations,
    proofs, bibliography, code, citations and reference commands. Custom theorem
    environments are recovered from the manuscript's own newtheorem commands.
    This is a conservative TeX scanner, not a complete TeX interpreter.
    """
    if not isinstance(tex, str):
        raise TypeError("TeX input must be text")
    spans = []

    def add(a, b, kind):
        spans.append({"start": a, "end": b, "kinds": [kind]})

    # Comments are retained literally. Ignore their command-shaped contents
    # during syntax scanning so an example/comment cannot close real math.
    scan = list(tex)
    for m in re.finditer(r"(?<!\\)%[^\r\n]*", tex):
        add(*m.span(), "comment")
        scan[m.start():m.end()] = " "*(m.end()-m.start())
    scan = "".join(scan)
    begin = re.search(r"\\begin\{document\}", scan)
    end = re.search(r"\\end\{document\}", scan)
    if bool(begin) != bool(end):
        raise ProtectionError("INCOMPLETE_DOCUMENT_BOUNDARY")
    if begin:
        add(0, begin.start(), "preamble")
        add(*begin.span(), "document_boundary")
        add(*end.span(), "document_boundary")

    # Verbatim syntax owns its contents; math-looking delimiters and fake end
    # commands inside it are text, not nested executable TeX structure.
    literal_scan = list(scan)
    for m in re.finditer(r"\\begin\{(verbatim\*?|lstlisting|minted|alltt)\}", scan):
        closing = "\\end{"+m.group(1)+"}"
        finish = scan.find(closing,m.end())
        if finish < 0:
            raise ProtectionError("UNCLOSED_LITERAL_ENVIRONMENT:"+m.group(1))
        finish += len(closing)
        add(m.start(),finish,"formal_environment:"+m.group(1))
        literal_scan[m.start():finish] = " "*(finish-m.start())
    scan = "".join(literal_scan)
    literal_scan = list(scan)
    for m in re.finditer(r"\\(?:verb\*?|lstinline(?:\[[^\]]*\])?)([^\sA-Za-z])", scan):
        finish = scan.find(m.group(1),m.end())
        if finish < 0:
            raise ProtectionError("UNCLOSED_INLINE_LITERAL")
        finish += 1
        add(m.start(),finish,"inline_code")
        literal_scan[m.start():finish] = " "*(finish-m.start())
    scan = "".join(literal_scan)

    environments = {"equation", "align", "alignat", "gather", "multline", "displaymath", "math", "eqnarray", "flalign",
                    "theorem", "lemma", "proposition", "corollary", "conjecture", "assumption", "definition", "proof",
                    "verbatim", "lstlisting", "minted", "alltt", "thebibliography"}
    environments.update(re.findall(r"\\newtheorem\*?\s*\{([^{}]+)\}", scan))
    stack = []
    for m in re.finditer(r"\\(begin|end)\s*\{([^{}]+)\}", scan):
        name = m.group(2)
        if name.rstrip("*") not in environments:
            continue
        if m.group(1) == "begin":
            stack.append((name, m.start()))
        else:
            if not stack or stack[-1][0] != name:
                raise ProtectionError("UNMATCHED_FORMAL_ENVIRONMENT:"+name)
            _, start = stack.pop()
            add(start, m.end(), "formal_environment:"+name)
    if stack:
        raise ProtectionError("UNCLOSED_FORMAL_ENVIRONMENT:"+stack[-1][0])

    # Ignore bodies already protected as environments when scanning delimiters.
    naked = list(scan)
    for s in spans:
        if any(k.startswith("formal_environment:") for k in s["kinds"]):
            naked[s["start"]:s["end"]] = " "*(s["end"]-s["start"])
    naked = "".join(naked)
    cursor = 0
    while cursor < len(naked):
        token = None
        for opening, closing in [(r"\[", r"\]"), (r"\(", r"\)")]:
            if naked.startswith(opening, cursor):
                token = (opening, closing)
                break
        if naked[cursor] == "$" and (cursor == 0 or naked[cursor-1] != "\\"):
            token = ("$$", "$$") if naked.startswith("$$", cursor) else ("$", "$")
        if token:
            opening, closing = token
            finish = cursor+len(opening)
            while True:
                finish = naked.find(closing, finish)
                if finish < 0:
                    raise ProtectionError("UNCLOSED_MATH_DELIMITER:"+opening)
                if closing == "$" and finish and naked[finish-1] == "\\":
                    finish += 1
                    continue
                break
            add(cursor, finish+len(closing), "math")
            cursor = finish+len(closing)
        else:
            cursor += 1

    for m in re.finditer(r"\\(?:cite[A-Za-z]*|(?:paren|text|auto|foot|super|smart)cite[A-Za-z]*|label|ref|eqref|autoref|[cC]ref|pageref|bibliography|bibliographystyle|ensuremath)\*?", naked):
        cursor = m.end()
        while cursor < len(naked) and naked[cursor].isspace():
            cursor += 1
        while cursor < len(naked) and naked[cursor] == "[":
            cursor = _balanced(naked, cursor, "[", "]")
            while cursor < len(naked) and naked[cursor].isspace():
                cursor += 1
        if cursor < len(naked) and naked[cursor] == "{":
            finish = _balanced(naked,cursor)
            add(m.start(), finish, "math" if "ensuremath" in m.group() else "citation_or_reference")

    for literal in protected_spans:
        if not isinstance(literal, str) or not literal:
            raise ProtectionError("PROTECTED_SPAN_MUST_BE_NONEMPTY_TEXT")
        matches = list(re.finditer(re.escape(literal), tex))
        if not matches:
            raise ProtectionError("EXPLICIT_PROTECTED_SPAN_MISSING:"+sha_bytes(literal.encode("utf-8")))
        for m in matches:
            add(*m.span(), "explicit_claim")

    merged = []
    for s in sorted(spans, key=lambda x: (x["start"], -x["end"])):
        if s["start"] == s["end"]:
            continue
        if merged and s["start"] < merged[-1]["end"]:
            merged[-1]["end"] = max(merged[-1]["end"], s["end"])
            merged[-1]["kinds"] = sorted(set(merged[-1]["kinds"]+s["kinds"]))
        else:
            merged.append(dict(s))
    nonce = sha_bytes(tex.encode("utf-8"))[:16]
    for i, s in enumerate(merged):
        s["id"] = f"P{i:05d}"
        s["text"] = tex[s["start"]:s["end"]]
        s["sha256"] = sha_bytes(s["text"].encode("utf-8"))
        s["token"] = f"@@PIE_LOCK_{nonce}_{i:05d}@@"
        if s["token"] in tex:
            raise ProtectionError("LOCK_TOKEN_COLLISION")
    return {"schema": "manuscript-formal-protection-v0.1", "source_text_sha256": sha_bytes(tex.encode("utf-8")),
            "segments": merged, "protected_characters": sum(s["end"]-s["start"] for s in merged),
            "scope": "EXACT_FORMAL_SPANS_AND_EXPLICIT_CLAIMS; UNRESTRICTED_PROSE_SEMANTICS_REQUIRES_RECEIVER_EVIDENCE"}


def mask_protected(tex, protected_spans=()):
    manifest = extract_protected(tex, protected_spans)
    chunks, cursor = [], 0
    for s in manifest["segments"]:
        chunks.extend([tex[cursor:s["start"]], s["token"]])
        cursor = s["end"]
    chunks.append(tex[cursor:])
    return "".join(chunks), manifest


def restore_protected(masked, manifest):
    """Restore only intact, once-occurring, ordered placeholders; never guess."""
    cursor = 0
    for s in manifest["segments"]:
        if masked.count(s["token"]) != 1:
            raise ProtectionError("LOCK_TOKEN_MISSING_OR_DUPLICATED:"+s["id"])
        position = masked.find(s["token"])
        if position < cursor:
            raise ProtectionError("LOCK_TOKEN_ORDER_CHANGED")
        cursor = position+len(s["token"])
    for s in manifest["segments"]:
        masked = masked.replace(s["token"], s["text"])
    return masked


def validate_preservation(original, candidate, protected_spans=()):
    try:
        before = extract_protected(original, protected_spans)
        after = extract_protected(candidate, protected_spans)
        left, right = before["segments"], after["segments"]
        changes = []
        for i in range(max(len(left),len(right))):
            a = left[i] if i < len(left) else None
            b = right[i] if i < len(right) else None
            if a is None or b is None or a["sha256"] != b["sha256"]:
                changes.append({"index": i, "before": None if a is None else {"sha256":a["sha256"],"kinds":a["kinds"]},
                                "after":None if b is None else {"sha256":b["sha256"],"kinds":b["kinds"]}})
        return {"schema":"manuscript-preservation-verdict-v0.1", "status":"PRESERVED" if not changes else "REJECTED",
                "passed":not changes, "original":before, "candidate":after, "changed_protected_segments":changes,
                "prose_changed": original != candidate, "semantic_claim_preservation":"NEEDS_RECEIVER_EVIDENCE",
                "human_sublime_score":None}
    except (ProtectionError,TypeError) as exc:
        return {"schema":"manuscript-preservation-verdict-v0.1", "status":"REJECTED", "passed":False,
                "error":str(exc), "semantic_claim_preservation":"NEEDS_RECEIVER_EVIDENCE", "human_sublime_score":None}


def _root(root=None):
    if root is not None:
        result = Path(root).resolve()
        if not (result/"PIE_v2.0/Fin/pie_runtime/manuscript.py").is_file():
            raise ValueError("BIND_PIE_ROOT_WITH_MANUSCRIPT_RUNTIME")
        return result
    for p in Path(__file__).resolve().parents:
        if (p/"PIE_v2.0/Fin/pie_runtime/manuscript.py").is_file():
            return p
    raise ValueError("BIND_PIE_ROOT_WITH_MANUSCRIPT_RUNTIME")


def _native(root):
    target = (root/"PIE_v2.0/Fin/pie_runtime/manuscript.py").resolve()
    old = sys.modules.get("pie_runtime.manuscript")
    if old is not None and Path(old.__file__).resolve() != target:
        raise ValueError("NATIVE_MANUSCRIPT_MODULE_ALREADY_BOUND_TO_OTHER_ROOT")
    added = str(root/"PIE_v2.0/Fin")
    sys.path.insert(0, added)
    try:
        return importlib.import_module("pie_runtime.manuscript")
    finally:
        sys.path.remove(added)


def polish_manuscript(draft_path, purpose, out_dir, rewrite, *, root=None,
                      case_source=None, protected_spans=(), compile_pdf=True):
    """Prepare -> actual callback -> literal preservation gates -> native compile.

    rewrite receives (full_tex, purpose), returning str or {text: str, ...}.
    Its invocation/provenance remains the caller's responsibility. The adapter
    retains that return. It neither impersonates a model nor awards sublimity.
    """
    root = _root(root)
    draft = Path(draft_path).resolve()
    baseline = source(draft)
    raw = draft.read_bytes()
    text = raw.decode("utf-8-sig")
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out/"SOURCE_SNAPSHOT.tex").write_bytes(raw)
    native = _native(root)
    native_source = source(native.__file__)
    protection = extract_protected(text,protected_spans)
    save(out/"FORMAL_PROTECTION.json",protection)
    if case_source is None:
        case = {"schema":"pie-manuscript-case-v0.1", "target":purpose,
                "law_sources":[source(__file__),native_source],
                "claims":[{"id":"PreserveManuscript","kind":"design_commitment",
                           "statement":"Polish the supplied manuscript under exact formal-material and explicit protected-claim preservation.",
                           "assumptions":[],"boundary":"Document-transformation commitment; scientific claim support and unrestricted paraphrase remain independently assessed.",
                           "evidence":[{"source":baseline,"role":"unchanged source manuscript"}]}],
                "residue":["Semantic adequacy of unprotected prose and human sublime effect require independent receiver evidence."]}
        save(out/"AUTO_BOUND_CASE.json",case)
        case_source = source(out/"AUTO_BOUND_CASE.json")
    elif isinstance(case_source,(str,Path)):
        case_source = source(case_source)
    prepared = native.prepare_manuscript({"case_source":case_source},root=root,runtime_services={"run_root":str(out/"native")})
    save(out/"PREPARE_RETURN.json",prepared)
    record = {"schema":"manuscript-polish-return-v0.1", "parent_source":baseline,
              "native_source":native_source,"adapter_source":source(__file__),"prepare":prepared,
              "case_source":case_source,"human_sublime_score":None,"semantic_claim_preservation":"NEEDS_RECEIVER_EVIDENCE"}
    if not prepared.get("manuscript_prepared"):
        record["status"] = "NEEDS_BINDINGS"
        save(out/"RESULT.json",record)
        return record
    returned = rewrite(text,purpose)
    if isinstance(returned,str):
        candidate, callback_record = returned,{"text":returned}
    elif isinstance(returned,dict) and isinstance(returned.get("text"),str):
        candidate, callback_record = returned["text"],returned
    else:
        raise ValueError("REWRITE_EXECUTOR_MUST_RETURN_TEXT_OR_TEXT_RECORD")
    save(out/"REWRITE_RETURN.json",callback_record)
    candidate_path = out/"polished.tex"
    candidate_path.write_bytes(candidate.encode("utf-8"))
    validation = validate_preservation(text,candidate,protected_spans)
    validation["parent_source_current"] = source(draft) == baseline
    if not validation["parent_source_current"]:
        validation.update(passed=False,status="REJECTED",error="PARENT_SOURCE_CHANGED_DURING_POLISH")
    save(out/"PRESERVATION.json",validation)
    record.update(validation=validation,draft_source=source(candidate_path),rewrite_return_source=source(out/"REWRITE_RETURN.json"))
    if not validation["passed"]:
        record["status"] = "REJECTED"
    elif compile_pdf:
        compiled = native.compile_manuscript({"input_source":prepared["input_source"],"draft_source":record["draft_source"]},
                                             root=root,runtime_services={"run_root":str(out/"native")})
        save(out/"COMPILE_RETURN.json",compiled)
        record.update(compile=compiled,status=compiled["status"])
    else:
        record["status"] = "POLISHED_SOURCE_FORMAL_SPANS_PRESERVED"
    save(out/"RESULT.json",record)
    return record


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manuscript",type=Path,required=True)
    ap.add_argument("--candidate",type=Path)
    ap.add_argument("--purpose",default="Polish prose while preserving mathematical and scientific obligations.")
    ap.add_argument("--out",type=Path)
    ap.add_argument("--case",type=Path)
    ap.add_argument("--root",type=Path)
    ap.add_argument("--no-compile",action="store_true")
    ap.add_argument("--inspect",action="store_true")
    args = ap.parse_args()
    if args.inspect:
        print(json.dumps(extract_protected(args.manuscript.read_bytes().decode("utf-8-sig")),ensure_ascii=False,indent=2))
        return
    if args.candidate is None or args.out is None:
        ap.error("bind --candidate and --out for an actual polish execution, or use --inspect")
    result = polish_manuscript(args.manuscript,args.purpose,args.out,
                               lambda text,purpose:{"text":args.candidate.read_bytes().decode("utf-8-sig"),"executor":"source-bound candidate","candidate_source":source(args.candidate)},
                               root=args.root,case_source=args.case,compile_pdf=not args.no_compile)
    print(json.dumps({k:v for k,v in result.items() if k != "validation"},ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()

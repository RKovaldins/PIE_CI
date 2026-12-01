"""Read-only PDF/Word packs for the existing Serena dispatcher, not another LSP.

Ordinary Python/Markdown calls retain their existing implementation. Binary
documents are projected on demand inside the same owned task executor. Results
carry their source bytes, page/OOXML anchor and projection limitations.
"""
from __future__ import annotations

from collections import OrderedDict
from functools import wraps
import fnmatch
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree as ET

VERSION = "pie-serena-document-packs-v0.1"
MAX_BYTES, MAX_TEXT, MAX_PAGES = 64 * 1024 * 1024, 8_000_000, 1000
PRUNED = {".git", ".serena", "node_modules", ".venv", "__pycache__"}
READ_TOOLS = {"search_for_pattern", "get_symbols_overview", "find_symbol"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
_CACHE = OrderedDict()


class DocumentError(ValueError):
    pass


def capabilities():
    config = json.loads(Path(__file__).with_name("document_packs.json").read_text(encoding="utf-8"))
    if config.get("schema") != VERSION or config.get("read_only") is not True:
        raise DocumentError("BIND_READ_ONLY_DOCUMENT_PACKS")
    return config


def supported(path):
    suffix = Path(path).suffix.lower()
    return suffix in {".doc", *[ext for p in capabilities()["packs"].values() if p["enabled"] for ext in p["extensions"]]}


def _word(raw):
    units, residue = [], []
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 4096 or sum(e.file_size for e in entries) > 128 * 1024 * 1024:
            raise DocumentError("DOCUMENT_EXPANSION_BUDGET")
        names = {e.filename for e in entries}
        if "word/document.xml" not in names:
            raise DocumentError("INVALID_WORD_PACKAGE")
        parts = ["word/document.xml"] + sorted(n for n in names if re.fullmatch(
            r"word/(?:header\d+|footer\d+|footnotes|endnotes|comments)\.xml", n))
        for part in parts:
            xml = archive.read(part)
            if len(xml) > 32 * 1024 * 1024 or b"<!DOCTYPE" in xml.upper():
                raise DocumentError("UNSUPPORTED_OR_OVERSIZED_WORD_XML")
            tree = ET.fromstring(xml)
            for number, paragraph in enumerate(tree.iter(W + "p"), 1):
                pieces = []
                for element in paragraph.iter():
                    if element.tag in {W + "t", M + "t"}:
                        pieces.append(element.text or "")
                    elif element.tag == W + "delText":
                        pieces.append("[deleted: " + (element.text or "") + "]")
                    elif element.tag == W + "tab":
                        pieces.append("\t")
                    elif element.tag in {W + "br", W + "cr"}:
                        pieces.append("\n")
                text = "".join(pieces)
                if not text.strip():
                    continue
                style = paragraph.find("./" + W + "pPr/" + W + "pStyle")
                heading = style is not None and bool(re.search("heading|title|virsraksts", style.get(W + "val", ""), re.I))
                equations = [ET.tostring(e, encoding="unicode") for e in paragraph.iter(M + "oMath")]
                if equations:
                    residue.append("OMML_STRUCTURE_PRESERVED_AS_XML_NOT_FORMALLY_INTERPRETED")
                unit = {"name": ("Heading" if heading else "Paragraph") + " " + str(number),
                    "anchor": {"part": part, "paragraph": number}, "text": text,
                    "kind": 3 if heading else 13}
                if heading:
                    unit["name"] += ": " + text.replace("/", "∕")[:100]
                if equations:
                    unit["equation_xml"] = equations
                units.append(unit)
    # Different OOXML parts can share paragraph numbers; namespace them.
    for unit in units:
        unit["name"] = unit["anchor"]["part"].split("/")[-1] + "/" + unit["name"]
    residue.extend(["PAGINATION_IS_WORD_RENDERER_DEPENDENT_USE_PART_AND_PARAGRAPH",
                    "IMAGES_AND_DRAWINGS_ARE_NOT_OCR_TEXT"])
    return units, list(dict.fromkeys(residue))


def _pdf(raw):
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(raw), strict=False)
    if reader.is_encrypted:
        raise DocumentError("ENCRYPTED_DOCUMENT_REQUIRES_EXPLICIT_DECRYPTED_INPUT")
    if len(reader.pages) > MAX_PAGES:
        raise DocumentError("DOCUMENT_PAGE_BUDGET")
    units, residue = [], ["PDF_TEXT_EXTRACTION_IS_NOT_LAYOUT_OR_EQUATION_VALIDATION"]
    for number, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        unit = {"name": "Page " + str(number), "kind": 2,
                "anchor": {"page": number}, "text": text,
                "text_status": "EXTRACTED_TEXT" if text.strip() else "NO_EXTRACTABLE_TEXT"}
        if not text.strip():
            residue.append("NO_EXTRACTABLE_TEXT: page " + str(number) + "; may be blank or require OCR")
        units.append(unit)
        if sum(len(u["text"]) for u in units) > MAX_TEXT:
            raise DocumentError("DOCUMENT_TEXT_BUDGET")
    return units, residue


def project(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    if not path.is_relative_to(root):
        raise DocumentError("BIND_EXACT_PROJECT_DOCUMENT")
    if path.suffix.lower() == ".doc":
        raise DocumentError("CONVERSION_REQUIRED: save legacy .doc as .docx before retrieval")
    if not supported(path) or not path.is_file():
        raise DocumentError("UNSUPPORTED_DOCUMENT")
    if path.stat().st_size > MAX_BYTES:
        raise DocumentError("DOCUMENT_BYTE_BUDGET")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    key = (str(path), sha, VERSION)
    if key not in _CACHE:
        units, residue = _pdf(raw) if path.suffix.lower() == ".pdf" else _word(raw)
        if sum(len(u["text"]) for u in units) > MAX_TEXT:
            raise DocumentError("DOCUMENT_TEXT_BUDGET")
        offset = 0
        for i, unit in enumerate(units):
            unit["lines"] = unit["text"].splitlines() or [""]
            unit["start_line"] = offset
            unit["end_line"] = offset + len(unit["lines"]) - 1
            unit["ordinal"] = i
            offset += len(unit["lines"]) + 1
        _CACHE[key] = {"units": units, "residue": residue}
        while len(_CACHE) > 16:
            _CACHE.popitem(last=False)
    _CACHE.move_to_end(key)
    return {**_CACHE[key], "relative_path": path.relative_to(root).as_posix(),
            "source_sha256": sha, "pack_version": VERSION,
            "coordinates": "EXTRACTED_TEXT_LINES_WITH_ORIGINAL_DOCUMENT_ANCHORS",
            "read_only": True}


def metadata(doc):
    return {key: doc[key] for key in ("relative_path", "source_sha256", "pack_version", "coordinates", "read_only", "residue")}


def _symbol(doc, unit, include_body=False):
    result = {"name_path": unit["name"], "kind": unit["kind"], "relative_path": doc["relative_path"],
              "body_location": {"start_line": unit["start_line"], "end_line": unit["end_line"]},
              "source_anchor": unit["anchor"], "source_sha256": doc["source_sha256"],
              "coordinates": doc["coordinates"], "read_only": True}
    if include_body:
        result["body"] = unit["text"]
        if unit.get("equation_xml"):
            result["equation_xml"] = unit["equation_xml"]
    if unit.get("text_status"):
        result["text_status"] = unit["text_status"]
    return result


def symbols(doc):
    result = []
    for unit in doc["units"]:
        result.append(_symbol(doc, unit))
        for i, line in enumerate(unit["lines"]):
            if len(line) <= 300 and re.search(r"[=≈≠∑∫]", line):
                result.append({"name_path": unit["name"] + "/Equation line " + str(i + 1),
                    "kind": 13, "relative_path": doc["relative_path"],
                    "body_location": {"start_line": unit["start_line"] + i, "end_line": unit["start_line"] + i},
                    "source_anchor": {**unit["anchor"], "extracted_line": i}, "body": line,
                    "source_sha256": doc["source_sha256"], "read_only": True,
                    "candidate_kind": "EXTRACTED_EQUATION_LINE_NOT_PARSED_EXPRESSION"})
    return result


def search(doc, args):
    flags = re.MULTILINE | (re.DOTALL if args.get("multiline", True) else 0)
    pattern = re.compile(args["substring_pattern"], flags)
    before, after = max(0, args.get("context_lines_before", 0)), max(0, args.get("context_lines_after", 0))
    matches = []
    for unit in doc["units"]:
        starts = [0]
        for line in unit["lines"]:
            starts.append(starts[-1] + len(line) + 1)
        import bisect
        for match in pattern.finditer(unit["text"]):
            line = max(0, bisect.bisect_right(starts, match.start()) - 1)
            end_line = max(line, bisect.bisect_right(starts, max(match.start(), match.end() - 1)) - 1)
            lo, hi = max(0, line - before), min(len(unit["lines"]), end_line + after + 1)
            matches.append({"source_anchor": {**unit["anchor"], "extracted_line": line},
                "start_line": unit["start_line"] + lo, "end_line": unit["start_line"] + hi - 1,
                "text": "\n".join(unit["lines"][lo:hi])})
    return {doc["relative_path"]: matches, "_document_source": metadata(doc)}


def find(doc, args):
    pattern = args["name_path_pattern"].strip("/")
    rows = []
    all_symbols = symbols(doc)
    for symbol in all_symbols:
        name = symbol["name_path"]
        match = pattern in name if args.get("substring_matching") else name == pattern or name.endswith("/" + pattern)
        kind = symbol["kind"]
        if match and (not args.get("include_kinds") or kind in args["include_kinds"]) and kind not in (args.get("exclude_kinds") or []):
            row = dict(symbol)
            if args.get("include_body") and "body" not in row:
                unit = next(u for u in doc["units"] if u["name"] == name)
                row.update(_symbol(doc, unit, True))
            elif not args.get("include_body"):
                row.pop("body", None)
            rows.append(row)
    maximum = args.get("max_matches", -1)
    if maximum >= 0 and len(rows) > maximum:
        return {"status": "REFINE_SYMBOL_QUERY", "total_matches": len(rows), "_document_source": metadata(doc)}
    return rows


def bounded(value, args):
    maximum = args.get("max_answer_chars", -1)
    maximum = 16000 if maximum is None or maximum < 0 else max(200, maximum)
    encoded = json.dumps(value, ensure_ascii=False)
    if len(encoded) > maximum:
        return json.dumps({"status": "OUTPUT_LIMIT", "available_chars": maximum, "required_chars": len(encoded),
            "next": "Narrow name_path_pattern or substring_pattern; use exact page/paragraph names and include_body.",
            "result_is_empty": False}, ensure_ascii=False)
    return encoded


def retrieve(tool_name, path, root, args):
    doc = project(path, root)
    if tool_name == "search_for_pattern":
        return search(doc, args)
    if tool_name == "find_symbol":
        return find(doc, args)
    if tool_name == "get_symbols_overview":
        return {"Document": [{"name_path": u["name"], "kind": u["kind"], "source_anchor": u["anchor"]}
                             for u in doc["units"]], "_document_source": metadata(doc)}
    raise DocumentError("READ_ONLY_DOCUMENT_PACK: no definition/reference semantics supplied for this format")


def _documents(target, root, args, project_ignored=None):
    for folder, dirs, files in os.walk(target, followlinks=False):
        dirs[:] = [d for d in dirs if d not in PRUNED and not Path(folder, d).is_symlink()]
        for name in sorted(files):
            path = Path(folder, name)
            if not supported(path) or path.is_symlink():
                continue
            relative = path.relative_to(root).as_posix()
            include, exclude = args.get("paths_include_glob"), args.get("paths_exclude_glob")
            if include and not fnmatch.fnmatch(relative, include):
                continue
            if exclude and fnmatch.fnmatch(relative, exclude):
                continue
            if args.get("skip_ignored_files", True) and project_ignored and project_ignored(relative):
                continue
            yield path


def install_document_packs(tool_class):
    """Keep extraction inside original apply_ex/issue_task, usage and timeouts."""
    config = capabilities()
    if config["packs"]["pdf"]["enabled"]:
        from pypdf import PdfReader  # fail visibly at startup if dependency is absent
    original = tool_class.get_apply_fn
    if getattr(original, "_pie_documents", False):
        return

    def get_apply_fn(self):
        base = original(self)

        @wraps(base)
        def apply(*args, **kwargs):
            name = self.get_name()
            if name == "get_current_config":
                return base(*args, **kwargs) + "\nDocument packs: pdf, word (read-only; on-demand page/OOXML projections). JSON remains controlled by project language_servers."
            project = self.agent.get_active_project()
            relative = kwargs.get("relative_path")
            if project is None or not relative:
                return base(*args, **kwargs)
            root = Path(project.project_root).resolve()
            target = (root / relative).resolve()
            if not target.is_relative_to(root):
                raise DocumentError("BIND_EXACT_PROJECT_DOCUMENT")
            if target.is_file() and supported(target):
                if self.can_edit() or name not in READ_TOOLS:
                    raise DocumentError("READ_ONLY_DOCUMENT_PACK: use a document editor for changes")
                return bounded(retrieve(name, target, root, kwargs), kwargs)
            if target.is_dir() and name in {"search_for_pattern", "find_symbol"} and not kwargs.get("restrict_search_to_code_files", False):
                text_result = base(*args, **kwargs)
                docs = []
                ignored = getattr(project, "is_ignored_path", None)
                for path in _documents(target, root, kwargs, ignored):
                    try:
                        docs.append(retrieve(name, path, root, kwargs))
                    except (ValueError, OSError, zipfile.BadZipFile, ET.ParseError) as error:
                        docs.append({"relative_path": path.relative_to(root).as_posix(), "status": "DOCUMENT_ERROR", "error": str(error)})
                if docs:
                    try:
                        text_result = json.loads(text_result)
                    except (ValueError, TypeError):
                        pass
                    return bounded({"text_results": text_result, "document_results": docs, "pack_version": VERSION}, kwargs)
                return text_result
            return base(*args, **kwargs)
        return apply

    get_apply_fn._pie_documents = True
    tool_class.get_apply_fn = get_apply_fn

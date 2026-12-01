"""Actual PDF/OOXML controls; no second Serena or project change."""
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import document_packs as packs


def write_fixtures(root):
    from pypdf import PdfWriter
    from pypdf.generic import NameObject, DictionaryObject, DecodedStreamObject
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    writer = PdfWriter()
    page = writer.add_blank_page(width=500, height=500)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 16 Tf 30 450 Td (Recoverable language) Tj 0 -30 Td (Valere: x = 1) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.add_blank_page(width=500, height=500)
    with (root / "pack_probe.pdf").open("wb") as output:
        writer.write(output)
    document = '''<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Valodas kāposti</w:t></w:r></w:p><w:p><w:r><w:t>mācīties — Discere. Source meanings remain candidates.</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Table cell: distinctio</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p><m:oMath><m:r><m:t>x = 1</m:t></m:r></m:oMath></w:p><w:sectPr/></w:body></w:document>'''
    with zipfile.ZipFile(root / "pack_probe.docx", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml", document)
    return root


class DocumentPackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = write_fixtures(Path(self.temp.name))

    def tearDown(self):
        self.temp.cleanup()

    def test_pdf_page_text_and_blank_are_distinct(self):
        doc = packs.project(self.root / "pack_probe.pdf", self.root)
        self.assertIn("Valere: x = 1", doc["units"][0]["text"])
        self.assertEqual(doc["units"][1]["text_status"], "NO_EXTRACTABLE_TEXT")
        result = packs.search(doc, {"substring_pattern": "Valere"})
        self.assertEqual(result["pack_probe.pdf"][0]["source_anchor"]["page"], 1)

    def test_word_paragraphs_tables_accents_and_math(self):
        doc = packs.project(self.root / "pack_probe.docx", self.root)
        self.assertEqual(len(doc["units"]), 4)
        self.assertIn("mācīties", doc["units"][1]["text"])
        self.assertIn("Table cell", doc["units"][2]["text"])
        self.assertTrue(doc["units"][3]["equation_xml"])
        hit = packs.find(doc, {"name_path_pattern": "Paragraph 2", "include_body": True})[0]
        self.assertEqual(hit["source_anchor"], {"part": "word/document.xml", "paragraph": 2})

    def test_cache_follows_content_not_file_name(self):
        path = self.root / "pack_probe.pdf"
        old = packs.project(path, self.root)["source_sha256"]
        path.write_bytes(path.read_bytes() + b"\n% changed\n")
        self.assertNotEqual(old, packs.project(path, self.root)["source_sha256"])

    def test_invalid_input_and_legacy_doc_are_explicit(self):
        path = self.root / "wrong.docx"
        path.write_bytes(b"not an archive")
        with self.assertRaises(zipfile.BadZipFile):
            packs.project(path, self.root)
        legacy = self.root / "old.doc"
        legacy.write_bytes(b"legacy")
        with self.assertRaisesRegex(packs.DocumentError, "CONVERSION_REQUIRED"):
            packs.project(legacy, self.root)

    def test_escape_is_refused(self):
        with self.assertRaisesRegex(packs.DocumentError, "BIND_EXACT_PROJECT"):
            packs.project(self.root / "pack_probe.pdf", self.root / "child")

    def test_equation_lines_are_candidates(self):
        doc = packs.project(self.root / "pack_probe.pdf", self.root)
        result = packs.find(doc, {"name_path_pattern": "Equation line", "substring_matching": True, "include_body": True})
        self.assertTrue(result)
        self.assertTrue(all(r["candidate_kind"] == "EXTRACTED_EQUATION_LINE_NOT_PARSED_EXPRESSION" for r in result))

    def test_output_limit_does_not_report_no_matches(self):
        result = json.loads(packs.bounded({"body": "x" * 1000}, {"max_answer_chars": 200}))
        self.assertEqual(result["status"], "OUTPUT_LIMIT")
        self.assertFalse(result["result_is_empty"])

    def test_dispatch_is_inside_original_task_function(self):
        # The extension wraps get_apply_fn, not apply_ex/issue_task ownership.
        class Agent:
            def get_active_project(inner):
                return type("Project", (), {"project_root": str(self.root)})()
        class Tool:
            agent = Agent()
            def get_name(self): return "search_for_pattern"
            def can_edit(self): return False
            def get_apply_fn(self): return lambda **kw: "ORIGINAL"
        packs.install_document_packs(Tool)
        result = Tool().get_apply_fn()(relative_path="pack_probe.docx", substring_pattern="mācīties")
        self.assertIn("source_sha256", result)
        self.assertIn("word/document.xml", result)
        self.assertEqual(Tool().get_apply_fn()(relative_path="source.py", substring_pattern="x"), "ORIGINAL")


if __name__ == "__main__":
    import sys
    if "--write-fixtures" in sys.argv:
        print(write_fixtures(Path(__file__).with_name("fixtures")))
    else:
        unittest.main()

#!/usr/bin/env python3
"""PIE Risk Analysis intake form generator and processor.

The processor accepts the respondent's declarations and cited references as
authoritative inputs to the instance. It validates structure, declared types,
domain ancestry, and required-field completeness. It does not open, read, or
judge the referenced records.

Commands:
    python RISK_INTAKE_PROCESSOR_v0_1.py templates --output-dir ../forms
    python RISK_INTAKE_PROCESSOR_v0_1.py process FILLED_FORM.docx --output-dir results
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


FORM_SCHEMA = "pie-risk-declared-reference-intake-v0.1"
PROCESSOR_VERSION = "0.1"
PLACEHOLDER_PREFIX = "[ENTER"

NAVY = "18324B"
BLUE = "236A8D"
TEAL = "2A8C82"
INK = "24313A"
MID = "60717C"
LIGHT = "D9E1E6"
PALE_BLUE = "EAF1F6"
PALE_TEAL = "E8F4F2"
PALE_GOLD = "FFF4D6"
WHITE = "FFFFFF"

CONTENT_DXA = 9360
TABLE_INDENT_DXA = 120
CELL_MARGINS_DXA = {"top": 100, "bottom": 100, "start": 120, "end": 120}


def find_risk_root() -> Path:
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if parent.name == "RISK ANALYSIS" and (parent / "examples").exists():
            return parent
        candidate = parent / "RISK ANALYSIS"
        if (candidate / "examples").exists():
            return candidate
    raise FileNotFoundError("Could not locate the RISK ANALYSIS folder relative to this script")


RISK_ROOT = find_risk_root()

DOMAINS = {
    "eib_financed_university_campus": {
        "short": "Campus Building",
        "pack": RISK_ROOT / "examples" / "eib_university_campus" / "domain_instantiation.json",
        "catalog": RISK_ROOT / "runs" / "cycle_0009" / "clean" / "eib_financed_university_campus" / "risk_catalog.json",
        "template": "CAMPUS_BUILDING_RISK_ANALYSIS_INPUT_FORM_v0_1.docx",
    },
    "cbrn_hazmat_medical_mission": {
        "short": "CBRN / HazMat Medical Mission",
        "pack": RISK_ROOT / "examples" / "cbrn_hazmat_medical_mission" / "domain_instantiation.json",
        "catalog": RISK_ROOT / "runs" / "cycle_0009" / "clean" / "cbrn_hazmat_medical_mission" / "risk_catalog.json",
        "template": "CBRN_HAZMAT_MEDICAL_RISK_ANALYSIS_INPUT_FORM_v0_1.docx",
    },
}


def load_domain(domain_id: str):
    if domain_id not in DOMAINS:
        raise ValueError(f"Unsupported domain_id: {domain_id}")
    cfg = DOMAINS[domain_id]
    pack = json.loads(cfg["pack"].read_text(encoding="utf-8"))
    catalog = json.loads(cfg["catalog"].read_text(encoding="utf-8"))
    return cfg, pack, catalog


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, margins):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side in ("top", "bottom", "start", "end"):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(margins[side]))
        node.set(qn("w:type"), "dxa")


def apply_table_geometry(table, widths_dxa, indent_dxa=TABLE_INDENT_DXA):
    if sum(widths_dxa) != CONTENT_DXA:
        raise ValueError(f"Table widths must sum to {CONTENT_DXA}: {widths_dxa}")
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr

    def ensure(tag):
        node = tbl_pr.find(qn(tag))
        if node is None:
            node = OxmlElement(tag)
            tbl_pr.append(node)
        return node

    tbl_w = ensure("w:tblW")
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(CONTENT_DXA))
    tbl_ind = ensure("w:tblInd")
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_ind.set(qn("w:w"), str(indent_dxa))
    layout = ensure("w:tblLayout")
    layout.set(qn("w:type"), "fixed")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for i, width in enumerate(widths_dxa):
        table.columns[i].width = Twips(width)
    for row in table.rows:
        row.height = None
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for i, cell in enumerate(row.cells):
            cell.width = Twips(widths_dxa[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:type"), "dxa")
            tc_w.set(qn("w:w"), str(widths_dxa[i]))
            set_cell_margins(cell, CELL_MARGINS_DXA)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def set_run_font(run, name="Calibri", size=11, color=INK, bold=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def style_paragraph(paragraph, *, size=11, color=INK, bold=False, after=6, before=0, line=1.25, keep=False):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line
    fmt.keep_with_next = keep
    for run in paragraph.runs:
        set_run_font(run, size=size, color=color, bold=bold)


def add_page_field(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Page ")
    set_run_font(run, size=8, color=MID)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)


def configure_styles(doc: Document):
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25

    for name, size, color, before, after in (
        ("Title", 26, NAVY, 0, 6),
        ("Subtitle", 13, MID, 0, 18),
        ("Heading 1", 16, BLUE, 18, 10),
        ("Heading 2", 13, BLUE, 14, 7),
        ("Heading 3", 12, NAVY, 10, 5),
    ):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.font.bold = name != "Subtitle"
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True


def add_label_value_table(doc, rows, widths=(1700, 7660), fill_value=None):
    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"
    for label, value in rows:
        cells = table.add_row().cells
        cells[0].text = label
        cells[1].text = value
        set_cell_shading(cells[0], PALE_BLUE)
        if fill_value and label in fill_value:
            set_cell_shading(cells[1], fill_value[label])
        for run in cells[0].paragraphs[0].runs:
            set_run_font(run, size=8.5, color=NAVY, bold=True)
        for run in cells[1].paragraphs[0].runs:
            set_run_font(run, size=9.5, color=INK)
        cells[0].paragraphs[0].paragraph_format.space_after = Pt(0)
        cells[1].paragraphs[0].paragraph_format.space_after = Pt(0)
        set_row_cant_split(table.rows[-1])
    apply_table_geometry(table, list(widths))
    if table.rows:
        set_repeat_header(table.rows[0])
    return table


def add_callout(doc, title: str, body: str, fill=PALE_TEAL):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    cell.text = ""
    p1 = cell.paragraphs[0]
    r1 = p1.add_run(title)
    set_run_font(r1, size=11, color=NAVY, bold=True)
    p1.paragraph_format.space_after = Pt(4)
    p2 = cell.add_paragraph(body)
    style_paragraph(p2, size=10, after=0, line=1.15)
    apply_table_geometry(table, [CONTENT_DXA])
    set_repeat_header(table.rows[0])
    return table


def add_form_card(doc, *, card_type, card_id, title, prompt, allowed_state=None, feeds=None):
    heading = doc.add_paragraph(style="Heading 2")
    heading.add_run(title)

    rows = [
        ("CARD_TYPE", card_type),
        ("CARD_ID", card_id),
        ("QUESTION", prompt),
    ]
    if feeds:
        rows.append(("FEEDS", feeds))
    if allowed_state:
        rows.append(("DECLARED_STATE", f"[ENTER ONE: {allowed_state}]"))
    rows.extend([
        ("ANSWER", "[ENTER EXACT ANSWER OR BASIS HERE]"),
        ("ACCOUNTABLE_AUTHORITY", "[ENTER PERSON, ROLE OR AUTHORITY]"),
        ("REFERENCE_TITLE_ID", "[ENTER DOCUMENT, RECORD OR STANDARD TITLE / ID]"),
        ("REFERENCE_LOCATION", "[ENTER PAGE, CLAUSE, TABLE, DRAWING, CELL OR RECORD LOCATION]"),
        ("REFERENCE_ISSUER", "[ENTER ISSUER / OWNER]"),
        ("EFFECTIVE_DATE_VERSION", "[ENTER DATE AND VERSION]"),
        ("NOTES", "[OPTIONAL]"),
    ])
    fill_fields = {
        "DECLARED_STATE": PALE_GOLD,
        "ANSWER": PALE_GOLD,
        "ACCOUNTABLE_AUTHORITY": PALE_GOLD,
        "REFERENCE_TITLE_ID": PALE_GOLD,
        "REFERENCE_LOCATION": PALE_GOLD,
        "REFERENCE_ISSUER": PALE_GOLD,
        "EFFECTIVE_DATE_VERSION": PALE_GOLD,
    }
    table = add_label_value_table(doc, rows, fill_value=fill_fields)
    for row_index, row in enumerate(table.rows):
        for paragraph in row.cells[0].paragraphs + row.cells[1].paragraphs:
            paragraph.paragraph_format.keep_with_next = row_index < len(table.rows) - 1
    answer_index = next(i for i, row in enumerate(rows) if row[0] == "ANSWER")
    table.rows[answer_index].cells[1].add_paragraph(" ")
    table.rows[answer_index].cells[1].add_paragraph(" ")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_template(domain_id: str, output_path: Path):
    cfg, pack, catalog = load_domain(domain_id)
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.right_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    configure_styles(doc)

    header = section.header.paragraphs[0]
    header.text = "PIE RISK ANALYSIS  /  DECLARED-REFERENCE INTAKE"
    style_paragraph(header, size=8, color=MID, bold=True, after=0, line=1.0)
    footer = section.footer.paragraphs[0]
    add_page_field(footer)

    kicker = doc.add_paragraph()
    kicker.add_run("DOMAIN INTAKE PACK")
    style_paragraph(kicker, size=9, color=TEAL, bold=True, after=3, line=1.0)
    title = doc.add_paragraph(style="Title")
    title.add_run(f"{cfg['short']} Risk Analysis")
    subtitle = doc.add_paragraph(style="Subtitle")
    subtitle.add_run("Complete written answers and cite the exact records you rely on")

    meta = [
        ("FORM_SCHEMA", FORM_SCHEMA),
        ("DOMAIN_ID", domain_id),
        ("INSTANCE_ID", "[ENTER UNIQUE INSTANCE OR MISSION ID]"),
        ("ANALYSIS_DATE", "[ENTER YYYY-MM-DD]"),
        ("RESPONDENT", "[ENTER NAME / ROLE / ORGANIZATION]"),
    ]
    add_label_value_table(doc, meta, fill_value={"INSTANCE_ID": PALE_GOLD, "ANALYSIS_DATE": PALE_GOLD, "RESPONDENT": PALE_GOLD})
    doc.add_paragraph()
    add_callout(
        doc,
        "Input contract",
        "Your answer and cited authority are accepted as authoritative inputs to this risk-analysis instance. The processor carries them into every descendant risk. It checks required structure and allowed states; it does not open, verify or reinterpret the cited record.",
    )
    doc.add_paragraph()
    add_callout(
        doc,
        "Processing depth",
        "This form seats domain facts, invariant state and pressure state. It produces traceable risk identities and current-state findings. Probability, control effectiveness, priority, acceptance and treatment decisions require later forms and are not inferred here.",
        fill=PALE_GOLD,
    )

    doc.add_page_break()
    doc.add_heading("1. Domain input packages", level=1)
    intro = doc.add_paragraph(
        "State the exact instance facts. Every answer must include an accountable authority and a precise reference location."
    )
    style_paragraph(intro, after=10)
    for item in pack["required_domain_inputs"]:
        feeds = ", ".join(item["required_for"])
        add_form_card(
            doc,
            card_type="DOMAIN_INPUT",
            card_id=item["input_id"],
            title=item["input_id"].replace("_", " ").title(),
            prompt=item["description"],
            feeds=feeds,
        )

    doc.add_page_break()
    doc.add_heading("2. Invariant state declarations", level=1)
    intro = doc.add_paragraph(
        "Declare whether each operational demand HOLDS, is BREACHED, or is UNKNOWN at the stated analysis date. Cite the record that justifies the declaration."
    )
    style_paragraph(intro, after=10)
    for inv in pack["operational_invariants"]:
        add_form_card(
            doc,
            card_type="INVARIANT",
            card_id=inv["invariant_id"],
            title=inv["invariant_id"].replace("_", " ").title(),
            prompt=inv["statement"],
            allowed_state="HOLDS | BREACHED | UNKNOWN",
            feeds=f"Forbidden end state: {inv['consequence']['description']}",
        )

    doc.add_page_break()
    doc.add_heading("3. Pressure state declarations", level=1)
    intro = doc.add_paragraph(
        "Declare whether each admitted pressure is ACTIVE, INACTIVE, or UNKNOWN at the stated analysis date. Cite the observation or authority supporting that declaration."
    )
    style_paragraph(intro, after=10)
    for pressure in pack["pressure_routes"]:
        targets = ", ".join(pressure["target_invariant_ids"])
        add_form_card(
            doc,
            card_type="PRESSURE",
            card_id=pressure["pressure_id"],
            title=pressure["pressure_id"].replace("_", " ").title(),
            prompt=pressure["description"],
            allowed_state="ACTIVE | INACTIVE | UNKNOWN",
            feeds=f"Compatible invariant boundaries: {targets}",
        )

    doc.add_page_break()
    doc.add_heading("4. Submission declaration", level=1)
    add_callout(
        doc,
        "Responsibility boundary",
        "The respondent owns the accuracy, relevance and interpretation of every answer and reference. PIE preserves the declared ancestry and exposes missing structure; it does not certify truth or competence.",
        fill=PALE_GOLD,
    )
    doc.add_paragraph()
    declaration = [
        ("RESPONDENT_NAME", "[ENTER NAME]"),
        ("ROLE_AUTHORITY", "[ENTER ROLE / AUTHORITY]"),
        ("SUBMISSION_DATE", "[ENTER YYYY-MM-DD]"),
        ("DECLARATION", "[ENTER: I ACCEPT RESPONSIBILITY FOR THE DECLARED INPUTS AND REFERENCES]"),
    ]
    add_label_value_table(doc, declaration, fill_value={label: PALE_GOLD for label, _ in declaration})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.core_properties.title = f"{cfg['short']} Risk Analysis Input Form"
    doc.core_properties.subject = "PIE declared-reference risk analysis intake"
    doc.core_properties.author = "PIE Risk Analysis"
    doc.core_properties.comments = f"Generated by RISK_INTAKE_PROCESSOR_v{PROCESSOR_VERSION}"
    doc.save(output_path)


def cell_text(cell) -> str:
    return "\n".join(p.text.strip() for p in cell.paragraphs if p.text.strip()).strip()


def is_blank(value: str | None) -> bool:
    if value is None:
        return True
    stripped = value.strip()
    return not stripped or stripped.upper().startswith(PLACEHOLDER_PREFIX) or stripped.upper() == "[OPTIONAL]"


def parse_form(path: Path):
    doc = Document(path)
    metadata = {}
    cards = {"DOMAIN_INPUT": {}, "INVARIANT": {}, "PRESSURE": {}}
    for table in doc.tables:
        pairs = {}
        for row in table.rows:
            if len(row.cells) < 2:
                continue
            key = cell_text(row.cells[0]).strip().upper()
            value = cell_text(row.cells[1]).strip()
            if key:
                pairs[key] = value
        if "FORM_SCHEMA" in pairs:
            metadata.update(pairs)
        if "CARD_TYPE" in pairs and "CARD_ID" in pairs:
            card_type = pairs["CARD_TYPE"].strip().upper()
            if card_type in cards:
                cards[card_type][pairs["CARD_ID"].strip()] = pairs
    return metadata, cards


REFERENCE_FIELDS = (
    "ANSWER",
    "ACCOUNTABLE_AUTHORITY",
    "REFERENCE_TITLE_ID",
    "REFERENCE_LOCATION",
    "REFERENCE_ISSUER",
    "EFFECTIVE_DATE_VERSION",
)


def card_reference(card):
    return {
        "answer": card.get("ANSWER", ""),
        "accountable_authority": card.get("ACCOUNTABLE_AUTHORITY", ""),
        "reference_title_id": card.get("REFERENCE_TITLE_ID", ""),
        "reference_location": card.get("REFERENCE_LOCATION", ""),
        "reference_issuer": card.get("REFERENCE_ISSUER", ""),
        "effective_date_version": card.get("EFFECTIVE_DATE_VERSION", ""),
        "notes": card.get("NOTES", ""),
        "authority_state": "DECLARED_AUTHORITATIVE_INPUT",
        "document_verification": "NOT_REQUESTED_NOT_PERFORMED",
    }


def validate_form(metadata, cards, pack):
    issues = []
    if metadata.get("FORM_SCHEMA") != FORM_SCHEMA:
        issues.append({"severity": "FATAL", "code": "schema_mismatch", "value": metadata.get("FORM_SCHEMA")})
    domain_id = pack["domain_binding"]["domain_id"]
    if metadata.get("DOMAIN_ID") != domain_id:
        issues.append({"severity": "FATAL", "code": "domain_mismatch", "value": metadata.get("DOMAIN_ID")})
    for key in ("INSTANCE_ID", "ANALYSIS_DATE", "RESPONDENT"):
        if is_blank(metadata.get(key)):
            issues.append({"severity": "ERROR", "code": "missing_metadata", "field": key})

    expected = {
        "DOMAIN_INPUT": [x["input_id"] for x in pack["required_domain_inputs"]],
        "INVARIANT": [x["invariant_id"] for x in pack["operational_invariants"]],
        "PRESSURE": [x["pressure_id"] for x in pack["pressure_routes"]],
    }
    allowed = {
        "INVARIANT": {"HOLDS", "BREACHED", "UNKNOWN"},
        "PRESSURE": {"ACTIVE", "INACTIVE", "UNKNOWN"},
    }
    for card_type, ids in expected.items():
        for card_id in ids:
            card = cards[card_type].get(card_id)
            if not card:
                issues.append({"severity": "ERROR", "code": "missing_card", "card_type": card_type, "card_id": card_id})
                continue
            for field in REFERENCE_FIELDS:
                if is_blank(card.get(field)):
                    issues.append({"severity": "ERROR", "code": "missing_field", "card_type": card_type, "card_id": card_id, "field": field})
            if card_type in allowed:
                state = card.get("DECLARED_STATE", "").strip().upper()
                if state not in allowed[card_type]:
                    issues.append({"severity": "ERROR", "code": "invalid_declared_state", "card_type": card_type, "card_id": card_id, "value": card.get("DECLARED_STATE", ""), "allowed": sorted(allowed[card_type])})
    return issues


def combine_state(invariant_state: str, pressure_state: str) -> str:
    matrix = {
        ("BREACHED", "ACTIVE"): "OBSERVED_BOUNDARY_VIOLATION",
        ("BREACHED", "INACTIVE"): "BREACH_ROUTE_CONFLICT",
        ("BREACHED", "UNKNOWN"): "BREACH_WITH_ROUTE_UNRESOLVED",
        ("HOLDS", "ACTIVE"): "ACTIVE_PRESSURE_BOUNDARY_HOLDS",
        ("HOLDS", "INACTIVE"): "DERIVED_ONLY_NO_ACTIVE_EVIDENCE",
        ("HOLDS", "UNKNOWN"): "PRESSURE_STATE_UNRESOLVED",
        ("UNKNOWN", "ACTIVE"): "ACTIVE_PRESSURE_BOUNDARY_UNRESOLVED",
        ("UNKNOWN", "INACTIVE"): "BOUNDARY_STATE_UNRESOLVED",
        ("UNKNOWN", "UNKNOWN"): "BOUNDARY_AND_PRESSURE_UNRESOLVED",
    }
    return matrix.get((invariant_state, pressure_state), "INPUT_INCOMPLETE")


def compile_analysis(metadata, cards, pack, catalog, issues):
    fatal = [i for i in issues if i["severity"] == "FATAL"]
    errors = [i for i in issues if i["severity"] == "ERROR"]
    risk_results = []
    for risk in catalog["risks"]:
        inv_id = risk["parent_invariant_id"]
        pressure_id = risk["pressure_id"]
        inv_card = cards["INVARIANT"].get(inv_id, {})
        pressure_card = cards["PRESSURE"].get(pressure_id, {})
        required_inputs = [cards["DOMAIN_INPUT"].get(i, {}) for i in risk["required_input_ids"]]
        related_incomplete = any(
            issue.get("card_id") in {inv_id, pressure_id, *risk["required_input_ids"]}
            for issue in errors
        )
        inv_state = inv_card.get("DECLARED_STATE", "").strip().upper()
        pressure_state = pressure_card.get("DECLARED_STATE", "").strip().upper()
        state = "INPUT_INCOMPLETE" if related_incomplete else combine_state(inv_state, pressure_state)
        risk_results.append({
            "risk_id": risk["risk_id"],
            "state": state,
            "risk_kind": risk["risk_kind"],
            "parent_invariant_id": inv_id,
            "invariant_state": inv_state or "UNSEATED",
            "pressure_id": pressure_id,
            "pressure_state": pressure_state or "UNSEATED",
            "pressure_kind": risk["pressure_kind"],
            "consequence": risk["consequence"],
            "exposure_or_failure_routes": risk["exposure_or_failure_routes"],
            "health_or_mission_effects": risk["health_or_mission_effects"],
            "ancestry_edges": risk["ancestry_edges"],
            "required_input_ids": risk["required_input_ids"],
            "declared_justification": {
                "invariant": card_reference(inv_card),
                "pressure": card_reference(pressure_card),
                "domain_inputs": {
                    input_id: card_reference(cards["DOMAIN_INPUT"].get(input_id, {}))
                    for input_id in risk["required_input_ids"]
                },
            },
        })

    if fatal:
        closure = "REJECTED"
    elif errors:
        closure = "OPEN_WITH_RESIDUE"
    else:
        closure = "ACCEPTED_WITH_RESIDUE"
    return {
        "schema": "pie-risk-declared-reference-analysis-v0.1",
        "processor_version": PROCESSOR_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "domain_binding": pack["domain_binding"],
        "instance": {
            "instance_id": metadata.get("INSTANCE_ID", ""),
            "analysis_date": metadata.get("ANALYSIS_DATE", ""),
            "respondent": metadata.get("RESPONDENT", ""),
        },
        "input_contract": {
            "authority_state": "RESPONDENT_DECLARATIONS_ACCEPTED_AS_AUTHORITATIVE_INSTANCE_INPUT",
            "referenced_documents_read": False,
            "referenced_documents_verified": False,
            "responsibility": "RESPONDENT",
        },
        "closure": closure,
        "validation_issue_count": len(issues),
        "risk_count": len(risk_results),
        "risk_state_counts": dict(sorted(Counter(r["state"] for r in risk_results).items())),
        "risks": risk_results,
        "carried_residue": [
            "likelihood_calibration_unseated",
            "control_effectiveness_unseated",
            "cross_risk_priority_unseated",
            "decision_authorization_unseated",
            "monitoring_contract_unseated",
            "domain_completeness_not_claimed",
        ],
    }


def write_markdown(analysis, issues, path: Path):
    lines = [
        f"# Risk Analysis - {analysis['domain_binding']['domain_label']}",
        "",
        f"- Instance: `{analysis['instance']['instance_id']}`",
        f"- Analysis date: `{analysis['instance']['analysis_date']}`",
        f"- Respondent: `{analysis['instance']['respondent']}`",
        f"- Closure: `{analysis['closure']}`",
        f"- Risk identities: `{analysis['risk_count']}`",
        "",
        "## Input contract",
        "",
        "The respondent's written answers and cited references are accepted as authoritative inputs to this instance. The processor did not open or verify referenced records.",
        "",
        "## Validation",
        "",
    ]
    if issues:
        for issue in issues:
            lines.append(f"- `{issue['severity']}` `{issue['code']}` - {json.dumps(issue, ensure_ascii=True, sort_keys=True)}")
    else:
        lines.append("- All required cards, fields and declared state types are structurally seated.")
    lines += ["", "## Risk results", "", "| State | Invariant | Pressure | Consequence |", "|---|---|---|---|"]
    for risk in analysis["risks"]:
        lines.append(
            f"| {risk['state']} | `{risk['parent_invariant_id']}` | `{risk['pressure_id']}` | {risk['consequence']['description']} |"
        )
    lines += ["", "## Carried residue", ""]
    for residue in analysis["carried_residue"]:
        lines.append(f"- `{residue}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_pdf(analysis, issues, path: Path):
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=colors.HexColor("#24313A"))
    small = ParagraphStyle("small", parent=body, fontSize=6.8, leading=8.6)
    head = ParagraphStyle("head", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#18324B"), spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=colors.HexColor("#236A8D"), spaceBefore=7, spaceAfter=5)
    th = ParagraphStyle("th", parent=small, fontName="Helvetica-Bold", textColor=colors.white)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=16*mm, bottomMargin=16*mm, title="PIE Risk Analysis Result")
    story = [
        Paragraph("PIE Risk Analysis Result", head),
        Paragraph(escape(analysis["domain_binding"]["domain_label"]), body),
        Spacer(1, 4*mm),
    ]
    summary = [
        [Paragraph("Instance", th), Paragraph("Closure", th), Paragraph("Risks", th), Paragraph("Issues", th)],
        [Paragraph(escape(analysis["instance"]["instance_id"] or "UNSEATED"), small), Paragraph(analysis["closure"], small), Paragraph(str(analysis["risk_count"]), small), Paragraph(str(len(issues)), small)],
    ]
    table = Table(summary, colWidths=[68*mm, 45*mm, 25*mm, 25*mm])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#18324B")), ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#D9E1E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
    story += [table, Spacer(1, 4*mm), Paragraph("Input contract", h2), Paragraph("Respondent declarations and references are authoritative inputs to this instance. Referenced documents were not opened or verified.", body), Paragraph("Validation", h2)]
    if issues:
        issue_rows = [[Paragraph("Severity", th), Paragraph("Code", th), Paragraph("Location", th)]]
        for issue in issues:
            location = " / ".join(str(issue.get(k, "")) for k in ("card_type", "card_id", "field") if issue.get(k))
            issue_rows.append([Paragraph(issue["severity"], small), Paragraph(issue["code"], small), Paragraph(escape(location or json.dumps(issue, ensure_ascii=True)), small)])
        it = Table(issue_rows, colWidths=[24*mm, 48*mm, 91*mm], repeatRows=1)
        it.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#18324B")), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F6F8F9")]), ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#D9E1E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
        story.append(it)
    else:
        story.append(Paragraph("All required cards, fields and state types are structurally seated.", body))
    story += [Paragraph("Risk results", h2)]
    rows = [[Paragraph("State", th), Paragraph("Invariant", th), Paragraph("Pressure", th), Paragraph("Consequence", th)]]
    for risk in analysis["risks"]:
        rows.append([Paragraph(risk["state"], small), Paragraph(escape(risk["parent_invariant_id"].replace("_", " ")), small), Paragraph(escape(risk["pressure_id"].replace("_", " ")), small), Paragraph(escape(risk["consequence"]["description"]), small)])
    rt = Table(rows, colWidths=[37*mm, 43*mm, 43*mm, 40*mm], repeatRows=1)
    rt.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#18324B")), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F6F8F9")]), ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#D9E1E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
    story += [rt, Paragraph("Carried residue", h2)]
    for residue in analysis["carried_residue"]:
        story.append(Paragraph("- " + escape(residue), body))
    doc.build(story)


def process_form(form_path: Path, output_dir: Path):
    metadata, cards = parse_form(form_path)
    domain_id = metadata.get("DOMAIN_ID", "")
    cfg, pack, catalog = load_domain(domain_id)
    issues = validate_form(metadata, cards, pack)
    analysis = compile_analysis(metadata, cards, pack, catalog, issues)
    output_dir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema": "pie-risk-declared-reference-validation-receipt-v0.1",
        "form": str(form_path.resolve()),
        "domain_id": domain_id,
        "closure": analysis["closure"],
        "issues": issues,
        "contract": analysis["input_contract"],
    }
    (output_dir / "validation_receipt.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    (output_dir / "risk_analysis.json").write_text(json.dumps(analysis, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    write_markdown(analysis, issues, output_dir / "risk_analysis.md")
    write_pdf(analysis, issues, output_dir / "risk_analysis.pdf")
    return analysis, issues


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_templates = sub.add_parser("templates", help="Generate both blank Word intake forms")
    p_templates.add_argument("--output-dir", type=Path, default=RISK_ROOT / "output" / "forms")
    p_process = sub.add_parser("process", help="Process one completed Word intake form")
    p_process.add_argument("form", type=Path)
    p_process.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    if args.command == "templates":
        for domain_id, cfg in DOMAINS.items():
            path = args.output_dir / cfg["template"]
            build_template(domain_id, path)
            print(path.resolve())
        return 0
    if args.command == "process":
        analysis, issues = process_form(args.form, args.output_dir)
        print(json.dumps({"closure": analysis["closure"], "risk_count": analysis["risk_count"], "issue_count": len(issues), "output_dir": str(args.output_dir.resolve())}, indent=2))
        return 2 if analysis["closure"] == "REJECTED" else 1 if analysis["closure"] == "OPEN_WITH_RESIDUE" else 0
    return 2


if __name__ == "__main__":
    sys.exit(cli())

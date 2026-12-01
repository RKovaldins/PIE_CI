from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[2]
RISK_ROOT = ROOT / "RISK ANALYSIS"
PACK_PATH = RISK_ROOT / "examples" / "eib_university_campus" / "domain_instantiation.json"
CATALOG_PATH = (
    RISK_ROOT
    / "runs"
    / "cycle_0009"
    / "clean"
    / "eib_financed_university_campus"
    / "risk_catalog.json"
)
OUTPUT_PATH = RISK_ROOT / "output" / "pdf" / "CAMPUS_BUILDING_RISK_ANALYSIS_WORKED_EXAMPLE_v0_1.pdf"


NAVY = colors.HexColor("#18324B")
BLUE = colors.HexColor("#236A8D")
TEAL = colors.HexColor("#2A8C82")
PALE_TEAL = colors.HexColor("#E8F4F2")
PALE_BLUE = colors.HexColor("#EAF1F6")
PALE_GOLD = colors.HexColor("#FFF4D6")
GOLD = colors.HexColor("#D49B21")
PALE_RED = colors.HexColor("#FBE9E7")
RED = colors.HexColor("#B7473A")
INK = colors.HexColor("#24313A")
MID = colors.HexColor("#60717C")
LIGHT = colors.HexColor("#D9E1E6")
VERY_LIGHT = colors.HexColor("#F6F8F9")
WHITE = colors.white


PAGE_W, PAGE_H = A4
LEFT = 17 * mm
RIGHT = 17 * mm
TOP = 18 * mm
BOTTOM = 16 * mm
CONTENT_W = PAGE_W - LEFT - RIGHT


styles = getSampleStyleSheet()
ST = {
    "cover_kicker": ParagraphStyle(
        "cover_kicker", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9,
        leading=11, textColor=TEAL, spaceAfter=6, tracking=1.2,
    ),
    "cover_title": ParagraphStyle(
        "cover_title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=27,
        leading=31, textColor=NAVY, spaceAfter=10,
    ),
    "cover_sub": ParagraphStyle(
        "cover_sub", parent=styles["Normal"], fontName="Helvetica", fontSize=12,
        leading=17, textColor=INK, spaceAfter=8,
    ),
    "h1": ParagraphStyle(
        "h1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=18,
        leading=22, textColor=NAVY, spaceBefore=2, spaceAfter=9, keepWithNext=True,
    ),
    "h2": ParagraphStyle(
        "h2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12,
        leading=15, textColor=BLUE, spaceBefore=8, spaceAfter=5, keepWithNext=True,
    ),
    "h3": ParagraphStyle(
        "h3", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=9.4,
        leading=12, textColor=NAVY, spaceBefore=4, spaceAfter=3, keepWithNext=True,
    ),
    "body": ParagraphStyle(
        "body", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.7,
        leading=12.2, textColor=INK, spaceAfter=5,
    ),
    "body_small": ParagraphStyle(
        "body_small", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.5,
        leading=10.1, textColor=INK, spaceAfter=3,
    ),
    "tiny": ParagraphStyle(
        "tiny", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.5,
        leading=8.3, textColor=INK,
    ),
    "table": ParagraphStyle(
        "table", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.2,
        leading=9.3, textColor=INK,
    ),
    "table_bold": ParagraphStyle(
        "table_bold", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.2,
        leading=9.3, textColor=NAVY,
    ),
    "table_head": ParagraphStyle(
        "table_head", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.2,
        leading=9.0, textColor=WHITE, alignment=TA_LEFT,
    ),
    "callout": ParagraphStyle(
        "callout", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9.2,
        leading=13, textColor=NAVY, alignment=TA_LEFT,
    ),
    "formula": ParagraphStyle(
        "formula", parent=styles["BodyText"], fontName="Courier-Bold", fontSize=8.6,
        leading=12, textColor=NAVY, alignment=TA_CENTER,
    ),
    "status": ParagraphStyle(
        "status", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=6.8,
        leading=8.5, textColor=NAVY,
    ),
    "footer": ParagraphStyle(
        "footer", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.4,
        leading=8, textColor=MID,
    ),
}


def p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, ST[style])


def bullet(text: str, style: str = "body") -> Paragraph:
    return Paragraph("- " + text, ParagraphStyle(
        f"bullet_{style}", parent=ST[style], leftIndent=10, firstLineIndent=-7,
        spaceAfter=3,
    ))


def section_title(number: str, title: str, subtitle: str | None = None):
    items = [p(f"{number}  {title}", "h1")]
    if subtitle:
        items.append(p(subtitle, "body"))
    items.append(Spacer(1, 2 * mm))
    return items


def box(content, bg=PALE_BLUE, border=BLUE, padding=7):
    t = Table([[content]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.7, border),
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
    ]))
    return t


def styled_table(rows, widths, header=True, font_size=None, repeat_rows=1, grid=True):
    converted = []
    for r_i, row in enumerate(rows):
        converted.append([
            cell if isinstance(cell, Flowable) else p(str(cell), "table_head" if header and r_i == 0 else "table")
            for cell in row
        ])
    t = Table(converted, colWidths=widths, repeatRows=repeat_rows if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands += [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY),
        ]
        if len(rows) > 1:
            commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, VERY_LIGHT]))
    if grid:
        commands += [
            ("GRID", (0, 0), (-1, -1), 0.35, LIGHT),
        ]
    if font_size:
        commands.append(("FONTSIZE", (0, 0), (-1, -1), font_size))
    t.setStyle(TableStyle(commands))
    return t


class CampusDocTemplate(BaseDocTemplate):
    def __init__(
        self,
        filename: str,
        *,
        running_label: str = "PIE RISK ANALYSIS / CAMPUS WORKED EXAMPLE",
        case_label: str = "ILLUSTRATIVE SYNTHETIC CASE / v0.1",
    ):
        self.running_label = running_label
        self.case_label = case_label
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=LEFT,
            rightMargin=RIGHT,
            topMargin=TOP,
            bottomMargin=BOTTOM,
            title="Campus Building Risk Analysis - Worked PIE Instantiation",
            author="PIE Risk Analysis",
            subject="Invariant-derived risk analysis worked example",
        )
        frame = Frame(LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM, id="normal")
        self.addPageTemplates(PageTemplate(id="main", frames=[frame], onPageEnd=self._decorate))

    def _decorate(self, canvas, doc):
        canvas.saveState()
        page_number = canvas.getPageNumber()
        if page_number > 1:
            canvas.setStrokeColor(LIGHT)
            canvas.setLineWidth(0.5)
            canvas.line(LEFT, PAGE_H - 11 * mm, PAGE_W - RIGHT, PAGE_H - 11 * mm)
            canvas.setFont("Helvetica-Bold", 6.6)
            canvas.setFillColor(MID)
            canvas.drawString(LEFT, PAGE_H - 8.2 * mm, self.running_label)
            canvas.setFont("Helvetica", 6.6)
            canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 8.2 * mm, self.case_label)
        canvas.setStrokeColor(LIGHT)
        canvas.setLineWidth(0.5)
        canvas.line(LEFT, 10 * mm, PAGE_W - RIGHT, 10 * mm)
        canvas.setFont("Helvetica", 6.4)
        canvas.setFillColor(MID)
        canvas.drawString(LEFT, 6.5 * mm, "No probability, ranking, control effectiveness or acceptance decision is implied.")
        canvas.drawRightString(PAGE_W - RIGHT, 6.5 * mm, f"Page {page_number}")
        canvas.restoreState()


def load_inputs():
    with PACK_PATH.open("r", encoding="utf-8") as fh:
        pack = json.load(fh)
    with CATALOG_PATH.open("r", encoding="utf-8") as fh:
        catalog = json.load(fh)
    return pack, catalog


INVARIANT_CODES = {
    "project_remains_eib_eligible_and_contract_aligned": "I1",
    "conditions_for_signature_and_disbursement_satisfied": "I2",
    "funding_and_liquidity_cover_authorized_project": "I3",
    "procurement_remains_lawful_competitive_and_project_eligible": "I4",
    "environmental_social_and_permit_gates_satisfied": "I5",
    "campus_function_safety_accessibility_and_quality_met": "I6",
    "energy_climate_and_indoor_environment_requirements_met": "I7",
    "cost_schedule_scope_and_change_control_remain_coherent": "I8",
    "campus_operations_and_affected_people_protected": "I9",
}

PRESSURE_CODES = {
    "finance_contract_condition_failure": "P1",
    "procurement_noncompliance_or_challenge": "P2",
    "permit_or_eia_gate_delay": "P3",
    "incomplete_site_due_diligence": "P4",
    "cost_inflation_scope_growth_or_estimate_error": "P5",
    "contractor_or_supplier_failure": "P6",
    "design_coordination_or_change_failure": "P7",
    "energy_or_climate_design_noncompliance": "P8",
    "construction_safety_or_labour_failure": "P9",
    "stakeholder_opposition_or_rights_harm": "P10",
    "existing_campus_operations_disruption": "P11",
    "governance_reporting_or_capacity_failure": "P12",
}


CASE_SEATS = [
    {
        "id": "campus_location_and_applicable_law",
        "title": "Location and applicable law",
        "answer": (
            "Fictional project in Riga, Latvia. Applicable envelope declared as Latvian planning, building, "
            "public procurement, environmental and labour regimes, plus the project-specific EIB finance and "
            "environmental/social conditions. The exact national EPBD-transposition checklist is not yet issued."
        ),
        "authority": "Aurora State University General Counsel (fictional)",
        "provenance": "LEGAL-REG-01 v1.2; regulatory applicability register",
        "effective": "2037-01-31",
        "attachments": "A01 applicability register; A02 planning opinion; A03 code matrix",
        "unlocks": "Sets predicates, legal gates and acceptance sets for I4, I5, I6 and I7; defines what noncompliance means.",
        "signal": "Energy transposition checklist unresolved; I7 remains partly unobserved.",
    },
    {
        "id": "cofinancing_and_cashflow_plan",
        "title": "Cofinancing and cashflow",
        "answer": (
            "EUR 150m committed: EIB EUR 70m, state capital EUR 55m, EU grant EUR 25m. Current forecast is "
            "EUR 158m. Minimum unrestricted liquidity is EUR 8m; forecast falls to EUR 3m if the June 2038 "
            "drawdown slips by 60 days. VAT and ineligible items are funded from the state allocation."
        ),
        "authority": "University Chief Financial Officer (fictional)",
        "provenance": "FIN-CF-04 v3.0; board-approved funding and monthly cashflow model",
        "effective": "2037-02-15",
        "attachments": "A04 sources-and-uses; A05 monthly cashflow; A06 debt-service schedule",
        "unlocks": "Supplies the numeric boundary and current observation for I3; connects P1, P4, P5 and P6 to funding failure.",
        "signal": "I3 is crossed at forecast level: EUR 158m requirement exceeds EUR 150m committed funding.",
    },
    {
        "id": "eib_product_and_finance_contract",
        "title": "EIB product and finance contract",
        "answer": (
            "Illustrative direct investment loan. Approved project is the teaching, research and student-services "
            "campus described in A08. Eligible expenditure and 50% financing ceiling apply. June 2038 drawdown "
            "requires building-permit evidence, procurement compliance certificate and updated cost-to-complete. "
            "Material scope/cost departures require notice and approval."
        ),
        "authority": "Borrower Authorized Signatory (fictional)",
        "provenance": "FIN-CONTRACT-01 execution copy plus CP schedule v2",
        "effective": "2036-11-20",
        "attachments": "A07 finance contract; A07a conditions schedule; A07b reporting calendar",
        "unlocks": "Defines I1 and I2 boundaries, the finance contribution to I3, and approval/reporting gates in I8.",
        "signal": "Permit evidence is on the drawdown critical path; current permit timing threatens P1.",
    },
    {
        "id": "environmental_social_and_eia_determination",
        "title": "Environmental, social and EIA determination",
        "answer": (
            "Competent authority issued a conditional screening decision: seasonal ecology survey and final traffic "
            "management plan must accompany the building-permit package. Ecology completion is scheduled May 2038, "
            "while permit submission is baselined for February 2038. Draft mitigation and grievance plans exist."
        ),
        "authority": "Project Environmental and Social Manager role - currently vacant; interim PMU Director",
        "provenance": "ES-SCREEN-02 v1; authority letter and ES action tracker",
        "effective": "2037-02-10",
        "attachments": "A09 screening decision; A10 ES action plan; A11 consultation log",
        "unlocks": "Seats authorization gates and evidence for I5, environmental/indoor requirements in I7, and protection envelope in I9.",
        "signal": "P3 is active because an authority prerequisite finishes after the baseline permit date.",
    },
    {
        "id": "procurement_strategy_and_plan",
        "title": "Procurement strategy and plan",
        "answer": (
            "Open procedure for main works; separate design and commissioning packages. Notices, award criteria, "
            "standstill, complaint route and audit file are defined. Two substitute evaluators have not yet filed "
            "conflict-of-interest declarations. Main works notice is planned for September 2037."
        ),
        "authority": "University Head of Procurement (fictional)",
        "provenance": "PROC-PLAN-03 v2.1; procurement committee minutes",
        "effective": "2037-02-12",
        "attachments": "A12 procurement plan; A13 evaluation protocol; A14 declarations register",
        "unlocks": "Defines the I4 acceptance set and observes P2 activation; connects procurement delay to I8.",
        "signal": "I4 is not yet demonstrated for the planned evaluation team; declarations are an exact gap.",
    },
    {
        "id": "project_scope_cost_schedule_and_contingency",
        "title": "Scope, cost, schedule and contingency",
        "answer": (
            "48,000 m2 across teaching/library, research laboratory and student-services buildings; 4,200 peak "
            "occupants. Approved baseline EUR 150m includes EUR 12m contingency. Current forecast EUR 158m after "
            "ground and utility allowances. Permit February 2038, mobilization April 2038, completion September 2041."
        ),
        "authority": "Project Management Unit Director (fictional)",
        "provenance": "BASELINE-06 v4.0; integrated cost and schedule status",
        "effective": "2037-02-15",
        "attachments": "A08 scope brief; A15 cost plan; A16 schedule; A17 change log",
        "unlocks": "Provides scope, horizon, thresholds and current variance for I1, I3 and I8; parameterizes P3, P5, P6, P7 and P11.",
        "signal": "Cost, permit and drawdown dates are mutually incoherent; I8 is threatened and I3 is crossed.",
    },
    {
        "id": "promoter_borrower_and_governance",
        "title": "Promoter, borrower and governance",
        "answer": (
            "Aurora State University is fictional borrower/promoter. PMU has six named functions; E&S manager is "
            "vacant. Change approval is clear to EUR 5m, but authority above EUR 5m is disputed between university "
            "board and ministry. Monthly EIB reporting owner is the PMU Director."
        ),
        "authority": "University Board Secretary (fictional)",
        "provenance": "GOV-RACI-05 v1.4; board delegation and PMU organization record",
        "effective": "2037-02-01",
        "attachments": "A18 governance charter; A19 RACI; A20 vacancy and delegation log",
        "unlocks": "Seats authority and reporting for I2 and I8; observes P12 and the promoter-capacity common cause.",
        "signal": "P12 is active: an accountable function is vacant and major-change authority is ambiguous.",
    },
    {
        "id": "site_title_surveys_and_existing_conditions",
        "title": "Site, title, surveys and existing conditions",
        "answer": (
            "Title and access rights confirmed. Utility survey is 90% complete; geotechnical investigation covers "
            "70% of planned boreholes. Suspected contaminated fill exists in the northwest works zone. Flood model "
            "and one seasonal ecology survey are pending. No intrusive archaeology result is available."
        ),
        "authority": "University Estates Director (fictional)",
        "provenance": "SITE-DD-07 v2.3; data-room index and survey status register",
        "effective": "2037-02-14",
        "attachments": "A21 title report; A22 utility survey; A23 geotechnical report; A24 contamination desk study",
        "unlocks": "Provides observations and route parameters for P4 against I3, I5, I6 and I8.",
        "signal": "P4 is active; several site questions remain unresolved and share one front-end-definition ancestor.",
    },
    {
        "id": "stakeholder_and_campus_continuity_plan",
        "title": "Stakeholder and campus continuity",
        "answer": (
            "Exam blackout dates, emergency access, noise limits and grievance route are declared. A six-hour power "
            "shutdown is planned during active research. Backup supply for -80 C research freezers has not been "
            "load-tested. Neighbour consultation has recorded no unresolved objection as of the effective date."
        ),
        "authority": "University Chief Operating Officer (fictional)",
        "provenance": "CONT-PLAN-02 v1.5; continuity workshop and stakeholder register",
        "effective": "2037-02-13",
        "attachments": "A25 continuity plan; A26 shutdown method; A27 grievance register",
        "unlocks": "Defines the I9 operating envelope and observes P10/P11; links disruption to I8 schedule coherence.",
        "signal": "P11 is active because a critical continuity dependency has not been demonstrated.",
    },
    {
        "id": "technical_brief_and_performance_requirements",
        "title": "Technical brief and performance requirements",
        "answer": (
            "Approved acceptance set covers capacity, accessibility, fire/life safety, security, ICT, utilities, "
            "indoor environment, energy, maintainability and commissioning. Design is at 60%. Laboratory exhaust "
            "and electrical-resilience interfaces remain unresolved; independent design review is not yet appointed."
        ),
        "authority": "University Technical Director (fictional)",
        "provenance": "TECH-BRIEF-08 v3.2; requirements and interface register",
        "effective": "2037-02-15",
        "attachments": "A28 employer requirements; A29 design compliance matrix; A30 interface register",
        "unlocks": "Defines the acceptance predicates for I6/I7 and observes P7/P8; makes missing functions testable.",
        "signal": "P7 is active; I6 and I7 are threatened until the two interfaces and review route close.",
    },
]


CURRENT_FINDINGS = [
    ("F1", "BOUNDARY CROSSED", "I3 x P5", "Forecast need is EUR 158m; committed funding is EUR 150m.", "Funding gap, emergency financing, scope loss or repayment stress.", "A04-A06, A15-A17"),
    ("F2", "ACTIVE ROUTE", "I2/I3/I5/I8 x P1/P3", "Ecology prerequisite completes after permit baseline; permit evidence gates June drawdown.", "Permit, disbursement and liquidity dates can fail as one chain.", "A07a, A09-A10, A16"),
    ("F3", "ACTIVE COMMON ROUTE", "I3/I5/I6/I8 x P4", "Geotechnical coverage is 70%; contamination, flood, ecology and archaeology reads are incomplete.", "Redesign, remediation, authorization delay, cost and function failures share one front-end cause.", "A21-A24"),
    ("F4", "EXACT GAP", "I4/I8 x P2", "Two substitute evaluators lack conflict declarations.", "Competition/integrity predicate is not yet demonstrated; challenge or delay remains open.", "A12-A14"),
    ("F5", "ACTIVE ROUTE", "I6/I7/I8 x P7/P8", "Laboratory exhaust and electrical-resilience interfaces are unresolved at 60% design.", "Late redesign can cross function, energy and schedule boundaries together.", "A28-A30"),
    ("F6", "ACTIVE ROUTE", "I9/I8 x P11", "Six-hour shutdown is planned; freezer backup has not been load-tested.", "Research loss, access disruption and schedule effects remain possible.", "A25-A27"),
    ("F7", "ACTIVE COMMON ROUTE", "I1/I2/I4/I8 x P12", "E&S lead is vacant; approval authority above EUR 5m is disputed.", "Delayed decisions/reporting can propagate into finance, procurement and change control.", "A18-A20"),
    ("F8", "UNRESOLVED", "I7 x P8", "Exact national energy-transposition checklist is not issued in the case record.", "Energy/indoor-environment compliance cannot yet be completely tested.", "A01-A03, A28-A29"),
]


def risk_label(risk):
    i_code = INVARIANT_CODES[risk["parent_invariant_id"]]
    p_code = PRESSURE_CODES[risk["pressure_id"]]
    return f"{i_code}-{p_code}"


def build_story(pack, catalog):
    story = []

    # Cover
    story += [Spacer(1, 20 * mm), p("PIE / SINGLE-LANE INSTANTIATION", "cover_kicker")]
    story.append(p("Campus Building Risk Analysis", "cover_title"))
    story.append(p("A worked, invariant-derived example for a fictional university campus using EIB financing", "cover_sub"))
    story.append(Spacer(1, 8 * mm))
    story.append(box([
        p("What this document demonstrates", "callout"),
        Spacer(1, 2 * mm),
        p(
            "Operational demands are stated as invariants, inverted into forbidden states, crossed only with admitted pressure routes, and then read against a specifically seated case form. Every finding preserves its invariant, pressure and evidence ancestry.",
            "body",
        ),
    ], bg=PALE_TEAL, border=TEAL, padding=11))
    story.append(Spacer(1, 10 * mm))
    overview_rows = [
        [p("CASE", "table_head"), p("DECLARED DEPTH", "table_head"), p("RESULT", "table_head")],
        [p("Aurora State University Campus, Riga (fictional)", "table_bold"),
         p("Exact risk derivation + partial current-state observation", "table"),
         p("33 possible risk identities; 8 current findings; ranking withheld", "table")],
    ]
    story.append(styled_table(overview_rows, [54 * mm, 57 * mm, 65 * mm]))
    story.append(Spacer(1, 18 * mm))
    story.append(p("READING RULE", "cover_kicker"))
    story.append(p(
        "All project names, people, dates, values and record identifiers are synthetic. They are complete enough to demonstrate seating and derivation, but they are not evidence about a real campus and must not be used as professional, legal, financial or engineering advice.",
        "body",
    ))
    story.append(Spacer(1, 6 * mm))
    story.append(p("Version 0.1 / generated from Risk Analysis cycles 0008-0010", "footer"))
    story.append(PageBreak())

    # Theorem
    story += section_title("1", "The theorem - short form", "Risk is a recoverable possible violation of a declared operational boundary.")
    story.append(box([
        p("RiskAnalyze(D, K) = RuntimeClosure(PIE operators; domain legality) restricted to operational-boundary violation", "formula"),
        Spacer(1, 3 * mm),
        p("Generate -> Sort -> Recover -> Compile", "formula"),
    ], bg=PALE_BLUE, border=BLUE, padding=10))
    story.append(Spacer(1, 6 * mm))
    theorem_rows = [
        ["Law", "Meaning in this example"],
        ["Typed boundary", "Each invariant names a scope, predicate, horizon and consequence. Hold and breach are distinguishable."],
        ["Admitted route", "A risk exists only where a declared pressure can cross that invariant boundary."],
        ["Non-erasing ancestry", "Every output retains the parent invariant, pressure route, evidence record and unresolved debt."],
        ["Honest closure", "Missing probability, control or decision seats remain missing. They are not replaced by prose or a score."],
        ["Conditional universality", "The method is domain-neutral; the campus facts, limits and laws are not."],
    ]
    story.append(styled_table(theorem_rows, [40 * mm, 136 * mm]))
    story.append(Spacer(1, 6 * mm))
    story.append(p("Derivation rule", "h2"))
    story.append(box([
        p("Invariant I: state that must hold", "body"),
        p("Inversion not(I): state that must not occur", "body"),
        p("Compatible pressure P: an admitted route capable of producing not(I)", "body"),
        p("Risk identity R(I,P): possible boundary violation with preserved ancestry", "body"),
        p("Evidence E: may show inactive, active, crossed or unresolved; E does not create the risk identity", "body"),
    ], bg=VERY_LIGHT, border=LIGHT, padding=8))
    story.append(Spacer(1, 5 * mm))
    story.append(p(
        "The theorem does not claim complete enumeration, one correct probability model, one ranking currency or an optimal decision. It guarantees a disciplined derivation and an explicit account of what remains unseated.",
        "body",
    ))
    story.append(PageBreak())

    # Process
    story += section_title("2", "Process: what goes in, what is done, what comes out")
    process = [
        [p("GOES IN", "table_head"), p("PIE-COMPILED WORK", "table_head"), p("COMES OUT", "table_head")],
        [
            [p("9 operational demands", "table_bold"), p("10 authorized input packages", "table"), p("12 admitted pressure routes", "table"), p("Evidence identifiers and current observations", "table")],
            [p("Invert every predicate", "table_bold"), p("Generate compatible I x P descendants", "table"), p("Preserve differences and ancestry", "table"), p("Read evidence without manufacturing facts", "table"), p("Compile findings, residue and next questions", "table")],
            [p("33 possible risk identities", "table_bold"), p("Current state: crossed / active / unresolved / derived only", "table"), p("Exact input gaps", "table"), p("Withheld claims", "table")],
        ],
    ]
    t = Table(process, colWidths=[CONTENT_W / 3] * 3)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, LIGHT),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("BACKGROUND", (0, 1), (0, 1), PALE_BLUE),
        ("BACKGROUND", (1, 1), (1, 1), PALE_TEAL),
        ("BACKGROUND", (2, 1), (2, 1), PALE_GOLD),
    ]))
    story.append(t)
    story.append(Spacer(1, 7 * mm))
    story.append(p("The document workflow", "h2"))
    steps = [
        ("1", "Person completes the ten package form and supplies a manifest of records."),
        ("2", "A compiled Python runner expands the packages into 149 detailed seats."),
        ("3", "Validation checks answer + authority + provenance + effective date/version."),
        ("4", "Exact gaps become targeted questions; unsupported claims remain unseated."),
        ("5", "Risk descendants are emitted only from seated invariants and admitted routes."),
        ("6", "Later scoring or decisions run only after their own seats are supplied."),
    ]
    flow_rows = []
    for n, text in steps:
        flow_rows.append([p(n, "table_bold"), p(text, "body_small")])
    flow = Table(flow_rows, colWidths=[10 * mm, 166 * mm])
    flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), NAVY),
        ("TEXTCOLOR", (0, 0), (0, -1), WHITE),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (1, 0), (1, -1), [WHITE, VERY_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.35, LIGHT),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(flow)
    story.append(Spacer(1, 6 * mm))
    story.append(box([
        p("Automation boundary", "callout"),
        p("The Python script can perform expansion, validation and compilation. PIE remains the derivation and reorganization machinery from which that script was compiled. New obstructions may require returning to PIE rather than silently patching the runner.", "body"),
    ], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    # Case basis
    story += section_title("3", "The specific case basis", "All facts below are declarations in the fictional case form.")
    case_rows = [
        ["Field", "Seated case value"],
        ["Project", "Aurora State University Campus, Riga, Latvia (fictional)"],
        ["Mission", "Design, procure, build, commission and finance a 48,000 m2 teaching, research and student-services campus"],
        ["Occupancy", "4,200 peak occupants; active teaching and research continue beside the works"],
        ["Finance", "EUR 150m committed; EIB EUR 70m, state EUR 55m, EU grant EUR 25m"],
        ["Current forecast", "EUR 158m, including ground and utility allowances"],
        ["Schedule", "Permit February 2038; mobilization April 2038; June 2038 drawdown; completion September 2041"],
        ["As-of date", "15 February 2037 unless a seat states otherwise"],
        ["Declared analysis depth", "Exact derivation and partial current-state observation"],
    ]
    story.append(styled_table(case_rows, [42 * mm, 134 * mm]))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Seat rule", "h2"))
    story.append(box([
        p("SEATED = response + accountable authority + provenance + effective date/version", "formula"),
        Spacer(1, 2 * mm),
        p("An attachment identifier supports traceability. In a real analysis the referenced record must exist and its content must be checked; this synthetic document supplies record summaries only.", "body_small"),
    ], bg=PALE_TEAL, border=TEAL, padding=8))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Analysis-depth ledger", "h2"))
    depth_rows = [
        ["Stage", "State in this example", "Authorized output"],
        ["1 Exact risk derivation", "SEATED", "Risk identities and I-P ancestry"],
        ["2 Current-state observation", "PARTIAL", "Crossed, active and unresolved findings where records speak"],
        ["3 Likelihood calibration", "UNSEATED", "No probabilities or frequencies"],
        ["4 Control effectiveness", "UNSEATED", "Controls may be named but no effectiveness claim"],
        ["5 Consequence and priority", "CONSEQUENCES ONLY", "Operational end states; no cross-risk ranking"],
        ["6 Decision authorization", "UNSEATED", "No acceptance, treatment or funding decision"],
        ["7 Monitoring and update", "PARTIAL", "Known dates/gaps only; no complete monitoring contract"],
    ]
    story.append(styled_table(depth_rows, [43 * mm, 42 * mm, 91 * mm]))
    story.append(PageBreak())

    # Invariants and inversions
    story += section_title("4", "Chosen operational demands and their inversions", "The inversion is the forbidden state. It is not an independently invented risk category.")
    inv_rows = [["ID", "Operational demand - must hold", "Inversion - must not happen"]]
    for inv in pack["operational_invariants"]:
        code = INVARIANT_CODES[inv["invariant_id"]]
        statement = inv["statement"]
        consequence = inv["consequence"]["description"]
        pred = inv["predicate"]
        if pred["operator"] == "==":
            inversion = f"The declared state becomes false: {consequence}."
        elif pred["operator"] == ">=":
            inversion = f"Available finance/liquidity falls below authorized requirements: {consequence}."
        elif pred["operator"] == "contains_all":
            inversion = f"One or more required members are missing: {consequence}."
        elif pred["operator"] == "within":
            inversion = f"The project moves outside the approved envelope: {consequence}."
        else:
            inversion = f"The protected predicate fails: {consequence}."
        inv_rows.append([p(code, "table_bold"), p(statement, "table"), p(inversion, "table")])
    story.append(styled_table(inv_rows, [11 * mm, 83 * mm, 82 * mm]))
    story.append(Spacer(1, 6 * mm))
    story.append(box([
        p("Output rule", "callout"),
        p("The analysis may emit only descendants of I1-I9 through admitted P1-P12 routes. A concern with no recoverable connection to this set is new input debt, not a silently added risk.", "body"),
    ], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    # Pressures
    story += section_title("5", "Admitted pressure routes", "These routes are the only generators used in the output catalog.")
    pressure_rows = [["ID", "Kind", "Pressure route", "Compatible invariant boundaries"]]
    for pressure in pack["pressure_routes"]:
        pressure_rows.append([
            p(PRESSURE_CODES[pressure["pressure_id"]], "table_bold"),
            pressure["kind"].replace("_", " "),
            pressure["description"],
            ", ".join(INVARIANT_CODES[i] for i in pressure["target_invariant_ids"]),
        ])
    story.append(styled_table(pressure_rows, [10 * mm, 28 * mm, 96 * mm, 42 * mm]))
    story.append(Spacer(1, 6 * mm))
    story.append(p("Pressure kinds", "h2"))
    story.append(p(
        "Direct routes act on a boundary directly. Dependency routes travel through a supplier, institution or affected group. Compound routes require interacting states. Common-cause descendants share an upstream owner; that shared ancestry blocks default independence but does not prove a statistical dependence model.",
        "body",
    ))
    story.append(PageBreak())

    # Seats, two per page-ish
    story += section_title("6", "The seated case form", "Ten human-scale packages carry the case facts. Each package preserves authority and provenance.")
    for idx, seat in enumerate(CASE_SEATS, start=1):
        card = []
        card.append(p(f"{idx}. {escape(seat['title'])}", "h2"))
        card_rows = [
            [p("PACKAGE ID", "status"), p(escape(seat["id"]), "tiny")],
            [p("ANSWER", "status"), p(escape(seat["answer"]), "body_small")],
            [p("AUTHORITY", "status"), p(escape(seat["authority"]), "body_small")],
            [p("PROVENANCE", "status"), p(escape(seat["provenance"]), "body_small")],
            [p("EFFECTIVE", "status"), p(escape(seat["effective"]), "body_small")],
            [p("RECORDS", "status"), p(escape(seat["attachments"]), "body_small")],
            [p("UNLOCKS", "status"), p(escape(seat["unlocks"]), "body_small")],
            [p("CASE SIGNAL", "status"), p(escape(seat["signal"]), "body_small")],
        ]
        t = Table(card_rows, colWidths=[25 * mm, 151 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), PALE_BLUE),
            ("ROWBACKGROUNDS", (1, 0), (1, -1), [WHITE, VERY_LIGHT]),
            ("GRID", (0, 0), (-1, -1), 0.35, LIGHT),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        card.append(t)
        story.append(KeepTogether(card))
        story.append(Spacer(1, 4 * mm))
        if idx in {2, 4, 6, 8}:
            story.append(PageBreak())
    story.append(PageBreak())

    # Package to analysis matrix
    story += section_title("7", "How each required input produces part of the analysis")
    map_rows = [["Input package", "Seats in the invariant", "Analysis capability produced"]]
    mappings = [
        ("Location and law", "Predicate target, measurement rule, authority", "Defines lawful/technical boundary for I4-I7; tests permit, procurement, safety and energy states."),
        ("Cofinancing/cashflow", "Numeric target, observation, horizon", "Compares required vs available finance for I3; detects gap and drawdown sensitivity."),
        ("EIB contract", "Scope, gates, consequence, authority", "Defines I1/I2; turns unmet conditions or unapproved change into finance-route risks."),
        ("E&S/EIA determination", "Gate set, timing, observation, authority", "Tests I5/I9 and part of I7; activates permit and stakeholder routes."),
        ("Procurement plan", "Required set, lifecycle, evidence owner", "Tests I4; establishes where challenge/noncompliance can reach I8."),
        ("Scope/cost/schedule", "Protected scope, thresholds, time, current state", "Tests I1/I3/I8; quantifies cost and schedule boundary crossings without assigning probability."),
        ("Governance", "Accountability, decision and reporting routes", "Tests I2/I8; reveals P12 and shared control/observation exposure."),
        ("Site due diligence", "Observation contract and route parameters", "Activates P4 and shows its compatible reach across I3/I5/I6/I8."),
        ("Continuity plan", "Approved operating envelope, threshold, observation", "Tests I9 and links P10/P11 to people, research and schedule consequences."),
        ("Technical brief", "Acceptance set, measurement and consequence", "Tests I6/I7; makes design omissions and commissioning failure recoverable."),
    ]
    for row in mappings:
        map_rows.append(list(row))
    story.append(styled_table(map_rows, [43 * mm, 52 * mm, 81 * mm]))
    story.append(Spacer(1, 6 * mm))
    story.append(box([
        p("Why ten packages become 149 detailed seats", "callout"),
        p("One package can feed several invariants. Each invariant then expands into scope, predicate, measurement, horizon, consequence, observation and authority seats. Each pressure adds activation, path, compatibility and detection seats. Controls, common causes, likelihood, priority, decision and monitoring add later seats. The package is the human input surface; the 149-seat form is the audit surface.", "body"),
    ], bg=PALE_TEAL, border=TEAL, padding=8))
    story.append(PageBreak())

    # Current findings
    story += section_title("8", "Case output - only from the seated inputs", "State vocabulary: crossed, active route, exact gap, unresolved, or derived only.")
    finding_rows = [["Finding", "State", "Ancestry", "Observed basis", "Operational consequence", "Records"]]
    for row in CURRENT_FINDINGS:
        finding_rows.append(list(row))
    story.append(styled_table(finding_rows, [14 * mm, 24 * mm, 28 * mm, 53 * mm, 40 * mm, 15 * mm]))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Interpretation", "h2"))
    story.append(bullet("F1 is a present forecast-level boundary crossing because the supplied values permit a direct >= comparison."))
    story.append(bullet("F2-F7 are active routes: the supplied facts contain conditions capable of crossing named boundaries, even though the final end state has not necessarily occurred."))
    story.append(bullet("F4 and F8 remain exact gaps. The method identifies the missing proof instead of guessing the answer."))
    story.append(bullet("No likelihood or priority order appears because no calibrated likelihood, impact-comparison or decision-authority seats were supplied."))
    story.append(Spacer(1, 6 * mm))
    story.append(box([
        p("Not activated by the supplied facts", "callout"),
        p("The catalog still contains contractor/supplier failure (P6), construction safety/labour failure (P9) and stakeholder-rights harm (P10). This case record contains no observation that activates them. They remain DERIVED ONLY rather than being erased or falsely declared safe.", "body"),
    ], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    # Full risk catalog
    story += section_title("9", "Complete derived risk catalog", f"All {len(catalog['risks'])} identities are direct products of one admitted invariant-pressure pairing.")
    risks_sorted = sorted(catalog["risks"], key=lambda r: (INVARIANT_CODES[r["parent_invariant_id"]], PRESSURE_CODES[r["pressure_id"]]))
    risk_rows = [["Risk", "Invariant boundary", "Pressure route", "Kind", "Forbidden end state"]]
    for risk in risks_sorted:
        risk_rows.append([
            risk_label(risk),
            f"{INVARIANT_CODES[risk['parent_invariant_id']]} {risk['parent_invariant_id'].replace('_', ' ')}",
            f"{PRESSURE_CODES[risk['pressure_id']]} {risk['pressure_id'].replace('_', ' ')}",
            risk["pressure_kind"].replace("_", " "),
            risk["consequence"]["end_state_id"].replace("_", " "),
        ])
    story.append(styled_table(risk_rows, [14 * mm, 49 * mm, 47 * mm, 27 * mm, 39 * mm], repeat_rows=1))
    story.append(Spacer(1, 5 * mm))
    story.append(p(
        "Catalog state is not event state. Every row is a lawful possible risk identity. Section 8 states what the supplied case evidence currently permits us to say about activation or boundary crossing.",
        "body",
    ))
    story.append(PageBreak())

    # Common causes and next inputs
    story += section_title("10", "Common causes, residue and exact next questions")
    story.append(p("Recovered common-cause structure", "h2"))
    cc_rows = [
        ["Recovered owner", "Observed descendants in this case", "Permitted statement"],
        ["Weak front-end definition and due diligence", "P1, P3, P4, P5, P7", "Several findings share upstream definition/due-diligence weakness. Do not multiply independent probabilities."],
        ["Promoter capacity and governance shortfall", "P2, P5, P10, P12", "Governance weakness can jointly expose finance, procurement, cost and stakeholder routes. Joint likelihood remains unseated."],
    ]
    story.append(styled_table(cc_rows, [52 * mm, 47 * mm, 77 * mm]))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Targeted follow-up questions", "h2"))
    followups = [
        "What authorized financing or scope action closes the EUR 8m forecast gap, and on what date?",
        "Can the ecology prerequisite or permit baseline be lawfully resequenced before the June drawdown gate?",
        "What completion dates and acceptance criteria govern geotechnical, contamination, flood, ecology and archaeology work?",
        "When will every evaluator file an authorized conflict declaration, and who verifies completeness?",
        "Who owns closure of laboratory exhaust and electrical-resilience interfaces, and what test proves closure?",
        "What load test proves continuity for -80 C freezers during the six-hour shutdown?",
        "Who has binding authority for changes above EUR 5m, and who acts as E&S owner until recruitment?",
        "Which enacted national energy/indoor-environment requirements form the final I7 acceptance set?",
    ]
    for q in followups:
        story.append(bullet(q, "body_small"))
    story.append(Spacer(1, 6 * mm))
    story.append(p("Explicitly withheld", "h2"))
    withheld = [
        "No probability, frequency or joint-likelihood model.",
        "No numerical risk score or cross-risk priority order.",
        "No claim that a named control is effective.",
        "No acceptance, treatment, procurement, financing or design decision.",
        "No claim that I1-I9 and P1-P12 exhaust the domain.",
    ]
    for item in withheld:
        story.append(bullet(item, "body_small"))
    story.append(PageBreak())

    # Evidence manifest summary
    story += section_title("11", "Attachment manifest - what a real respondent would return")
    manifest_rows = [["Group", "Records in the worked form", "What validation checks"]]
    manifest_rows += [
        ["Demand and authority", "A01-A03, A07-A07b, A09-A11, A18-A20", "Issuer, scope, binding status, version, effective date and accountable owner"],
        ["Boundaries and plans", "A04-A08, A12-A17, A25-A30", "Thresholds, approved baseline, required sets, horizons, change history and internal coherence"],
        ["Current observations", "A05, A10, A14-A17, A20, A22-A24, A26-A30", "Method, date, unit, coverage, freshness, contradictions and whether the record actually supports the claimed state"],
        ["Controls and history", "Named in the packs but not fully seated", "Implementation, availability, independence, effectiveness evidence, incidents and corrective actions"],
    ]
    story.append(styled_table(manifest_rows, [38 * mm, 65 * mm, 73 * mm]))
    story.append(Spacer(1, 7 * mm))
    story.append(box([
        p("Document-reading boundary", "callout"),
        p("A Python intake layer may extract candidate text and metadata from PDF, DOCX or XLSX files. It must not silently convert extracted language into verified evidence. The attachment manifest tells the runner which record is intended to support which seat; validation or a competent human confirms the mapping.", "body"),
    ], bg=PALE_BLUE, border=BLUE, padding=8))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Minimal output pack", "h2"))
    output_rows = [
        ["Artifact", "Contents"],
        ["Validation receipt", "Seated/unseated fields, authority/provenance checks and contradictions"],
        ["Risk catalog", "Invariant-pressure-consequence identities with full ancestry"],
        ["Current findings", "Evidence-linked state without invented probability"],
        ["Follow-up form", "Only the unresolved seats needed for the requested next depth"],
        ["Residue ledger", "Withheld likelihood, controls, ranking, decisions and monitoring obligations"],
    ]
    story.append(styled_table(output_rows, [44 * mm, 132 * mm]))
    story.append(PageBreak())

    # Sources
    story += section_title("12", "Basis and source register")
    story.append(p(
        "The method and form structure come from the local PIE Risk Analysis theorem chain. The domain pack admits the following official sources as boundary and route references. The synthetic case values are not drawn from these sources.",
        "body",
    ))
    source_rows = [["Authority / source", "Declared scope", "URL"]]
    for src in pack["source_register"]:
        source_rows.append([
            f"{src['authority']}: {src['title']}",
            src["scope"],
            src["url"],
        ])
    story.append(styled_table(source_rows, [48 * mm, 72 * mm, 56 * mm]))
    story.append(Spacer(1, 7 * mm))
    story.append(p("Local theorem chain", "h2"))
    local_rows = [
        ["Theorem", "Role"],
        ["On Universal Risk Analysis as Recoverable Runtime Closure v0.1", "Defines RiskAnalyze and honest closure."],
        ["On Domain Instantiation as Operator-Conserving Risk Projection v0.1", "Binds a domain without changing the operator."],
        ["On Missing Seats as Derived Input Obligations of Operational Invariants v0.1", "Derives the form from invariant and pressure structure."],
    ]
    story.append(styled_table(local_rows, [91 * mm, 85 * mm]))
    story.append(Spacer(1, 8 * mm))
    story.append(box([
        p("Final compression", "callout"),
        Spacer(1, 2 * mm),
        p("Operational demands define what must hold.", "formula"),
        p("Their inversions define what must not happen.", "formula"),
        p("Admitted pressures define how failure can occur.", "formula"),
        p("Seated inputs define what can presently be said.", "formula"),
        p("Unseated inputs define the exact next questions.", "formula"),
    ], bg=PALE_TEAL, border=TEAL, padding=10))

    return story


def main():
    pack, catalog = load_inputs()
    assert len(pack["operational_invariants"]) == 9
    assert len(pack["pressure_routes"]) == 12
    assert len(pack["required_domain_inputs"]) == 10
    assert len(catalog["risks"]) == 33
    assert {item["input_id"] for item in pack["required_domain_inputs"]} == {item["id"] for item in CASE_SEATS}

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = CampusDocTemplate(str(OUTPUT_PATH))
    doc.build(build_story(pack, catalog))
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

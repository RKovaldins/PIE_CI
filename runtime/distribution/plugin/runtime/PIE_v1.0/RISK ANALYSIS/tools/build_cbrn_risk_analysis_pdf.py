from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from build_campus_risk_analysis_pdf import (
    CONTENT_W,
    GOLD,
    LIGHT,
    MID,
    NAVY,
    PALE_BLUE,
    PALE_GOLD,
    PALE_TEAL,
    TEAL,
    VERY_LIGHT,
    WHITE,
    CampusDocTemplate,
    ST,
    box,
    bullet,
    p,
    section_title,
    styled_table,
)


ROOT = Path(__file__).resolve().parents[2]
RISK_ROOT = ROOT / "RISK ANALYSIS"
PACK_PATH = RISK_ROOT / "examples" / "cbrn_hazmat_medical_mission" / "domain_instantiation.json"
CATALOG_PATH = RISK_ROOT / "runs" / "cycle_0009" / "clean" / "cbrn_hazmat_medical_mission" / "risk_catalog.json"
OUTPUT_PATH = RISK_ROOT / "output" / "pdf" / "CBRN_HAZMAT_MEDICAL_RISK_ANALYSIS_WORKED_EXAMPLE_v0_1.pdf"


INVARIANT_CODES = {
    "pre_entry_hazard_characterization_complete": "I1",
    "respiratory_and_skin_protection_compatible": "I2",
    "responder_fitness_and_rehabilitation_maintained": "I3",
    "agent_specific_exposure_within_authorized_limit": "I4",
    "contamination_control_zones_preserved": "I5",
    "team_accountability_buddy_and_escape_available": "I6",
    "casualty_care_and_transfer_contamination_safe": "I7",
    "radiological_monitoring_and_dose_record_current": "I8",
}

PRESSURE_CODES = {
    "airborne_chemical_inhalation": "P1",
    "chemical_dermal_or_ocular_contact": "P2",
    "biological_aerosol_droplet_contact_or_inoculation": "P3",
    "external_ionizing_radiation_field": "P4",
    "radioactive_material_internal_contamination": "P5",
    "unknown_or_changing_idlh_atmosphere": "P6",
    "ppe_breach_or_configuration_error": "P7",
    "ppe_amplified_heat_and_exertion": "P8",
    "decontamination_delay_failure_or_incompatibility": "P9",
    "zone_or_transfer_boundary_failure": "P10",
    "physical_scene_hazard": "P11",
    "command_communications_or_buddy_loss": "P12",
    "delayed_or_unrecognized_exposure_effect": "P13",
}


CASE_SEATS = [
    {
        "id": "incident_agent_and_hazard_identity",
        "title": "Incident agent and hazard identity",
        "answer": (
            "Fictional pesticide-blending warehouse after a pressure event. An organophosphate formulation is confirmed; "
            "one volatile solvent component remains unidentified. Damaged roof panels, pooled liquid and restricted visibility "
            "are present. Biological and radiological screens are negative at the declared survey time."
        ),
        "authority": "Hazard Assessment Officer under Incident Command (fictional)",
        "provenance": "HAZ-ID-01 v2.0; incident hazard board and material inventory reconciliation",
        "effective": "2037-06-18 10:20Z",
        "attachments": "E01 incident inventory; E02 remote survey; E03 hazard board photograph record",
        "unlocks": "Defines the agent family, physical co-hazards and applicability of I1, I2, I4, I5 and I8.",
        "signal": "The unidentified solvent keeps the hazard picture incomplete and activates P6/P13.",
    },
    {
        "id": "agent_specific_exposure_limits",
        "title": "Agent-specific exposure limits",
        "answer": (
            "Incident Command declares oxygen below 19.5% or any unbounded toxic reading as an entry-withdrawal condition. "
            "The organophosphate limit and averaging period are entered in LIMIT-02. No authorized limit is available for "
            "the unidentified solvent; SCBA does not eliminate the requirement to bound mission duration and skin compatibility."
        ),
        "authority": "Safety Officer and Medical Director (fictional)",
        "provenance": "LIMIT-02 v1.3; entry criteria and medical protection basis",
        "effective": "2037-06-18 10:30Z",
        "attachments": "E04 limit register; E05 withdrawal card; E06 medical direction note",
        "unlocks": "Supplies the predicate and timing for I4 and part of the compatibility boundary in I2.",
        "signal": "The unidentified solvent has no seated limit, so I4 cannot be bounded for that component.",
    },
    {
        "id": "atmosphere_and_plume_measurements",
        "title": "Atmosphere and plume measurements",
        "answer": (
            "Remote entry-path readings show oxygen 19.3%, LEL 7%, and one PID reading above the instrument's calibrated "
            "range. Wind direction changed 40 degrees in 12 minutes. Cold-zone radiological background is unchanged and "
            "surface contamination screening is negative at the measured points."
        ),
        "authority": "Monitoring Group Supervisor (fictional)",
        "provenance": "AIR-MON-07 revision at 10:32Z; instrument and plume log",
        "effective": "2037-06-18 10:32Z",
        "attachments": "E07 instrument log; E08 calibration register; E09 plume sketch",
        "unlocks": "Reads I1/I4/I8 and supplies activation evidence for P1, P4-P6 and P13.",
        "signal": "Oxygen is below the declared boundary and one toxic reading is unbounded; P6 is active.",
    },
    {
        "id": "mission_entry_profile",
        "title": "Mission entry profile",
        "answer": (
            "Two-person reconnaissance and casualty location task. Planned hot-zone work is 18 minutes with a 10-minute "
            "egress air reserve. Primary route is marked; the secondary exit is obstructed by roof debris. Entry team, backup "
            "team, radio channel and withdrawal signal are assigned."
        ),
        "authority": "Operations Section Chief (fictional)",
        "provenance": "ENTRY-PLAN-04 v3.1; entry briefing and accountability board",
        "effective": "2037-06-18 10:35Z",
        "attachments": "E10 task card; E11 route sketch; E12 accountability board extract",
        "unlocks": "Defines task, horizon, work rate, buddy, communication and escape predicates for I1, I3, I4 and I6.",
        "signal": "The planned work interval exceeds the declared heat limit and the secondary escape route is not viable.",
    },
    {
        "id": "ppe_ensemble_compatibility",
        "title": "PPE ensemble compatibility",
        "answer": (
            "Positive-pressure SCBA and a vapor-protective suit are assigned. Respirator approval, cylinder duration and fit "
            "records are current. Suit and outer-glove compatibility is confirmed for the known formulation, but not for the "
            "unidentified solvent. Emergency egress air reserve is included in the entry profile."
        ),
        "authority": "PPE Unit Leader (fictional)",
        "provenance": "PPE-COMP-03 v2.4; ensemble approval and compatibility matrix",
        "effective": "2037-06-18 10:28Z",
        "attachments": "E13 respirator record; E14 ensemble matrix; E15 fit and inspection log",
        "unlocks": "Defines the complete barrier predicate in I2 and route parameters for P1, P2 and P7.",
        "signal": "Dermal compatibility remains unknown for one component; I2 is not fully seated as holding.",
    },
    {
        "id": "responder_medical_clearance_and_rehab_limits",
        "title": "Medical clearance and rehabilitation limits",
        "answer": (
            "Both assigned responders hold current role clearance. At the measured heat/work condition, Medical declares a "
            "15-minute maximum hot-zone work interval before mandatory withdrawal and rehabilitation. Planned work is 18 "
            "minutes. Hydration, symptom and return-to-duty criteria are recorded in MED-REHAB-05."
        ),
        "authority": "Incident Medical Director (fictional)",
        "provenance": "MED-REHAB-05 v1.2; responder clearance and work-rest order",
        "effective": "2037-06-18 10:31Z",
        "attachments": "E16 clearance roster; E17 work-rest order; E18 rehab criteria",
        "unlocks": "Defines and observes I3; parameterizes the compound heat route P8 and delayed-effect route P13.",
        "signal": "I3 is crossed in the plan: 18 minutes exceeds the declared 15-minute interval.",
    },
    {
        "id": "decontamination_protocol_and_compatibility",
        "title": "Decontamination protocol and compatibility",
        "answer": (
            "Gross water decontamination is authorized for the known formulation. Compatibility for the unidentified solvent "
            "is not established. A warm-zone corridor is marked, but runoff containment is not complete and the emergency "
            "casualty bypass route has not been rehearsed."
        ),
        "authority": "Decontamination Group Supervisor (fictional)",
        "provenance": "DECON-06 v1.6; decontamination and runoff plan",
        "effective": "2037-06-18 10:26Z",
        "attachments": "E19 decon plan; E20 compatibility table; E21 corridor diagram",
        "unlocks": "Defines I5/I7 and supplies activation evidence for P9/P10.",
        "signal": "P9 is active and I5/I7 remain unresolved because compatibility and containment are incomplete.",
    },
    {
        "id": "medical_treatment_and_countermeasure_plan",
        "title": "Medical treatment and countermeasure plan",
        "answer": (
            "Triage, symptomatic treatment authority and agent-directed antidote consultation are assigned to Medical. "
            "Transport has one contaminated-casualty package; the receiving emergency department has been warned. Exposure "
            "recording and 24-hour follow-up are ordered because the solvent component and latency remain unresolved."
        ),
        "authority": "Incident Medical Director (fictional)",
        "provenance": "MED-TX-09 v2.0; casualty care, transfer and follow-up plan",
        "effective": "2037-06-18 10:34Z",
        "attachments": "E22 treatment plan; E23 hospital notification; E24 exposure record form",
        "unlocks": "Defines the care-chain predicate in I7 and the recognition/follow-up route P13.",
        "signal": "Care authority is seated, but safe transfer still depends on the unresolved decon route.",
    },
    {
        "id": "local_command_and_legal_authority",
        "title": "Command and legal authority",
        "answer": (
            "The fictional municipal Incident Commander owns entry authorization; Safety can stop work; Medical owns clearance, "
            "treatment and rehabilitation. Command has not authorized entry while the toxic reading, glove compatibility, "
            "secondary escape and decon compatibility gaps remain open."
        ),
        "authority": "Incident Commander (fictional)",
        "provenance": "ICS-AUTH-01 operational period 1; delegation and entry-gate record",
        "effective": "2037-06-18 10:36Z",
        "attachments": "E25 command chart; E26 delegation log; E27 entry-gate decision",
        "unlocks": "Seats authority for I1/I6 and fixes who may accept, stop or revise the planned mission.",
        "signal": "The correct current command output is NO ENTRY; risk findings describe why, not an entry recommendation.",
    },
]


INVARIANT_STATES = {
    "I1": "BREACHED",
    "I2": "UNKNOWN",
    "I3": "BREACHED",
    "I4": "BREACHED",
    "I5": "UNKNOWN",
    "I6": "BREACHED",
    "I7": "UNKNOWN",
    "I8": "HOLDS",
}

PRESSURE_STATES = {
    "P1": "ACTIVE", "P2": "ACTIVE", "P3": "INACTIVE", "P4": "INACTIVE", "P5": "INACTIVE",
    "P6": "ACTIVE", "P7": "ACTIVE", "P8": "ACTIVE", "P9": "ACTIVE", "P10": "UNKNOWN",
    "P11": "ACTIVE", "P12": "ACTIVE", "P13": "ACTIVE",
}

CURRENT_FINDINGS = [
    ("F1", "BOUNDARY CROSSED", "I1 x P6/P11", "Unidentified solvent, oxygen 19.3%, over-range PID and damaged roof remain in the entry picture.", "Entry lacks a defensible protection and withdrawal basis.", "E01-E12"),
    ("F2", "BOUNDARY UNRESOLVED", "I2 x P1/P2/P7", "Respiratory records are current, but suit/glove compatibility is unknown for one solvent.", "Inhalation and dermal protection cannot be declared complete.", "E13-E15"),
    ("F3", "BOUNDARY CROSSED", "I3 x P8", "Planned hot-zone work is 18 minutes; Medical's declared limit is 15 minutes.", "Heat/exertion can impair safe execution and withdrawal.", "E10, E16-E18"),
    ("F4", "BOUNDARY CROSSED", "I4 x P1/P6", "Oxygen is below the declared boundary and toxic concentration is unbounded.", "Exposure cannot be kept within the authorized basis.", "E04-E09"),
    ("F5", "ACTIVE ROUTE", "I5/I7 x P9/P10", "Decon compatibility and runoff containment are incomplete; casualty bypass is unrehearsed.", "Secondary contamination or treatment delay remains possible.", "E19-E24"),
    ("F6", "BOUNDARY CROSSED", "I6 x P11/P12", "Secondary exit is obstructed despite assigned buddy, backup and radio.", "A distressed responder may not have a viable alternative withdrawal route.", "E10-E12"),
    ("F7", "ACTIVE COMMON ROUTE", "I1/I2/I5/I7 x P6/P7/P10/P13", "One unresolved hazard identity reaches monitoring, PPE, decon and follow-up descendants.", "Shared hazard-picture loss prevents independent treatment of these findings.", "E01-E09, E13-E24"),
    ("F8", "CONDITIONAL HOLDS", "I8 x P4/P5", "Declared radiological screen is negative at measured points and command does not identify a radiological source.", "Radiological risks remain derived but have no active evidence in this instance.", "E02, E07-E09"),
]


def load_inputs():
    return json.loads(PACK_PATH.read_text(encoding="utf-8")), json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def risk_label(risk):
    return f"{INVARIANT_CODES[risk['parent_invariant_id']]}-{PRESSURE_CODES[risk['pressure_id']]}"


def build_story(pack, catalog):
    story = []
    story += [Spacer(1, 18 * mm), p("PIE / SINGLE-LANE INSTANTIATION", "cover_kicker")]
    story.append(p("CBRN / HazMat Medical Risk Analysis", "cover_title"))
    story.append(p("A worked, invariant-derived mission example using declared authoritative inputs and references", "cover_sub"))
    story.append(Spacer(1, 7 * mm))
    story.append(box([
        p("What this document demonstrates", "callout"),
        Spacer(1, 2 * mm),
        p("Medical, exposure and mission-execution risks are derived from eight operational demands, their inversions and thirteen admitted pressure routes. Case declarations and cited records determine current state; the method does not invent or independently verify facts.", "body"),
    ], bg=PALE_TEAL, border=TEAL, padding=11))
    story.append(Spacer(1, 9 * mm))
    overview = [
        ["CASE", "DECLARED DEPTH", "RESULT"],
        ["Pesticide warehouse reconnaissance (fictional)", "Exact derivation + current-state declaration", "32 possible identities; 8 grouped findings; entry not authorized"],
    ]
    story.append(styled_table(overview, [58*mm, 58*mm, 60*mm]))
    story.append(Spacer(1, 17 * mm))
    story.append(p("READING RULE", "cover_kicker"))
    story.append(p("All names, dates, values, authorities and record identifiers are synthetic. This is a method demonstration, not operational CBRN, HazMat or medical direction. In a real instance the competent respondent owns every declaration and cited authority.", "body"))
    story.append(PageBreak())

    story += section_title("1", "The theorem - short form", "Risk is a recoverable possible violation of a declared operational boundary.")
    story.append(box([
        p("RiskAnalyze(D, K) = RuntimeClosure(PIE operators; domain legality) restricted to operational-boundary violation", "formula"),
        Spacer(1, 3*mm), p("Generate -> Sort -> Recover -> Compile", "formula"),
    ], bg=PALE_BLUE, border=colors.HexColor("#236A8D"), padding=10))
    story.append(Spacer(1, 6*mm))
    laws = [
        ["Law", "Mission meaning"],
        ["Typed boundary", "Each demand names protected people/task, predicate, time boundary and medical or mission consequence."],
        ["Admitted route", "A risk exists only where a declared exposure or execution pressure can cross that boundary."],
        ["Declared authority", "The respondent's written answer and reference are authoritative inputs to the instance."],
        ["Non-erasing ancestry", "Every output retains invariant, pressure, case answer and cited-record ancestry."],
        ["Honest closure", "Missing likelihood, control effectiveness and decision seats remain explicit residue."],
    ]
    story.append(styled_table(laws, [40*mm, 136*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(box([
        p("Invariant I: what must remain true", "body"),
        p("Inversion not(I): the forbidden medical or mission state", "body"),
        p("Compatible pressure P: an admitted exposure or execution route", "body"),
        p("Risk R(I,P): the recoverable possible violation", "body"),
        p("Declaration E: the respondent states HOLDS/BREACHED/UNKNOWN and ACTIVE/INACTIVE/UNKNOWN with references", "body"),
    ], bg=VERY_LIGHT, border=LIGHT, padding=8))
    story.append(PageBreak())

    story += section_title("2", "Process: what goes in, what is done, what comes out")
    process = [
        ["GOES IN", "COMPILED WORK", "COMES OUT"],
        ["8 operational demands\n9 domain input packages\n13 pressure declarations\nReferences and exact locations", "Invert predicates\nGenerate compatible I x P risks\nCarry declared authority\nCombine invariant/pressure state\nCompile residue", "32 risk identities\nCurrent mission findings\nExact missing seats\nNo invented probability or recommendation"],
    ]
    story.append(styled_table(process, [CONTENT_W/3]*3))
    story.append(Spacer(1, 7*mm))
    story.append(p("Deterministic state compilation", "h2"))
    state_rows = [
        ["Invariant declaration", "Pressure declaration", "Compiled result"],
        ["BREACHED", "ACTIVE", "Observed boundary violation"],
        ["HOLDS", "ACTIVE", "Active pressure; boundary presently declared to hold"],
        ["UNKNOWN", "ACTIVE", "Active pressure; boundary unresolved"],
        ["Any", "UNKNOWN", "Pressure route unresolved"],
        ["HOLDS", "INACTIVE", "Derived risk only; no active evidence declared"],
    ]
    story.append(styled_table(state_rows, [55*mm, 55*mm, 66*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(box([
        p("Processor boundary", "callout"),
        p("The script parses the Word form and validates required fields and allowed state values. It does not inspect instruments, plans, standards or medical records. The respondent owns the truth and interpretation of those references.", "body"),
    ], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    story += section_title("3", "Specific mission basis", "All facts are declarations in the fictional worked form.")
    mission = [
        ["Field", "Declared mission value"],
        ["Incident", "Pesticide-blending warehouse after pressure event; organophosphate known, volatile solvent unidentified"],
        ["Task", "Two-person hot-zone reconnaissance and casualty location"],
        ["Atmosphere", "Oxygen 19.3%; LEL 7%; one PID reading above calibrated range; changing wind"],
        ["PPE", "Positive-pressure SCBA and vapor-protective suit; unknown solvent glove compatibility unresolved"],
        ["Time", "18-minute planned work; Medical authorizes 15 minutes at declared heat/work condition"],
        ["Escape", "Primary route marked; secondary exit obstructed"],
        ["Decon", "Known-formulation gross decon authorized; unknown solvent compatibility and runoff incomplete"],
        ["Command state", "NO ENTRY pending closure or authorized revision of the gaps"],
        ["As-of", "18 June 2037, 10:36Z (fictional)"],
    ]
    story.append(styled_table(mission, [42*mm, 134*mm]))
    story.append(Spacer(1, 7*mm))
    story.append(p("Declared invariant and pressure states", "h2"))
    state_summary = [
        ["Invariant states", "Pressure states"],
        [", ".join(f"{k} {v}" for k,v in INVARIANT_STATES.items()), ", ".join(f"{k} {v}" for k,v in PRESSURE_STATES.items())],
    ]
    story.append(styled_table(state_summary, [88*mm, 88*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(box([p("Seat rule", "callout"), p("SEATED = exact answer + accountable authority + reference title/ID + exact location + issuer + effective date/version", "formula")], bg=PALE_TEAL, border=TEAL, padding=8))
    story.append(PageBreak())

    story += section_title("4", "Operational demands and their inversions", "The forbidden state is mechanically derived from the protected demand.")
    inv_rows = [["ID", "Must hold", "Must not happen", "Case state"]]
    for inv in pack["operational_invariants"]:
        code = INVARIANT_CODES[inv["invariant_id"]]
        inv_rows.append([code, inv["statement"], inv["consequence"]["description"], INVARIANT_STATES[code]])
    story.append(styled_table(inv_rows, [10*mm, 78*mm, 68*mm, 20*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(box([p("Output boundary", "callout"), p("Only descendants of I1-I8 through P1-P13 are emitted. A concern outside this ancestry becomes new input or route debt; it is not silently added.", "body")], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    story += section_title("5", "Admitted exposure and mission-execution routes")
    pressure_rows = [["ID", "Kind", "Pressure", "Targets", "Case state"]]
    for pressure in pack["pressure_routes"]:
        code = PRESSURE_CODES[pressure["pressure_id"]]
        pressure_rows.append([code, pressure["kind"].replace("_", " "), pressure["description"], ", ".join(INVARIANT_CODES[x] for x in pressure["target_invariant_ids"]), PRESSURE_STATES[code]])
    story.append(styled_table(pressure_rows, [9*mm, 25*mm, 91*mm, 27*mm, 24*mm]))
    story.append(Spacer(1, 5*mm))
    story.append(p("Shared ancestry does not supply a joint probability model. It only forbids treating related descendants as independent without an admitted model.", "body"))
    story.append(PageBreak())

    story += section_title("6", "The seated mission form", "Nine packages carry the facts and cited-record ancestry.")
    for idx, seat in enumerate(CASE_SEATS, start=1):
        card = [p(f"{idx}. {escape(seat['title'])}", "h2")]
        rows = [
            [p("PACKAGE ID", "status"), p(escape(seat["id"]), "tiny")],
            [p("ANSWER", "status"), p(escape(seat["answer"]), "body_small")],
            [p("AUTHORITY", "status"), p(escape(seat["authority"]), "body_small")],
            [p("PROVENANCE", "status"), p(escape(seat["provenance"]), "body_small")],
            [p("EFFECTIVE", "status"), p(escape(seat["effective"]), "body_small")],
            [p("RECORDS", "status"), p(escape(seat["attachments"]), "body_small")],
            [p("UNLOCKS", "status"), p(escape(seat["unlocks"]), "body_small")],
            [p("CASE SIGNAL", "status"), p(escape(seat["signal"]), "body_small")],
        ]
        t = Table(rows, colWidths=[25*mm, 151*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (0,-1), PALE_BLUE), ("ROWBACKGROUNDS", (1,0), (1,-1), [WHITE, VERY_LIGHT]),
            ("GRID", (0,0), (-1,-1), 0.35, LIGHT), ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
            ("TOPPADDING", (0,0), (-1,-1), 3.5), ("BOTTOMPADDING", (0,0), (-1,-1), 3.5),
        ]))
        card.append(t)
        story.append(KeepTogether(card))
        story.append(Spacer(1, 4*mm))
        if idx in {2,4,6,8}:
            story.append(PageBreak())
    story.append(PageBreak())

    story += section_title("7", "How each input produces part of the analysis")
    mappings = [
        ["Input", "Seats", "Analysis produced"],
        ["Hazard identity", "Scope, applicability, agent and physical-hazard family", "Selects I1/I2/I4/I5/I8 boundaries and activates agent-compatible routes."],
        ["Exposure limits", "Predicate target, averaging time, withdrawal authority", "Makes I2/I4 hold or breach testable."],
        ["Atmosphere/plume", "Current observation, units, location and time", "Reads I1/I4/I8 and activation of P1/P4-P6/P13."],
        ["Entry profile", "Task, duration, team, escape and communications", "Tests I1/I3/I4/I6 and parameterizes heat, physical and command routes."],
        ["PPE compatibility", "Barrier set, approval and duration", "Tests I2 and parameterizes P1/P2/P7."],
        ["Medical/rehab", "Clearance, work-rest, symptoms and withdrawal", "Tests I3 and activates P8/P13."],
        ["Decontamination", "Zone crossing and compatibility envelope", "Tests I5/I7 and activates P9/P10."],
        ["Treatment/transfer", "Care authority, receiving route and follow-up", "Tests I7 and carries delayed-effect ancestry."],
        ["Command/legal", "Entry, stop-work and medical decision authority", "Seats I1/I6 authority and determines the authorized current mission state."],
    ]
    story.append(styled_table(mappings, [43*mm, 52*mm, 81*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(box([p("Why the Word form also asks invariant and pressure states", "callout"), p("A deterministic script cannot safely infer HOLDS/BREACHED or ACTIVE/INACTIVE from unrestricted prose. The competent respondent declares those typed states and cites the basis. PIE then carries, combines and audits the declared ancestry without pretending to understand the source documents.", "body")], bg=PALE_TEAL, border=TEAL, padding=8))
    story.append(PageBreak())

    story += section_title("8", "Mission output - only from the seated declarations")
    finding_rows = [["Finding", "State", "Ancestry", "Declared basis", "Medical / mission consequence", "Records"]]
    finding_rows.extend(CURRENT_FINDINGS)
    story.append(styled_table(finding_rows, [14*mm, 27*mm, 30*mm, 52*mm, 38*mm, 15*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(p("Interpretation", "h2"))
    story.append(bullet("F1, F3, F4 and F6 are declared boundary violations in the planned mission state."))
    story.append(bullet("F2 and F5 are unresolved because the supplied authority explicitly says the necessary compatibility or route is not established."))
    story.append(bullet("F7 preserves common ancestry instead of multiplying risks as if independent."))
    story.append(bullet("F8 keeps radiological risk identities but reports no active evidence in the declared instance."))
    story.append(Spacer(1, 5*mm))
    story.append(box([p("Authorized current output", "callout"), p("The cited Incident Command declaration is NO ENTRY pending closure or revision. The analysis preserves that declared command state; it does not independently issue operational or medical direction.", "body")], bg=PALE_GOLD, border=GOLD, padding=8))
    story.append(PageBreak())

    story += section_title("9", "Complete derived risk catalog", f"All {len(catalog['risks'])} identities are one admitted invariant-pressure pairing.")
    risk_rows = [["Risk", "Invariant", "Pressure", "Kind", "Forbidden end state"]]
    for risk in sorted(catalog["risks"], key=lambda r: (INVARIANT_CODES[r["parent_invariant_id"]], PRESSURE_CODES[r["pressure_id"]])):
        risk_rows.append([
            risk_label(risk), f"{INVARIANT_CODES[risk['parent_invariant_id']]} {risk['parent_invariant_id'].replace('_',' ')}",
            f"{PRESSURE_CODES[risk['pressure_id']]} {risk['pressure_id'].replace('_',' ')}", risk["pressure_kind"].replace("_"," "), risk["consequence"]["end_state_id"].replace("_"," "),
        ])
    story.append(styled_table(risk_rows, [14*mm, 49*mm, 47*mm, 27*mm, 39*mm], repeat_rows=1))
    story.append(Spacer(1, 5*mm))
    story.append(p("Catalog state is not event state. Every row is a lawful possible identity; Section 8 states what the respondent's current declarations permit the processor to compile.", "body"))
    story.append(PageBreak())

    story += section_title("10", "Common causes, residue and exact next questions")
    cc = [
        ["Recovered owner", "Descendants", "Permitted statement"],
        ["Loss of hazard picture", "P6, P7, P10, P13", "One missing/changed hazard picture jointly reaches atmosphere, PPE, zone transfer and follow-up. Independence is withheld."],
        ["Mission command and communications failure", "P6, P10, P12", "Command/communications loss can jointly degrade hazard recognition, boundaries and rescue. Joint likelihood remains unseated."],
    ]
    story.append(styled_table(cc, [50*mm, 40*mm, 86*mm]))
    story.append(Spacer(1, 6*mm))
    story.append(p("Targeted next questions", "h2"))
    for text in [
        "What authorized method identifies or bounds the solvent and over-range reading?",
        "What ensemble compatibility record covers the unresolved solvent and mission duration?",
        "Will the task be reduced to the 15-minute medical boundary or will Medical issue a revised basis?",
        "What route makes the secondary escape viable before entry?",
        "What agent-compatible decontamination and runoff arrangement closes P9/P10?",
        "What observation terminates the delayed/unrecognized exposure route and defines follow-up?",
    ]:
        story.append(bullet(text, "body_small"))
    story.append(Spacer(1, 5*mm))
    story.append(p("Explicitly withheld", "h2"))
    for text in [
        "No probability, frequency or joint model.", "No numerical risk score or cross-risk ranking.",
        "No independent claim that a named control is effective.", "No medical treatment, PPE or entry recommendation from the processor.",
        "No claim that the eight invariants and thirteen routes exhaust CBRN/HazMat risk.",
    ]:
        story.append(bullet(text, "body_small"))
    story.append(PageBreak())

    story += section_title("11", "Reference manifest and processor contract")
    manifest = [
        ["Reference group", "Worked-example records", "What the script does"],
        ["Hazard and limits", "E01-E09", "Carries answer, authority, title/ID, exact location, issuer and date/version."],
        ["Mission and PPE", "E10-E15", "Maps cited declarations to I1-I6 and compatible pressure descendants."],
        ["Medical and decon", "E16-E24", "Carries medical, work-rest, contamination and transfer ancestry."],
        ["Command", "E25-E27", "Carries authorization and responsibility into the compiled receipt."],
    ]
    story.append(styled_table(manifest, [42*mm, 48*mm, 86*mm]))
    story.append(Spacer(1, 7*mm))
    story.append(box([p("No document import", "callout"), p("The respondent writes the exact answer into the Word form and names the record location used. The processor treats that declaration as authoritative for the instance. It does not open the record, compare quotations or determine whether the respondent was correct.", "body")], bg=PALE_BLUE, border=colors.HexColor("#236A8D"), padding=8))
    story.append(Spacer(1, 7*mm))
    outputs = [
        ["Processor output", "Contents"],
        ["validation_receipt.json", "Missing fields, invalid types and closure state"],
        ["risk_analysis.json", "Machine-readable risks with full declaration/reference ancestry"],
        ["risk_analysis.md", "Human-readable result and carried residue"],
        ["risk_analysis.pdf", "Portable summary of the same compiled result"],
    ]
    story.append(styled_table(outputs, [48*mm, 128*mm]))
    story.append(PageBreak())

    story += section_title("12", "Basis and source register")
    story.append(p("The domain pack admits the following official sources as general boundary and route references. Synthetic mission declarations E01-E27 are separate and do not represent real records.", "body"))
    sources = [["Authority / source", "Declared scope", "URL"]]
    for src in pack["source_register"]:
        sources.append([f"{src['authority']}: {src['title']}", src["scope"], src["url"]])
    story.append(styled_table(sources, [48*mm, 72*mm, 56*mm]))
    story.append(Spacer(1, 7*mm))
    story.append(p("Local theorem chain", "h2"))
    local = [
        ["Theorem", "Role"],
        ["Universal Risk Analysis as Recoverable Runtime Closure", "Defines lawful risk derivation and honest closure."],
        ["Domain Instantiation as Operator-Conserving Risk Projection", "Binds CBRN/HazMat facts without changing the operator."],
        ["Missing Seats as Derived Input Obligations", "Derives the input form from invariant and pressure structure."],
    ]
    story.append(styled_table(local, [91*mm, 85*mm]))
    story.append(Spacer(1, 8*mm))
    story.append(box([
        p("Final compression", "callout"), Spacer(1, 2*mm),
        p("Demands define what must hold.", "formula"), p("Inversions define what must not happen.", "formula"),
        p("Exposure and execution routes define how it can fail.", "formula"), p("Competent declarations define current state.", "formula"),
        p("PIE carries ancestry, residue and exact next questions.", "formula"),
    ], bg=PALE_TEAL, border=TEAL, padding=10))
    return story


def main():
    pack, catalog = load_inputs()
    assert len(pack["operational_invariants"]) == 8
    assert len(pack["pressure_routes"]) == 13
    assert len(pack["required_domain_inputs"]) == 9
    assert len(catalog["risks"]) == 32
    assert {x["input_id"] for x in pack["required_domain_inputs"]} == {x["id"] for x in CASE_SEATS}
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = CampusDocTemplate(
        str(OUTPUT_PATH),
        running_label="PIE RISK ANALYSIS / CBRN-HAZMAT WORKED EXAMPLE",
    )
    doc.title = "CBRN / HazMat Medical Risk Analysis - Worked PIE Instantiation"
    doc.build(build_story(pack, catalog))
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

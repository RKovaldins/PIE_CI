from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path

from docx import Document
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[2]
PROCESSOR_PATH = ROOT / "RISK ANALYSIS" / "output" / "tool" / "RISK_INTAKE_PROCESSOR_v0_1.py"
FORMS_DIR = ROOT / "RISK ANALYSIS" / "output" / "forms"


def load_processor():
    spec = importlib.util.spec_from_file_location("risk_intake_processor", PROCESSOR_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def table_rows(table):
    return {row.cells[0].text.strip().upper(): row.cells[1] for row in table.rows if len(row.cells) >= 2}


def fill_form(source: Path, destination: Path, domain_id: str):
    doc = Document(source)
    for table in doc.tables:
        rows = table_rows(table)
        if "FORM_SCHEMA" in rows:
            rows["INSTANCE_ID"].text = f"smoke_{domain_id}"
            rows["ANALYSIS_DATE"].text = "2037-01-01"
            rows["RESPONDENT"].text = "Smoke Test Authority"
        if "CARD_TYPE" in rows and "CARD_ID" in rows:
            card_type = rows["CARD_TYPE"].text.strip().upper()
            card_id = rows["CARD_ID"].text.strip()
            if "DECLARED_STATE" in rows:
                rows["DECLARED_STATE"].text = "HOLDS" if card_type == "INVARIANT" else "INACTIVE"
            rows["ANSWER"].text = f"Authoritative smoke-test declaration for {card_id}"
            rows["ACCOUNTABLE_AUTHORITY"].text = "Smoke Test Authority"
            rows["REFERENCE_TITLE_ID"].text = f"REF-{card_id}"
            rows["REFERENCE_LOCATION"].text = "clause 1"
            rows["REFERENCE_ISSUER"].text = "Smoke Test Issuer"
            rows["EFFECTIVE_DATE_VERSION"].text = "2037-01-01 v1"
            rows["NOTES"].text = "Processor integration test"
        if "RESPONDENT_NAME" in rows:
            rows["RESPONDENT_NAME"].text = "Smoke Test Authority"
            rows["ROLE_AUTHORITY"].text = "Test owner"
            rows["SUBMISSION_DATE"].text = "2037-01-01"
            rows["DECLARATION"].text = "I ACCEPT RESPONSIBILITY FOR THE DECLARED INPUTS AND REFERENCES"
    destination.parent.mkdir(parents=True, exist_ok=True)
    doc.save(destination)


def main():
    processor = load_processor()
    expected_risks = {
        "eib_financed_university_campus": 33,
        "cbrn_hazmat_medical_mission": 32,
    }
    summaries = []
    with tempfile.TemporaryDirectory(prefix="pie_risk_processor_smoke_") as tmp:
        tmp_path = Path(tmp)
        for domain_id, cfg in processor.DOMAINS.items():
            source = FORMS_DIR / cfg["template"]
            blank_meta, blank_cards = processor.parse_form(source)
            _, pack, _ = processor.load_domain(domain_id)
            blank_issues = processor.validate_form(blank_meta, blank_cards, pack)
            assert blank_issues, "Blank template must remain visibly unseated"

            filled = tmp_path / f"{domain_id}.docx"
            fill_form(source, filled, domain_id)
            out_dir = tmp_path / f"{domain_id}_results"
            analysis, issues = processor.process_form(filled, out_dir)
            assert not issues, issues
            assert analysis["closure"] == "ACCEPTED_WITH_RESIDUE"
            assert analysis["risk_count"] == expected_risks[domain_id]
            assert set(analysis["risk_state_counts"]) == {"DERIVED_ONLY_NO_ACTIVE_EVIDENCE"}
            for risk in analysis["risks"]:
                assert risk["declared_justification"]["invariant"]["reference_title_id"].startswith("REF-")
                assert risk["declared_justification"]["pressure"]["authority_state"] == "DECLARED_AUTHORITATIVE_INPUT"
            assert PdfReader(out_dir / "risk_analysis.pdf").pages
            for filename in ("validation_receipt.json", "risk_analysis.json", "risk_analysis.md", "risk_analysis.pdf"):
                assert (out_dir / filename).exists()
            summaries.append({
                "domain_id": domain_id,
                "risk_count": analysis["risk_count"],
                "closure": analysis["closure"],
                "output_pdf_pages": len(PdfReader(out_dir / "risk_analysis.pdf").pages),
            })
    print(json.dumps({"status": "PASS", "domains": summaries}, indent=2))


if __name__ == "__main__":
    main()

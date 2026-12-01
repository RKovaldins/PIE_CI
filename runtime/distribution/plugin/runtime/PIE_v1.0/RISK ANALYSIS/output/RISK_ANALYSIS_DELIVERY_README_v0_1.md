# PIE Risk Analysis Delivery Pack v0.1

## Included domains

- Campus building using EIB financing.
- CBRN / HazMat medical mission.

Each domain has a worked-example PDF and a blank Word intake form. Both Word forms are processed by the same Python script.

## Input contract

The respondent's written answers and cited references are authoritative inputs to the selected instance.

The processor:

- checks required cards and fields;
- checks allowed declared state values;
- preserves invariant, pressure, answer and reference ancestry;
- compiles current risk states and explicit residue.

The processor does not open, read, verify or reinterpret the cited documents. Accuracy and relevance remain the respondent's responsibility.

## Complete a form

Fill every yellow field. Do not change `FORM_SCHEMA`, `DOMAIN_ID`, `CARD_TYPE`, `CARD_ID` or the labels in the left column.

For every domain answer, invariant declaration and pressure declaration provide:

- the exact answer or basis;
- accountable authority;
- reference title or record ID;
- exact page, clause, table, drawing, cell or record location;
- reference issuer;
- effective date and version.

Invariant state must be `HOLDS`, `BREACHED` or `UNKNOWN`.

Pressure state must be `ACTIVE`, `INACTIVE` or `UNKNOWN`.

## Process a completed form

From the repository root:

```powershell
& '<PYTHON>' -B 'RISK ANALYSIS\output\tool\RISK_INTAKE_PROCESSOR_v0_1.py' process '<FILLED_FORM.docx>' --output-dir '<RESULT_FOLDER>'
```

Use the bundled or local Python runtime containing `python-docx`, `reportlab` and `pypdf`.

## Outputs

- `validation_receipt.json` - structural/type gaps and closure.
- `risk_analysis.json` - complete machine-readable risks and reference ancestry.
- `risk_analysis.md` - readable analysis and residue.
- `risk_analysis.pdf` - portable result summary.

`ACCEPTED_WITH_RESIDUE` is expected when the complete form is supplied because likelihood, control effectiveness, priority, decision authorization and monitoring remain separate later analysis depths.

## Regenerate blank templates

```powershell
& '<PYTHON>' -B 'RISK ANALYSIS\output\tool\RISK_INTAKE_PROCESSOR_v0_1.py' templates --output-dir 'RISK ANALYSIS\output\forms'
```

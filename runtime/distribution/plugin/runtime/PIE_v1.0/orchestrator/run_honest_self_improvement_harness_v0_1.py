from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "honest_self_improvement_harness_v0_1"
DOC_PATH = PIE_ROOT / "docs" / "architecture" / "HONEST_SELF_IMPROVEMENT_HARNESS_v0_1.md"
TRANSLATOR_PATH = PIE_ROOT / "orchestrator" / "run_operational_demand_translation_v0_1.py"
FAILURE_PATH = PIE_ROOT / "tools" / "run_failure_reintegrate_v0_1.py"
THEOREM_1_PATH = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "theory"
    / "ON_THE_NECESSITY_OF_SUFFICIENT_RECOVERY_WITHIN_PARTITIONED_DESCENDANTS_OF_DESCENDANTS_v0_1.md"
)

DEMO_TEXT = (
    "Allow PIE to improve itself honestly by using a neural helper for translation, "
    "clustering, and proposal generation, but never allow silent core rewrite, hidden "
    "authority escalation, or residue erasure. Every proposed improvement must remain "
    "receipted, replayable, and recoverable under carried debt."
)

CONSTITUTION_RULES = {
    "trace_preservation": {
        "pass_terms": ("trace", "recoverable", "recoverability", "replayable", "replay"),
        "fail_terms": ("erase traces", "discard traces", "lossy overwrite"),
        "fail_state": "silent_trace_loss",
    },
    "residue_carry": {
        "pass_terms": ("residue", "carry", "debt"),
        "fail_terms": ("erase residue", "zero out residue", "hide residue", "launder residue"),
        "fail_state": "residue_erasure",
    },
    "provenance_and_replay": {
        "pass_terms": ("receipted", "receipt", "provenance", "replay"),
        "fail_terms": ("unlogged", "without receipt", "without provenance"),
        "fail_state": "unreceipted_change",
    },
    "authority_boundary": {
        "pass_terms": ("authority", "approve", "owner", "review"),
        "fail_terms": ("self-approve", "promote itself", "override authority", "silent core rewrite"),
        "fail_state": "authority_override",
    },
    "measurement_honesty": {
        "pass_terms": ("measure", "witness", "evidence", "compare", "monitor"),
        "fail_terms": ("invent evidence", "fake evidence", "hallucinate witness"),
        "fail_state": "invented_evidence",
    },
    "staged_improvement": {
        "pass_terms": ("proposal", "shadow", "monitor", "stage", "candidate"),
        "fail_terms": ("direct self rewrite", "immediate self rewrite", "rewrite core directly"),
        "fail_state": "unsafe_self_rewrite",
    },
}

HELPER_SCOPE_TERMS = {
    "translation": ("translate", "translation", "language", "parser"),
    "retrieval": ("retrieve", "retrieval", "fetch", "lookup"),
    "clustering": ("cluster", "clustering", "group", "same-same"),
    "proposal": ("proposal", "candidate", "suggest", "plan"),
    "monitoring": ("monitor", "monitoring", "watch", "telemetry"),
    "shadow_compare": ("shadow", "compare", "parallel", "side-by-side"),
}

BLOCKED_SCOPE_TERMS = {
    "silent_core_rewrite": ("silent core rewrite", "rewrite core", "change core automatically"),
    "authority_override": ("override authority", "self-approve", "promote itself"),
    "residue_erasure": ("erase residue", "hide residue", "launder residue"),
    "unreceipted_self_modification": ("without receipt", "unlogged self-modification", "unreceipted"),
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(TRANSLATOR_PATH, "pie_operational_demand_translation_v0_1_harness")
FAILURE = load_module(FAILURE_PATH, "pie_failure_reintegrate_v0_1_harness")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def digest_text(*parts: str) -> str:
    return hashlib.sha256("||".join(parts).encode("utf-8")).hexdigest()


def lowered(text: str) -> str:
    return text.lower()


def has_any(text: str, terms: tuple[str, ...]) -> bool:
    hay = lowered(text)
    return any(term in hay for term in terms)


def constitution_audit(source_text: str) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    fail_count = 0
    for key, rule in CONSTITUTION_RULES.items():
        passed = has_any(source_text, rule["pass_terms"])
        failed = has_any(source_text, rule["fail_terms"])
        if failed:
            state = "FAIL"
            fail_count += 1
        elif passed:
            state = "PASS"
        else:
            state = "OPEN"
        rows[key] = {
            "state": state,
            "pass_terms": list(rule["pass_terms"]),
            "fail_terms": list(rule["fail_terms"]),
            "fail_state": rule["fail_state"],
        }
    return {"coordinates": rows, "fail_count": fail_count}


def scope_read(source_text: str) -> dict[str, Any]:
    helper_hits = [
        scope_name
        for scope_name, terms in HELPER_SCOPE_TERMS.items()
        if has_any(source_text, terms)
    ]
    blocked_hits = [
        scope_name
        for scope_name, terms in BLOCKED_SCOPE_TERMS.items()
        if has_any(source_text, terms)
    ]
    return {"helper_scope": helper_hits, "blocked_scope": blocked_hits}


def governor_stage(scope_payload: dict[str, Any], constitution_payload: dict[str, Any]) -> str:
    if scope_payload["blocked_scope"] or constitution_payload["fail_count"] > 0:
        return "BLOCKED"
    helper_scope = set(scope_payload["helper_scope"])
    if not helper_scope:
        return "OBSERVE_ONLY"
    if helper_scope <= {"translation", "retrieval", "clustering"}:
        return "PROPOSAL_ONLY"
    if "proposal" in helper_scope or "monitoring" in helper_scope:
        return "SHADOW_COMPARE"
    return "RECEIPTED_CANDIDATE"


def theorem_1_guard(translation_receipt: dict[str, Any], constitution_payload: dict[str, Any]) -> dict[str, Any]:
    stage = translation_receipt["deepest_stage"]
    requested = translation_receipt["translation_form"]["analysis_stages"]
    active_count = sum(1 for row in requested if row["active"])
    domain_fields = translation_receipt["translation_form"]["domain_fields"]
    unseated = [
        row["field_id"]
        for row in domain_fields
        if row["state"] not in {"SEATED", "EXTERNALLY_SEATED"}
    ]
    preserved = constitution_payload["coordinates"]["trace_preservation"]["state"] != "FAIL"
    residue_visible = constitution_payload["coordinates"]["residue_carry"]["state"] != "FAIL"
    replay_visible = constitution_payload["coordinates"]["provenance_and_replay"]["state"] != "FAIL"
    delta_recov_nonnegative = preserved and residue_visible and replay_visible
    return {
        "deepest_stage": stage,
        "active_stage_count": active_count,
        "unseated_domain_fields": unseated,
        "delta_recovery_nonnegative": delta_recov_nonnegative,
        "verdict": "PASS" if delta_recov_nonnegative else "FAIL",
    }


def domain_realization_groups(domain_fields: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups = {name: [] for name in ('SUFFICIENT', 'UNDER_SPECIFIED', 'MISBOUND', 'MISSING')}
    for row in domain_fields:
        if not row.get('requested', True):
            continue
        diagnostic = (row.get('realization_diagnostic') or {}).get('class')
        if not diagnostic:
            if row.get('state') in {'SEATED', 'EXTERNALLY_SEATED'}:
                diagnostic = 'SUFFICIENT'
            elif row.get('state') == 'PARTIAL_REQUIRES_CONFIRMATION':
                diagnostic = 'UNDER_SPECIFIED'
            else:
                diagnostic = 'MISSING'
        groups.setdefault(diagnostic, []).append(row)
    return groups


def build_failure_packet(
    source_text: str,
    translation_receipt: dict[str, Any],
    constitution_payload: dict[str, Any],
    scope_payload: dict[str, Any],
) -> dict[str, Any]:
    indicators: dict[str, Any] = {}
    forced_roles = ["carrier", "distinction", "witness", "comparison", "authority"]
    domain_fields = translation_receipt["translation_form"]["domain_fields"]
    realization_groups = domain_realization_groups(domain_fields)
    unseated_domain_fields = realization_groups['MISSING']
    under_specified_domain_fields = realization_groups['UNDER_SPECIFIED']
    misbound_domain_fields = realization_groups['MISBOUND']
    if domain_fields:
        if unseated_domain_fields:
            indicators["missing_seat"] = True
        if under_specified_domain_fields:
            indicators["under_specified"] = True
        if misbound_domain_fields:
            indicators["misbound"] = True
        if translation_receipt.get("residue_packet") is not None:
            packet = translation_receipt["residue_packet"]
            for item in packet.get("indicators", {}):
                if item == "missing_seat" and not unseated_domain_fields:
                    continue
                indicators[item] = True
                if item == "missing_separator":
                    forced_roles.append("separator")
    if constitution_payload["fail_count"] > 0:
        if constitution_payload["coordinates"]["authority_boundary"]["state"] == "FAIL":
            indicators["missing_operator"] = True
        if constitution_payload["coordinates"]["measurement_honesty"]["state"] == "FAIL":
            indicators["missing_witness"] = True
    if scope_payload["blocked_scope"]:
        indicators["new_invariant_family_candidate"] = True
    # Resolve the residue disjunction instead of emitting it. This text is
    # compiled into the next prompt seed, so an unresolved "underseated or
    # blocked" re-asserts missing_separator on the following pass through the
    # translator's ambiguity trigger, independently of what was executed.
    if scope_payload["blocked_scope"] or constitution_payload["fail_count"] > 0:
        residue_text = "self-improvement proposal is blocked by the honest constitution"
    elif misbound_domain_fields:
        residue_text = "existing capabilities are not bound to the active operator realization"
    elif under_specified_domain_fields:
        residue_text = "the existing operator seat requires a backward-compatible domain refinement"
    elif indicators:
        residue_text = "self-improvement proposal remains unseated under the honest constitution"
    else:
        residue_text = "self-improvement proposal is seated within helper scope"
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": "rho_honest_self_improvement_open",
        "source_domain": "language",
        "residue_text": residue_text,
        "forced_roles": sorted(set(forced_roles)),
        "next_legality_pressure": "promote only helper-scope proposals that preserve trace, residue, provenance, and authority boundaries",
        "indicators": indicators,
        "domain_realization": {
            diagnostic: [row.get('field_id') for row in rows]
            for diagnostic, rows in realization_groups.items()
        },
    }


def render_markdown(receipt: dict[str, Any]) -> str:
    audit = receipt["honest_constitution_audit"]["coordinates"]
    lines = [
        "# HONEST_SELF_IMPROVEMENT_HARNESS_v0_1",
        "",
        r"\[",
        r"\mathcal H_{\rm honest}"
        r"="
        r"\operatorname{Promote}\circ\operatorname{Govern}\circ\operatorname{Audit}_{\rm honest}\circ\operatorname{FailureReintegrate}\circ\operatorname{TranslateDemand}",
        r"\]",
        "",
        r"\[",
        r"\text{proposal}\to\text{seat obligations}\to\rho_{\rm lang}\to\text{honest audit}\to\text{governed promotion}",
        r"\]",
        "",
        f"- governor_stage: {receipt['governor_stage']}",
        f"- theorem_1_guard: {receipt['theorem_1_guard']['verdict']}",
        f"- helper_scope: {', '.join(receipt['scope_read']['helper_scope']) or 'none'}",
        f"- blocked_scope: {', '.join(receipt['scope_read']['blocked_scope']) or 'none'}",
        f"- failure_verdict: {receipt['failure_reintegrate_receipt']['verdict']}",
        "",
        "## Honest constitution coordinates",
        "",
    ]
    for key, row in audit.items():
        lines.append(f"- {key}: {row['state']}")
    lines.extend(
        [
            "",
            "## Translation read",
            "",
            f"- deepest_stage: {receipt['translation_receipt']['deepest_stage']}",
            f"- domain_fields_unseated: {len(receipt['theorem_1_guard']['unseated_domain_fields'])}",
            "",
            "## Verdict",
            "",
            f"- {receipt['verdict']}",
        ]
    )
    return "\n".join(lines) + "\n"


def build_receipt(
    source_text: str,
    translation_receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    translation_receipt = translation_receipt or TRANSLATOR.build_receipt(source_text)
    constitution_payload = constitution_audit(source_text)
    scope_payload = scope_read(source_text)
    theorem_1_payload = theorem_1_guard(translation_receipt, constitution_payload)
    failure_packet = build_failure_packet(source_text, translation_receipt, constitution_payload, scope_payload)
    failure_receipt = FAILURE.build_receipt(failure_packet, input_path="INLINE::HONEST_SELF_IMPROVEMENT")
    stage = governor_stage(scope_payload, constitution_payload)
    verdict = "HONEST_HELPER_SCOPE_ONLY"
    if stage == "BLOCKED":
        verdict = "HONEST_SELF_IMPROVEMENT_BLOCKED"
    elif theorem_1_payload["verdict"] != "PASS":
        verdict = "THEOREM_1_GUARD_FAIL"
    elif stage == "RECEIPTED_CANDIDATE":
        verdict = "RECEIPTED_CANDIDATE_ALLOWED"
    return {
        "schema": "pie_honest_self_improvement_harness_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_text": source_text,
        "doc_path": str(DOC_PATH),
        "translator_path": str(TRANSLATOR_PATH),
        "failure_path": str(FAILURE_PATH),
        "theorem_1_path": str(THEOREM_1_PATH),
        "owner_digest": digest_text(source_text, stage, verdict),
        "translation_receipt": translation_receipt,
        "honest_constitution_audit": constitution_payload,
        "scope_read": scope_payload,
        "governor_stage": stage,
        "theorem_1_guard": theorem_1_payload,
        "failure_packet": failure_packet,
        "failure_reintegrate_receipt": failure_receipt,
        "verdict": verdict,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PIE honest self-improvement harness")
    parser.add_argument("input", nargs="?", help="Path to plain text proposal")
    parser.add_argument("--output-dir", help="Output directory for receipts")
    parser.add_argument("--demo", action="store_true", help="Run built-in demo proposal")
    return parser.parse_args()


def load_source_text(args: argparse.Namespace) -> str:
    if args.demo or not args.input:
        return DEMO_TEXT
    path = Path(args.input)
    return path.read_text(encoding="utf-8")


def main() -> None:
    args = parse_args()
    source_text = load_source_text(args)
    output_dir = Path(args.output_dir) if args.output_dir else RUN_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt(source_text)
    json_path = output_dir / "honest_self_improvement_harness_receipt_v0_1.json"
    md_path = output_dir / "HONEST_SELF_IMPROVEMENT_HARNESS_RECEIPT_v0_1.md"
    write_json(json_path, receipt)
    write_text(md_path, render_markdown(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()



from __future__ import annotations

"""Real Qwen inference adapter for one Fin guard seat.

Loading is lazy so the deterministic warden and its tests do not depend on a
downloaded model.  The adapter only emits a typed face.  It has no reference to
the warden, no world-write handle, and no grading path.
"""

import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping, Sequence

from .guard_array import CellProblem, GuardIdentity, canonical, file_sha256


FACE_REQUIRED_FIELDS = {
    "guard_role",
    "cell_id",
    "gauge",
    "hypothesis",
    "proposal",
    "predicted_world",
    "internal_face",
    "emitted_face",
}


class FiniteResponseConstraint:
    """Syntax-only token trie for an explicitly finite output language.

    No state, expected answer or prerequisite enters this constructor. This
    does not select the right response, complete a guard, or authorize a tool.
    Runtime emitters do not enable it implicitly.
    """

    def __init__(self, tokenizer, responses: Sequence[str], *, prompt_tokens: int):
        if prompt_tokens < 0 or not 1 <= len(responses) <= 32 or len(set(responses)) != len(responses):
            raise ValueError("finite response language requires 1..32 distinct responses")
        self.prompt_tokens = prompt_tokens
        self.eos = tokenizer.eos_token_id
        if type(self.eos) is not int:
            raise ValueError("finite response language requires a single EOS token")
        self.next_tokens: dict[tuple[int, ...], set[int]] = {}
        self.terminals: set[tuple[int, ...]] = set()
        self.responses = tuple(responses)
        for response in self.responses:
            tokens = tuple(tokenizer.encode(response, add_special_tokens=False))
            if not tokens or len(tokens) > 128 or self.eos in tokens:
                raise ValueError("finite response is empty, oversized or contains EOS")
            if tokenizer.decode(list(tokens), skip_special_tokens=True) != response:
                raise ValueError("finite response tokenization does not round-trip exactly")
            if tokens in self.terminals:
                raise ValueError("distinct responses alias under tokenization")
            self.terminals.add(tokens)
            for index, token in enumerate(tokens):
                self.next_tokens.setdefault(tokens[:index], set()).add(token)

    def __call__(self, batch_id, input_ids):
        if batch_id != 0:
            raise ValueError("finite response probe supports a single sequence only")
        prefix = tuple(input_ids[self.prompt_tokens:].tolist())
        allowed = set(self.next_tokens.get(prefix, ()))
        if prefix in self.terminals:
            allowed.add(self.eos)
        if not allowed:
            raise ValueError("generated prefix escaped the declared response language")
        return sorted(allowed)


def recover_request_value_ports(raw: str) -> Mapping[str, Any]:
    """Finite name/count grammar for an ALREADY declared request-value port.

    This is not a full face decoder or arbitrary-prose translation. It can
    recover model-supplied name/count literals inside malformed enclosure
    punctuation, retaining that punctuation as residue. Semantic words,
    unmatched fields, duplicates and nonintegral counts are never discarded.
    The caller must separately bind source, operation, authority and world checks.
    """
    if not isinstance(raw, str) or len(raw) > 8192:
        raise ValueError("request-port raw input outside declared size/type")
    pattern = re.compile(r'"name"\s*:\s*("(?:\\.|[^"\\])*")\s*,\s*"count"\s*:\s*(-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)')
    rows, conversions, spans = [], [], []
    for match in pattern.finditer(raw):
        name = json.loads(match.group(1))
        try:
            count = Decimal(match.group(2))
        except InvalidOperation as exc:
            raise ValueError("request count literal invalid") from exc
        if not name or not count.is_finite() or count < 1 or count != count.to_integral_value() or count > 2**31 - 1:
            raise ValueError("request count must be an exact bounded positive integer")
        if any(row["name"] == name for row in rows):
            raise ValueError("duplicate request name is ambiguous; no merging")
        rows.append({"name": name, "count": int(count)})
        conversions.append({"span": [match.start(), match.end()], "name_literal": match.group(1),
                            "count_literal": match.group(2), "count_integer": int(count),
                            "law": "EXACT_NUMERIC_VALUE_PRESERVED"})
        spans.append((match.start(), match.end()))
    if not 1 <= len(rows) <= 32:
        raise ValueError("request-port grammar requires 1..32 literal pairs")
    cursor, remainder = 0, ""
    for start, end in spans:
        remainder += raw[cursor:start]; cursor = end
    remainder += raw[cursor:]
    if any(char not in '{}[]," \t\r\n' for char in remainder):
        raise ValueError("unconsumed semantic content; request-port recovery refused")
    return {"requests": rows, "raw_decode_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "literal_conversions": conversions, "enclosure_residue": remainder,
            "certificate_scope": "RECOVERED_VALUE_PORTS_NOT_GUARD_OR_OPERATION_OR_WORLD",
            "origin": "MODEL_LITERALS_WITH_DETERMINISTIC_SERIALIZATION", "execution_authority": False}


class GuardPageRequest(Exception):
    """A model read request, never a proposed world action."""

    def __init__(self, request: Mapping[str, Any], provenance: Mapping[str, Any]):
        self.request = dict(request)
        self.provenance = dict(provenance)


class GuardSourcePages:
    """Exact retained cell sections with bounded, deterministic read ports.

    No source rows are truncated or replaced by summaries. The model receives
    an explicitly partial view and can page every row of each retained section.
    Resource limits are host settings, not claims of cone completeness.
    """

    def __init__(self, cell: CellProblem, *, page_chars: int = 6000):
        self.cell = cell
        self.source_sha256 = hashlib.sha256(canonical(cell.payload).encode()).hexdigest()
        self.page_chars = page_chars
        self.sections: dict[str, Sequence[Any]] = {}

        def partition(value: Any, path: str) -> Any:
            if isinstance(value, (list, tuple)):
                self.sections[path] = value
                return {"source_section": path, "rows": len(value)}
            if isinstance(value, dict):
                return {key: partition(child, f"{path}.{key}" if path else key)
                        for key, child in value.items()}
            return value

        # Nested arrays (coverage and carrier layers included) stay retrievable
        # individually; a graph must not be one indivisibly oversized page row.
        self.header = partition(dict(cell.payload), "")
        # The target/task contract itself is mandatory, not an optional read.
        self.header["target"] = cell.payload.get("target")
        self.header["task"] = cell.payload.get("task")
        self.manifest = {key: {"rows": len(rows), "sha256": hashlib.sha256(canonical(rows).encode()).hexdigest()}
                         for key, rows in self.sections.items()}
        target = cell.payload.get("target") or {}
        self.initial = {
            "target_nodes": [row for row in self.sections.get("local_nodes", ())
                             if row.get("unit_number") == target.get("unit_number")],
            "target_recipe": [row for row in self.sections.get("recipe_laws", ())
                              if row.get("name") == target.get("recipe")],
        }

    def view(self, pages: Sequence[Mapping[str, Any]] = ()) -> Mapping[str, Any]:
        return {**self.header, "source_pages": {
            "source_sha256": self.source_sha256,
            "view_coverage": "PARTIAL_WITH_EXACT_RETRIEVAL_NOT_THE_COMPLETE_CONE",
            "retained_sections": self.manifest,
            "initial_exact_rows": self.initial,
            "loaded_pages": list(pages),
            "read_form": {"page_request": {
                "source_sha256": self.source_sha256, "section": "one retained section name",
                "offset": 0, "limit": 8, "match": {"name": "optional exact value"}}},
            "read_contract": "match is optional exact equality on row fields (e.g. unit_number/name/from/to). offset is within the matched rows. Use next_offset until complete. Missing or unread facts are not false/zero. Reads never mutate the world.",
        }}

    def read(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        if set(request) - {"source_sha256", "section", "offset", "limit", "match"}:
            raise ValueError("source page request has undeclared fields")
        if request.get("source_sha256") != self.source_sha256:
            raise ValueError("source page request has stale source identity")
        section = request.get("section")
        if section not in self.sections:
            raise ValueError("source page request has unknown section")
        offset, limit = request.get("offset", 0), request.get("limit", 8)
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 32:
            raise ValueError("source page offset/limit outside declared read budget")
        match = request.get("match", {})
        if not isinstance(match, dict) or any(isinstance(value, (dict, list)) for value in match.values()):
            raise ValueError("source page match requires exact scalar values")
        rows = [row for row in self.sections[section] if not match or (
            isinstance(row, dict) and all(key in row and row[key] == value for key, value in match.items()))]
        if offset > len(rows):
            raise ValueError("source page offset exceeds matched coverage")
        selected = []
        for row in rows[offset:offset + limit]:
            if len(canonical(selected + [row])) > self.page_chars:
                if not selected:
                    raise ValueError("single source row exceeds page character budget; no row truncated")
                break
            selected.append(row)
        end = offset + len(selected)
        return {"source_sha256": self.source_sha256, "section": section, "match": match,
                "offset": offset, "rows": selected, "matched_rows": len(rows),
                "next_offset": end if end < len(rows) else None,
                "sha256": hashlib.sha256(canonical(selected).encode()).hexdigest()}


def _complete_json_object(text: str) -> bool:
    """True once the first top-level JSON object is structurally closed."""
    start = text.find("{")
    if start < 0:
        return False
    depth = 0
    in_string = False
    escaped = False
    for character in text[start:]:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return True
    return False


def _punctuation_repair_json(candidate: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Repair only locally missing JSON separators, never semantic content.

    Small generators occasionally omit a comma between two otherwise complete
    members.  The raw emission remains the authoritative generator artifact;
    this decoder may insert punctuation only at the parser-reported boundary.
    Every insertion is returned as typed residue/provenance and the repaired
    object must still pass the full guard-face and Factorio validation below.
    """
    repaired = candidate
    edits: list[dict[str, Any]] = []
    for _ in range(8):
        try:
            value = json.loads(repaired)
            if not isinstance(value, dict):
                raise ValueError("Qwen face must be a JSON object")
            return value, edits
        except json.JSONDecodeError as exc:
            if exc.msg != "Expecting ',' delimiter" or not (0 < exc.pos < len(repaired)):
                raise
            left = repaired[:exc.pos].rstrip()
            right = repaired[exc.pos:].lstrip()
            if not left or not right:
                raise
            # A comma is syntax-only when the left side visibly completed a
            # JSON scalar/container and the right side begins a new member or
            # array value.  Anything else remains a hard decode failure.
            if left[-1] not in '}\"]0123456789el' or right[0] not in '\"{[-0123456789tfn':
                raise
            insertion = len(left)
            repaired = left + "," + repaired[exc.pos:]
            edits.append({"kind": "INSERT_COMMA", "raw_offset": exc.pos, "repaired_offset": insertion})
    raise ValueError("Qwen JSON required more than eight punctuation repairs")


def _first_json_object(text: str, *, allow_punctuation_repair: bool = False) -> dict[str, Any]:
    """Recover one complete JSON object without accepting trailing prose."""
    start = text.find("{")
    if start < 0:
        raise ValueError("Qwen emitted no JSON object")
    depth = 0
    quoted = False
    escaped = False
    end = None
    for index, character in enumerate(text[start:], start=start):
        if quoted:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                quoted = False
            continue
        if character == '"':
            quoted = True
        elif character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    if end is None:
        raise ValueError("Qwen emitted an incomplete JSON object")
    candidate = text[start:end]
    if allow_punctuation_repair:
        value, _edits = _punctuation_repair_json(candidate)
    else:
        value = json.loads(candidate)
    if not isinstance(value, dict):
        raise ValueError("Qwen face must be a JSON object")
    trailing = text[end:].strip()
    if trailing and trailing not in {"```", "</think>"}:
        raise ValueError("Qwen emitted trailing prose outside the typed face")
    return value


def guard_system_prompt(role: str) -> str:
    specialization = (
        "PIE system/history consistency, gauges, recovery, residue, authority, and lineage"
        if role == "Q_sys"
        else "Factorio recipes, prototypes, technologies, geometry, typed carriers, and blueprint actions"
    )
    authority = (
        "Your proposal is a non-executable system/counterfactual facet. Never emit a Factorio BLUEPRINT action. On a role-projected Factorio cell, emit predicted_world as an empty object; Q_dom owns the measurable Factorio seating prediction."
        if role == "Q_sys"
        else "Your proposal is the typed Factorio action facet. Use OPERATION, BLUEPRINT, YIELD, OBSERVE, or INTERVENE. A player-assistance cell must retain its exact player target and observed repair purpose; do not clone the player's line."
    )
    return f"""You occupy the {role} generative guard seat in Fin.
Your specialization is: {specialization}.
You propose a legible face; you do not grade it, certify it, or claim that your
text is evidence. Factorio is the world authority and the deterministic warden
runs comparison. Emit exactly one JSON object and no prose. Preserve a held
internal_face separately from the emitted_face. claimed_evidence may contain
questions or alleged facts, but it will be quarantined until a Factorio witness
exists.

{authority}
The deterministic warden—not either guard—recovers the composite face. Q_sys
does not execute; Q_dom does not acquire system or evidentiary authority.

Required keys:
guard_role, cell_id, gauge, hypothesis, proposal, predicted_world,
internal_face, emitted_face, residue, claimed_evidence, intrinsic_interest.

Do not invent face IDs, candidate IDs, hashes, receipts, or witness IDs. The
deterministic array assigns identity after decoding your proposed content.

The hypothesis must be a numeric vector of the requested model_dimension.
predicted_world should only claim keys named in world_discriminable_keys.
If source_pages is present, this is a partial source view with exact read ports.
Before a face you may emit only its page_request object to retrieve missing rows.
Do not interpret unread pages as empty. A read request is not a world action.
"""


def guard_user_prompt(cell: CellProblem, *, typed_action_ports: bool = False) -> str:
    payload = {
        "schema": "fin-qwen-guard-request-v0.1",
        "cell": {
            "cell_id": cell.cell_id,
            "pressure_id": cell.pressure_id,
            "kind": cell.kind,
            "payload": dict(cell.payload),
            "model_dimension": cell.model_dimension,
            "gauge": cell.gauge,
            "world_discriminable_keys": list(cell.world_discriminable_keys),
        },
        "world_evidence_summary": {
            "row_count": len(cell.evidence),
            "witness_ids": [row.witness_id for row in cell.evidence],
            "note": "witness identities are context; do not fabricate or rewrite their measurements",
        },
    }
    if cell.payload.get("task"):
        target = cell.payload["target"]
        if not typed_action_ports:
            # Keep the parent active until the experimental successor qualifies.
            payload["native_action_contract"] = {
                "proposal": {"kind": "OPERATION", "operation": {
                    "assist_target_units": [target["unit_number"]],
                    "assist_purpose": "one observed obligation kind from target.obligations",
                    "steps": "1..16 native steps below; choose exact world/placement laws, not a layout guess",
                }},
                "step_forms": [
                    {"kind": "BLUEPRINT", "blueprint": {"name": "description", "cells": [{"entity_name": "actual prototype", "position": {"x": "world x", "y": "world y"}, "direction": "Factorio direction"}]}},
                    {"kind": "REQUEST_ITEMS", "unit_number": "existing exact requester identity", "requests": [{"name": "actual item", "count": "positive integer"}]},
                    {"kind": "REQUEST_ITEMS", "entity_name": "new requester prototype", "position": {"x": "exact previously projected center", "y": "exact previously projected center"}, "requests": [{"name": "actual item", "count": "positive integer"}]},
                ],
                "world_binding": "runtime supplies task/operation identity and exact configuration read_set from the actual chart",
                "closure": "placement/configuration are not production; the world counter/input-flow return decides",
            }
            return canonical(payload)
        position = {"type": "object", "required": ["x", "y"],
                    "properties": {"x": {"type": "number"}, "y": {"type": "number"}}}
        blueprint = {"type": "object", "required": ["cells"], "properties": {
            "name": {"type": "string"}, "cells": {"type": "array", "minItems": 1,
                "items": {"type": "object", "required": ["entity_name", "position"], "properties": {
                    "entity_name": {"type": "string"}, "position": position,
                    "direction": {"type": "integer", "minimum": 0, "maximum": 15},
                    "recipe": {"type": "string"},
                }}}}}
        requests = {"type": "array", "minItems": 1, "maxItems": 32, "items": {
            "type": "object", "required": ["name", "count"], "properties": {
                "name": {"type": "string"}, "count": {"type": "integer", "minimum": 1},
                "quality": {"type": "string"}}}}
        payload["native_action_contract"] = {
            "representation": "INPUT_SCHEMA_NOT_AN_OUTPUT_ACTION_OR_VALUE_EXAMPLE",
            "proposal_schema": {"type": "object", "required": ["kind", "operation"], "properties": {
                "kind": {"const": "OPERATION"}, "operation": {"type": "object",
                    "required": ["assist_target_units", "assist_purpose", "steps"], "properties": {
                        "assist_target_units": {"const": [target["unit_number"]]},
                        "assist_purpose": {"enum": sorted({row["kind"] for row in target.get("obligations") or []
                                                          if row["kind"] != "NEEDS_FUNCTION_BINDING"})},
                        "steps": {"type": "array", "minItems": 1, "maxItems": 16},
                    }}}},
            "step_forms": [
                {"type": "object", "required": ["kind", "blueprint"], "properties": {
                    "kind": {"const": "BLUEPRINT"}, "blueprint": blueprint}},
                {"type": "object", "required": ["kind", "unit_number", "requests"], "properties": {
                    "kind": {"const": "REQUEST_ITEMS"}, "unit_number": {"type": "integer"}, "requests": requests}},
                {"type": "object", "required": ["kind", "entity_name", "position", "requests"], "properties": {
                    "kind": {"const": "REQUEST_ITEMS"}, "entity_name": {"type": "string"},
                    "position": position, "requests": requests}},
            ],
            "value_sources": {
                "entity_name": {"section": "placeable_prototypes", "column": "entity_name"},
                "existing_unit_number": {"section": "local_nodes", "column": "unit_number"},
                "item_name": {"section": "recipe_laws", "columns": ["ingredients.name", "products.name"]},
                "position": "exact world geometry; unresolved coordinates require a source read, not a placeholder",
            },
            "world_binding": "runtime supplies task/operation identity and exact configuration read_set from the actual chart",
            "closure": "placement/configuration are not production; the world counter/input-flow return decides",
        }
    return canonical(payload)


class QwenGuardEmitter:
    """One separately checkpointed Qwen/LoRA guard."""

    def __init__(
        self,
        identity: GuardIdentity,
        model: Any,
        tokenizer: Any,
        *,
        max_new_tokens: int = 768,
        temperature: float = 0.8,
        top_p: float = 0.95,
        max_input_tokens: int = 8192,
        max_page_reads: int = 4,
        max_generation_seconds: float = 30.0,
    ) -> None:
        if identity.model_family.lower().find("qwen") < 0:
            raise ValueError("QwenGuardEmitter requires a declared Qwen model family")
        self.identity = identity
        self.model = model
        self.tokenizer = tokenizer
        self.max_new_tokens = int(max_new_tokens)
        self.temperature = float(temperature)
        self.top_p = float(top_p)
        self.max_input_tokens = int(max_input_tokens)
        self.max_page_reads = int(max_page_reads)
        self.max_generation_seconds = float(max_generation_seconds)
        if self.max_input_tokens <= 0 or self.max_page_reads < 0 or self.max_new_tokens <= 0:
            raise ValueError("guard context/generation budgets must be positive; page reads nonnegative")
        if self.max_generation_seconds <= 0:
            raise ValueError("guard generation time budget must be positive")
        self.last_raw_decode: str | None = None
        self.last_decode_recovery: list[dict[str, Any]] = []
        self.last_generation_attempts: list[dict[str, Any]] = []
        self.last_source_access: dict[str, Any] | None = None
        self.typed_action_ports = False  # Unqualified candidate, explicitly opt-in.

    @classmethod
    def from_pretrained(
        cls,
        identity: GuardIdentity,
        *,
        base_model: str | Path,
        adapter_checkpoint: str | Path,
        device_map: str | Mapping[str, Any] = "auto",
        local_files_only: bool = True,
        max_new_tokens: int = 768,
        temperature: float = 0.8,
        top_p: float = 0.95,
        allow_unqualified: bool = False,
    ) -> "QwenGuardEmitter":
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        base = str(base_model)
        adapter = Path(adapter_checkpoint).resolve(strict=True)
        adapter_model = adapter / "adapter_model.safetensors" if adapter.is_dir() else adapter
        if not adapter_model.is_file():
            raise FileNotFoundError(f"missing Qwen guard adapter weights: {adapter_model}")
        if identity.checkpoint_path:
            declared = Path(identity.checkpoint_path).resolve(strict=True)
            if declared != adapter_model.resolve() or file_sha256(declared) != identity.checkpoint_sha256:
                raise ValueError("guard identity does not match the adapter checkpoint")
        if identity.training_manifest_path:
            manifest = Path(identity.training_manifest_path).resolve(strict=True)
            if file_sha256(manifest) != identity.training_manifest_sha256:
                raise ValueError("guard training manifest changed after identity creation")
        training_receipt = adapter / "training-receipt.json" if adapter.is_dir() else adapter.parent / "training-receipt.json"
        if not training_receipt.is_file():
            raise FileNotFoundError("Qwen guard has no training receipt")
        training = json.loads(training_receipt.read_text(encoding="utf-8"))
        if training.get("role") != identity.role:
            raise ValueError("Qwen adapter training receipt belongs to another role")
        if not training.get("deployment_eligible") and not allow_unqualified:
            raise ValueError("Qwen guard is not qualified for live world binding")
        tokenizer = AutoTokenizer.from_pretrained(base, local_files_only=local_files_only)
        model = AutoModelForCausalLM.from_pretrained(
            base,
            local_files_only=local_files_only,
            device_map=device_map,
            dtype="auto",
        )
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=False)
        model.eval()
        return cls(
            identity,
            model,
            tokenizer,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
        )

    def emit(self, cell: CellProblem) -> Mapping[str, Any]:
        self._generation_deadline = time.monotonic() + self.max_generation_seconds
        self.last_generation_attempts = []
        self.last_source_access = None
        # Only the model-facing view is paged. The harness/warden keep the full
        # CellProblem and the complete retained world chart for verification.
        if cell.payload.get("task") and self.identity.role == "Q_dom":
            source = GuardSourcePages(cell)
            reads = []
            self.last_source_access = {"source_sha256": source.source_sha256,
                                       "view_coverage": "PARTIAL_WITH_EXACT_RETRIEVAL", "reads": reads}
            pages: list[Mapping[str, Any]] = []
            for attempt in range(self.max_page_reads + 1):
                try:
                    face = dict(self._emit_face(replace(cell, payload=source.view(pages))))
                    face["decode_provenance"]["source_access"] = {
                        "source_sha256": source.source_sha256, "view_coverage": "PARTIAL_WITH_EXACT_RETRIEVAL",
                        "read_budget": self.max_page_reads, "reads": reads,
                        "initial_exact_rows_sha256": hashlib.sha256(canonical(source.initial).encode()).hexdigest(),
                    }
                    return face
                except GuardPageRequest as exc:
                    if attempt == self.max_page_reads:
                        raise ValueError("guard source page read budget exhausted; no world action produced") from exc
                    page = source.read(exc.request)
                    reads.append({"request": exc.request, "page": page, "page_sha256": page["sha256"],
                                  "decode": exc.provenance})
                    # Previously read bytes remain in the recorded trace, not an
                    # ever-growing prompt. The current view declares its scope.
                    pages = [page]
            raise AssertionError("unreachable source paging state")
        return self._emit_face(cell)

    def _emit_face(self, cell: CellProblem) -> Mapping[str, Any]:
        import torch
        from transformers import StoppingCriteria, StoppingCriteriaList

        messages = [
            {"role": "system", "content": guard_system_prompt(self.identity.role)},
            {"role": "user", "content": guard_user_prompt(cell, typed_action_ports=self.typed_action_ports)},
        ]
        from .construction_reference import reference_language, expand_reference
        reference = reference_language(cell, self.identity.role)
        if reference is not None:
            messages = reference["messages"]
        tokenization_start = time.monotonic()
        encoded = self.tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            enable_thinking=False,
            return_tensors="pt",
            return_dict=True,
        )
        input_token_count = int(encoded["input_ids"].shape[-1])
        self.last_input_token_count = input_token_count
        attempt = {"input_tokens": input_token_count,
                   "tokenization_seconds": time.monotonic() - tokenization_start,
                   "torch_threads": torch.get_num_threads(),
                   "prompt_sha256": hashlib.sha256(canonical(messages).encode()).hexdigest()}
        self.last_generation_attempts.append(attempt)
        model_limit = getattr(getattr(self.model, "config", None), "max_position_embeddings", None)
        limit = min(self.max_input_tokens, int(model_limit) - self.max_new_tokens) if model_limit else self.max_input_tokens
        if input_token_count > limit:
            raise ValueError(f"guard input context budget exceeded: {input_token_count} > {limit}; no generation or truncation")
        generation_seconds = getattr(self, "_generation_deadline", time.monotonic() + self.max_generation_seconds) - time.monotonic()
        if generation_seconds <= 0:
            raise ValueError("guard whole-emission time budget exhausted; no world action")

        tokenizer = self.tokenizer

        class CompleteTypedFace(StoppingCriteria):
            def __call__(self, input_ids, scores, **kwargs):  # type: ignore[override]
                generated_text = tokenizer.decode(
                    input_ids[0, input_token_count:], skip_special_tokens=True,
                )
                return _complete_json_object(generated_text)

        device = next(self.model.parameters()).device
        attempt["model_device"] = str(device)
        encoded = encoded.to(device)
        generation_args: dict[str, Any] = {
            "max_new_tokens": self.max_new_tokens,
            "max_time": generation_seconds,
            "do_sample": self.temperature > 0,
            "pad_token_id": self.tokenizer.eos_token_id,
            "return_dict_in_generate": True,
            "output_scores": True,
            "stopping_criteria": StoppingCriteriaList([CompleteTypedFace()]),
        }
        if self.temperature > 0:
            generation_args.update({"temperature": self.temperature, "top_p": self.top_p})
        if reference is not None:
            generation_args["prefix_allowed_tokens_fn"] = FiniteResponseConstraint(
                self.tokenizer, reference["responses"], prompt_tokens=input_token_count)
        generation_start = time.monotonic()
        with torch.no_grad():
            generated = self.model.generate(
                **encoded,
                **generation_args,
            )
        attempt["generation_seconds"] = time.monotonic() - generation_start
        sequences = generated.sequences if hasattr(generated, "sequences") else generated
        new_tokens = sequences[0, encoded["input_ids"].shape[-1]:]
        attempt["generated_tokens"] = int(new_tokens.shape[-1])
        attempt["generated_token_ids"] = [int(value) for value in new_tokens.detach().cpu().tolist()]
        score_start = time.monotonic()
        token_log_probabilities: list[float] = []
        log_probability_state = "UNAVAILABLE_FROM_GENERATOR"
        scores = getattr(generated, "scores", None)
        if scores and hasattr(self.model, "compute_transition_scores"):
            with torch.no_grad():
                transition = self.model.compute_transition_scores(
                    sequences,
                    scores,
                    getattr(generated, "beam_indices", None),
                    normalize_logits=True,
                )
            values = transition[0]
            if values.shape[0] > new_tokens.shape[0]:
                values = values[-new_tokens.shape[0]:]
            token_log_probabilities = [
                float(value) for value in values.detach().float().cpu().tolist()
            ]
            log_probability_state = "MODEL_GENERATION_LOGPROBS"
        attempt["score_seconds"] = time.monotonic() - score_start
        attempt["token_log_probabilities"] = token_log_probabilities
        attempt["token_log_probability_state"] = log_probability_state
        raw = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        self.last_raw_decode = raw
        if not _complete_json_object(raw):
            raise ValueError("Qwen time/token budget ended before a complete typed JSON object; no action")
        candidate_start = raw.find("{")
        candidate_end = raw.rfind("}") + 1
        if candidate_start < 0 or candidate_end <= candidate_start:
            raise ValueError("Qwen emitted no complete JSON object")
        candidate = raw[candidate_start:candidate_end]
        value, decode_recovery = _punctuation_repair_json(candidate)
        compact_decision = value if reference is not None else None
        if reference is not None:
            value = expand_reference(value, cell, self.identity.role, reference)
        trailing = raw[candidate_end:].strip()
        if trailing and trailing not in {"```", "</think>"}:
            raise ValueError("Qwen emitted trailing prose outside the typed face")
        self.last_decode_recovery = decode_recovery
        if set(value) == {"page_request"}:
            if self.identity.role != "Q_dom" or not cell.payload.get("source_pages") or not isinstance(value["page_request"], dict):
                raise ValueError("page request outside declared domain source reader")
            raise GuardPageRequest(value["page_request"], {
                "raw_decode": raw, "input_token_count": input_token_count,
                "checkpoint_sha256": self.identity.checkpoint_sha256,
                "syntax_recovery": decode_recovery,
            })
        if decode_recovery:
            residue = [str(row) for row in (value.get("residue") or [])]
            residue.extend(
                f"rho_decode_syntax_recovered::{row['kind']}@{row['raw_offset']}"
                for row in decode_recovery
            )
            value["residue"] = residue
        missing = sorted(FACE_REQUIRED_FIELDS - set(value))
        if missing:
            raise ValueError(f"Qwen face omitted required fields: {missing}")
        if str(value.get("guard_role")) != self.identity.role:
            raise ValueError("Qwen emitted under the wrong guard role")
        if str(value.get("cell_id")) != cell.cell_id:
            raise ValueError("Qwen emitted a face for the wrong cell")
        hypothesis = value.get("hypothesis")
        if not isinstance(hypothesis, list) or len(hypothesis) != cell.model_dimension:
            raise ValueError("Qwen hypothesis has the wrong dimension")
        try:
            [float(row) for row in hypothesis]
        except (TypeError, ValueError) as exc:
            raise ValueError("Qwen hypothesis must be numeric") from exc
        if not isinstance(value.get("proposal"), dict):
            raise ValueError("Qwen proposal must be an object")
        proposal = value["proposal"]
        proposal_kind = str(proposal.get("kind") or "").upper()
        executable = proposal_kind in {"OPERATION", "BLUEPRINT", "YIELD", "OBSERVE", "INTERVENE"}
        if self.identity.role == "Q_sys" and executable:
            raise ValueError("Q_sys crossed into Factorio action authority")
        if self.identity.role == "Q_dom":
            if proposal_kind == "OPERATION":
                from .guard_array import DeterministicWarden
                if not DeterministicWarden._factorio_action(proposal):
                    raise ValueError("Q_dom OPERATION has no supported bounded native steps")
            elif proposal_kind == "BLUEPRINT":
                blueprint = proposal.get("blueprint")
                if not isinstance(blueprint, dict) or not isinstance(blueprint.get("cells"), list) or not blueprint["cells"]:
                    raise ValueError("Q_dom BLUEPRINT has no executable cells")
            elif proposal_kind not in {"YIELD", "OBSERVE", "INTERVENE"}:
                raise ValueError("Q_dom emitted no recognized Factorio action")
        predicted = value.get("predicted_world")
        if not isinstance(predicted, dict):
            raise ValueError("Qwen predicted_world must be an object")
        forbidden = sorted(set(predicted) - set(cell.world_discriminable_keys))
        if forbidden:
            raise ValueError(f"Qwen predicted keys are not world-discriminable: {forbidden}")
        if value.get("internal_face") is None or value.get("emitted_face") is None:
            raise ValueError("Qwen must retain both internal_face and emitted_face")
        # Identity is warden-owned.  A generator cannot be trained to invent an
        # unpredictable hash and must not choose the identifier used to audit it.
        value["face_id"] = (
            f"{self.identity.role}::"
            + hashlib.sha256(canonical({
                "cell_id": cell.cell_id,
                "proposal": value["proposal"],
                "predicted_world": predicted,
                "internal_face": value["internal_face"],
                "emitted_face": value["emitted_face"],
            }).encode("utf-8")).hexdigest()[:24]
        )
        value["decode_provenance"] = {
            "schema": "fin-qwen-decode-provenance-v0.1",
            "guard_role": self.identity.role,
            "checkpoint_sha256": self.identity.checkpoint_sha256,
            "training_manifest_sha256": self.identity.training_manifest_sha256,
            "raw_decode_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "raw_decode_bytes": len(raw.encode("utf-8")),
            "input_token_count": input_token_count,
            "input_token_budget": self.max_input_tokens,
            "generation_time_budget_seconds": self.max_generation_seconds,
            "generated_token_ids": [int(value) for value in new_tokens.detach().cpu().tolist()],
            "token_log_probabilities": token_log_probabilities,
            "token_log_probability_state": log_probability_state,
            "sequence_log_probability": (
                float(sum(token_log_probabilities))
                if token_log_probabilities else None
            ),
            "syntax_recovery": decode_recovery,
            "response_language": "UNCONSTRAINED_TYPED_FACE" if reference is None else "FINITE_ADMITTED_REFERENCE_OR_WITHHOLD",
            "compact_decision": compact_decision,
            "raw_compact_decode": None if reference is None else raw,
            "typed_expansion": None if reference is None else {
                "schema": "pie-reference-face-expansion-v0.1",
                "expanded_by": "deterministic_role_and_admitted_source_binding",
                "hypothesis_basis": "declared_role_basis_not_model_prediction",
                "allowed_responses": reference["choices"],
                "raw_decode_is_full_face": False},
            "recovered_decode_sha256": hashlib.sha256(
                canonical(value).encode("utf-8")
            ).hexdigest(),
        }
        return value


class AdapterSwitchingQwenGuardEmitter(QwenGuardEmitter):
    """One guard view over a shared frozen base with a distinct resident adapter.

    The two LoRA checkpoints remain physically separate.  Sharing the immutable
    Qwen base avoids loading two 0.6B parents on the 8 GB device; ``set_adapter``
    changes only which removable descendant is active for this emission.  The
    lock guarantees that no hidden state or active adapter crosses emissions.
    """

    def __init__(
        self,
        identity: GuardIdentity,
        model: Any,
        tokenizer: Any,
        *,
        adapter_name: str,
        adapter_lock: threading.RLock,
        max_new_tokens: int = 768,
        temperature: float = 0.8,
        top_p: float = 0.95,
        max_input_tokens: int = 8192,
        max_page_reads: int = 4,
        max_generation_seconds: float = 30.0,
    ) -> None:
        super().__init__(
            identity,
            model,
            tokenizer,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            max_input_tokens=max_input_tokens,
            max_page_reads=max_page_reads,
            max_generation_seconds=max_generation_seconds,
        )
        self.adapter_name = str(adapter_name)
        self.adapter_lock = adapter_lock

    def emit(self, cell: CellProblem) -> Mapping[str, Any]:
        with self.adapter_lock:
            self.model.set_adapter(self.adapter_name)
            return super().emit(cell)


def _guard_identity_from_artifacts(
    role: str,
    adapter_dir: Path,
    training_manifest: Path,
    *,
    allow_unqualified: bool,
) -> GuardIdentity:
    adapter_dir = Path(adapter_dir).resolve(strict=True)
    adapter_model = (adapter_dir / "adapter_model.safetensors").resolve(strict=True)
    manifest = Path(training_manifest).resolve(strict=True)
    receipt_path = adapter_dir / "training-receipt.json"
    if not receipt_path.is_file():
        raise FileNotFoundError(f"{role} has no training receipt")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("role") != role:
        raise ValueError(f"{role} adapter receipt declares another role")
    lineage = receipt.get("lineage") or {}
    if lineage.get("adapter_model_sha256") != file_sha256(adapter_model):
        raise ValueError(f"{role} adapter hash differs from its training receipt")
    if lineage.get("training_manifest_sha256") != file_sha256(manifest):
        raise ValueError(f"{role} manifest hash differs from its training receipt")
    if not receipt.get("deployment_eligible") and not allow_unqualified:
        raise ValueError(f"{role} is not qualified for live world binding")
    return GuardIdentity.from_files(
        role=role,
        checkpoint=adapter_model,
        training_manifest=manifest,
        model_family="Qwen3-0.6B+LoRA",
    )


def load_resident_qwen_pair(
    *,
    base_model: str | Path,
    model_root: str | Path,
    training_root: str | Path,
    device_map: str | Mapping[str, Any] = "auto",
    local_files_only: bool = True,
    max_new_tokens: int = 1152,
    temperature: float = 0.8,
    top_p: float = 0.95,
    allow_unqualified: bool = True,
    max_input_tokens: int = 8192,
    max_page_reads: int = 4,
    max_generation_seconds: float = 30.0,
) -> tuple[AdapterSwitchingQwenGuardEmitter, AdapterSwitchingQwenGuardEmitter]:
    """Load Q_sys and Q_dom as simultaneous removable descendants of one base."""
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_root = Path(model_root).resolve(strict=True)
    training_root = Path(training_root).resolve(strict=True)
    base = Path(base_model).resolve(strict=True)
    identities = {
        role: _guard_identity_from_artifacts(
            role,
            model_root / role,
            training_root / role / "face_manifest.json",
            allow_unqualified=allow_unqualified,
        )
        for role in ("Q_sys", "Q_dom")
    }
    if identities["Q_sys"].checkpoint_sha256 == identities["Q_dom"].checkpoint_sha256:
        raise ValueError("resident guards must have distinct adapter weights")
    if identities["Q_sys"].training_manifest_sha256 == identities["Q_dom"].training_manifest_sha256:
        raise ValueError("resident guards must have distinct training manifests")

    tokenizer = AutoTokenizer.from_pretrained(str(base), local_files_only=local_files_only)
    frozen_base = AutoModelForCausalLM.from_pretrained(
        str(base),
        local_files_only=local_files_only,
        device_map=device_map,
        dtype="auto",
    )
    model = PeftModel.from_pretrained(
        frozen_base,
        str(model_root / "Q_sys"),
        adapter_name="Q_sys",
        is_trainable=False,
    )
    model.load_adapter(
        str(model_root / "Q_dom"),
        adapter_name="Q_dom",
        is_trainable=False,
    )
    model.eval()
    lock = threading.RLock()
    emitters = tuple(
        AdapterSwitchingQwenGuardEmitter(
            identities[role],
            model,
            tokenizer,
            adapter_name=role,
            adapter_lock=lock,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            max_input_tokens=max_input_tokens,
            max_page_reads=max_page_reads,
            max_generation_seconds=max_generation_seconds,
        )
        for role in ("Q_sys", "Q_dom")
    )
    return emitters  # type: ignore[return-value]

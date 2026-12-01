"""PIE actuation bridge v0.1.

Closes the missing transition

    A_t^{known-needed} -> A_t^{executed} -> R_t -> demand_{t+1}

FailureReintegrate already emits `next_action_class`. Nothing consumed it.
This bridge routes that class to the seated main tool surface, executes it
where the surface's authoritative script is the operator ring, and returns a
receipt whose text re-enters the next demand.

No primitive is defined here. Routing is resolved by running the repository's
own `tools/run_main_*_tool_v0_*.py` surface emitters and reading their
declared `authoritative_scripts`. FailureReintegrate's own witness cluster
names `run_main_sort_tool` and `run_main_null_aperture_tool` as its
continuations, which is why the separator and witness classes route there.

Execution split:

- surfaces whose authoritative script is `operators/pie_main_operator_v1_9.py`
  (Sort_2) run inline on the ring;
- every other surface returns a dispatch request naming the exact seated
  script, so an unexecuted class is a named seat rather than a silent skip.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


PIE_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = PIE_ROOT / "tools"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"
RUN_DIR = PIE_ROOT / "runs" / "pie_actuation_bridge_v0_1"

# The translator's own ambiguity trigger. Text this bridge feeds back into the
# demand is audited against it: an ambiguity token in generated text
# re-asserts missing_separator on the next pass whatever was executed.
AMBIGUITY_RE = re.compile(r"\b(or|maybe|perhaps|either)\b", re.IGNORECASE)

# action class -> main tool surface symbol.
# Each mapping is read off the surface's own declared direct_read.
ACTION_SURFACE: dict[str, str] = {
    # The separator parent is the Y=separator face of PrimitiveGenerator;
    # Sort_2 remains the descendant surface that partitions survivors once the seat exists.
    "separator_generation": "PrimitiveGenerator",
    "separator_search": "Sort_2",
    "seat_recovery": "Sort_2",
    "operator_refinement": "CoreMechanismPullUp",
    "operator_rebinding": "CoreMechanismPullUp",
    # NullAperture is FailureReintegrate's other declared continuation.
    "witness_search": "NullAperture",
    "zero_event_residue_test": "NullAperture",
    "observation_contract_repair": "NullAperture",
    # Abstract_Y traces a lived object back to its generator seat.
    "operator_derivation": "Abstract_Y",
    # CoreUpdate owns frozen parent -> minimal change -> self-audit -> promote.
    "operator_compile_audit": "CoreUpdate",
    # LawBreak stresses a claimed law face by lawful variation.
    "invariant_family_audit": "LawBreak",
    # UnoReverso recovers an earlier missing face through later realization.
    "bridge_recovery": "UnoReverso",
    "ledger_recovery": "Pullback_tau",
    "symbol_scrub_rerun": "Scrub",
    # CompareRecoverably owns chart, transport, quotient, then subtraction.
    "metric_repair": "CompareRecoverably",
    "close": "Close_one",
    # Carry and inline repair stay inside FailureReintegrate's own cluster.
    "carry_external_pressure": "FailureReintegrate",
    "inline_fix": "FailureReintegrate",
}

# Action classes that share a surface but are not the same operation. These
# are the separators Sort must preserve: routing them together is a lawful
# quotient of the dispatch target, never of the operation itself.
SURFACE_INTERNAL_SEPARATORS: dict[str, str] = {
    "separator_generation": "derive the operator that partitions surviving classes",
    "separator_search": "partition surviving classes",
    "seat_recovery": "seat a named missing role",
    "operator_refinement": "extend an existing operator on the same seat",
    "operator_rebinding": "bind an existing capability to the active local realization",
    "witness_search": "obtain an absent witness",
    "zero_event_residue_test": "test an apparent zero for event residue",
    "observation_contract_repair": "tighten measurement semantics",
    "bridge_recovery": "recover readout face back to operative body",
    "ledger_recovery": "recover event/update ledger ordering",
    "carry_external_pressure": "carry without compiling as mechanism",
    "inline_fix": "repair inline when residue type is preserved",
    "close": "close the current face when no typed obstruction remains",
}

# The face each action class occupies, read as (relation, position).
#
#     T(w) = ( rho(w), tau(w) )
#     rho in {valere, equivalentia, esse}      relation, in the lexeme
#     tau in {+1, 0, -1}                       position: Pi X Pi, I_X, Q X Q
#
# Keyed by site, never by token. A word like "class" or "state" carries a
# different face at every occurrence, so translating the token would force a
# choice among its faces and discard the rest -- the same quotient that made
# the labels ambiguous to begin with. The token stays exactly as it is; the
# face rides alongside it, the way SURFACE_INTERNAL_SEPARATORS already carries
# the operation alongside the shared dispatch verb.
#
# Every entry here is read off that map's seated role text and nothing else. An
# action class with no seated role text gets no face, and the absence is emitted
# as residue rather than filled in by inference.
SURFACE_INTERNAL_FACES: dict[str, tuple[str, int]] = {
    # "derive the operator that partitions surviving classes" -- the acting operator
    "separator_generation": ("valere", 1),
    # "partition surviving classes" -- the partition is the interface itself
    "separator_search": ("equivalentia", 0),
    # "seat a named missing role" -- places into the selected block
    "seat_recovery": ("valere", 1),
    "operator_refinement": ("valere", 1),
    "operator_rebinding": ("equivalentia", 0),
    # "obtain an absent witness" -- the witness holds or it does not
    "witness_search": ("esse", -1),
    # "test an apparent zero for event residue" -- the null aperture
    "zero_event_residue_test": ("esse", 0),
    # "tighten measurement semantics" -- comparison, not force
    "observation_contract_repair": ("equivalentia", 0),
    # "recover readout face back to operative body" -- the forced-upon, recovered
    "bridge_recovery": ("valere", -1),
    # "recover event/update ledger ordering" -- ordering is a comparison
    "ledger_recovery": ("equivalentia", -1),
    # "carry without compiling as mechanism" -- held in the discarded block
    "carry_external_pressure": ("valere", -1),
    # "repair inline when residue type is preserved" -- acts in the selected block
    "inline_fix": ("valere", 1),
    "close": ("esse", 1),
}

TAU_BLOCK: dict[int, str] = {1: "Pi X Pi", 0: "I_X", -1: "Q X Q"}


def surface_internal_face(action_class: str) -> tuple[str, int] | None:
    """The (relation, position) pair for one site, or None if not seated."""
    return SURFACE_INTERNAL_FACES.get(action_class)


def unfaced_action_classes(action_classes: Iterable[str]) -> list[str]:
    """Sites carrying no seated face. Named as obligations, never inferred."""
    return sorted(
        action_class
        for action_class in set(action_classes)
        if action_class not in SURFACE_INTERNAL_FACES
    )


_SURFACE_CACHE: dict[str, dict[str, Any]] | None = None
_SORT_CACHE: dict[str, Any] | None = None


def load_failure_action_classes() -> dict[str, str]:
    """obstruction -> action class, read from the seated FailureReintegrate tool."""
    path = TOOLS_DIR / "run_failure_reintegrate_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_failure_reintegrate_v0_1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load FailureReintegrate from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return dict(module.ACTION_CLASS)


def load_operator():
    spec = importlib.util.spec_from_file_location(OPERATOR_PATH.stem, OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load main operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV22


OPERATOR = load_operator()


def load_tool_surfaces() -> dict[str, dict[str, Any]]:
    """Run the seated main tool emitters and index them by tool symbol.

    The emitters print their surface at module scope, so stdout is captured
    rather than reimplemented here.
    """
    global _SURFACE_CACHE
    if _SURFACE_CACHE is not None:
        return _SURFACE_CACHE

    surfaces: dict[str, dict[str, Any]] = {}
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    for path in sorted(TOOLS_DIR.glob("run_main_*_tool_v0_*.py")):
        buffer = io.StringIO()
        spec = importlib.util.spec_from_file_location(f"surface_{path.stem}", path)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        try:
            with contextlib.redirect_stdout(buffer):
                spec.loader.exec_module(module)
            surface = json.loads(buffer.getvalue())
        except Exception:  # a broken surface must not take the loop down
            continue
        key = str(surface.get("tool", path.stem))
        # later versions of the same tool win
        if key not in surfaces or path.stem > surfaces[key].get("_source", ""):
            surface["_source"] = path.stem
            surfaces[key] = surface
    _SURFACE_CACHE = surfaces
    return surfaces


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def runs_on_ring(surface: dict[str, Any]) -> bool:
    return any("pie_main_operator" in str(item) for item in surface.get("authoritative_scripts", []))


# --------------------------------------------------------------------------
# Sort runs before dispatch. The routing table is a quotient of the action
# classes by dispatch target, so it has to pass Sort_2 first: same-operation
# classes grouped, real separators preserved, ancestry carried, residue kept.
# --------------------------------------------------------------------------


def sort_action_surface() -> dict[str, Any]:
    """Sort the action classes onto surfaces before anything is executed."""
    global _SORT_CACHE
    if _SORT_CACHE is not None:
        return _SORT_CACHE

    surfaces = load_tool_surfaces()
    obstruction_to_action = load_failure_action_classes()

    groups: dict[str, list[str]] = {}
    for action_class, tool in sorted(ACTION_SURFACE.items()):
        groups.setdefault(tool, []).append(action_class)

    same_operation_classes = [
        f"{tool}::{'+'.join(members)}" for tool, members in sorted(groups.items())
    ]
    # Every class carrying its own target role is a real separator and may not
    # be collapsed into its surface-mate.
    real_separators = [
        f"{action_class}::{role}"
        for action_class, role in sorted(SURFACE_INTERNAL_SEPARATORS.items())
        if action_class in ACTION_SURFACE
    ]
    ancestry_edges = [
        f"{obstruction}->{action_class}"
        for obstruction, action_class in sorted(obstruction_to_action.items())
    ] + [
        f"{action_class}->{tool}" for action_class, tool in sorted(ACTION_SURFACE.items())
    ]
    unrouted = sorted(set(obstruction_to_action.values()) - set(ACTION_SURFACE))
    unresolved_surfaces = sorted(
        {tool for tool in ACTION_SURFACE.values() if tool not in surfaces}
    )
    carried_residue = [f"{name}_surface_unseated" for name in unrouted]
    carried_residue += [f"{tool}_surface_not_emitting" for tool in unresolved_surfaces]

    phase = OPERATOR.runtime_sort_phase(
        same_operation_classes,
        real_separators,
        ancestry_edges,
        carried_residue,
    )

    _SORT_CACHE = {
        "schema": "pie_actuation_sort_v0_1",
        "same_operation_classes": same_operation_classes,
        "real_separators": real_separators,
        "ancestry_edges": ancestry_edges,
        "carried_residue": carried_residue,
        "sort_read": clean(getattr(phase, "typed_read", "")),
        "routed_class_count": len(ACTION_SURFACE),
        "obstruction_class_count": len(obstruction_to_action),
        "coverage_complete": not unrouted,
        "closure": "ACCEPTED" if not carried_residue else "ACCEPTED_WITH_RESIDUE",
    }
    return _SORT_CACHE


# --------------------------------------------------------------------------
# argument recovery: every argument is read off the translation receipt
# --------------------------------------------------------------------------


def candidate_reads(translation_receipt: dict[str, Any]) -> list[dict[str, Any]]:
    form = translation_receipt.get("translation_form", {})
    return list(form.get("declared_input_cards", []))


def unseated_fields(translation_receipt: dict[str, Any]) -> list[str]:
    form = translation_receipt.get("translation_form", {})
    return [
        clean(row.get("field_id"))
        for row in form.get("domain_fields", [])
        if row.get("state") not in {"SEATED", "EXTERNALLY_SEATED"}
    ]


def language_reached_fields(translation_receipt: dict[str, Any]) -> list[str]:
    """Owed seats the prose arrived at without filling.

    unseated_fields counts everything not SEATED or EXTERNALLY_SEATED, which is
    the correct total but collapses two states: a seat the demand named and a
    seat nothing has touched. Both are still owed, so the total is right and
    unchanged; reporting only the total is what discarded the one quantity that
    moves with the demand.
    """
    form = translation_receipt.get("translation_form", {})
    return [
        clean(row.get("field_id"))
        for row in form.get("domain_fields", [])
        if row.get("state") == "PARTIAL_REQUIRES_CONFIRMATION"
    ]


def vote_signature(read: dict[str, Any]) -> tuple[str, ...]:
    return tuple(sorted(read.get("role_votes", {})))


def same_operation_pair(reads: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Two clauses the translator cannot tell apart by role vote alone."""
    for index, left in enumerate(reads):
        for right in reads[index + 1 :]:
            if vote_signature(left) == vote_signature(right):
                return left, right
    return None


# Witness probes over a clause read: the faces a separator may use.
# `input_id` is deliberately excluded. It differs for every pair, so it would
# report a separation between any two clauses; a witness that separates
# everything separates nothing and would manufacture a false separator.
WITNESS_PROBES: dict[str, Any] = {
    "authority_state": lambda read: clean(read.get("authority_state")),
    "vote_count": lambda read: len(read.get("role_votes", {})),
    "vote_weight": lambda read: tuple(sorted(read.get("role_votes", {}).items())),
}


# --------------------------------------------------------------------------
# ring execution (Sort_2)
# --------------------------------------------------------------------------


def carrier_ancestry(binding: dict[str, Any] | None) -> list[str]:
    """Ancestry edges that exist only because a support is seated."""
    if not binding or not binding.get("seated"):
        return []
    law = clean(binding.get("law_id")) or "carrier"
    face = binding.get("face", {})
    edges = [f"{law}->support_{cell}" for cell in face.get("support", [])[:6]]
    edges += [f"support_{a}->contact_{b}" for a, b in face.get("contact", [])[:4]]
    return edges


def carrier_residue(binding: dict[str, Any] | None) -> list[str]:
    if not binding or not binding.get("seated"):
        return ["carrier_unseated_no_shared_support"]
    return list(binding.get("carried_residue", []))


def execute_sort_2(
    translation_receipt: dict[str, Any],
    action_class: str,
    binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reads = candidate_reads(translation_receipt)
    missing = unseated_fields(translation_receipt)
    reached = language_reached_fields(translation_receipt)
    untouched = [name for name in missing if name not in reached]
    pair = same_operation_pair(reads)
    if not missing:
        seat_read = "every domain field on this face is seated"
    else:
        # Name the untouched seat first; a reached one already carries clause
        # text and is further along even though both are still owed.
        first = (untouched or missing)[0]
        seat_read = f"first unseated role is {first}, with {len(missing)} seat(s) still owed"
        if reached:
            seat_read += f"; {len(reached)} reached by this demand: {', '.join(reached)}"

    # seat_recovery asks which role is missing, not which classes survive.
    if action_class == "seat_recovery":
        return {
            "primitive": "runtime_sort_phase",
            "executed": bool(missing),
            "finding": f"sort read the seat ledger over {len(reads)} admitted clause(s): {seat_read}",
            "unseated_fields": missing,
            "closure": "OPEN_CARRIED" if missing else "ACCEPTED",
            "carried_residue": [f"{name}_unseated" for name in missing[:4]]
            + carrier_residue(binding),
        }

    if not reads:
        # No admitted clause means nothing was sorted. Reporting "no separator
        # owed" here would close on an empty read.
        return {
            "primitive": "runtime_sort_phase",
            "executed": False,
            "finding": "sort found no admitted clause on this face, so no separator question was posed",
            "separator_found": False,
            "closure": "OPEN_CARRIED",
            "carried_residue": ["no_admitted_clause_to_sort"] + [f"{name}_unseated" for name in missing[:3]],
        }

    if pair is None:
        sort_phase = OPERATOR.runtime_sort_phase(
            [clean(read.get("input_id")) for read in reads],
            [],
            [f"demand->{clean(read.get('input_id'))}" for read in reads]
            + carrier_ancestry(binding),
            tuple(missing[:4]) + tuple(carrier_residue(binding)),
        )
        return {
            "primitive": "runtime_sort_phase",
            "executed": True,
            "finding": (
                f"sort admitted {len(reads)} clause(s), each with a distinct role-vote signature, "
                "so no two candidates survive together and no separator is owed"
            ),
            "separator_found": True,
            "sort_read": clean(getattr(sort_phase, "typed_read", "")),
            "closure": "ACCEPTED_WITH_RESIDUE" if missing else "ACCEPTED",
            "carried_residue": [f"{name}_unseated" for name in missing[:4]],
        }

    left, right = pair
    names = [clean(left.get("input_id")), clean(right.get("input_id"))]
    # operator_equivalent applies the comparator as a unary quotient map and
    # compares the images, so the role-vote signature is passed directly.
    result = OPERATOR.fiber_audit(
        left,
        right,
        comparator=vote_signature,
        witnesses=list(WITNESS_PROBES.values()),
    )
    separating = [name for name, probe in WITNESS_PROBES.items() if probe(left) != probe(right)]

    if result.separated:
        return {
            "primitive": "fiber_audit",
            "executed": True,
            "finding": (
                f"fiber audit separated {names[0]} from {names[1]} on witness "
                f"{', '.join(separating)}, so the surviving classes are partitioned"
            ),
            "separator_found": True,
            "separating_witnesses": separating,
            "compared": names,
            "operator_residue": clean(result.residue),
            "closure": "ACCEPTED_WITH_RESIDUE",
            "carried_residue": [f"fiber_identity_{names[0]}_{names[1]}_promoted_under_witness"],
        }
    return {
        "primitive": "fiber_audit",
        "executed": True,
        "finding": (
            f"fiber audit read {names[0]} and {names[1]} as indistinguishable under every seated witness"
        ),
        "separator_found": False,
        "separating_witnesses": [],
        "compared": names,
        "operator_residue": clean(result.residue),
        "closure": "OPEN_CARRIED",
        "carried_residue": [f"separator_absent_between_{names[0]}_and_{names[1]}"],
    }


def execute_separator_generator(
    translation_receipt: dict[str, Any],
    action_class: str,
    binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    kernel_path = TOOLS_DIR / "run_separator_generation_kernel_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_separator_generation_kernel_v0_1", kernel_path)
    if spec is None or spec.loader is None:
        return {
            "primitive": "separator_generation_kernel",
            "executed": False,
            "finding": f"cannot load separator generator kernel from {kernel_path}",
            "closure": "OPEN_CARRIED",
            "carried_residue": ["separator_generation_kernel_unloadable"],
        }
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    payload = module.generate_separator_kernel(translation_receipt, action_class)
    if binding and binding.get("seated"):
        carried = list(payload.get("carried_residue") or [])
        payload["carried_residue"] = carried + carrier_residue(binding)
    return payload


def execute_close_one(
    translation_receipt: dict[str, Any],
    action_class: str,
    binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    missing = unseated_fields(translation_receipt)
    residue_packet = translation_receipt.get("residue_packet")
    carried = carrier_residue(binding)
    request_aperture = translation_receipt.get("request_aperture") or {}
    aperture_id = clean(request_aperture.get("aperture_id"))
    bound_domain_id = clean(
        ((translation_receipt.get("translation_form") or {}).get("domain_binding") or {}).get("domain_id")
    )
    request_binding_required = bool(aperture_id)
    request_aperture_bound = (
        clean(request_aperture.get("status")) == "REQUEST_APERTURE_INSTANTIATED"
        and clean(request_aperture.get("closure_subject")) == aperture_id
        and bound_domain_id == aperture_id
    )
    admitted = (
        not missing
        and residue_packet is None
        and (not request_binding_required or request_aperture_bound)
    )
    if admitted:
        finding = "every requested seat is filled and the request-relative closure subject remains bound"
    elif request_binding_required and not request_aperture_bound:
        finding = "Close_one refused because the translation floor is not bound to its request aperture"
    else:
        finding = "Close_one remains outside its positive domain because a requested seat or typed obstruction is open"
    aperture_residue = (
        ["request_aperture_binding_mismatch"]
        if request_binding_required and not request_aperture_bound
        else []
    )
    return {
        "primitive": "Close_one",
        "executed": admitted,
        "finding": finding,
        "closure_subject": aperture_id or "legacy_translation_form",
        "request_aperture_bound": request_aperture_bound if request_binding_required else None,
        "closure": "ACCEPTED_WITH_RESIDUE" if admitted and carried else "ACCEPTED" if admitted else "OPEN_CARRIED",
        "carried_residue": carried if admitted else [
            *[f"{name}_unseated" for name in missing],
            *(list((residue_packet or {}).get("indicators") or {})),
            *aperture_residue,
            *carried,
        ],
    }


INLINE_EXECUTORS: dict[str, Any] = {
    "Sort_2": execute_sort_2,
    "PrimitiveGenerator": execute_separator_generator,
    "Close_one": execute_close_one,
}


def dispatch_request(surface: dict[str, Any], tool: str, action_class: str) -> dict[str, Any]:
    """A seated-but-not-run surface names its executable rather than skipping."""
    scripts = [str(item) for item in surface.get("authoritative_scripts", [])]
    dispatch = OPERATOR.positive_dispatch(action_class, bool(scripts))
    return {
        "primitive": f"{tool}::dispatch_request",
        "executed": False,
        "finding": (
            f"{action_class} routes to the seated {tool} surface; "
            f"its authoritative script is {Path(scripts[0]).name if scripts else 'unlisted'}"
        ),
        "authoritative_scripts": scripts,
        "dispatched": dispatch.dispatched,
        "reason": clean(dispatch.reason),
        "closure": "OPEN_CARRIED",
        "carried_residue": [f"{action_class}_awaiting_{tool}_run"],
    }


def actuate(
    action_class: str,
    translation_receipt: dict[str, Any],
    carrier_binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute one PIE-derived action class against the seated tool surface."""
    action_class = clean(action_class)
    surfaces = load_tool_surfaces()
    sort_payload = sort_action_surface()  # Sort_2 runs before any dispatch
    tool = ACTION_SURFACE.get(action_class)
    surface = surfaces.get(tool or "", {})

    if tool is None:
        payload: dict[str, Any] = {
            "primitive": "none",
            "executed": False,
            "finding": f"action class {action_class} has no seated main tool surface",
            "closure": "OPEN_CARRIED",
            "carried_residue": [f"{action_class}_surface_unseated"],
        }
    elif tool in INLINE_EXECUTORS:
        payload = INLINE_EXECUTORS[tool](translation_receipt, action_class, carrier_binding)
    else:
        payload = dispatch_request(surface, tool, action_class)

    delta = build_demand_delta(action_class, payload)
    ambiguity = sorted({hit.lower() for hit in AMBIGUITY_RE.findall(delta)})
    return {
        "schema": "pie_actuation_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "action_class": action_class,
        "routed_surface": tool or "none",
        "surface_direct_read": clean(surface.get("direct_read")),
        "operator_core_version": OPERATOR.core_version,
        "carrier_seated": bool((carrier_binding or {}).get("seated")),
        "carrier_law_id": clean((carrier_binding or {}).get("law_id")),
        "sort": sort_payload,
        "execution": payload,
        "demand_delta": delta,
        "ambiguity_tokens_emitted": ambiguity,
        "self_audit": "CLEAN" if not ambiguity else "AMBIGUITY_REEMITTED",
        "verdict": "ACTUATED" if payload.get("executed") else "ACTUATION_REFUSED",
    }


def build_demand_delta(action_class: str, payload: dict[str, Any]) -> str:
    """Text handed to the next pass. Must not re-arm the ambiguity trigger."""
    residue = payload.get("carried_residue") or []
    residue_text = f" Carried residue: {', '.join(residue)}." if residue else ""
    return (
        f"Executed {action_class} through {payload.get('primitive', 'none')}. "
        f"Result: {clean(payload.get('finding'))}.{residue_text}"
    )


def build_receipt(
    action_class: str,
    translation_receipt: dict[str, Any],
    carrier_binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return actuate(action_class, translation_receipt, carrier_binding)


def render_md(receipt: dict[str, Any]) -> str:
    execution = receipt["execution"]
    lines = [
        "# PIE actuation bridge v0.1",
        "",
        f"- action_class: `{receipt['action_class']}`",
        f"- routed_surface: `{receipt['routed_surface']}`",
        f"- primitive: `{execution.get('primitive')}`",
        f"- verdict: `{receipt['verdict']}`",
        f"- closure: `{execution.get('closure')}`",
        f"- self_audit: `{receipt['self_audit']}`",
        "",
        "## Direct read",
        "",
        "- A PIE-derived action class is routed to its seated main tool surface and executed there.",
        "- The resulting receipt text re-enters the next demand, so the loop reads its own execution.",
        "",
        "## Finding",
        "",
        f"- {execution.get('finding')}",
        "",
        "## Carried residue",
        "",
    ]
    lines.extend(f"- {item}" for item in (execution.get("carried_residue") or ["none"]))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Execute a PIE-derived next_action_class against the seated main tool surface."
    )
    parser.add_argument("--action-class", help="e.g. separator_search")
    parser.add_argument("--translation-receipt", help="path to a translation receipt json")
    parser.add_argument("--output", help="receipt json path")
    parser.add_argument("--list-surfaces", action="store_true", help="print the resolved routing table")
    args = parser.parse_args()

    if not args.list_surfaces and not args.action_class:
        parser.error("--action-class is required unless --list-surfaces is given")

    if args.list_surfaces:
        surfaces = load_tool_surfaces()
        table = {
            action: {
                "surface": tool,
                "on_ring": runs_on_ring(surfaces.get(tool, {})),
                "authoritative_scripts": surfaces.get(tool, {}).get("authoritative_scripts", []),
            }
            for action, tool in sorted(ACTION_SURFACE.items())
        }
        print(json.dumps(table, indent=2, ensure_ascii=False))
        return

    translation: dict[str, Any] = {}
    if args.translation_receipt:
        translation = json.loads(Path(args.translation_receipt).read_text(encoding="utf-8-sig"))

    receipt = build_receipt(args.action_class, translation)
    out = Path(args.output) if args.output else RUN_DIR / "pie_actuation_receipt_v0_1.json"
    write_json(out, receipt)
    (out.parent / "PIE_ACTUATION_BRIDGE_v0_1.md").write_text(render_md(receipt), encoding="utf-8")
    print(json.dumps({
        "action_class": receipt["action_class"],
        "routed_surface": receipt["routed_surface"],
        "primitive": receipt["execution"].get("primitive"),
        "verdict": receipt["verdict"],
        "self_audit": receipt["self_audit"],
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()

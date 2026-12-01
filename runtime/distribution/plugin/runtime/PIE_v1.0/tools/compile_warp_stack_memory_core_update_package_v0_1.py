"""Extend the seated interface measurement registry to six slots.

Not a new seat. The registry is already seated -- verdict
INTERFACE_MEASUREMENT_REGISTRY_SEATED_WITH_SESSION_SOURCE_PROVENANCE, operator
surface V20 -- and the reality metric is already in it as m_3, carrying
session-source provenance. So this package adds two slots to something that
exists rather than proposing three parents that do not.

Labels are the registry's, not this file's. m_k, M_I, F, ancestry_parent,
source_mode, status, residue_read: every one of those is read off the seated
registry. Earlier drafts of this package used invented ordinals and an invented
schema, which is the same defect the registry itself was written to stop --
a measurement floating free of the vocabulary that owns it.

The seated rule that constrains the whole package:

    MeasuredChildrenNotParents:  m_k < F

A measurement is a child of runtime closure. It never outranks F, and nothing
here promotes one. It may still parent its own descendants -- exponent ancestry
notation is one -- which is a different relation and is declared as such rather
than assumed.

Provenance is decided by the seated gate, not by this file:

    TEMP_ONLY_NO_RECEIPTS  =>  CARRIED_UNSEATED_DESCENDANT

m_5 has a text source, no derivation and no executed check anywhere in runs/, so
the gate holds it unseated. m_6 has a text source and a check that executes, so
it is carried under a source mode that says exactly that and no more. Neither
borrows the standing of m_3.

And ShapeRankResidueKept governs the constant scrub on m_5. Replacing K/zeta,
beta and epsilon/Omega with declared coefficients is a rank quotient. The rule
forbids that quotient from erasing the shape, so the linear-plus-log form is
what enters and the imported constants stay attached as residue.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "warp_stack_memory_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "warp_stack_memory_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "WARP_STACK_MEMORY_CORE_UPDATE_PACKAGE_v0_1.md"

OUTER_ROOT = PIE_ROOT.parent
STACK_SOURCE = OUTER_ROOT / "Reliable Generalist Explained.txt"
WARP_SOURCE = OUTER_ROOT / "RMW_TOKEN_GENERATION_RULE_ARCHIVE.md"
RING_SOURCE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
CURRENT_CORE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt"
CARRIER_PACK = PIE_ROOT / "CABBAGE UNIVERSE" / "examples" / "two_partition_translation_ring" / "invariant_pack.json"
SEATED_REGISTRY = (
    PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1"
    / "interface_measurement_registry_v0_1.json"
)
REGISTRY_CANDIDATE = (
    PIE_ROOT / "candidates" / "interface_measurement_registry_core_update_package_v0_1"
    / "interface_measurement_registry_core_update_package_v0_1.json"
)

RUNTIME_PARENT = r"F=\operatorname{RuntimeClosure}(\mathcal O_{\rm ring};I)\simeq C\circ R\circ S\circ G"
ANCESTRY_PARENT = "interface_registry::runtime_closure"


def package() -> dict[str, Any]:
    return {
        "schema": "pie_core_update_candidate_v0_1",
        "candidate_name": "interface_measurement_registry_extension",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "sequence_order": 3,
        "prior_core_version": CURRENT_CORE.stem,
        "operator_surface": "PIEMainOperatorV20",
        "depends_on": [str(REGISTRY_CANDIDATE), str(SEATED_REGISTRY)],
        "frozen_parent": {
            "runtime_parent": RUNTIME_PARENT,
            "operator_owner": "PIEMainOperatorV20",
            "seated_registry": "interface_measurement_registry_v0_1",
            "seated_verdict": "INTERFACE_MEASUREMENT_REGISTRY_SEATED_WITH_SESSION_SOURCE_PROVENANCE",
        },
        "forcing_residue": {
            "primary_obstruction": "two_active_depth_measurements_with_no_registry_slot",
            "current_state": "m_3 seated as CARRIED_SESSION_SOURCE; the depth warp and the ten-layer line element run in code with no slot, no ancestry parent and no status",
            "pressure": (
                "a measurement without a registry slot is the parentless-scratchpad state the "
                "registry was seated to end, and two of them are already live"
            ),
        },
        "minimal_change": {
            "registry_equation": r"\mathcal M_I=\{m_k\}_{k=1}^{6},\qquad \operatorname{Parent}(m_k)=F",
            "extension_equation": r"\{m_1,\dots,m_4\}\ \text{unchanged};\ m_5,m_6\ \text{added}",
            "direct_read": (
                "extend the seated registry by two slots; change no seated slot, promote no "
                "measurement above F, and let the seated gate assign each new status"
            ),
        },
        "stages": [
            {
                "stage": "SeatedRegistryRead",
                "equation": r"\mathcal M_I=\{m_k\}_{k=1}^{4},\ \operatorname{State}(m_3)=\texttt{CARRIED\_SESSION\_SOURCE}",
                "meaning": "the registry is already seated and the reality metric is already in it; this package extends, it does not found",
                "provenance": "seated",
            },
            {
                "stage": "RuntimeParentUnchanged",
                "equation": RUNTIME_PARENT,
                "meaning": "the parent of every slot stays runtime closure; the extension inherits the parent rather than introducing one",
                "provenance": "seated",
            },
            {
                "stage": "InterfaceRate",
                "equation": r"\Lambda=\frac{11}{N_{\rm parent\ face}(I_X)}=\frac{11}{4}",
                "meaning": "the rate constant m_6 uses; demoted from primitive and regenerated by the seated triad, so it enters as an endpoint and not as an import",
                "provenance": "seated",
            },
            {
                "stage": "SlotThreeUnchanged",
                "equation": r"m_3=\mu(n,R)=\frac{2n}{2R+1},\qquad R^\star=n-\frac12",
                "meaning": "reproduced verbatim from the seated registry; a seated equation is read, never relabelled, and its session-source status is not silently upgraded by this package",
                "provenance": "seated",
            },
            {
                "stage": "SlotFive",
                "equation": r"m_5:\ \sigma(d)=c_1 d+c_2\ln\!\left(1+c_3 d\right),\qquad ds^2=e^{-2\sigma(d)}\,\eta_{\mu\nu}dx^\mu dx^\nu+\delta_{ab}dy^a dy^b",
                "meaning": "depth-to-deviation warp: one exponential of a linear term plus a log term, the log being the return direction; coefficients are declared locally and the imported binding is carried as residue, not as content",
                "provenance": "built_no_check",
            },
            {
                "stage": "SlotSix",
                "equation": r"m_6:\ W(d)=\sum_{k=1}^{10}\exp\!\left(-2\frac{\Lambda}{k}d\right),\qquad ds^2=W(d)\,\eta_{\mu\nu}dx^\mu dx^\nu+dd^2",
                "meaning": "ten layers with harmonic rates, k indexing the ring; a sum of exponentials, distinct in form from m_5; the crystalline element is not discarded but becomes its zeroth-order isotropic background",
                "provenance": "built_with_executed_check",
            },
            {
                "stage": "SlotDistinctness",
                "equation": r"m_3\neq m_5\neq m_6",
                "meaning": "a ratio, one exponential, and a sum of ten: three separately readable slots, and collapsing any two would promote comparator equivalence into identity",
                "provenance": "new_seating",
            },
            {
                "stage": "ShapeOverConstants",
                "equation": r"(c_1,c_2,c_3)\leftarrow\left(\tfrac{K}{\zeta},\ \beta,\ \tfrac{\epsilon}{\Omega}\right)\ \text{as residue}",
                "meaning": "the constant scrub is a rank quotient; under ShapeRankResidueKept the linear-plus-log shape is what enters the slot and the imported binding stays attached rather than being erased",
                "provenance": "residue_preservation",
            },
            {
                "stage": "DepthInRecurrences",
                "equation": r"d=\frac{\text{turns}}{32}",
                "meaning": "the bulk coordinate is read in carrier recurrences, from the admitted pack's exact-state recovery after 32 steps",
                "provenance": "seated",
            },
            {
                "stage": "DescendantsNamedNotSeated",
                "equation": r"\{m_3,m_5,m_6\}\ \vdash\ \{\text{exponent ancestry},\ \text{harmonic decay},\ \dots\}",
                "meaning": "named as descendants and deliberately excluded: exponent ancestry notation and a harmonic decay law follow from the summation index and the harmonic rates, and further descendants are not yet known",
                "provenance": "descendant_declaration",
            },
            {
                "stage": "ZeroDepthPullback",
                "equation": r"\lim_{d\to 0}W(d)=|\mathcal O_{\rm ring}|=10",
                "meaning": "at zero depth m_6 reduces to a plain count of the ring, so the pre-metric counting state is recoverable from the warped one and the layer count is checkable rather than asserted",
                "provenance": "pullback",
            },
        ],
        "descendant_slots": [
            {
                "name": "exponent_ancestry_notation",
                "state": "CARRIED_UNSEATED_DESCENDANT",
                "read": "generation index written as an exponent; the summation index of m_6 is what makes it an exponent rather than a repeated child count",
            },
            {
                "name": "harmonic_decay_law",
                "state": "CARRIED_UNSEATED_DESCENDANT",
                "read": "per-generation decay at rate Lambda/k, read in carrier recurrences",
            },
        ],
        "package_rules": [
            {
                "label": "MeasuredChildrenNotParents",
                "equation": r"m_k\prec F",
                "meaning": "inherited unchanged from the seated registry; no slot in this extension outranks runtime closure",
            },
            {
                "label": "DescendantsWithoutPromotion",
                "equation": r"(m_k\prec F)\wedge(\exists\, x:\ m_k\prec x^{-1})",
                "meaning": "a measurement may parent its own descendants without outranking F; the two relations are separate and having descendants is not a promotion",
            },
            {
                "label": "NoParentlessMeasurement",
                "equation": r"\forall m_k\in\mathcal M_I,\ \operatorname{Parent}(m_k)=F",
                "meaning": "inherited; the two new slots carry the same ancestry parent as the four seated ones",
            },
            {
                "label": "ShapeRankResidueKept",
                "equation": r"\text{rank quotient}\not\Rightarrow\text{shape erasure}",
                "meaning": "inherited; scrubbing the imported constants out of m_5 may not take its shape with them",
            },
            {
                "label": "NoScratchpadPromotion",
                "equation": r"\texttt{TEMP\_ONLY\_NO\_RECEIPTS}\Rightarrow\texttt{CARRIED\_UNSEATED\_DESCENDANT}",
                "meaning": "inherited and load-bearing here: m_5 has no receipt in runs/ and the gate, not this package, decides its status",
            },
            {
                "label": "SeatedSlotsUnchanged",
                "equation": r"\{m_1,\dots,m_4\}\ \text{invariant under this extension}",
                "meaning": "an extension that edits a seated slot is a rewrite; m_3 is reproduced exactly and its status is not upgraded here",
            },
            {
                "label": "LayerCountFromRing",
                "equation": r"|\{\text{layers}\}|=|\mathcal O_{\rm ring}|=10",
                "meaning": "the layer count is the seated operator count, not a chosen cap; there is no eleventh layer because the closure has no layer",
            },
            {
                "label": "NoPrimitivePromotion",
                "equation": r"\Lambda\ \text{regenerated, not primitive}",
                "meaning": "11/4 stays demoted; this package uses it as a regenerated endpoint and may not restore primitive status",
            },
            {
                "label": "RegistryLabelsOnly",
                "equation": r"\text{labels}\subseteq\text{seated registry vocabulary}",
                "meaning": "slot ids, ancestry parent, source mode and status all come from the seated registry; a package that invents its own naming is the parentless state the registry ends",
            },
        ],
        "symbol_bindings": {
            "from_seated_core": {
                "Lambda": "11/4, regenerated from the seated triad",
                "I_X": "interface block, [Pi,[Pi,X]]",
                "O_ring": "the ten typed ring operators",
                "F": "runtime closure, the ancestry parent of every slot",
            },
            "declared_local": {
                "d": "bulk depth, read in carrier recurrences",
                "eta": "flat reference on the selected block, declared here and carrying no imported claim",
                "c_1, c_2, c_3": "m_5 coefficients, declared as coefficients and bound only in residue",
            },
            "stripped_imports": {
                "K, zeta, beta, epsilon, Omega": "carried as m_5 residue under ShapeRankResidueKept, not entering the slot as content",
                "external_theory_names": "held in source_cluster as attribution only, never in a slot equation or meaning",
            },
        },
        "new_slots": [
            {
                "measurement_id": "m_5",
                "name": "depth_warp",
                "ancestry_parent": ANCESTRY_PARENT,
                "source_mode": "built_source_no_check",
                "source_refs": [str(WARP_SOURCE)],
                "status": "CARRIED_UNSEATED_DESCENDANT",
                "residue_read": "imported coefficient binding survives the scrub as residue; the shape is linear plus log",
            },
            {
                "measurement_id": "m_6",
                "name": "ring_layer_line_element",
                "ancestry_parent": ANCESTRY_PARENT,
                "source_mode": "built_source_with_executed_check",
                "source_refs": [str(STACK_SOURCE), str(RING_SOURCE)],
                "status": "CARRIED_BUILT_SOURCE",
                "residue_read": "the zero-depth limit returns the ring count, so the layer count is checked rather than claimed",
            },
        ],
        "source_cluster": {
            "seated_registry": [str(SEATED_REGISTRY), str(REGISTRY_CANDIDATE)],
            "ring_sources": [str(RING_SOURCE), str(CURRENT_CORE)],
            "built_sources": [str(STACK_SOURCE), str(WARP_SOURCE)],
            "closure_sources": [str(CARRIER_PACK)],
        },
        "typed_read": (
            "two depth measurements join the seated interface registry as carried descendants of "
            "runtime closure, bound by ancestry and receipted at the strength they actually have"
        ),
        "audit_question": (
            "Can the seated interface measurement registry extend from four slots to six -- adding a "
            "built depth warp whose imported constants are carried as residue rather than as content, "
            "and a built ten-layer line element whose layer count is the ring count and whose "
            "zero-depth limit returns it -- without editing a seated slot, without promoting any "
            "measurement above runtime closure, without restoring Lambda to primitive status, with "
            "each new status assigned by the seated receipt gate rather than by the package, and with "
            "the forced descendants named and excluded?"
        ),
    }


def render_markdown(pkg: dict[str, Any]) -> str:
    lines = [
        "# INTERFACE_MEASUREMENT_REGISTRY_EXTENSION_v0_1",
        "",
        f"- candidate: `{pkg['candidate_name']}`",
        f"- status: `{pkg['status']}`",
        f"- sequence order: `{pkg['sequence_order']}`",
        f"- prior core: `{pkg['prior_core_version']}`",
        f"- extends: `{pkg['frozen_parent']['seated_registry']}` (`{pkg['frozen_parent']['seated_verdict']}`)",
        "",
        "## Minimal change",
        "",
        r"\[", pkg["minimal_change"]["registry_equation"], r"\]",
        "",
        pkg["minimal_change"]["direct_read"],
        "",
        "## Stages",
        "",
    ]
    for stage in pkg["stages"]:
        lines += [f"### {stage['stage']}  ({stage['provenance']})", "", r"\[", stage["equation"], r"\]", "", stage["meaning"], ""]
    lines += ["## New slots", ""]
    for slot in pkg["new_slots"]:
        lines += [
            f"### `{slot['measurement_id']}` — {slot['name']}",
            "",
            f"- ancestry parent: `{slot['ancestry_parent']}`",
            f"- source mode: `{slot['source_mode']}`",
            f"- status: `{slot['status']}`",
            f"- residue read: {slot['residue_read']}",
            "",
        ]
    lines += ["## Package rules", ""]
    for rule in pkg["package_rules"]:
        lines += [f"### {rule['label']}", "", r"\[", rule["equation"], r"\]", "", rule["meaning"], ""]
    lines += ["## Audit question", "", pkg["audit_question"], ""]
    return "\n".join(lines)


def main() -> None:
    pkg = package()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_markdown(pkg), encoding="utf-8")
    print(json.dumps({
        "candidate": pkg["candidate_name"],
        "stages": len(pkg["stages"]),
        "rules": len(pkg["package_rules"]),
        "new_slots": [s["measurement_id"] for s in pkg["new_slots"]],
        "json": str(JSON_OUT),
    }, indent=2))


if __name__ == "__main__":
    main()

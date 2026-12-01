from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_3.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


ResolutionDirectionResult = _BASE.ResolutionDirectionResult
DispatchResult = _BASE.DispatchResult
PIEMainOperatorV13 = _BASE.PIEMainOperatorV13


@dataclass(frozen=True)
class PrimitiveFamily:
    name: str
    target_role: str
    preserved_criterion: str
    allowed_variation: tuple[str, ...]
    exclusion_boundary: str
    recovery_contract: str
    minimality_read: str
    descendants: tuple[str, ...]
    absolute_primitive_denied: bool = True
    turtle_stable: bool = True


class PIEMainOperatorV14(PIEMainOperatorV13):
    core_version = "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE"
    legacy_core_version = PIEMainOperatorV13.core_version

    @staticmethod
    def primitive_family(
        name: str,
        target_role: str,
        preserved_criterion: str,
        allowed_variation: Sequence[str],
        exclusion_boundary: str,
        recovery_contract: str,
        minimality_read: str,
        descendants: Sequence[str],
    ) -> PrimitiveFamily:
        return PrimitiveFamily(
            name=name,
            target_role=target_role,
            preserved_criterion=preserved_criterion,
            allowed_variation=tuple(allowed_variation),
            exclusion_boundary=exclusion_boundary,
            recovery_contract=recovery_contract,
            minimality_read=minimality_read,
            descendants=tuple(descendants),
        )

    @classmethod
    def canonical_primitive_families(cls) -> tuple[PrimitiveFamily, ...]:
        return (
            cls.primitive_family(
                name="P_control_shell",
                target_role="route system pressure lawfully",
                preserved_criterion="Gamma_8 plus {A_in,A_out,A_up} stays informative while operator inventory grows",
                allowed_variation=(
                    "operator inventory",
                    "child turtle count",
                    "scientific content",
                    "lane identities",
                ),
                exclusion_boundary="trigger sprawl, chronology mistake, or negative guard accumulation",
                recovery_contract="recover the v0.28 shell read on the parent admissible domain",
                minimality_read="no smaller control description preserves broad pressure type plus resolution direction together",
                descendants=(
                    "trigger shell",
                    "positive dispatch",
                    "A_in",
                    "A_out",
                    "A_up",
                ),
            ),
            cls.primitive_family(
                name="P_compare",
                target_role="read unlike states together lawfully",
                preserved_criterion="embed, transport, readable face, then subtract",
                allowed_variation=(
                    "coordinates",
                    "quotient choices",
                    "host state",
                    "payload type",
                ),
                exclusion_boundary="subtraction before transport or failure to admit a common readable chart",
                recovery_contract="recover comparator apparatus and same-same readable compare receipts",
                minimality_read="no smaller compare cut preserves lawful subtraction plus carried non-comparability",
                descendants=(
                    "comparator apparatus",
                    "same-same chart",
                    "typed debt D_ab",
                    "transport audit",
                ),
            ),
            cls.primitive_family(
                name="P_higher_order",
                target_role="read local susceptibility after lawful admission",
                preserved_criterion="second variation only on an admitted readable chart",
                allowed_variation=(
                    "local action",
                    "branch structure",
                    "sector weights",
                    "eigenmode basis",
                ),
                exclusion_boundary="Hessian before admission or without typed witness conditions",
                recovery_contract="recover transported Hessian compare as descendant of lawful compare state",
                minimality_read="no smaller higher-order cut preserves admitted chart plus lawful curvature read",
                descendants=(
                    "Delta H",
                    "mode susceptibility",
                    "branch tracking",
                    "same-same Hessian compare",
                ),
            ),
            cls.primitive_family(
                name="P_external_witness",
                target_role="use outside pressure without granting constructive authority",
                preserved_criterion="witness may expose mismatch; mechanism promotes only if it survives witness deletion",
                allowed_variation=(
                    "witness domain",
                    "observable stream",
                    "fit family",
                    "pressure severity",
                ),
                exclusion_boundary="witness redesigns owner or semantic label steers dispatch",
                recovery_contract="recover derive-vs-carry behavior on sky, Fermi, and other witness lanes",
                minimality_read="no smaller witness rule preserves both informative damage and constructive restraint",
                descendants=(
                    "A_out",
                    "Fermi gate",
                    "sky pressure",
                    "externalization gate",
                ),
            ),
            cls.primitive_family(
                name="P_owner_vocabulary",
                target_role="type one owner over several jointly earned descendants",
                preserved_criterion="common-parent pressure compresses several seated descendants into one lawful owner request",
                allowed_variation=(
                    "which descendants are co-owned",
                    "lane identity",
                    "research domain",
                ),
                exclusion_boundary="no shared owner pressure or vocabulary changes outcome-bearing distinctions",
                recovery_contract="recover the epoch 9 owner-vocabulary lift and its Fermi extension",
                minimality_read="no smaller owner description spans the earned descendants without dropping one",
                descendants=(
                    "owner vocabulary lift",
                    "owner description test",
                    "common ancestor request",
                ),
            ),
            cls.primitive_family(
                name="P_local_cut",
                target_role="construct primitive families themselves",
                preserved_criterion="local sufficiency plus recoverability plus turtle stability plus boundary plus minimality",
                allowed_variation=(
                    "target role Y",
                    "descendant family D_Y",
                    "criterion I_Y",
                ),
                exclusion_boundary="absolute primitive promotion",
                recovery_contract="recover the current primitive-family inventory from seated system history",
                minimality_read="no smaller meta-cut can distinguish lawful primitive roles from absolute-bottom language",
                descendants=(
                    "PrimitiveRoleNotObject",
                    "PrimitiveFamily",
                    "PrimitiveRecoverability",
                    "PrimitiveDemotion",
                ),
            ),
        )


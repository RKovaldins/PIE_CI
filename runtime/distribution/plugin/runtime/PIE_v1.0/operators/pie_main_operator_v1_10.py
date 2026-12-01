from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_9.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PIEMainOperatorV19 = _BASE.PIEMainOperatorV19
RuntimeClosureCycle = _BASE.RuntimeClosureCycle


@dataclass(frozen=True)
class ExternalAuthoritySeat:
    seat_id: str
    field_id: str
    seat_state: str
    accountable_organization: str
    competent_authorities: tuple[str, ...]
    lineage_claim: str
    typed_read: str
    provenance: tuple[str, ...]


@dataclass(frozen=True)
class InterfaceMeasurement:
    measurement_id: str
    name: str
    equation: str
    direct_read: str
    ancestry_parent: str
    source_mode: str
    source_refs: tuple[str, ...]
    status: str
    residue_read: str | None


@dataclass(frozen=True)
class InterfaceMeasurementRegistry:
    registry_id: str
    operator_surface: str
    runtime_parent: str
    operator_owner: str
    measurements: tuple[InterfaceMeasurement, ...]
    typed_read: str


class PIEMainOperatorV20(PIEMainOperatorV19):
    core_version = PIEMainOperatorV19.core_version
    legacy_operator_version = "PIEMainOperatorV19"
    runtime_owner_version = "APERTURE_INTERFACE_PROMOTION_OWNER_v0_1"

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        mapping = dict(PIEMainOperatorV19.operator_ownership_map())
        mapping.update(
            {
                "external_authority_seat": {
                    "operator_surface": "PIEMainOperatorV20",
                    "role": "live owner of externally seated authority seats that remain claimed by ancestry",
                },
                "interface_measurement_registry": {
                    "operator_surface": "PIEMainOperatorV20",
                    "role": "live owner of carried interface-measurement descendants under runtime closure",
                },
            }
        )
        return mapping

    @classmethod
    def external_authority_seat(
        cls,
        *,
        accountable_organization: str,
        competent_authorities: Sequence[str],
        lineage_claim: str,
        provenance: Sequence[str],
    ) -> ExternalAuthoritySeat:
        return ExternalAuthoritySeat(
            seat_id="seat__domain__competent_authority",
            field_id="competent_authority",
            seat_state="EXTERNALLY_SEATED",
            accountable_organization=accountable_organization,
            competent_authorities=tuple(competent_authorities),
            lineage_claim=lineage_claim,
            typed_read=(
                "the authority seat is filled by an external accountable owner that remains claimed by ancestry; "
                "the system does not forge internal authority to close the hole"
            ),
            provenance=tuple(provenance),
        )

    @classmethod
    def live_authority_prefill(
        cls,
        *,
        accountable_organization: str,
        competent_authorities: Sequence[str],
        lineage_claim: str,
        provenance: Sequence[str],
    ) -> dict[str, Any]:
        seat = cls.external_authority_seat(
            accountable_organization=accountable_organization,
            competent_authorities=competent_authorities,
            lineage_claim=lineage_claim,
            provenance=provenance,
        )
        return {
            "seat_state": seat.seat_state,
            "accountable_authority": seat.accountable_organization,
            "competent_authorities": list(seat.competent_authorities),
            "lineage_claim": seat.lineage_claim,
            "provenance": list(seat.provenance),
        }

    @classmethod
    def interface_measurement(
        cls,
        *,
        measurement_id: str,
        name: str,
        equation: str,
        direct_read: str,
        ancestry_parent: str,
        source_mode: str,
        source_refs: Sequence[str],
        status: str = "CARRIED_SESSION_SOURCE",
        residue_read: str | None = None,
    ) -> InterfaceMeasurement:
        return InterfaceMeasurement(
            measurement_id=measurement_id,
            name=name,
            equation=equation,
            direct_read=direct_read,
            ancestry_parent=ancestry_parent,
            source_mode=source_mode,
            source_refs=tuple(source_refs),
            status=status,
            residue_read=residue_read,
        )

    @classmethod
    def interface_measurement_registry(
        cls,
        *,
        registry_id: str,
        measurements: Sequence[InterfaceMeasurement],
    ) -> InterfaceMeasurementRegistry:
        return InterfaceMeasurementRegistry(
            registry_id=registry_id,
            operator_surface="PIEMainOperatorV20",
            runtime_parent=r"F=\operatorname{RuntimeClosure}(\mathcal O_{\rm ring};I)\simeq C\circ R\circ S\circ G",
            operator_owner="PIEMainOperatorV18",
            measurements=tuple(measurements),
            typed_read=(
                "interface measurements are carried descendants of runtime closure; "
                "they are bound by ancestry and receipted without pretending they replace the parent"
            ),
        )

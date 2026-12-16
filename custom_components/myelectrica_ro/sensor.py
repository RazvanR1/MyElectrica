"""Sensors for MyElectrica România."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CURRENCY, HISTORY_LIMIT
from .coordinator import MyElectricaConfigEntry
from .entity import MyElectricaEntity
from .parser import PointData


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _invoice_rows(point: PointData, only_unpaid: bool = False) -> list[dict[str, Any]]:
    rows = point.unpaid_invoices if only_unpaid else point.invoices
    return [
        {
            "factura": inv.invoice_id,
            "emisa": _iso(inv.issue_date),
            "scadenta": _iso(inv.due_date),
            "total": inv.total,
            "rest_de_plata": inv.unpaid,
        }
        for inv in rows[:HISTORY_LIMIT]
    ]


def _last_invoice_attrs(point: PointData) -> dict[str, Any]:
    last = point.invoices[0] if point.invoices else None
    return {
        "factura": last.invoice_id if last else None,
        "emisa": _iso(last.issue_date) if last else None,
        "scadenta": _iso(last.due_date) if last else None,
        "rest_de_plata": last.unpaid if last else None,
        "istoric": _invoice_rows(point),
    }


def _meter_attrs(point: PointData) -> dict[str, Any]:
    last = point.last_reading
    return {
        "data_citire": _iso(last.reading_date) if last else None,
        "tip_citire": last.reading_type if last else None,
        "serie_contor": point.meter_serial,
        "istoric": [
            {"data": _iso(r.reading_date), "index": r.index, "tip": r.reading_type}
            for r in reversed(point.readings[-HISTORY_LIMIT:])
        ],
    }


def _payment_attrs(point: PointData) -> dict[str, Any]:
    last = point.payments[0] if point.payments else None
    return {
        "data_plata": _iso(last.payment_date) if last else None,
        "sursa": last.source if last else None,
        "istoric": [
            {"data": _iso(p.payment_date), "suma": p.amount, "sursa": p.source}
            for p in point.payments[:HISTORY_LIMIT]
        ],
    }


@dataclass(frozen=True, kw_only=True)
class MyElectricaSensorDescription(SensorEntityDescription):
    """Describes a MyElectrica sensor."""

    value_fn: Callable[[PointData], Any]
    attrs_fn: Callable[[PointData], dict[str, Any]] | None = None


SENSORS: tuple[MyElectricaSensorDescription, ...] = (
    MyElectricaSensorDescription(
        key="amount_due",
        translation_key="amount_due",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda p: p.amount_due,
        attrs_fn=lambda p: {"facturi_neachitate": _invoice_rows(p, only_unpaid=True)},
    ),
    MyElectricaSensorDescription(
        key="last_invoice",
        translation_key="last_invoice",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda p: p.invoices[0].total if p.invoices else None,
        attrs_fn=_last_invoice_attrs,
    ),
    MyElectricaSensorDescription(
        key="due_date",
        translation_key="due_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda p: p.next_due_date(),
    ),
    MyElectricaSensorDescription(
        key="meter_index",
        translation_key="meter_index",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=0,
        value_fn=lambda p: p.last_reading.index if p.last_reading else None,
        attrs_fn=_meter_attrs,
    ),
    MyElectricaSensorDescription(
        key="last_reading_date",
        translation_key="last_reading_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda p: p.last_reading.reading_date if p.last_reading else None,
    ),
    MyElectricaSensorDescription(
        key="self_reading_start",
        translation_key="self_reading_start",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda p: p.pac_start,
    ),
    MyElectricaSensorDescription(
        key="self_reading_end",
        translation_key="self_reading_end",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda p: p.pac_end,
    ),
    MyElectricaSensorDescription(
        key="annual_convention",
        translation_key="annual_convention",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=0,
        value_fn=lambda p: p.annual_convention,
        attrs_fn=lambda p: {"profil_lunar": {str(m): q for m, q in sorted(p.convention.items())}},
    ),
    MyElectricaSensorDescription(
        key="last_payment",
        translation_key="last_payment",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda p: p.payments[0].amount if p.payments else None,
        attrs_fn=_payment_attrs,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyElectricaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        MyElectricaSensor(coordinator, nlc, description)
        for nlc in coordinator.data
        for description in SENSORS
    )


class MyElectricaSensor(MyElectricaEntity, SensorEntity):
    """A MyElectrica sensor."""

    entity_description: MyElectricaSensorDescription

    def __init__(self, coordinator, nlc: str, description: MyElectricaSensorDescription) -> None:
        super().__init__(coordinator, nlc, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.point)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.point)

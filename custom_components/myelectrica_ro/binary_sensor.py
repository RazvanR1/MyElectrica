"""Binary sensors for MyElectrica România."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import MyElectricaConfigEntry
from .entity import MyElectricaEntity

OVERDUE = BinarySensorEntityDescription(
    key="overdue",
    translation_key="overdue",
    device_class=BinarySensorDeviceClass.PROBLEM,
)
WINDOW = BinarySensorEntityDescription(
    key="self_reading_window",
    translation_key="self_reading_window",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyElectricaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        MyElectricaBinarySensor(coordinator, nlc, description)
        for nlc in coordinator.data
        for description in (OVERDUE, WINDOW)
    )


class MyElectricaBinarySensor(MyElectricaEntity, BinarySensorEntity):
    """Overdue invoices / self-reading window open."""

    def __init__(self, coordinator, nlc: str, description: BinarySensorEntityDescription) -> None:
        super().__init__(coordinator, nlc, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        today = dt_util.now().date()
        if self.entity_description.key == "overdue":
            return self.point.overdue(today)
        return self.point.window_open(today)

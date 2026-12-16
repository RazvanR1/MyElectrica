"""Number entity holding the meter index to submit."""

from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.const import EntityCategory, UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MyElectricaConfigEntry
from .entity import MyElectricaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyElectricaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(IndexToSubmit(coordinator, nlc) for nlc in coordinator.data)


class IndexToSubmit(MyElectricaEntity, RestoreNumber):
    """The reading the user wants to send with the Submit button."""

    _attr_translation_key = "index_to_submit"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 9_999_999
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, nlc: str) -> None:
        super().__init__(coordinator, nlc, "index_to_submit")
        self._attr_native_value = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_number_data()) is not None:
            self._attr_native_value = last.native_value
        self.coordinator.pending_index[self._nlc] = self._attr_native_value

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        self.coordinator.pending_index[self._nlc] = value
        self.async_write_ha_state()

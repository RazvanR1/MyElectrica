"""Button that submits the self-reading (autocitire) to MyElectrica."""

from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import MyElectricaError
from .const import DOMAIN
from .coordinator import MyElectricaConfigEntry
from .entity import MyElectricaEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyElectricaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(SubmitIndexButton(coordinator, nlc) for nlc in coordinator.data)


class SubmitIndexButton(MyElectricaEntity, ButtonEntity):
    """Sends the value of the "Index de trimis" entity to MyElectrica."""

    _attr_translation_key = "submit_index"

    def __init__(self, coordinator, nlc: str) -> None:
        super().__init__(coordinator, nlc, "submit_index")

    def _refuse(self, key: str, **placeholders: str) -> None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key=key,
            translation_placeholders=placeholders or None,
        )

    async def async_press(self) -> None:
        point = self.point
        value = self.coordinator.pending_index.get(self._nlc)
        if value is None:
            self._refuse("no_index")
        if not point.window_open(dt_util.now().date()):
            self._refuse("window_closed")
        if (last := point.last_reading) is not None and value < last.index:
            self._refuse("index_too_low", last=f"{last.index:g}")
        if not point.meter_serial or not point.register_code:
            self._refuse("meter_unknown")

        try:
            await self.coordinator.api.submit_index(
                self._nlc, point.meter_serial, point.register_code, value
            )
        except MyElectricaError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="submit_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        _LOGGER.info("Self-reading sent for one MyElectrica consumption point")
        await self.coordinator.async_request_refresh()

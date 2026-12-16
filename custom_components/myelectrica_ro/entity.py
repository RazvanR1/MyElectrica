"""Base entity for MyElectrica România."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN, MANUFACTURER
from .coordinator import MyElectricaCoordinator
from .parser import PointData


class MyElectricaEntity(CoordinatorEntity[MyElectricaCoordinator]):
    """An entity bound to one consumption point (NLC)."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: MyElectricaCoordinator, nlc: str, key: str) -> None:
        super().__init__(coordinator)
        self._nlc = nlc
        self._attr_unique_id = f"{nlc}_{key}"
        point = coordinator.data[nlc]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, nlc)},
            name=point.address or f"NLC {nlc}",
            manufacturer=MANUFACTURER,
            model=f"Loc de consum {nlc}",
            serial_number=point.meter_serial,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.myelectrica.ro",
        )

    @property
    def point(self) -> PointData:
        return self.coordinator.data[self._nlc]

    @property
    def available(self) -> bool:
        return super().available and self._nlc in self.coordinator.data

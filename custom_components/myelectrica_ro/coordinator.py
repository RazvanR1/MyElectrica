"""Data update coordinator for MyElectrica România."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MyElectricaApi, MyElectricaAuthError, MyElectricaError
from .const import CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL, DOMAIN
from .parser import (
    ConsumptionPoint,
    PointData,
    extract_points,
    parse_convention,
    parse_flat,
    parse_invoices,
    parse_meter,
    parse_payments,
    parse_readings,
)

_LOGGER = logging.getLogger(__name__)
RETRY_AFTER_FAILURE = timedelta(minutes=15)

type MyElectricaConfigEntry = ConfigEntry[MyElectricaCoordinator]


class MyElectricaCoordinator(DataUpdateCoordinator[dict[str, PointData]]):
    """Fetches every consumption point of the account, keyed by NLC."""

    config_entry: MyElectricaConfigEntry

    def __init__(self, hass: HomeAssistant, entry: MyElectricaConfigEntry) -> None:
        self._interval = timedelta(
            hours=entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=self._interval,
        )
        self.api = MyElectricaApi(
            async_get_clientsession(hass),
            entry.data[CONF_EMAIL],
            entry.data[CONF_PASSWORD],
        )
        # Raw payloads of the last refresh, for diagnostics.
        self.raw: dict[str, Any] = {}
        # Index typed by the user for each NLC, set by the number entity.
        self.pending_index: dict[str, float | None] = {}

    async def _async_update_data(self) -> dict[str, PointData]:
        try:
            data = await self._fetch()
        except MyElectricaAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except MyElectricaError as err:
            # Retry sooner than the normal interval after a transient error.
            self.update_interval = min(RETRY_AFTER_FAILURE, self._interval)
            raise UpdateFailed(str(err)) from err
        self.update_interval = self._interval
        return data

    async def _fetch(self) -> dict[str, PointData]:
        hierarchy = await self.api.hierarchy()
        raw: dict[str, Any] = {"hierarchy": hierarchy}
        points = extract_points(hierarchy)
        if not points:
            raise UpdateFailed("No consumption point (NLC) found on this account")

        previous = self.data or {}
        invoices: dict[str, Any] = {}
        payments: dict[str, Any] = {}
        for code in {p.client_code for p in points}:
            try:
                raw[f"invoices_{code}"] = inv = await self.api.invoices(code)
                raw[f"payments_{code}"] = pay = await self.api.payments(code)
            except MyElectricaAuthError:
                raise
            except MyElectricaError as err:
                _LOGGER.warning("Invoices/payments not refreshed: %s", err)
                continue
            invoices[code] = parse_invoices(inv)
            payments[code] = parse_payments(pay)

        result: dict[str, PointData] = {}
        for point in points:
            try:
                result[point.nlc] = await self._fetch_point(
                    point, invoices, payments, raw
                )
            except MyElectricaAuthError:
                raise
            except MyElectricaError as err:
                _LOGGER.warning("Consumption point not refreshed: %s", err)
                if point.nlc in previous:
                    result[point.nlc] = previous[point.nlc]

        if not result:
            raise UpdateFailed("No consumption point could be refreshed")
        self.raw = raw
        return result

    async def _fetch_point(
        self,
        point: ConsumptionPoint,
        invoices: dict[str, Any],
        payments: dict[str, Any],
        raw: dict[str, Any],
    ) -> PointData:
        nlc = point.nlc
        data = PointData(
            nlc=nlc,
            client_code=point.client_code,
            address=point.address,
            balance=point.balance,
            pac_start=point.pac_start,
            pac_end=point.pac_end,
        )
        raw[f"contract_{nlc}"] = contract = await self.api.contract(nlc)
        raw[f"meter_{nlc}"] = meter_raw = await self.api.meter_list(nlc)
        raw[f"readings_{nlc}"] = readings = await self.api.readings(
            point.client_code, nlc
        )
        raw[f"convention_{nlc}"] = convention = await self.api.convention(nlc)

        data.contract = parse_flat(contract)
        meter = parse_meter(meter_raw)
        data.meter_serial = meter.get("meter_serial")
        data.pac_start = meter.get("pac_start") or data.pac_start
        data.pac_end = meter.get("pac_end") or data.pac_end
        data.pac_flag = bool(meter.get("pac_flag"))
        data.readings = parse_readings(readings)
        data.register_code = meter.get("register_code") or next(
            (r.register for r in reversed(data.readings) if r.register), None
        )
        data.convention = parse_convention(convention)

        all_invoices = invoices.get(point.client_code)
        if all_invoices is None and nlc in (self.data or {}):
            data.invoices = self.data[nlc].invoices
            data.payments = self.data[nlc].payments
        else:
            all_invoices = all_invoices or []
            own = [i for i in all_invoices if i.nlc == nlc]
            data.invoices = own or all_invoices
            data.payments = payments.get(point.client_code) or []
        return data

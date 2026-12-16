"""Diagnostics for MyElectrica România."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .coordinator import MyElectricaConfigEntry

TO_REDACT = {
    CONF_EMAIL,
    CONF_PASSWORD,
    "app_token",
    "token",
    "Email",
    "Phone",
    "Telefon",
    "FirstName",
    "LastName",
    "Name",
    "Nume",
    "Prenume",
    "CNP",
    "CUI",
    "Street",
    "HouseNumber",
    "Building",
    "Entrance",
    "Floor",
    "RoomNumber",
    "address",
    "IBAN",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MyElectricaConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "points": async_redact_data(
            {f"point_{i}": asdict(p) for i, p in enumerate(coordinator.data.values())},
            TO_REDACT | {"nlc", "client_code", "meter_serial"},
        ),
        "raw": async_redact_data(
            {f"payload_{i}": v for i, v in enumerate(coordinator.raw.values())},
            TO_REDACT | {"IdLocConsum", "ClientCode", "SerieContor", "NLC", "nlcField"},
        ),
    }

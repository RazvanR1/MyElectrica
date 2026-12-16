"""Setup, entity and button tests."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.myelectrica_ro.api import MyElectricaAuthError

from .conftest import NLC


def _eid(hass: HomeAssistant, platform: str, key: str) -> str:
    ent_reg = er.async_get(hass)
    entity_id = ent_reg.async_get_entity_id(platform, "myelectrica_ro", f"{NLC}_{key}")
    assert entity_id, key
    return entity_id


async def _setup(hass, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_and_states(hass: HomeAssistant, mock_api, entry) -> None:
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED

    state = lambda p, k: hass.states.get(_eid(hass, p, k))  # noqa: E731
    assert state("sensor", "amount_due").state == "123.45"
    assert state("sensor", "last_invoice").state == "123.45"
    assert state("sensor", "due_date").state == "2026-11-20"
    assert state("sensor", "meter_index").state == "1250.0"
    assert state("sensor", "annual_convention").state == "1200.0"
    assert state("sensor", "last_payment").state == "99.1"
    assert state("binary_sensor", "self_reading_window").state == "on"
    assert state("binary_sensor", "overdue").state in ("on", "off")
    assert len(state("sensor", "meter_index").attributes["istoric"]) == 2

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_auth_failure_starts_reauth(hass: HomeAssistant, mock_api, entry) -> None:
    mock_api.hierarchy.side_effect = MyElectricaAuthError
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


async def test_submit_index(hass: HomeAssistant, mock_api, entry) -> None:
    await _setup(hass, entry)
    button = _eid(hass, "button", "submit_index")
    number = _eid(hass, "number", "index_to_submit")

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)

    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": 1100}, blocking=True
    )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    mock_api.submit_index.assert_not_called()

    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": 1300}, blocking=True
    )
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    mock_api.submit_index.assert_awaited_once_with(NLC, "ABC123", "001", 1300.0)


async def test_diagnostics(hass: HomeAssistant, mock_api, entry) -> None:
    from custom_components.myelectrica_ro.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    await _setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"]["password"] == "**REDACTED**"
    assert NLC not in str(diag)

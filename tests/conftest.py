"""Fixtures for MyElectrica România tests."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.myelectrica_ro.const import DOMAIN

NLC = "5001234567"
CLIENT = "1000123456"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


def hierarchy() -> dict[str, Any]:
    today = date.today()
    return {
        "error": False,
        "details": [
            {
                "ClientCode": CLIENT,
                "to_ContContract": [
                    {
                        "Balance": "123,45",
                        "to_LocConsum": [
                            {
                                "IdLocConsum": NLC,
                                "Street": "Str. Exemplu",
                                "HouseNumber": "1",
                                "City": "Cluj-Napoca",
                                "StartDatePAC": (today - timedelta(days=2)).isoformat(),
                                "EndDatePAC": (today + timedelta(days=3)).isoformat(),
                            }
                        ],
                    }
                ],
            }
        ],
    }


PAYLOADS: dict[str, Any] = {
    "contract": {"body": {"response": {"ContractNo": "C1", "Tariff": "CS"}}},
    "meter": {
        "body": {
            "response": {
                "PACIndicator": "X",
                "to_Contor": [
                    {"SerieContor": "ABC123", "to_Cadran": [{"RegisterCode": "001"}]}
                ],
            }
        }
    },
    "readings": {
        "body": {
            "response": [
                {"ReadingDate": "2026-06-01", "Index": "1000", "RegisterCode": "001"},
                {"ReadingDate": "/Date(1788220800000)/", "Index": "1250,0", "RegisterCode": "001"},
            ]
        }
    },
    "convention": {
        "body": {"response": [{"Month": str(m), "Quantity": "100"} for m in range(1, 13)]}
    },
    "invoices": {
        "body": {
            "response": [
                {
                    "FiscalNumber": "F2",
                    "IssueDate": "2026-11-05",
                    "DueDate": "2026-11-20",
                    "TotalAmount": "123.45",
                    "UnpaidValue": "123.45",
                    "nlcField": NLC,
                },
                {
                    "FiscalNumber": "F1",
                    "IssueDate": "2026-10-05",
                    "DueDate": "2026-10-20",
                    "TotalAmount": "99.10",
                    "UnpaidValue": "0",
                    "nlcField": NLC,
                },
            ]
        }
    },
    "payments": {
        "body": {"response": [{"PaymentDate": "2026-10-18", "PaidValue": "99.10", "PaymentSource": "Card"}]}
    },
}


@pytest.fixture
def mock_api():
    """Patch the API client used by the coordinator and config flow."""
    with (
        patch(
            "custom_components.myelectrica_ro.coordinator.MyElectricaApi", autospec=True
        ) as coord_cls,
        patch(
            "custom_components.myelectrica_ro.config_flow.MyElectricaApi", new=coord_cls
        ),
    ):
        api = coord_cls.return_value
        api.async_login = AsyncMock()
        api.hierarchy = AsyncMock(side_effect=lambda: hierarchy())
        api.contract = AsyncMock(return_value=PAYLOADS["contract"])
        api.meter_list = AsyncMock(return_value=PAYLOADS["meter"])
        api.readings = AsyncMock(return_value=PAYLOADS["readings"])
        api.convention = AsyncMock(return_value=PAYLOADS["convention"])
        api.invoices = AsyncMock(return_value=PAYLOADS["invoices"])
        api.payments = AsyncMock(return_value=PAYLOADS["payments"])
        api.submit_index = AsyncMock(return_value={"httpCode": "200"})
        yield api


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="user@example.com",
        title="user@example.com",
        data={CONF_EMAIL: "user@example.com", CONF_PASSWORD: "secret"},
    )

"""Constants for the MyElectrica România integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "myelectrica_ro"
MANUFACTURER: Final = "Electrica România"
ATTRIBUTION: Final = "Date furnizate de myelectrica.ro"

CONF_UPDATE_INTERVAL: Final = "update_interval"
DEFAULT_UPDATE_INTERVAL: Final = 6  # hours
MIN_UPDATE_INTERVAL: Final = 1
MAX_UPDATE_INTERVAL: Final = 24

HISTORY_LIMIT: Final = 12
HISTORY_LOOKBACK_DAYS: Final = 730
CURRENCY: Final = "RON"

BASE_URL: Final = "https://api.myelectrica.ro/api"
LOGIN_URL: Final = f"{BASE_URL}/login"
HIERARCHY_URL: Final = f"{BASE_URL}/account-data-hierarchy"
CLIENT_DATA_URL: Final = f"{BASE_URL}/client-data/{{client_code}}"
CONTRACT_URL: Final = f"{BASE_URL}/contract-nlc-details/{{nlc}}"
INVOICES_URL: Final = (
    f"{BASE_URL}/client-code-invoices/{{client_code}}/{{start}}/{{end}}/{{unpaid}}"
)
PAYMENTS_URL: Final = f"{BASE_URL}/client-code-payments/{{client_code}}/{{start}}/{{end}}"
METER_LIST_URL: Final = f"{BASE_URL}/meter-list/{{nlc}}"
READINGS_URL: Final = f"{BASE_URL}/readings/{{client_code}}/{{nlc}}"
# "consumtion" is the API's own spelling.
CONVENTION_URL: Final = f"{BASE_URL}/consumtion-convention/{{nlc}}"
SET_INDEX_URL: Final = f"{BASE_URL}/set-index"

REQUEST_TIMEOUT: Final = 30
USER_AGENT: Final = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

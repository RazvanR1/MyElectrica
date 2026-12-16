"""Async client for the MyElectrica customer API (api.myelectrica.ro).

``POST /login`` returns an ``app_token`` that is sent as a bearer token on
every other call. When a call answers 401/403 the client logs in again once
and replays it.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, timedelta
from typing import Any

import aiohttp

from .const import (
    CLIENT_DATA_URL,
    CONTRACT_URL,
    CONVENTION_URL,
    HIERARCHY_URL,
    HISTORY_LOOKBACK_DAYS,
    INVOICES_URL,
    LOGIN_URL,
    METER_LIST_URL,
    PAYMENTS_URL,
    READINGS_URL,
    REQUEST_TIMEOUT,
    SET_INDEX_URL,
    USER_AGENT,
)
from .parser import build_index_payload

_LOGGER = logging.getLogger(__name__)


class MyElectricaError(Exception):
    """Generic API error."""


class MyElectricaAuthError(MyElectricaError):
    """The e-mail or password was rejected."""


class MyElectricaConnectionError(MyElectricaError):
    """The API could not be reached."""


def _message(data: Any) -> str | None:
    if isinstance(data, dict):
        for key in ("message", "error_message", "msg", "detail"):
            value = data.get(key)
            if isinstance(value, str) and value:
                return value
    return None


def _token(data: Any) -> str | None:
    if not isinstance(data, dict):
        return None
    for key in ("app_token", "token", "access_token", "accessToken"):
        value = data.get(key)
        if isinstance(value, str) and value:
            return value
    for key in ("data", "result", "user", "body"):
        if isinstance(nested := data.get(key), dict) and (found := _token(nested)):
            return found
    return None


class MyElectricaApi:
    """Thin wrapper that returns the decoded JSON of each endpoint."""

    def __init__(
        self, session: aiohttp.ClientSession, email: str, password: str
    ) -> None:
        self._session = session
        self._email = email
        self._password = password
        self._token: str | None = None
        self._lock = asyncio.Lock()

    @staticmethod
    def _headers(token: str | None = None) -> dict[str, str]:
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Origin": "https://www.myelectrica.ro",
            "Referer": "https://www.myelectrica.ro/",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    @staticmethod
    async def _decode(resp: aiohttp.ClientResponse) -> Any:
        try:
            return await resp.json(content_type=None)
        except ValueError:
            raise MyElectricaError(
                f"Unexpected non-JSON answer (HTTP {resp.status})"
            ) from None

    async def async_login(self) -> None:
        """Log in and keep the bearer token."""
        payload = {"email": self._email, "parola": self._password}
        try:
            async with self._session.post(
                LOGIN_URL,
                json=payload,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                if resp.status in (400, 401, 403):
                    raise MyElectricaAuthError("Invalid e-mail or password")
                if resp.status >= 500:
                    raise MyElectricaConnectionError(f"HTTP {resp.status} at login")
                data = await self._decode(resp)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MyElectricaConnectionError("MyElectrica is unreachable") from err

        if isinstance(data, dict) and data.get("error") is True:
            raise MyElectricaAuthError(_message(data) or "Invalid e-mail or password")
        if not (token := _token(data)):
            raise MyElectricaAuthError(_message(data) or "Login returned no token")
        self._token = token

    async def _request(
        self, method: str, url: str, payload: dict[str, Any] | None = None
    ) -> Any:
        async with self._lock:
            if self._token is None:
                await self.async_login()
        for attempt in range(2):
            try:
                async with self._session.request(
                    method,
                    url,
                    json=payload,
                    headers=self._headers(self._token),
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                ) as resp:
                    if resp.status in (401, 403):
                        if attempt == 0:
                            async with self._lock:
                                await self.async_login()
                            continue
                        raise MyElectricaAuthError("Session rejected")
                    if resp.status == 404:
                        return None
                    if resp.status >= 400:
                        raise MyElectricaError(f"HTTP {resp.status}")
                    return await self._decode(resp)
            except (aiohttp.ClientError, TimeoutError) as err:
                # The URL is not logged: it contains account numbers.
                raise MyElectricaConnectionError("MyElectrica is unreachable") from err
        raise MyElectricaAuthError("Could not authenticate")

    # ── Endpoints ────────────────────────────────────────────────────────
    async def hierarchy(self) -> Any:
        return await self._request("GET", HIERARCHY_URL)

    async def client_data(self, client_code: str) -> Any:
        return await self._request("GET", CLIENT_DATA_URL.format(client_code=client_code))

    async def contract(self, nlc: str) -> Any:
        return await self._request("GET", CONTRACT_URL.format(nlc=nlc))

    async def meter_list(self, nlc: str) -> Any:
        return await self._request("GET", METER_LIST_URL.format(nlc=nlc))

    async def readings(self, client_code: str, nlc: str) -> Any:
        return await self._request(
            "GET", READINGS_URL.format(client_code=client_code, nlc=nlc)
        )

    async def convention(self, nlc: str) -> Any:
        return await self._request("GET", CONVENTION_URL.format(nlc=nlc))

    @staticmethod
    def _range() -> tuple[str, str]:
        today = date.today()
        return (today - timedelta(days=HISTORY_LOOKBACK_DAYS)).isoformat(), today.isoformat()

    async def invoices(self, client_code: str) -> Any:
        start, end = self._range()
        return await self._request(
            "GET",
            INVOICES_URL.format(
                client_code=client_code, start=start, end=end, unpaid="false"
            ),
        )

    async def payments(self, client_code: str) -> Any:
        start, end = self._range()
        return await self._request(
            "GET", PAYMENTS_URL.format(client_code=client_code, start=start, end=end)
        )

    async def submit_index(
        self, nlc: str, meter_serial: str, register_code: str, index: float
    ) -> Any:
        """Send a self-reading. The only write this integration makes."""
        data = await self._request(
            "POST",
            SET_INDEX_URL,
            build_index_payload(nlc, meter_serial, register_code, index),
        )
        if data is None:
            raise MyElectricaError("MyElectrica did not accept the reading")
        if isinstance(data, dict):
            if data.get("error") is True:
                raise MyElectricaError(_message(data) or "Reading rejected")
            code = data.get("httpCode")
            if code not in (None, "") and not str(code).startswith("2"):
                raise MyElectricaError(_message(data) or f"Reading rejected ({code})")
        return data

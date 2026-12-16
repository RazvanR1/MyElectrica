"""Turn MyElectrica's SAP-shaped JSON into plain dataclasses.

This module has no Home Assistant imports, so it can be tested on its own.
Most endpoints wrap their content as ``{"body": {"response": ...}}`` and key
names vary in case between endpoints, so every lookup is tolerant.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

_TRUTHY = {"x", "a", "true", "1", "da", "yes", "y"}


# ── Models ─────────────────────────────────────────────────────────────────
@dataclass(slots=True)
class Reading:
    """One meter reading."""

    reading_date: date
    index: float
    register: str | None = None
    reading_type: str | None = None


@dataclass(slots=True)
class Invoice:
    """One invoice."""

    invoice_id: str | None
    issue_date: date | None
    due_date: date | None
    total: float | None
    unpaid: float
    status: str | None = None
    nlc: str | None = None


@dataclass(slots=True)
class Payment:
    """One payment."""

    payment_date: date | None
    amount: float | None
    invoice_id: str | None = None
    source: str | None = None


@dataclass(slots=True)
class ConsumptionPoint:
    """A consumption point (NLC) as found in the account hierarchy."""

    nlc: str
    client_code: str
    address: str | None = None
    balance: float | None = None
    pac_start: date | None = None
    pac_end: date | None = None


@dataclass(slots=True)
class PointData:
    """Everything the entities need for one consumption point."""

    nlc: str
    client_code: str
    address: str | None = None
    balance: float | None = None
    meter_serial: str | None = None
    register_code: str | None = None
    pac_start: date | None = None
    pac_end: date | None = None
    pac_flag: bool = False
    readings: list[Reading] = field(default_factory=list)
    invoices: list[Invoice] = field(default_factory=list)
    payments: list[Payment] = field(default_factory=list)
    convention: dict[int, float] = field(default_factory=dict)
    contract: dict[str, Any] = field(default_factory=dict)

    # ── Derived values ────────────────────────────────────────────────────
    @property
    def last_reading(self) -> Reading | None:
        return self.readings[-1] if self.readings else None

    @property
    def unpaid_invoices(self) -> list[Invoice]:
        return [i for i in self.invoices if i.unpaid > 0]

    @property
    def amount_due(self) -> float:
        if self.balance is not None:
            return round(max(self.balance, 0.0), 2)
        return round(sum(i.unpaid for i in self.unpaid_invoices), 2)

    def next_due_date(self) -> date | None:
        dates = [i.due_date for i in self.unpaid_invoices if i.due_date]
        return min(dates) if dates else None

    def overdue(self, today: date) -> bool:
        return any(
            i.due_date is not None and i.due_date < today
            for i in self.unpaid_invoices
        )

    def window_open(self, today: date) -> bool:
        """Whether today is inside the self-reading (PAC) window."""
        if self.pac_start and self.pac_end:
            return self.pac_start <= today <= self.pac_end
        return self.pac_flag

    @property
    def annual_convention(self) -> float | None:
        return round(sum(self.convention.values()), 2) if self.convention else None


# ── Primitive converters ───────────────────────────────────────────────────
_SAP_DATE = re.compile(r"/Date\((-?\d+)")


def to_date(value: Any) -> date | None:
    """Parse the date spellings the API uses into a ``date``."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if match := _SAP_DATE.search(text):
        return datetime.fromtimestamp(int(match.group(1)) / 1000, UTC).date()
    if text.startswith("0000"):
        return None
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10] if "-" in text[:10] else text, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        return None


def to_float(value: Any) -> float | None:
    """Parse numbers, including Romanian ``1.234,56`` spellings."""
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    negative = text.endswith("-")  # SAP writes negatives as "12.50-"
    text = text.rstrip("-")
    try:
        number = float(text)
    except ValueError:
        return None
    return -number if negative else number


def unwrap(payload: Any) -> Any:
    """Peel ``body`` / ``response`` / ``details`` / ``data`` wrappers."""
    node = payload
    for _ in range(5):
        if not isinstance(node, dict):
            return node
        for key in ("body", "response", "details", "data", "results", "d"):
            if key in node:
                node = node[key]
                break
        else:
            return node
    return node


def as_list(payload: Any) -> list[dict[str, Any]]:
    node = unwrap(payload)
    if isinstance(node, list):
        return [n for n in node if isinstance(n, dict)]
    if isinstance(node, dict):
        return [node]
    return []


def get(node: dict[str, Any], *names: str) -> Any:
    """Case-insensitive lookup of the first non-empty key among ``names``."""
    lowered = {str(k).lower(): v for k, v in node.items()}
    for name in names:
        value = lowered.get(name.lower())
        if value not in (None, ""):
            return value
    return None


def _str(value: Any) -> str | None:
    return None if value in (None, "") else str(value).strip()


# ── Hierarchy ──────────────────────────────────────────────────────────────
_NLC_KEYS = ("IdLocConsum", "NLC", "nlc", "nlc_code", "POD")
_CLIENT_KEYS = ("ClientCode", "client_code", "CodClient", "cod_client")
_BALANCE_KEYS = ("Balance", "Sold", "balance")


def format_address(node: dict[str, Any]) -> str | None:
    def g(key: str) -> str:
        return str(get(node, key) or "").strip()

    street = " ".join(x for x in (g("Street"), g("HouseNumber")) if x)
    parts = [
        street,
        f"bl. {g('Building')}" if g("Building") else "",
        f"sc. {g('Entrance')}" if g("Entrance") else "",
        f"et. {g('Floor')}" if g("Floor") else "",
        f"ap. {g('RoomNumber')}" if g("RoomNumber") else "",
        g("City"),
    ]
    text = ", ".join(p for p in parts if p)
    return text or _str(get(node, "Address", "Adresa"))


def extract_points(hierarchy: Any) -> list[ConsumptionPoint]:
    """Walk the account tree and collect every (client code, NLC) pair.

    The tree is walked generically, so extra SAP levels don't break discovery.
    A client code or balance seen on a parent applies to its children.
    """
    points: list[ConsumptionPoint] = []
    seen: set[str] = set()

    def walk(node: Any, client: str | None, balance: float | None) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item, client, balance)
            return
        if not isinstance(node, dict):
            return
        client = _str(get(node, *_CLIENT_KEYS)) or client
        own_balance = to_float(get(node, *_BALANCE_KEYS))
        balance = own_balance if own_balance is not None else balance
        nlc = _str(get(node, *_NLC_KEYS))
        if nlc and client and nlc not in seen:
            seen.add(nlc)
            points.append(
                ConsumptionPoint(
                    nlc=nlc,
                    client_code=client,
                    address=format_address(node),
                    balance=balance,
                    pac_start=to_date(get(node, "StartDatePAC")),
                    pac_end=to_date(get(node, "EndDatePAC")),
                )
            )
        for value in node.values():
            if isinstance(value, (dict, list)):
                walk(value, client, balance)

    walk(hierarchy, None, None)
    return points


def describe_shape(node: Any, depth: int = 0) -> Any:
    """The key/type skeleton of a payload, without any values.

    Logged when no consumption point is found, so the structure can be
    inspected without exposing personal data.
    """
    if depth > 6:
        return "..."
    if isinstance(node, dict):
        return {str(k): describe_shape(v, depth + 1) for k, v in node.items()}
    if isinstance(node, list):
        return [describe_shape(node[0], depth + 1), f"x{len(node)}"] if node else []
    return type(node).__name__


# ── Per-endpoint parsers ───────────────────────────────────────────────────
def parse_readings(payload: Any) -> list[Reading]:
    """Meter readings, oldest first."""
    readings: list[Reading] = []
    for row in as_list(payload):
        when = to_date(get(row, "ReadingDate", "reading_date", "DataCitire"))
        index = to_float(get(row, "Index", "index", "Valoare"))
        if when is None or index is None:
            continue
        readings.append(
            Reading(
                reading_date=when,
                index=index,
                register=_str(get(row, "RegisterCode", "register_code")),
                reading_type=_str(
                    get(row, "MeterReadingType", "RegisterDescription", "reading_type")
                ),
            )
        )
    readings.sort(key=lambda r: r.reading_date)
    return readings


def parse_invoices(payload: Any) -> list[Invoice]:
    """Invoices, newest first."""
    invoices = [
        Invoice(
            invoice_id=_str(get(row, "FiscalNumber", "InvoiceID", "invoice_id")),
            issue_date=to_date(get(row, "IssueDate", "issue_date")),
            due_date=to_date(get(row, "DueDate", "due_date")),
            total=to_float(get(row, "TotalAmount", "total_amount", "Amount")),
            unpaid=to_float(get(row, "UnpaidValue", "unpaid_value")) or 0.0,
            status=_str(get(row, "InvoiceStatus", "invoice_status")),
            nlc=_str(get(row, "nlcField", "NLC", "IdLocConsum")),
        )
        for row in as_list(payload)
    ]
    invoices.sort(key=lambda i: i.issue_date or date.min, reverse=True)
    return invoices


def parse_payments(payload: Any) -> list[Payment]:
    """Payments, newest first."""
    payments = [
        Payment(
            payment_date=to_date(get(row, "PaymentDate", "payment_date")),
            amount=to_float(get(row, "PaidValue", "paid_value", "Amount")),
            invoice_id=_str(get(row, "FiscalNumber", "InvoiceID")),
            source=_str(get(row, "PaymentSource", "payment_source")),
        )
        for row in as_list(payload)
    ]
    payments.sort(key=lambda p: p.payment_date or date.min, reverse=True)
    return payments


def parse_convention(payload: Any) -> dict[int, float]:
    """Agreed consumption profile as ``{month: kWh}``."""
    profile: dict[int, float] = {}
    for row in as_list(payload):
        quantity = to_float(get(row, "Quantity", "quantity", "Cantitate"))
        try:
            month = int(str(get(row, "Month", "month", "Luna")))
        except ValueError:
            continue
        if 1 <= month <= 12 and quantity is not None:
            profile[month] = quantity
    return profile


def parse_meter(payload: Any) -> dict[str, Any]:
    """Meter serial, register code and the self-reading window."""
    node = unwrap(payload)
    if isinstance(node, list):
        node = next((n for n in node if isinstance(n, dict)), None)
    if not isinstance(node, dict):
        return {}
    serial = register = None
    meters = get(node, "to_Contor", "meters")
    if isinstance(meters, list) and meters and isinstance(meters[0], dict):
        serial = _str(get(meters[0], "SerieContor", "serial"))
        dials = get(meters[0], "to_Cadran")
        if isinstance(dials, list) and dials and isinstance(dials[0], dict):
            register = _str(get(dials[0], "RegisterCode"))
    flag = str(get(node, "PACIndicator", "pac_indicator") or "").strip().lower()
    return {
        "meter_serial": serial or _str(get(node, "SerieContor")),
        "register_code": register,
        "pac_start": to_date(get(node, "StartDatePAC")),
        "pac_end": to_date(get(node, "EndDatePAC")),
        "pac_flag": flag in _TRUTHY,
    }


def parse_flat(payload: Any) -> dict[str, Any]:
    """A response object as a flat dict of its scalar fields."""
    node = unwrap(payload)
    if isinstance(node, list):
        node = next((n for n in node if isinstance(n, dict)), None)
    if not isinstance(node, dict):
        return {}
    return {k: v for k, v in node.items() if not isinstance(v, (dict, list))}


def build_index_payload(
    nlc: str, meter_serial: str, register_code: str, index: float
) -> dict[str, Any]:
    """Body for the ``set-index`` call."""
    value = int(index) if float(index).is_integer() else index
    return {
        "NLC": nlc,
        "to_Contor": [
            {
                "SerieContor": meter_serial,
                "to_Cadran": [{"RegisterCode": register_code, "Index": str(value)}],
            }
        ],
    }

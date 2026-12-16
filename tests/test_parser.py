"""Tests for the HA-independent parser."""

from datetime import date

from custom_components.myelectrica_ro.parser import (
    build_index_payload,
    describe_shape,
    extract_points,
    parse_invoices,
    parse_meter,
    parse_readings,
    to_date,
    to_float,
)

from .conftest import CLIENT, NLC, PAYLOADS, hierarchy


def test_to_float() -> None:
    assert to_float("1.234,56") == 1234.56
    assert to_float("12,5") == 12.5
    assert to_float("12.50-") == -12.5
    assert to_float(7) == 7.0
    assert to_float("") is None
    assert to_float("abc") is None


def test_to_date() -> None:
    assert to_date("2026-01-31") == date(2026, 1, 31)
    assert to_date("2026-01-31T10:00:00") == date(2026, 1, 31)
    assert to_date("20260131") == date(2026, 1, 31)
    assert to_date("31.01.2026") == date(2026, 1, 31)
    assert to_date("/Date(1769817600000)/") == date(2026, 1, 31)
    assert to_date("0000-00-00") is None
    assert to_date(None) is None


def test_extract_points() -> None:
    points = extract_points(hierarchy())
    assert len(points) == 1
    point = points[0]
    assert point.nlc == NLC
    assert point.client_code == CLIENT
    assert point.balance == 123.45
    assert point.address == "Str. Exemplu 1, Cluj-Napoca"


def test_readings_sorted() -> None:
    readings = parse_readings(PAYLOADS["readings"])
    assert [r.index for r in readings] == [1000.0, 1250.0]


def test_invoices_newest_first() -> None:
    invoices = parse_invoices(PAYLOADS["invoices"])
    assert invoices[0].invoice_id == "F2"
    assert invoices[0].unpaid == 123.45


def test_meter() -> None:
    meter = parse_meter(PAYLOADS["meter"])
    assert meter["meter_serial"] == "ABC123"
    assert meter["register_code"] == "001"
    assert meter["pac_flag"] is True


def test_index_payload() -> None:
    body = build_index_payload("1", "S", "001", 1300.0)
    assert body["to_Contor"][0]["to_Cadran"][0]["Index"] == "1300"


def test_describe_shape_hides_values() -> None:
    shape = describe_shape(hierarchy())
    assert NLC not in str(shape)
    assert shape["details"][1] == "x1"

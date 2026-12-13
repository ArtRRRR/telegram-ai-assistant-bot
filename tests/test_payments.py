from __future__ import annotations

from bot.services.payments import parse_days, pre_checkout_ok, pro_payload


def test_payload_roundtrip(settings):
    assert pro_payload(settings) == "pro:30"
    assert parse_days("pro:30") == 30


def test_bad_payloads():
    assert parse_days("pro:0") is None
    assert parse_days("pro:-5") is None
    assert parse_days("pro:abc") is None
    assert parse_days("other:30") is None
    assert parse_days(None) is None
    assert parse_days("") is None


def test_pre_checkout_validation(settings):
    assert pre_checkout_ok(settings, "pro:30", "XTR", 100) is True
    assert pre_checkout_ok(settings, "pro:30", "XTR", 99) is False
    assert pre_checkout_ok(settings, "pro:30", "RUB", 100) is False
    assert pre_checkout_ok(settings, "pro:7", "XTR", 100) is False
    assert pre_checkout_ok(settings, None, "XTR", 100) is False

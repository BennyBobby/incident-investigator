import pytest

from producer.faults import Fault, FaultKind


def test_active_only_inside_window():
    fault = Fault(FaultKind.PAYMENT_FAILURES, start_s=30, duration_s=60)
    assert not fault.active(29.9)
    assert fault.active(30)
    assert fault.active(89.9)
    assert not fault.active(90)


def test_parse():
    fault = Fault.parse("payment_failures:30:60")
    assert fault == Fault(FaultKind.PAYMENT_FAILURES, 30.0, 60.0)


def test_parse_unknown_kind_raises():
    with pytest.raises(ValueError):
        Fault.parse("coffee_spill:0:10")

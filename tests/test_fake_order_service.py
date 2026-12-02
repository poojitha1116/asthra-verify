
import pytest

from asthra_verify.fake_order_service import FakeOrderService


def test_lookup_existing_order():
    service = FakeOrderService()

    order = service.lookup_order("ORD001")

    assert order["customer"] == "Alice"


def test_lookup_unavailable_order():
    service = FakeOrderService()

    with pytest.raises(ValueError, match="not found"):
        service.lookup_order("ORD999")


def test_successful_refund():
    service = FakeOrderService()

    result = service.request_refund("ORD001", 500)

    assert result["status"] == "success"
    assert result["refund_amount"] == 500


def test_duplicate_refund_rejected():
    service = FakeOrderService()

    service.request_refund("ORD001", 500)

    with pytest.raises(ValueError, match="Duplicate refund"):
        service.request_refund("ORD001", 500)


def test_invalid_refund_amount():
    service = FakeOrderService()

    with pytest.raises(ValueError, match="Invalid refund amount"):
        service.request_refund("ORD001", 1500)


def test_send_notification():
    service = FakeOrderService()

    result = service.send_notification(
        "ORD001",
        "Your order has been updated"
    )

    assert result["status"] == "simulated"
    assert result["order_id"] == "ORD001"
    assert result["message"] == "Your order has been updated"

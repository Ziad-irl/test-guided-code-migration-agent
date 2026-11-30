import pytest
from pydantic import ValidationError
from src.processor import process_order


def test_valid_order_without_discount():
    payload = {
        "order_id": "ORD-101",
        "customer_email": "Omar@Example.com",
        "items": [
            {"name": "Keyboard", "quantity": 1, "unit_price": 80.0},
            {"name": "Mouse", "quantity": 2, "unit_price": 20.0},
        ],
    }
    output = process_order(payload)
    assert output["customer_email"] == "omar@example.com"
    assert output["subtotal"] == 120.0
    assert output["final_total"] == 120.0


def test_valid_vip_discount():
    payload = {
        "order_id": "ORD-102",
        "customer_email": "client@test.com",
        "items": [{"name": "Monitor", "quantity": 1, "unit_price": 200.0}],
        "discount_code": "VIP50",
    }
    output = process_order(payload)
    assert output["final_total"] == 150.0


def test_deliberate_failure_vip_below_minimum():
    payload = {
        "order_id": "ORD-103",
        "customer_email": "client@test.com",
        "items": [{"name": "Cable", "quantity": 1, "unit_price": 25.0}],
        "discount_code": "VIP50",
    }
    with pytest.raises(ValidationError):
        process_order(payload)


def test_deliberate_failure_invalid_email():
    payload = {
        "order_id": "ORD-104",
        "customer_email": "not-an-email",
        "items": [{"name": "Cable", "quantity": 1, "unit_price": 25.0}],
    }
    with pytest.raises(ValidationError):
        process_order(payload)
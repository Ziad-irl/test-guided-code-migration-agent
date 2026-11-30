from src.models import Order


def process_order(raw_data: dict) -> dict:
    order = Order.parse_obj(raw_data)
    subtotal = sum(item.quantity * item.unit_price for item in order.items)
    discount = 50.0 if order.discount_code == "VIP50" else 0.0

    result = order.dict()
    result["subtotal"] = subtotal
    result["final_total"] = max(0.0, subtotal - discount)
    return result

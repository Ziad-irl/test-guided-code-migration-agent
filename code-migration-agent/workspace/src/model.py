from typing import List
from pydantic import BaseModel, Field, root_validator, validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

    class Config:
        orm_mode = True


class Order(BaseModel):
    order_id: str
    customer_email: str
    items: List[OrderItem]
    discount_code: str | None = None

    @validator("customer_email")
    def validate_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Invalid email address")
        return v.lower()

    @root_validator
    def check_discount_eligibility(cls, values: dict) -> dict:
        items = values.get("items", [])
        discount = values.get("discount_code")
        total = sum(item.quantity * item.unit_price for item in items)
        if discount == "VIP50" and total < 100:
            raise ValueError("VIP50 requires a minimum order total of 100")
        return values
    
from typing import List
from pydantic import BaseModel, Field, validator


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)

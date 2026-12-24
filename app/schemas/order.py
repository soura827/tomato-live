
from typing import Any
from pydantic import BaseModel, Field, ConfigDict


class OrderCreate(BaseModel):
    restaurant_id: str
    items: list[dict[str, Any]] = Field(min_length=1)


class OrderResponse(BaseModel):
    id: str
    customer_id: str
    restaurant_id: str
    rider_id: str | None
    items: list[dict[str, Any]]
    total: float
    status: str
    payment_status: str
    created_at: Any

    model_config = ConfigDict(from_attributes=True)


class OrderStatusUpdate(BaseModel):
    status: str

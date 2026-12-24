
from datetime import datetime

from pydantic import BaseModel, Field


class RiderLocationUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RiderLocationResponse(BaseModel):
    id: str
    order_id: str
    rider_id: str
    latitude: float
    longitude: float
    recorded_at: datetime

    model_config = {"from_attributes": True}

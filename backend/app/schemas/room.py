from datetime import time
from typing import List
from pydantic import BaseModel


class RoomResource(BaseModel):
    id: int
    name: str
    category: str
    description: str


class RoomOut(BaseModel):
    id: int
    name: str
    description: str
    location: str
    capacity: int
    price_per_hour: float
    opening_time: time
    closing_time: time
    is_active: bool
    resources: List[RoomResource]

    model_config = {"from_attributes": True}

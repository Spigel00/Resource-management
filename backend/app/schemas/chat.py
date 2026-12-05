from datetime import date, time
from typing import List, Optional
from pydantic import BaseModel, Field


class Requirements(BaseModel):
    purpose: Optional[str] = None
    attendees: Optional[int] = Field(default=None, ge=1)
    date: Optional[date] = None
    start_time: Optional[time] = None
    duration_minutes: Optional[int] = Field(default=None, ge=30)
    required_resources: List[str] = Field(default_factory=list)
    preferred_resources: List[str] = Field(default_factory=list)
    preferred_location: Optional[str] = None
    budget: Optional[float] = Field(default=None, ge=0)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class SuggestedRoom(BaseModel):
    id: int
    name: str
    description: str
    location: str
    capacity: int
    price_per_hour: float
    resources: List[str]
    match_category: str
    score: int
    explanation: str
    missing_preferred: List[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    assistant_response: str
    structured_requirements: Requirements
    clarification_required: bool
    suggested_rooms: List[SuggestedRoom] = Field(default_factory=list)
    match_explanations: List[str] = Field(default_factory=list)
    booking_action_status: str = "none"

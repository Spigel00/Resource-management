from datetime import date as DateType, time as TimeType
from typing import List, Optional
from pydantic import BaseModel, Field


class Requirements(BaseModel):
    purpose: Optional[str] = None
    attendees: Optional[int] = Field(default=None, ge=1)
    date: Optional[DateType] = None
    start_time: Optional[TimeType] = None
    duration_minutes: Optional[int] = Field(default=None, ge=30)
    required_resources: List[str] = Field(default_factory=list)
    preferred_resources: List[str] = Field(default_factory=list)
    preferred_location: Optional[str] = None
    budget: Optional[float] = Field(default=None, ge=0)
    budget_type: Optional[str] = Field(default=None, pattern="^(hourly|total)$")
    special_requirements: List[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ConversationTurn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str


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
    estimated_total_cost: float | None = None
    availability_status: str = "available"


class ChatResponse(BaseModel):
    assistant_response: str
    structured_requirements: Requirements
    clarification_required: bool
    suggested_rooms: List[SuggestedRoom] = Field(default_factory=list)
    match_explanations: List[str] = Field(default_factory=list)
    booking_action_status: str = "none"
    agent_trace: List[dict] = Field(default_factory=list)
    workflow_state: str = "collecting_requirements"
    primary_recommendation: SuggestedRoom | None = None
    alternatives: List[SuggestedRoom] = Field(default_factory=list)
    decision_summary: str = ""

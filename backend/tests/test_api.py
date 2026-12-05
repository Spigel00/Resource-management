import os
os.environ["DATABASE_URL"] = "sqlite:///./test_resource_booking.db"

from fastapi.testclient import TestClient
from app.core.database import Base, engine, SessionLocal
from app.main import app
from app.seed.mock_data import seed_database

Base.metadata.create_all(bind=engine)
db = SessionLocal()
try:
    seed_database(db)
finally:
    db.close()

client = TestClient(app)


def test_health_and_rooms():
    health = client.get("/api/health")
    assert health.status_code == 200
    rooms = client.get("/api/rooms")
    assert rooms.status_code == 200
    assert len(rooms.json()) >= 8


def test_chat_clarification_and_recommendations():
    session_id = "pytest-chat"
    first = client.post("/api/chat", json={"session_id": session_id, "message": "I need a room for 12 people tomorrow with a microphone and projector"})
    assert first.status_code == 200
    assert first.json()["clarification_required"] is True

    second = client.post("/api/chat", json={"session_id": session_id, "message": "10 AM for two hours"})
    assert second.status_code == 200
    assert second.json()["suggested_rooms"]


def test_selection_requires_explicit_confirmation():
    session_id = "pytest-confirmation"
    client.post("/api/chat", json={"session_id": session_id, "message": "Room for 6 people on 2026-12-20 at 10 AM for 1 hour with Wi-Fi"})
    response = client.post("/api/bookings", json={
        "session_id": session_id,
        "room_id": 1,
        "customer_name": "Test User",
        "customer_email": "test@example.com",
        "customer_phone": "9876543210",
        "confirmed": False,
    })
    assert response.status_code == 400

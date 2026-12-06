import os
from pathlib import Path

TEST_DATABASE = Path(__file__).resolve().parent.parent / "test_resource_booking.db"
TEST_DATABASE.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE}"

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
    assert not any(item.get("tool") == "search_rooms" for item in first.json()["agent_trace"] if item.get("event") == "tool_call")

    second = client.post("/api/chat", json={"session_id": session_id, "message": "10 AM for two hours"})
    assert second.status_code == 200
    assert second.json()["suggested_rooms"]
    assert second.json()["primary_recommendation"] is not None
    assert second.json()["alternatives"]
    assert second.json()["suggested_rooms"][0]["id"] == second.json()["primary_recommendation"]["id"]
    primary = second.json()["primary_recommendation"]
    duration_hours = second.json()["structured_requirements"]["duration_minutes"] / 60
    expected_total = round(primary["price_per_hour"] * duration_hours, 2)
    assert primary["name"] in second.json()["assistant_response"]
    assert f"₹{expected_total:,.2f}" in second.json()["assistant_response"]
    assert any(item.get("tool") == "search_rooms" for item in second.json()["agent_trace"] if item.get("event") == "tool_call")


def test_telegram_style_ambiguous_time_then_duration():
    session_id = "pytest-telegram-clarification"
    first = client.post("/api/chat", json={"session_id": session_id, "message": "I need a room for 10 people tomorrow around 11"})
    assert first.status_code == 200
    assert first.json()["clarification_required"] is True
    assert first.json()["structured_requirements"]["attendees"] == 10
    assert first.json()["structured_requirements"]["start_time"] is None
    assert "Room " not in first.json()["assistant_response"]

    duration = client.post("/api/chat", json={"session_id": session_id, "message": "For 2 hours"})
    assert duration.status_code == 200
    assert duration.json()["structured_requirements"]["attendees"] == 10
    assert duration.json()["structured_requirements"]["duration_minutes"] == 120
    assert duration.json()["structured_requirements"]["start_time"] is None
    assert duration.json()["clarification_required"] is True


def test_selection_requires_explicit_confirmation():
    session_id = "pytest-confirmation"
    chat = client.post("/api/chat", json={"session_id": session_id, "message": "Room for 6 people on 2026-12-20 at 10 AM for 1 hour with Wi-Fi"})
    assert chat.status_code == 200
    room_id = chat.json()["suggested_rooms"][0]["id"]
    selection = client.post("/api/chat", json={"session_id": session_id, "message": f"I'll take room {room_id}"})
    assert selection.json()["booking_action_status"] == "awaiting_contact_details"

    response = client.post("/api/bookings", json={
        "session_id": session_id,
        "room_id": room_id,
        "customer_name": "Test User",
        "customer_email": "test@example.com",
        "customer_phone": "9876543210",
        "confirmed": False,
    })
    assert response.status_code == 400


def test_direct_catalogue_booking_uses_shared_service():
    created = client.post("/api/bookings", json={
        "room_id": 1,
        "customer_name": "Catalogue User",
        "customer_email": "catalogue@example.com",
        "customer_phone": "9876543210",
        "confirmed": True,
        "booking_date": "2099-12-22",
        "start_time": "10:00",
        "duration_minutes": 60,
        "attendees": 4,
        "purpose": "Team discussion",
    })
    assert created.status_code == 200
    booking = created.json()
    assert booking["status"] == "pending_payment"
    assert booking["total_amount"] == 900.0


def test_pending_booking_and_demo_confirmation():
    session_id = "pytest-payment"
    chat = client.post("/api/chat", json={"session_id": session_id, "message": "Room for 6 people on 2099-12-21 at 11 AM for 2 hours with Wi-Fi"})
    assert chat.status_code == 200
    room_id = chat.json()["suggested_rooms"][0]["id"]
    client.post("/api/chat", json={"session_id": session_id, "message": f"I'll take room {room_id}"})

    created = client.post("/api/bookings", json={
        "session_id": session_id,
        "room_id": room_id,
        "customer_name": "Test User",
        "customer_email": "test@example.com",
        "customer_phone": "9876543210",
        "confirmed": True,
        "approved_summary": True,
    })
    assert created.status_code == 200
    booking = created.json()
    assert booking["status"] == "pending_payment"

    payment = client.post(f"/api/bookings/{booking['booking_reference']}/demo-payment")
    assert payment.status_code == 200
    assert payment.json()["status"] == "confirmed"

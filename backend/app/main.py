from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, SessionLocal
from app.core.database import Base
from app.models import Room, Resource, Booking
from app.seed.mock_data import seed_database
from app.api.rooms import router as rooms_router
from app.api.chat import router as chat_router
from app.api.bookings import router as bookings_router
from app.api.health import router as health_router

app = FastAPI(title="Corporate Resource Booking", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rooms_router)
app.include_router(chat_router)
app.include_router(bookings_router)
app.include_router(health_router)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

from datetime import datetime, time
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Table, Text, Time
from sqlalchemy.orm import relationship
from app.core.database import Base

room_resources = Table(
    "room_resources",
    Base.metadata,
    Column("id", Integer, primary_key=True),
    Column("room_id", ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False),
    Column("resource_id", ForeignKey("resources.id", ondelete="CASCADE"), nullable=False),
)


class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=False, default="")
    location = Column(String(150), nullable=False)
    capacity = Column(Integer, nullable=False)
    price_per_hour = Column(Numeric(10, 2), nullable=False)
    opening_time = Column(Time, nullable=False, default=time(8, 0))
    closing_time = Column(Time, nullable=False, default=time(20, 0))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    resources = relationship("Resource", secondary=room_resources, back_populates="rooms")


class Resource(Base):
    __tablename__ = "resources"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, unique=True)
    category = Column(String(100), nullable=False)
    description = Column(Text, nullable=False, default="")
    rooms = relationship("Room", secondary=room_resources, back_populates="resources")

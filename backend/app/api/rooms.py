from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Room, Resource
from app.schemas.room import RoomOut

router = APIRouter(prefix="/api", tags=["rooms"])


@router.get("/rooms", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).filter(Room.is_active == True).order_by(Room.capacity).all()


@router.get("/rooms/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(Room).filter(Room.id == room_id, Room.is_active == True).first()
    if not room:
        raise HTTPException(404, "Room not found")
    return room


@router.get("/resources")
def list_resources(db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name, "category": r.category, "description": r.description}
            for r in db.query(Resource).order_by(Resource.name).all()]

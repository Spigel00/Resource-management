from sqlalchemy.orm import Session
from app.schemas.chat import Requirements
from app.services.matching_service import search_rooms


def get_available_resources(db: Session):
    from app.models import Resource
    return [{"name": r.name, "description": r.description} for r in db.query(Resource).order_by(Resource.name).all()]


def search_rooms_tool(db: Session, requirements: Requirements, start_at=None, end_at=None):
    return search_rooms(db, requirements, start_at, end_at)

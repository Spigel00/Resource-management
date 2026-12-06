import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health(db: Session = Depends(get_db)):
    postgres = "ok"
    try:
        db.execute(text("SELECT 1"))
        dialect = db.bind.dialect.name if db.bind is not None else "unknown"
        postgres = "ok" if dialect == "postgresql" else f"sqlite-fallback"
    except Exception:
        postgres = "error"
    ollama = "error"
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            ollama = "ok" if response.status_code == 200 else "error"
    except Exception:
        pass
    return {"status": "ok" if postgres == "ok" and ollama == "ok" else "degraded", "postgresql": postgres, "ollama": ollama}

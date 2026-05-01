from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db

router = APIRouter()


@router.get("/")
async def get_users(_db: AsyncSession = Depends(get_db)):
    return {"message": "users list"}

from fastapi import APIRouter
from app.api.v1.endpoints import router as users

# NOTE: main app router to be served in main.py
api_router = APIRouter()
api_router.include_router(users, prefix="/users", tags=["Users"])

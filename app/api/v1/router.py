from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.events import router as events_router
from app.api.v1.reminders import router as reminders_router
from app.api.v1.users import router as users_router
from app.api.v1.venues import router as venues_router

# NOTE: main app router to be served in main.py
api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(events_router, prefix="/events", tags=["Events"])
api_router.include_router(reminders_router, prefix="/reminders", tags=["Reminders"])
api_router.include_router(users_router, prefix="/users", tags=["Users"])
api_router.include_router(venues_router, prefix="/venues", tags=["Venues"])

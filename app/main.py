from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.v1.router import api_router


app = FastAPI(
    title="EventSync",
    description="A platform to create and manage events, venues, and RSVPs.",
    version="1.0.0",
)


app.include_router(api_router, prefix="/api/v1")

# Serve the compiled frontend from the same FastAPI app.
# This keeps local development and production deployment paths simple.
app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")

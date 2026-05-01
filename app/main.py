from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.v1.router import api_router

app = FastAPI(title="Fast Backend")

app.include_router(api_router, prefix="/api/v1")

# serve frontend build
app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")

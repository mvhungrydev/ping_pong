from fastapi import FastAPI

from app.web.health import router as health_router

# The name `app` matters: the test imports it as "from app.main import app",
# and Uvicorn will start it as "app.main:app".
app = FastAPI()

# Copies the router's routes onto the app, so /health keeps the same URL.
# Later stories add more routers here.
app.include_router(health_router)

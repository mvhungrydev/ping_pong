from fastapi import FastAPI

from app.web.health import router as health_router
from app.web.ws import router as ws_router

# The name `app` matters: the test imports it as "from app.main import app",
# and Uvicorn will start it as "app.main:app".
app = FastAPI()

# Copies each router's routes onto the app, so /health and /ws keep the same
# URLs. Later stories add more routers here.
app.include_router(health_router)
app.include_router(ws_router)

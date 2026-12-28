from fastapi import FastAPI

from app.config import Config
from app.lobby.lobby import Lobby
from app.web.health import router as health_router
from app.web.ws import router as ws_router

# The name `app` matters: the test imports it as "from app.main import app",
# and Uvicorn will start it as "app.main:app".
app = FastAPI()

# Copies each router's routes onto the app, so /health and /ws keep the same
# URLs. Later stories add more routers here.
app.include_router(health_router)
app.include_router(ws_router)

# The one shared lobby. Every connection reads it from websocket.app.state, so
# they all see the same players. The test fixture in tests/web/conftest.py
# replaces it before each test.
app.state.lobby = Lobby(Config())

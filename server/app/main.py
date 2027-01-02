import os
import time

from fastapi import FastAPI

from app.config import Config
from app.lobby.heartbeat import Heartbeat
from app.lobby.lobby import Lobby
from app.web.health import router as health_router
from app.web.origins import parse_allowed_origins
from app.web.ws import router as ws_router

# The name `app` matters: the test imports it as "from app.main import app",
# and Uvicorn will start it as "app.main:app".
print("main.py: Creating the FastAPI app")
app = FastAPI()

# Copies each router's routes onto the app, so /health and /ws keep the same
# URLs. Later stories add more routers here.
print("main.py: Including the health and WebSocket routes")
app.include_router(health_router)
app.include_router(ws_router)

# The one shared Config. This is the only place that reads the environment,
# once at startup, so parse_allowed_origins itself stays pure. os.environ.get
# returns None when ALLOWED_ORIGINS is not set, and None becomes the default
# (only http://localhost:5173). To set it when running Uvicorn locally, put it
# in front of the command, for example:
#   ALLOWED_ORIGINS="http://localhost:5173,https://my-site.example" \
#       uvicorn app.main:app --reload
print("main.py: Building the config")
config = Config(
    allowed_origins=parse_allowed_origins(os.environ.get("ALLOWED_ORIGINS"))
)
app.state.config = config

# The one shared lobby. Every connection reads it from websocket.app.state, so
# they all see the same players. The test fixture in tests/web/conftest.py
# replaces it before each test.
print("main.py: Creating the shared lobby")
app.state.lobby = Lobby(config)

print("main.py: Creating the heartbeat with the real clock")
app.state.heartbeat = Heartbeat(app.state.lobby, config, time.monotonic)

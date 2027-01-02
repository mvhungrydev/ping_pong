import time

import pytest

from app.config import Config
from app.lobby.heartbeat import Heartbeat
from app.lobby.lobby import Lobby
from app.main import app


# autouse means every test in tests/web/ runs this without asking for it by
# name. The scope stays at the default (one run per test), so no test sees
# another one's players.
@pytest.fixture(autouse=True)
def fresh_lobby():
    print("conftest.py: Putting a fresh config, lobby and heartbeat on the app")
    # No yield or cleanup is needed: the next test replaces them again. A test
    # that wants other settings assigns its own Config to app.state.config.
    # monkeypatch.setattr is NOT used for this: State keeps its values in an
    # inner dict, so pytest cannot restore them and deletes the attribute.
    config = Config()
    app.state.config = config
    app.state.lobby = Lobby(config)
    # Built from the NEW lobby: a heartbeat left from an earlier test would still
    # point at that test's lobby. The real clock is fine here; a test that
    # controls time puts its own heartbeat on the app.
    app.state.heartbeat = Heartbeat(app.state.lobby, config, time.monotonic)

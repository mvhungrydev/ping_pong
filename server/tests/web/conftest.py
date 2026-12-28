import pytest

from app.config import Config
from app.lobby.lobby import Lobby
from app.main import app


# autouse means every test in tests/web/ runs this without asking for it by
# name. The scope stays at the default (one run per test), so no test sees
# another one's players.
@pytest.fixture(autouse=True)
def fresh_lobby():
    print("conftest.py: Putting a fresh lobby on the app")
    # No yield or cleanup is needed: the next test replaces it again.
    app.state.lobby = Lobby(Config())

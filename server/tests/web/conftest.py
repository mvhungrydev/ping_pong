import pytest

from app.config import Config
from app.lobby.lobby import Lobby
from app.main import app


# autouse means every test in tests/web/ runs this without asking for it by
# name. The scope stays at the default (one run per test), so no test sees
# another one's players.
@pytest.fixture(autouse=True)
def fresh_lobby():
    print("conftest.py: Putting a fresh config and lobby on the app")
    # No yield or cleanup is needed: the next test replaces them again. A test
    # that wants other settings assigns its own Config to app.state.config.
    # monkeypatch.setattr is NOT used for this: State keeps its values in an
    # inner dict, so pytest cannot restore them and deletes the attribute.
    config = Config()
    app.state.config = config
    app.state.lobby = Lobby(config)

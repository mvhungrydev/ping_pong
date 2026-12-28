import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web.origins import DEFAULT_ORIGIN


# The default scope is right: one client per test, so no test shares state with
# another.
@pytest.fixture
def client():
    print("conftest.py: Making a client with an allowed Origin header")
    # The default header is sent on every websocket_connect, so no test needs
    # to pass it. A header passed to one websocket_connect call overrides it,
    # and a plain TestClient(app) sends none.
    # Return, not yield: nothing needs cleaning up afterwards.
    return TestClient(app, headers={"origin": DEFAULT_ORIGIN})

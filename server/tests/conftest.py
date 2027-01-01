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
    #
    # The `with` matters for broadcasts: without it, every websocket_connect
    # starts its OWN event loop in its own thread, so a send from one
    # connection's handler to another connection's socket never arrives and
    # the test hangs. Inside the `with`, all connections share one loop, as
    # they do under Uvicorn. The code after `yield` runs when the test ends.
    with TestClient(app, headers={"origin": DEFAULT_ORIGIN}) as test_client:
        yield test_client

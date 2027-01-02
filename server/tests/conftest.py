import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web.origins import DEFAULT_ORIGIN


# autouse=True runs this for EVERY test in the project without the test asking
# for it, and autouse fixtures run before the others, so the banner comes before
# the client fixture's own print. With `pytest -s`, every print below a banner,
# from the test or from app code such as ws.py and lobby.py, belongs to that
# test. request.node is the test being run: .name is the function name and
# .nodeid is "file::function". The code after `yield` runs when the test ends,
# pass or fail.
@pytest.fixture(autouse=True)
def test_banner(request: pytest.FixtureRequest):
    # The leading blank line moves the banner off pytest's own progress line.
    print(f"\n===== RUNNING: {request.node.name} ({request.node.nodeid}) =====")
    yield
    print(f"===== FINISHED: {request.node.name} =====")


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

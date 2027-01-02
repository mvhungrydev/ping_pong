# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from starlette.websockets import WebSocketDisconnect  # noqa: E402

from app.config import Config  # noqa: E402
from app.main import app  # noqa: E402
from app.web.origins import DEFAULT_ORIGIN  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# How a refusal looks from a test: when the server closes the socket BEFORE
# accepting, the handshake fails and websocket_connect(...) itself raises
# WebSocketDisconnect, with code 1008. Wrap the connect in pytest.raises and
# check the code.
#
# A header passed to one websocket_connect call overrides the fixture's
# default. A plain TestClient(app) sends no Origin header at all.


# %%
def test_allowed_origin_is_accepted(client: TestClient):
    print("test_origin_check.py: This test checks that an allowed origin can connect")
    print("test_origin_check.py: Connecting with the default allowed origin")
    with client.websocket_connect("/ws"):
        # Reaching this line is the proof: the handshake was not refused.
        print("test_origin_check.py: Connection was accepted")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_allowed_origin_is_accepted")


# %%
def test_other_origin_is_refused(client: TestClient):
    print("test_origin_check.py: This test checks that another origin is refused")
    print("test_origin_check.py: Connecting with the origin https://evil.example")
    print("test_origin_check.py: Asserting if connecting with the origin https://evil.example raises WebSocketDisconnect")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "https://evil.example"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # 1008 is "policy violation", the code the server closes with.
    print(f"test_origin_check.py: Asserting if `error.value.code`: {error.value.code!r} equals 1008")
    assert error.value.code == 1008


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_other_origin_is_refused")


# %%
def test_look_alike_origin_is_refused(client: TestClient):
    print("test_origin_check.py: This test checks that a look-alike origin is refused")
    print("test_origin_check.py: Connecting with a look-alike origin")
    print(
        "test_origin_check.py: Asserting if connecting with the origin http://localhost:5173.evil.com "
        "raises WebSocketDisconnect"
    )
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "http://localhost:5173.evil.com"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # It starts with an allowed origin, but only an exact match is accepted.
    print(f"test_origin_check.py: Asserting if `error.value.code`: {error.value.code!r} equals 1008")
    assert error.value.code == 1008


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_look_alike_origin_is_refused")


# %%
def test_missing_origin_header_is_refused():
    print("test_origin_check.py: This test checks that a connection without an Origin header is refused")
    # A plain client, built here on purpose: the fixture would add the header.
    plain_client = TestClient(app)

    print("test_origin_check.py: Connecting with no Origin header")
    print("test_origin_check.py: Asserting if connecting with no Origin header raises WebSocketDisconnect")
    with pytest.raises(WebSocketDisconnect) as error:
        with plain_client.websocket_connect("/ws"):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    print(f"test_origin_check.py: Asserting if `error.value.code`: {error.value.code!r} equals 1008")
    assert error.value.code == 1008


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_missing_origin_header_is_refused")


# %%
def test_refused_connection_leaves_the_lobby_empty(client: TestClient):
    print("test_origin_check.py: This test checks that a refused connection leaves the lobby empty")
    print("test_origin_check.py: Attempting a connection that must be refused")
    print("test_origin_check.py: Asserting if connecting with the origin https://evil.example raises WebSocketDisconnect")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/ws", headers={"origin": "https://evil.example"}
        ):
            pass

    print(f"test_origin_check.py: Players: {app.state.lobby.players}")
    # A refused connection must leave no trace in the lobby.
    print(f"test_origin_check.py: Asserting if `len(app.state.lobby.players)`: {len(app.state.lobby.players)!r} equals 0")
    assert len(app.state.lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_refused_connection_leaves_the_lobby_empty")


# %%
def test_origin_from_the_variable_is_accepted(client: TestClient):
    print("test_origin_check.py: This test checks that an origin from ALLOWED_ORIGINS can connect")
    # The fixture in tests/web/conftest.py puts a fresh Config on the app
    # before each test, so this cannot leak into the next test.
    print("test_origin_check.py: Replacing the config: only a.example is allowed")
    app.state.config = Config(allowed_origins={"https://a.example"})

    print("test_origin_check.py: Connecting with the origin https://a.example")
    with client.websocket_connect("/ws", headers={"origin": "https://a.example"}):
        # Reaching this line proves the endpoint uses the configured set.
        print("test_origin_check.py: Connection was accepted")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_origin_from_the_variable_is_accepted")


# %%
def test_default_origin_is_refused_when_the_set_is_replaced(client: TestClient):
    print("test_origin_check.py: This test checks that the default origin is refused when the set is replaced")
    print("test_origin_check.py: Replacing the config: only a.example is allowed")
    app.state.config = Config(allowed_origins={"https://a.example"})

    # The fixture's default origin is localhost, which is no longer in the set.
    print("test_origin_check.py: Connecting with the default origin")
    print(f"test_origin_check.py: Asserting if connecting with the default origin {DEFAULT_ORIGIN} raises WebSocketDisconnect")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws"):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # The default is not special: the endpoint reads the set.
    print(f"test_origin_check.py: Asserting if `error.value.code`: {error.value.code!r} equals 1008")
    assert error.value.code == 1008


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_default_origin_is_refused_when_the_set_is_replaced")


# %%
def test_preview_origin_is_refused(client: TestClient):
    print("test_origin_check.py: This test checks that a preview origin is refused")
    # Only the production site is allowed. The addresses are made up.
    app.state.config = Config(allowed_origins={"https://my-app.azurestaticapps.net"})

    print("test_origin_check.py: Connecting with a preview environment origin")
    print(
        "test_origin_check.py: Asserting if connecting with the origin https://my-app-5.eastus2.azurestaticapps.net "
        "raises WebSocketDisconnect"
    )
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "https://my-app-5.eastus2.azurestaticapps.net"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # Story 1.6: Static Web Apps preview environments are not allowed. This
    # passes because the match is exact; it is here to name the criterion, so
    # a pattern added later fails with a clear name.
    print(f"test_origin_check.py: Asserting if `error.value.code`: {error.value.code!r} equals 1008")
    assert error.value.code == 1008


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origin_check.py", "test_preview_origin_is_refused")

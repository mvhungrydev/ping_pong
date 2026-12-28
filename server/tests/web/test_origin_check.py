import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.config import Config
from app.main import app

# How a refusal looks from a test: when the server closes the socket BEFORE
# accepting, the handshake fails and websocket_connect(...) itself raises
# WebSocketDisconnect, with code 1008. Wrap the connect in pytest.raises and
# check the code.
#
# A header passed to one websocket_connect call overrides the fixture's
# default. A plain TestClient(app) sends no Origin header at all.


def test_allowed_origin_is_accepted(client):
    print("test_origin_check.py: Connecting with the default allowed origin")
    with client.websocket_connect("/ws"):
        # Reaching this line is the proof: the handshake was not refused.
        print("test_origin_check.py: Connection was accepted")


def test_other_origin_is_refused(client):
    print("test_origin_check.py: Connecting with the origin https://evil.example")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "https://evil.example"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # 1008 is "policy violation", the code the server closes with.
    assert error.value.code == 1008


def test_look_alike_origin_is_refused(client):
    print("test_origin_check.py: Connecting with a look-alike origin")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "http://localhost:5173.evil.com"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # It starts with an allowed origin, but only an exact match is accepted.
    assert error.value.code == 1008


def test_missing_origin_header_is_refused():
    # A plain client, built here on purpose: the fixture would add the header.
    plain_client = TestClient(app)

    print("test_origin_check.py: Connecting with no Origin header")
    with pytest.raises(WebSocketDisconnect) as error:
        with plain_client.websocket_connect("/ws"):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    assert error.value.code == 1008


def test_refused_connection_leaves_the_lobby_empty(client):
    print("test_origin_check.py: Attempting a connection that must be refused")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/ws", headers={"origin": "https://evil.example"}
        ):
            pass

    print(f"test_origin_check.py: Players: {app.state.lobby.players}")
    # A refused connection must leave no trace in the lobby.
    assert len(app.state.lobby.players) == 0


def test_origin_from_the_variable_is_accepted(client):
    # The fixture in tests/web/conftest.py puts a fresh Config on the app
    # before each test, so this cannot leak into the next test.
    print("test_origin_check.py: Replacing the config: only a.example is allowed")
    app.state.config = Config(allowed_origins={"https://a.example"})

    print("test_origin_check.py: Connecting with the origin https://a.example")
    with client.websocket_connect("/ws", headers={"origin": "https://a.example"}):
        # Reaching this line proves the endpoint uses the configured set.
        print("test_origin_check.py: Connection was accepted")


def test_default_origin_is_refused_when_the_set_is_replaced(client):
    print("test_origin_check.py: Replacing the config: only a.example is allowed")
    app.state.config = Config(allowed_origins={"https://a.example"})

    # The fixture's default origin is localhost, which is no longer in the set.
    print("test_origin_check.py: Connecting with the default origin")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws"):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # The default is not special: the endpoint reads the set.
    assert error.value.code == 1008


def test_preview_origin_is_refused(client):
    # Only the production site is allowed. The addresses are made up.
    app.state.config = Config(allowed_origins={"https://my-app.azurestaticapps.net"})

    print("test_origin_check.py: Connecting with a preview environment origin")
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/ws", headers={"origin": "https://my-app-5.eastus2.azurestaticapps.net"}
        ):
            pass
    print(f"test_origin_check.py: Connection was refused with code {error.value.code}")

    # Story 1.6: Static Web Apps preview environments are not allowed. This
    # passes because the match is exact; it is here to name the criterion, so
    # a pattern added later fails with a clear name.
    assert error.value.code == 1008

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_ws_accepts_connection():
    # Entering the `with` block performs the WebSocket handshake. If the server
    # accepts, the block runs; if it refuses, or the route is missing, the
    # `with` line raises WebSocketDisconnect.
    print("Testing WebSocket connection to /ws")
    with client.websocket_connect("/ws"):
        print("Testing WebSocket connection to /ws")
        # Reaching this point is the proof, so there is nothing to assert.
        pass

# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import pytest  # noqa: E402

from tests.adhoc import run_test  # noqa: E402


# %%
def test_ws_accepts_connection(client):
    # Entering the `with` block performs the WebSocket handshake. If the server
    # accepts, the block runs; if it refuses, or the route is missing, the
    # `with` line raises WebSocketDisconnect.
    print("Testing WebSocket connection to /ws")
    with client.websocket_connect("/ws"):
        print("Testing WebSocket connection to /ws")
        # Reaching this point is the proof, so there is nothing to assert.
        pass


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_ws_accepts_connection")


# %%
def test_ws_bad_json_gets_error_and_stays_open(client):
    print("test_ws.py: Connecting to /ws to send bad json")
    with client.websocket_connect("/ws") as ws:
        # send_text, not send_json: send_json would encode the data first, so
        # it could never send text that is not valid JSON.
        print("test_ws.py: Sending text that is not json")
        ws.send_text("this is not json")

        # receive_json waits until the server sends something.
        print("test_ws.py: Waiting for the first reply")
        reply = ws.receive_json()
        print(f"test_ws.py: First reply: {reply}")
        assert reply["type"] == "error"
        assert reply["code"] == "bad_message"

        # A second bad message proves the connection stayed open. If the server
        # had closed the socket after the first error, this receive would raise
        # WebSocketDisconnect.
        print("test_ws.py: Sending a second bad message")
        ws.send_text("still not json")
        print("test_ws.py: Waiting for the second reply")
        reply = ws.receive_json()
        print(f"test_ws.py: Second reply: {reply}")
        assert reply["type"] == "error"
        assert reply["code"] == "bad_message"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_ws_bad_json_gets_error_and_stays_open")


# %%
# Runs once per kind of bad input. ids gives each case a short name, so the
# report says which kind failed instead of printing the raw text.
@pytest.mark.parametrize(
    "bad_text",
    [
        "this is not json",
        '{"type": "zzz"}',
        '{"type": "hello", "color": "red"}',
    ],
    ids=["not_json", "unknown_type", "missing_field"],
)
def test_ws_any_bad_input_gets_error_and_stays_open(client, bad_text):
    print(f"test_ws.py: Sending bad input: {bad_text}")
    with client.websocket_connect("/ws") as ws:
        ws.send_text(bad_text)
        reply = ws.receive_json()
        print(f"test_ws.py: First reply: {reply}")
        assert reply["type"] == "error"
        assert reply["code"] == "bad_message"

        # A second reply proves the connection stayed open after the first
        # error. A closed socket would raise WebSocketDisconnect here.
        print("test_ws.py: Sending the same bad input again")
        ws.send_text(bad_text)
        reply = ws.receive_json()
        print(f"test_ws.py: Second reply: {reply}")
        assert reply["type"] == "error"
        assert reply["code"] == "bad_message"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_ws_any_bad_input_gets_error_and_stays_open")

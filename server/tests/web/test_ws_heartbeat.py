# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402

from app.lobby.heartbeat import Heartbeat  # noqa: E402
from app.lobby.player import Player  # noqa: E402
from app.main import app  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# A reminder for every test below: receive_json waits forever if the server
# never replies, so a missing reply HANGS the test. Run these with a timeout.


# %%
def test_joining_starts_tracking_the_player(client: TestClient):
    print("test_ws_heartbeat.py: This test checks that joining over /ws starts tracking the player")

    # A clock that never moves, so the expected time is known exactly. 100.0 and
    # not 0.0, because 0.0 is what an untracked player has.
    def clock() -> float:
        return 100.0

    # The same fresh lobby and config that conftest.py put on the app.
    print("test_ws_heartbeat.py: Putting a heartbeat with a fixed clock on the app")
    app.state.heartbeat = Heartbeat(app.state.lobby, app.state.config, clock)

    with client.websocket_connect("/ws") as ws:
        print("test_ws_heartbeat.py: Sending hello as Ann")
        ws.send_json({"type": "hello", "name": "Ann", "color": "pink"})

        print("test_ws_heartbeat.py: Waiting for the welcome and the lobby list")
        welcome = ws.receive_json()
        ws.receive_json()

        # Read INSIDE the with block: closing the socket removes Ann from the lobby.
        print("test_ws_heartbeat.py: Looking up Ann in the lobby")
        ann: Player = app.state.lobby.players[welcome["player_id"]]

        print(f"test_ws_heartbeat.py: Asserting if `ann.last_heard`: {ann.last_heard} equals `clock()`: {clock()}")
        assert ann.last_heard == clock()


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_ws_heartbeat.py", "test_joining_starts_tracking_the_player")


# %%
def test_a_pong_over_the_socket_updates_last_heard(client: TestClient):
    print("test_ws_heartbeat.py: This test checks that a pong over /ws updates last_heard only")

    # A list, so the test can move the time after the heartbeat has the clock.
    now = [100.0]

    def clock() -> float:
        return now[0]

    print("test_ws_heartbeat.py: Putting a heartbeat with a movable clock on the app")
    app.state.heartbeat = Heartbeat(app.state.lobby, app.state.config, clock)

    with client.websocket_connect("/ws") as ws:
        print("test_ws_heartbeat.py: Sending hello as Ann")
        ws.send_json({"type": "hello", "name": "Ann", "color": "pink"})

        print("test_ws_heartbeat.py: Waiting for the welcome and the lobby list")
        welcome = ws.receive_json()
        ws.receive_json()

        print("test_ws_heartbeat.py: Moving the time to 120 and sending a pong")
        now[0] = 120.0
        ws.send_json({"type": "pong"})

        # A pong gets no reply, so the test cannot tell when the server has read
        # it. Messages are handled in order: once the error for this bad text
        # arrives, the pong has been handled. Bad text is never recorded.
        print("test_ws_heartbeat.py: Sending bad text and waiting for the error")
        ws.send_text("not json")
        ws.receive_json()

        print("test_ws_heartbeat.py: Looking up Ann in the lobby")
        ann: Player = app.state.lobby.players[welcome["player_id"]]

        print(f"test_ws_heartbeat.py: Asserting if `ann.last_heard`: {ann.last_heard} equals `clock()`: {clock()}")
        assert ann.last_heard == clock()

        # Still the join time: a pong must not reset the idle clock.
        print(f"test_ws_heartbeat.py: Asserting if `ann.last_active`: {ann.last_active} equals 100.0")
        assert ann.last_active == 100.0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_ws_heartbeat.py", "test_a_pong_over_the_socket_updates_last_heard")

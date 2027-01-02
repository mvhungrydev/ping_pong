# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.lobby.heartbeat import Heartbeat  # noqa: E402
from app.main import app  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# A reminder for every test below: receive_json waits forever if the server
# never replies, so a missing reply HANGS the test. Run these with a timeout.


# %%
def test_joining_starts_tracking_the_player(client):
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
        ann = app.state.lobby.players[welcome["player_id"]]

        print(f"test_ws_heartbeat.py: Asserting if `ann.last_heard`: {ann.last_heard} equals `clock()`: {clock()}")
        assert ann.last_heard == clock()


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_ws_heartbeat.py", "test_joining_starts_tracking_the_player")

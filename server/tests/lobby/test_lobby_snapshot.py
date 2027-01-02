# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.config import Config  # noqa: E402
from app.lobby.lobby import Lobby  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
def make_lobby():
    # A fresh, empty lobby for each test. test_lobby.py has its own copy; the
    # test file names must stay unique, so this one is local.
    return Lobby(Config())


# %%
def test_snapshot_of_an_empty_lobby_has_no_players():
    print("test_lobby_snapshot.py: This test checks that the snapshot of an empty lobby has no players")
    lobby = make_lobby()

    print("test_lobby_snapshot.py: Taking a snapshot of an empty lobby")
    snapshot = lobby.snapshot()
    print(f"test_lobby_snapshot.py: Snapshot: {snapshot}")

    # An empty list, not None and not an error.
    print(f'test_lobby_snapshot.py: Asserting if `snapshot.type`: {snapshot.type!r} equals "lobby"')
    assert snapshot.type == "lobby"

    print(f"test_lobby_snapshot.py: Asserting if `snapshot.players`: {snapshot.players!r} equals []")
    assert snapshot.players == []


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_snapshot.py", "test_snapshot_of_an_empty_lobby_has_no_players")


# %%
def test_snapshot_lists_every_player_with_the_four_fields():
    print("test_lobby_snapshot.py: This test checks that the snapshot lists every player with the four fields")
    lobby = make_lobby()
    mike = lobby.join("Mike", "red")
    ann = lobby.join("Ann", "pink")

    print("test_lobby_snapshot.py: Taking a snapshot with two players")
    snapshot = lobby.snapshot()
    print(f"test_lobby_snapshot.py: Snapshot: {snapshot}")

    print(f"test_lobby_snapshot.py: Asserting if `len(snapshot.players)`: {len(snapshot.players)!r} equals 2")
    assert len(snapshot.players) == 2
    # Player calls it id, the message calls it player_id: the id from the join
    # reply must come back under the message's name.
    by_id = {entry.player_id: entry for entry in snapshot.players}

    print(
        f"test_lobby_snapshot.py: Asserting if `by_id[mike.reply.player_id].name`: {by_id[mike.reply.player_id].name!r} "
        'equals "Mike"'
    )
    assert by_id[mike.reply.player_id].name == "Mike"

    print(
        "test_lobby_snapshot.py: Asserting if `by_id[mike.reply.player_id].color`: "
        f'{by_id[mike.reply.player_id].color!r} equals "red"'
    )
    assert by_id[mike.reply.player_id].color == "red"

    print(
        "test_lobby_snapshot.py: Asserting if `by_id[mike.reply.player_id].status`: "
        f'{by_id[mike.reply.player_id].status!r} equals "idle"'
    )
    assert by_id[mike.reply.player_id].status == "idle"

    print(
        f"test_lobby_snapshot.py: Asserting if `by_id[ann.reply.player_id].name`: {by_id[ann.reply.player_id].name!r} "
        'equals "Ann"'
    )
    assert by_id[ann.reply.player_id].name == "Ann"

    print(
        f"test_lobby_snapshot.py: Asserting if `by_id[ann.reply.player_id].color`: {by_id[ann.reply.player_id].color!r} "
        'equals "pink"'
    )
    assert by_id[ann.reply.player_id].color == "pink"

    print(
        "test_lobby_snapshot.py: Asserting if `by_id[ann.reply.player_id].status`: "
        f'{by_id[ann.reply.player_id].status!r} equals "idle"'
    )
    assert by_id[ann.reply.player_id].status == "idle"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_snapshot.py", "test_snapshot_lists_every_player_with_the_four_fields")


# %%
def test_snapshot_does_not_contain_the_session_token():
    print("test_lobby_snapshot.py: This test checks that the snapshot does not contain the session token")
    lobby = make_lobby()
    mike = lobby.join("Mike", "red")

    print("test_lobby_snapshot.py: Taking a snapshot and dumping it to JSON")
    text = lobby.snapshot().model_dump_json()
    print(f"test_lobby_snapshot.py: Snapshot JSON: {text}")

    # A client may only receive what snapshot() chooses to copy, and the token
    # is a secret.
    print(f"test_lobby_snapshot.py: Asserting if `mike.player.token not in text`: {mike.player.token not in text}")
    assert mike.player.token not in text


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_snapshot.py", "test_snapshot_does_not_contain_the_session_token")


# %%
def test_snapshot_reflects_a_status_change():
    print("test_lobby_snapshot.py: This test checks that the snapshot shows a changed status")
    lobby = make_lobby()
    mike = lobby.join("Mike", "red")

    print("test_lobby_snapshot.py: Changing Mike's status to playing")
    mike.player.status = "playing"
    snapshot = lobby.snapshot()
    print(f"test_lobby_snapshot.py: Snapshot: {snapshot}")

    # Every status change broadcasts a new snapshot, so it must read the
    # current status each time.
    print(
        f"test_lobby_snapshot.py: Asserting if `snapshot.players[0].status`: {snapshot.players[0].status!r} equals "
        '"playing"'
    )
    assert snapshot.players[0].status == "playing"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_snapshot.py", "test_snapshot_reflects_a_status_change")


# %%
def test_snapshot_is_a_copy_not_the_live_players():
    print("test_lobby_snapshot.py: This test checks that the snapshot is a copy, not the live players")
    lobby = make_lobby()
    mike = lobby.join("Mike", "red")

    print("test_lobby_snapshot.py: Taking a snapshot while Mike is idle")
    earlier = lobby.snapshot()

    print("test_lobby_snapshot.py: Changing Mike's status to playing afterwards")
    mike.player.status = "playing"
    print(f"test_lobby_snapshot.py: Earlier snapshot: {earlier}")

    # A snapshot is a photograph: a list already on its way out must not
    # change when a player changes afterwards.
    print(f'test_lobby_snapshot.py: Asserting if `earlier.players[0].status`: {earlier.players[0].status!r} equals "idle"')
    assert earlier.players[0].status == "idle"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_snapshot.py", "test_snapshot_is_a_copy_not_the_live_players")

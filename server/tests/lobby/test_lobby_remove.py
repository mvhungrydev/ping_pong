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
    # A fresh, empty lobby for each test. The test file names must stay unique,
    # so this helper is local to this file.
    return Lobby(Config())


# %%
def test_removing_a_player_takes_them_out_of_the_lobby():
    print("test_lobby_remove.py: This test checks that remove takes the player out of the lobby")
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(ann.player.id)

    print(f"test_lobby_remove.py: Players left: {lobby.players}")

    print(
        f"test_lobby_remove.py: Asserting if `ann.player.id`: {ann.player.id!r} is not in the `lobby.players`: "
        f"{lobby.players!r}"
    )
    assert ann.player.id not in lobby.players

    print(f"test_lobby_remove.py: Asserting if `lobby.players`: {lobby.players!r} equals {{}}")
    assert lobby.players == {}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_remove.py", "test_removing_a_player_takes_them_out_of_the_lobby")


# %%
def test_removing_a_player_frees_their_name():
    print("test_lobby_remove.py: This test checks that a removed player's name can be used again")
    lobby = make_lobby()
    first = lobby.join("Ann", "pink")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(first.player.id)

    # The bug this prevents: a player who closed their tab could not come back
    # under the same name, because the old entry was still taking it.
    print("test_lobby_remove.py: Joining as Ann again")
    second = lobby.join("Ann", "pink")
    print(f"test_lobby_remove.py: Second join reply: {second.reply.type}")

    print(f'test_lobby_remove.py: Asserting if `second.reply.type`: {second.reply.type!r} equals "welcome"')
    assert second.reply.type == "welcome"

    print(f"test_lobby_remove.py: Asserting if `second.player`: {second.player!r} is not None")
    assert second.player is not None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_remove.py", "test_removing_a_player_frees_their_name")


# %%
def test_removing_one_player_leaves_the_others():
    print("test_lobby_remove.py: This test checks that removing one player leaves the others")
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")
    ben = lobby.join("Ben", "red")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(ann.player.id)

    snapshot = lobby.snapshot()
    print(f"test_lobby_remove.py: Snapshot after removing Ann: {snapshot}")

    # Only Ann goes: Ben is still stored and still listed.
    print(f"test_lobby_remove.py: Asserting if `ben.player.id`: {ben.player.id!r} is in the `lobby.players`: {lobby.players!r}")
    assert ben.player.id in lobby.players
    names = [entry.name for entry in snapshot.players]

    print(f'test_lobby_remove.py: Asserting if `names`: {names!r} equals ["Ben"]')
    assert names == ["Ben"]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_remove.py", "test_removing_one_player_leaves_the_others")


# %%
def test_removing_an_unknown_id_does_nothing():
    print("test_lobby_remove.py: This test checks that removing an unknown id does nothing")
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")

    # A failed send and a closed socket can both try to remove the same player,
    # so removing someone who is not there must not raise.
    print("test_lobby_remove.py: Removing an id that is not in the lobby")
    lobby.remove("no-such-id")

    print(f"test_lobby_remove.py: Players left: {lobby.players}")

    print(
        f"test_lobby_remove.py: Asserting if `list(lobby.players)`: {list(lobby.players)!r} equals `[ann.player.id]`: "
        f"{[ann.player.id]!r}"
    )
    assert list(lobby.players) == [ann.player.id]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_remove.py", "test_removing_an_unknown_id_does_nothing")

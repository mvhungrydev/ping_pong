# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import asyncio  # noqa: E402
import json  # noqa: E402

from app.config import Config  # noqa: E402
from app.lobby.lobby import Lobby  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
class RecordingSender:
    """Stands in for a websocket. Records every text sent to it."""

    def __init__(self):
        self.sent = []

    async def send_text(self, text: str):
        print(f"RecordingSender: recording text: {text}")
        self.sent.append(text)


# %%
class FailingSender:
    """Stands in for a socket that has just died: every send raises."""

    async def send_text(self, text: str):
        print("FailingSender: the socket is dead, raising")
        raise RuntimeError("socket is dead")


# %%
def make_lobby():
    # A fresh, empty lobby for each test. The test file names must stay
    # unique, so this helper is local.
    return Lobby(Config())


# %%
def test_broadcast_sends_the_list_to_everyone():
    print("test_lobby_broadcast.py: This test checks that broadcast sends the lobby list to everyone")
    lobby = make_lobby()
    senders = [RecordingSender(), RecordingSender(), RecordingSender()]
    for name, sender in zip(["Mike", "Ann", "Bob"], senders, strict=True):
        lobby.join(name, "red", sender)

    print("test_lobby_broadcast.py: Broadcasting to three players")
    asyncio.run(lobby.broadcast())

    for sender in senders:
        # Exactly one message each, and it is the full list.
        print(f"test_lobby_broadcast.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1")
        assert len(sender.sent) == 1
        data = json.loads(sender.sent[0])
        print(f"test_lobby_broadcast.py: A player received: {data}")

        print(f'test_lobby_broadcast.py: Asserting if `data["type"]`: {data["type"]!r} equals "lobby"')
        assert data["type"] == "lobby"

        print(f'test_lobby_broadcast.py: Asserting if `len(data["players"])`: {len(data["players"])!r} equals 3')
        assert len(data["players"]) == 3


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_broadcast.py", "test_broadcast_sends_the_list_to_everyone")


# %%
def test_a_failing_sender_does_not_stop_the_others():
    print("test_lobby_broadcast.py: This test checks that one failing sender does not stop the others")
    lobby = make_lobby()
    first = RecordingSender()
    last = RecordingSender()
    lobby.join("Mike", "red", first)
    lobby.join("Ann", "pink", FailingSender())
    lobby.join("Bob", "green", last)

    print("test_lobby_broadcast.py: Broadcasting with one dead socket")
    # Reaching the next line means broadcast did not raise.
    asyncio.run(lobby.broadcast())

    # The dead socket is in the middle, so both players around it must still
    # have received the list.
    print(f"test_lobby_broadcast.py: Asserting if `len(first.sent)`: {len(first.sent)!r} equals 1")
    assert len(first.sent) == 1

    print(f"test_lobby_broadcast.py: Asserting if `len(last.sent)`: {len(last.sent)!r} equals 1")
    assert len(last.sent) == 1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_broadcast.py", "test_a_failing_sender_does_not_stop_the_others")


# %%
def test_a_failed_send_does_not_remove_the_player():
    print("test_lobby_broadcast.py: This test checks that a failed send does not remove the player")
    lobby = make_lobby()
    lobby.join("Mike", "red", RecordingSender())
    lobby.join("Ann", "pink", FailingSender())

    print("test_lobby_broadcast.py: Broadcasting with one dead socket")
    asyncio.run(lobby.broadcast())
    print(f"test_lobby_broadcast.py: Players left: {len(lobby.players)}")

    # Removal belongs to the disconnect path (story 1.4 step 4), where the dead
    # socket's own receive loop ends. Broadcasting must not remove anyone.
    print(f"test_lobby_broadcast.py: Asserting if `len(lobby.players)`: {len(lobby.players)!r} equals 2")
    assert len(lobby.players) == 2


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_broadcast.py", "test_a_failed_send_does_not_remove_the_player")


# %%
def test_players_without_a_sender_are_skipped():
    print("test_lobby_broadcast.py: This test checks that players without a sender are skipped")
    lobby = make_lobby()
    sender = RecordingSender()
    lobby.join("Mike", "red", sender)
    # No sender at all: join's default is None.
    lobby.join("Ann", "pink")

    print("test_lobby_broadcast.py: Broadcasting with one player that has no sender")
    asyncio.run(lobby.broadcast())

    # Mike still gets a list that includes both players.
    print(f"test_lobby_broadcast.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1")
    assert len(sender.sent) == 1

    print(
        'test_lobby_broadcast.py: Asserting if `len(json.loads(sender.sent[0])["players"])`: '
        f"{len(json.loads(sender.sent[0])["players"])!r} equals 2"
    )
    assert len(json.loads(sender.sent[0])["players"]) == 2


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_broadcast.py", "test_players_without_a_sender_are_skipped")


# %%
def test_broadcast_on_an_empty_lobby_does_nothing():
    print("test_lobby_broadcast.py: This test checks that broadcast on an empty lobby does nothing")
    lobby = make_lobby()

    print("test_lobby_broadcast.py: Broadcasting to an empty lobby")
    # Reaching the next line means it did not raise.
    asyncio.run(lobby.broadcast())
    print("test_lobby_broadcast.py: Broadcast finished")

    print(f"test_lobby_broadcast.py: Asserting if `len(lobby.players)`: {len(lobby.players)!r} equals 0")
    assert len(lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby_broadcast.py", "test_broadcast_on_an_empty_lobby_does_nothing")

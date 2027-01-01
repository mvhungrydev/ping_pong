import asyncio
import json

from app.config import Config
from app.lobby.lobby import Lobby


class RecordingSender:
    """Stands in for a websocket. Records every text sent to it."""

    def __init__(self):
        self.sent = []

    async def send_text(self, text):
        print(f"RecordingSender: recording text: {text}")
        self.sent.append(text)


class FailingSender:
    """Stands in for a socket that has just died: every send raises."""

    async def send_text(self, text):
        print("FailingSender: the socket is dead, raising")
        raise RuntimeError("socket is dead")


def make_lobby():
    # A fresh, empty lobby for each test. The test file names must stay
    # unique, so this helper is local.
    return Lobby(Config())


def test_broadcast_sends_the_list_to_everyone():
    lobby = make_lobby()
    senders = [RecordingSender(), RecordingSender(), RecordingSender()]
    for name, sender in zip(["Mike", "Ann", "Bob"], senders, strict=True):
        lobby.join(name, "red", sender)

    print("test_lobby_broadcast.py: Broadcasting to three players")
    asyncio.run(lobby.broadcast())

    for sender in senders:
        # Exactly one message each, and it is the full list.
        assert len(sender.sent) == 1
        data = json.loads(sender.sent[0])
        print(f"test_lobby_broadcast.py: A player received: {data}")
        assert data["type"] == "lobby"
        assert len(data["players"]) == 3


def test_a_failing_sender_does_not_stop_the_others():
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
    assert len(first.sent) == 1
    assert len(last.sent) == 1


def test_a_failed_send_does_not_remove_the_player():
    lobby = make_lobby()
    lobby.join("Mike", "red", RecordingSender())
    lobby.join("Ann", "pink", FailingSender())

    print("test_lobby_broadcast.py: Broadcasting with one dead socket")
    asyncio.run(lobby.broadcast())
    print(f"test_lobby_broadcast.py: Players left: {len(lobby.players)}")

    # Removal belongs to the disconnect path (story 1.4 step 4), where the dead
    # socket's own receive loop ends. Broadcasting must not remove anyone.
    assert len(lobby.players) == 2


def test_players_without_a_sender_are_skipped():
    lobby = make_lobby()
    sender = RecordingSender()
    lobby.join("Mike", "red", sender)
    # No sender at all: join's default is None.
    lobby.join("Ann", "pink")

    print("test_lobby_broadcast.py: Broadcasting with one player that has no sender")
    asyncio.run(lobby.broadcast())

    # Mike still gets a list that includes both players.
    assert len(sender.sent) == 1
    assert len(json.loads(sender.sent[0])["players"]) == 2


def test_broadcast_on_an_empty_lobby_does_nothing():
    lobby = make_lobby()

    print("test_lobby_broadcast.py: Broadcasting to an empty lobby")
    # Reaching the next line means it did not raise.
    asyncio.run(lobby.broadcast())
    print("test_lobby_broadcast.py: Broadcast finished")

    assert len(lobby.players) == 0

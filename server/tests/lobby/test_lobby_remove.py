from app.config import Config
from app.lobby.lobby import Lobby


def make_lobby():
    # A fresh, empty lobby for each test. The test file names must stay unique,
    # so this helper is local to this file.
    return Lobby(Config())


def test_removing_a_player_takes_them_out_of_the_lobby():
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(ann.player.id)

    print(f"test_lobby_remove.py: Players left: {lobby.players}")
    assert ann.player.id not in lobby.players
    assert lobby.players == {}


def test_removing_a_player_frees_their_name():
    lobby = make_lobby()
    first = lobby.join("Ann", "pink")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(first.player.id)

    # The bug this prevents: a player who closed their tab could not come back
    # under the same name, because the old entry was still taking it.
    print("test_lobby_remove.py: Joining as Ann again")
    second = lobby.join("Ann", "pink")
    print(f"test_lobby_remove.py: Second join reply: {second.reply.type}")

    assert second.reply.type == "welcome"
    assert second.player is not None


def test_removing_one_player_leaves_the_others():
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")
    ben = lobby.join("Ben", "red")

    print("test_lobby_remove.py: Removing Ann")
    lobby.remove(ann.player.id)

    snapshot = lobby.snapshot()
    print(f"test_lobby_remove.py: Snapshot after removing Ann: {snapshot}")

    # Only Ann goes: Ben is still stored and still listed.
    assert ben.player.id in lobby.players
    names = [entry.name for entry in snapshot.players]
    assert names == ["Ben"]


def test_removing_an_unknown_id_does_nothing():
    lobby = make_lobby()
    ann = lobby.join("Ann", "pink")

    # A failed send and a closed socket can both try to remove the same player,
    # so removing someone who is not there must not raise.
    print("test_lobby_remove.py: Removing an id that is not in the lobby")
    lobby.remove("no-such-id")

    print(f"test_lobby_remove.py: Players left: {lobby.players}")
    assert list(lobby.players) == [ann.player.id]

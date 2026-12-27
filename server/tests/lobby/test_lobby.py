from app.config import Config
from app.lobby.lobby import Lobby
from app.protocol.messages import Error, Welcome


def make_lobby(config=None):
    # A fresh, empty lobby for each test, so no test sees another one's players.
    # A test can pass its own Config instead of the defaults.
    return Lobby(config if config is not None else Config())


def test_valid_join_returns_welcome():
    lobby = make_lobby()

    print("test_lobby.py: Joining as Mike with red")
    result = lobby.join("Mike", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    assert isinstance(result.reply, Welcome)
    assert result.reply.player_id != ""
    assert result.reply.session_token != ""
    # This is a fresh join, not a resumed seat.
    assert result.reply.resumed is False
    # The rules come from the config, not from numbers typed into join.
    assert result.reply.rules.points_to_win == 11
    assert result.reply.rules.win_margin == 2
    assert result.player is not None


def test_join_stores_the_cleaned_name_and_fixed_color():
    lobby = make_lobby()

    print("test_lobby.py: Joining with a messy name and an unknown color")
    result = lobby.join("  Mike   V ", "chartreuse")
    print(f"test_lobby.py: Joined player: {result.player}")

    # The name was trimmed and collapsed, and the unknown color became red.
    assert result.player.name == "Mike V"
    assert result.player.color == "red"


def test_same_name_in_another_case_is_name_taken():
    lobby = make_lobby()
    lobby.join("Mike", "red")

    print("test_lobby.py: Joining again as mIKE")
    result = lobby.join("mIKE", "black")
    print(f"test_lobby.py: Second join reply: {result.reply}")

    assert isinstance(result.reply, Error)
    assert result.reply.code == "name_taken"
    assert result.player is None


def test_refused_join_does_not_add_the_player():
    lobby = make_lobby()
    lobby.join("Mike", "red")

    print("test_lobby.py: Joining again as mIKE, which must be refused")
    lobby.join("mIKE", "black")
    print(f"test_lobby.py: Players in the lobby: {len(lobby.players)}")

    # Only the first Mike is online. The refused one was never stored.
    assert len(lobby.players) == 1


def test_invalid_name_is_refused_and_not_added():
    lobby = make_lobby()

    print("test_lobby.py: Joining with the invalid name !!!")
    result = lobby.join("!!!", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    assert isinstance(result.reply, Error)
    assert result.reply.code == "invalid_name"
    assert result.player is None
    assert len(lobby.players) == 0


def test_names_that_differ_only_in_spaces_and_case_collide():
    lobby = make_lobby()
    lobby.join("Mike  V", "red")

    print("test_lobby.py: Joining as 'mike v', the same name once cleaned")
    result = lobby.join("mike v", "red")
    print(f"test_lobby.py: Second join reply: {result.reply}")

    # Uniqueness compares the cleaned name, not the raw text.
    assert isinstance(result.reply, Error)
    assert result.reply.code == "name_taken"


def test_two_joins_get_different_ids_and_tokens():
    lobby = make_lobby()

    print("test_lobby.py: Joining as Mike and as Ann")
    mike = lobby.join("Mike", "red")
    ann = lobby.join("Ann", "pink")
    print(f"test_lobby.py: Joined {mike.player} and {ann.player}")

    # A hard-coded or reused id or token would make these equal.
    assert mike.player.id != ann.player.id
    assert mike.player.token != ann.player.token


def test_join_uses_the_config_it_is_given():
    lobby = make_lobby(Config(max_name_length=5))

    print("test_lobby.py: Joining as Michael with a name limit of 5")
    result = lobby.join("Michael", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    # Seven characters is over this config's limit, so the limit is not
    # hard-coded to 16 inside join.
    assert isinstance(result.reply, Error)
    assert result.reply.code == "invalid_name"

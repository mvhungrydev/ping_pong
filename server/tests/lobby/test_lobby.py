# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.config import Config  # noqa: E402
from app.lobby.lobby import Lobby  # noqa: E402
from app.protocol.messages import Error, Welcome  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
def make_lobby(config: Config | None = None):
    # A fresh, empty lobby for each test, so no test sees another one's players.
    # A test can pass its own Config instead of the defaults.
    return Lobby(config if config is not None else Config())


# %%
def test_valid_join_returns_welcome():
    print(
        "test_lobby.py: This test checks that a valid join returns a Welcome message with a player ID and session token."
    )
    lobby = make_lobby()

    print("test_lobby.py: Joining as Mike with red")
    result = lobby.join("Mike", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    print(
        f"test_lobby.py: Asserting if `result.reply`: {result.reply} is an instance of  {Welcome}"
    )
    assert isinstance(result.reply, Welcome)

    print(
        f"test_lobby.py: Asserting if player ID `result.reply.player_id`: {result.reply.player_id} is not empty"
    )
    assert result.reply.player_id != ""

    print(
        f"test_lobby.py: Asserting if session token `result.reply.session_token`: {result.reply.session_token} is not empty"
    )
    assert result.reply.session_token != ""
    # This is a fresh join, not a resumed seat.

    print(
        f"test_lobby.py: Asserting if `result.reply.resumed` {result.reply.resumed} is False"
    )
    assert result.reply.resumed is False
    # The rules come from the config, not from numbers typed into join.

    print(
        f"test_lobby.py: Asserting if `result.reply.rules.points_to_win`: {result.reply.rules.points_to_win} equals 11"
    )
    assert result.reply.rules.points_to_win == 11

    print(
        f"test_lobby.py: Asserting if `result.reply.rules.win_margin`: {result.reply.rules.win_margin} equals 2"
    )
    assert result.reply.rules.win_margin == 2

    print(f"test_lobby.py: Asserting if `result.player`: {result.player} is not None")
    assert result.player is not None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby.py", "test_valid_join_returns_welcome")


# %%
def test_join_stores_the_cleaned_name_and_fixed_color():
    print(
        "test_lobby.py: This test checks that join stores the cleaned name and the color"
    )
    lobby = make_lobby()

    print("test_lobby.py: Joining with a messy name and an unknown color")
    result = lobby.join("  Mike   V ", "chartreuse")
    print(f"test_lobby.py: Joined player: {result.player}")

    # The name was trimmed and collapsed, and the unknown color became red.
    print(
        f'test_lobby.py: Asserting if `result.player.name`: {result.player.name!r} equals "Mike V"'
    )
    assert result.player.name == "Mike V"

    print(
        f'test_lobby.py: Asserting if `result.player.color`: {result.player.color!r} equals "red"'
    )
    assert result.player.color == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(
        "tests/lobby/test_lobby.py", "test_join_stores_the_cleaned_name_and_fixed_color"
    )


# %%
def test_same_name_in_another_case_is_name_taken():
    print(
        "test_lobby.py: This test checks that the same name in another case is refused as name_taken"
    )
    lobby = make_lobby()
    lobby.join("Mike", "red")

    print("test_lobby.py: Joining again as mIKE")
    result = lobby.join("mIKE", "black")
    print(f"test_lobby.py: Second join reply: {result.reply}")

    print(
        f"test_lobby.py: Asserting if the type of `result.reply`: {type(result.reply).__name__} is Error"
    )
    assert isinstance(result.reply, Error)

    print(
        f'test_lobby.py: Asserting if `result.reply.code`: {result.reply.code!r} equals "name_taken"'
    )
    assert result.reply.code == "name_taken"

    print(f"test_lobby.py: Asserting if `result.player`: {result.player!r} is None")
    assert result.player is None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(
        "tests/lobby/test_lobby.py", "test_same_name_in_another_case_is_name_taken"
    )


# %%
def test_refused_join_does_not_add_the_player():
    print("test_lobby.py: This test checks that a refused join does not add a player")
    lobby = make_lobby()
    lobby.join("Mike", "red")

    print("test_lobby.py: Joining again as mIKE, which must be refused")
    lobby.join("mIKE", "black")
    print(f"test_lobby.py: Players in the lobby: {len(lobby.players)}")

    # Only the first Mike is online. The refused one was never stored.
    print(
        f"test_lobby.py: Asserting if `len(lobby.players)`: {len(lobby.players)!r} equals 1"
    )
    assert len(lobby.players) == 1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby.py", "test_refused_join_does_not_add_the_player")


# %%
def test_invalid_name_is_refused_and_not_added():
    print(
        "test_lobby.py: This test checks that an invalid name is refused and not added"
    )
    lobby = make_lobby()

    print("test_lobby.py: Joining with the invalid name !!!")
    result = lobby.join("!!!", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    print(
        f"test_lobby.py: Asserting if the type of `result.reply`: {type(result.reply).__name__} is Error"
    )
    assert isinstance(result.reply, Error)

    print(
        f'test_lobby.py: Asserting if `result.reply.code`: {result.reply.code!r} equals "invalid_name"'
    )
    assert result.reply.code == "invalid_name"

    print(f"test_lobby.py: Asserting if `result.player`: {result.player!r} is None")
    assert result.player is None

    print(
        f"test_lobby.py: Asserting if `len(lobby.players)`: {len(lobby.players)!r} equals 0"
    )
    assert len(lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby.py", "test_invalid_name_is_refused_and_not_added")


# %%
def test_names_that_differ_only_in_spaces_and_case_collide():
    print(
        "test_lobby.py: This test checks that names that differ only in spaces and case collide"
    )
    lobby = make_lobby()
    lobby.join("Mike  V", "red")

    print("test_lobby.py: Joining as 'mike v', the same name once cleaned")
    result = lobby.join("mike v", "red")
    print(f"test_lobby.py: Second join reply: {result.reply}")

    # Uniqueness compares the cleaned name, not the raw text.
    print(
        f"test_lobby.py: Asserting if the type of `result.reply`: {type(result.reply).__name__} is Error"
    )
    assert isinstance(result.reply, Error)

    print(
        f'test_lobby.py: Asserting if `result.reply.code`: {result.reply.code!r} equals "name_taken"'
    )
    assert result.reply.code == "name_taken"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(
        "tests/lobby/test_lobby.py",
        "test_names_that_differ_only_in_spaces_and_case_collide",
    )


# %%
def test_two_joins_get_different_ids_and_tokens():
    print("test_lobby.py: This test checks that two joins get different ids and tokens")
    lobby = make_lobby()

    print("test_lobby.py: Joining as Mike and as Ann")
    mike = lobby.join("Mike", "red")
    ann = lobby.join("Ann", "pink")
    print(f"test_lobby.py: Joined {mike.player} and {ann.player}")

    # A hard-coded or reused id or token would make these equal.
    print(
        f"test_lobby.py: Asserting if `mike.player.id`: {mike.player.id!r} is not `ann.player.id`: {ann.player.id!r}"
    )
    assert mike.player.id != ann.player.id

    print(
        f"test_lobby.py: Asserting if `mike.player.token != ann.player.token`: {mike.player.token != ann.player.token}"
    )
    assert mike.player.token != ann.player.token


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby.py", "test_two_joins_get_different_ids_and_tokens")


# %%
def test_join_uses_the_config_it_is_given():
    print("test_lobby.py: This test checks that join follows the config it is given")
    lobby = make_lobby(Config(max_name_length=5))

    print("test_lobby.py: Joining as Michael with a name limit of 5")
    result = lobby.join("Michael", "red")
    print(f"test_lobby.py: Join reply: {result.reply}")

    # Seven characters is over this config's limit, so the limit is not
    # hard-coded to 16 inside join.
    print(
        f"test_lobby.py: Asserting if the type of `result.reply`: {type(result.reply).__name__} is Error"
    )
    assert isinstance(result.reply, Error)

    print(
        f'test_lobby.py: Asserting if `result.reply.code`: {result.reply.code!r} equals "invalid_name"'
    )
    assert result.reply.code == "invalid_name"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_lobby.py", "test_join_uses_the_config_it_is_given")

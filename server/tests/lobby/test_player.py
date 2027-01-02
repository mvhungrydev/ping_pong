# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.lobby.player import Player  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
def test_new_player_starts_idle():
    print("test_player.py: This test checks that a new player stores its values and starts idle")
    print("test_player.py: Building a player")
    player = Player("p1", "Mike", "red", "tok")
    print(f"test_player.py: Built player: {player}")

    # Status is not an argument: every new player starts idle.
    print(f'test_player.py: Asserting if `player.status`: {player.status!r} equals "idle"')
    assert player.status == "idle"
    # The four fixed fields hold exactly what was passed in.
    print(f'test_player.py: Asserting if `player.id`: {player.id!r} equals "p1"')
    assert player.id == "p1"

    print(f'test_player.py: Asserting if `player.name`: {player.name!r} equals "Mike"')
    assert player.name == "Mike"

    print(f'test_player.py: Asserting if `player.color`: {player.color!r} equals "red"')
    assert player.color == "red"

    print(f'test_player.py: Asserting if `player.token == "tok"`: {player.token == "tok"}')
    assert player.token == "tok"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_player.py", "test_new_player_starts_idle")


# %%
def test_player_repr_shows_name_and_hides_token():
    print("test_player.py: This test checks that the player repr shows the name and hides the token")
    player = Player("p1", "Mike", "red", "secret-token")

    print("test_player.py: Taking the repr of a player")
    text = repr(player)
    print(f"test_player.py: Repr is: {text}")

    print(f'test_player.py: Asserting if "Mike" is in `text`: {text!r}')
    assert "Mike" in text
    # The token is a secret, so it must never end up in printed output.
    print(f'test_player.py: Asserting if `"secret-token" not in text`: {"secret-token" not in text}')
    assert "secret-token" not in text


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_player.py", "test_player_repr_shows_name_and_hides_token")

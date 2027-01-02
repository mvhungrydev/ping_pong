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
    print("test_player.py: Building a player")
    player = Player("p1", "Mike", "red", "tok")
    print(f"test_player.py: Built player: {player}")

    # Status is not an argument: every new player starts idle.
    assert player.status == "idle"
    # The four fixed fields hold exactly what was passed in.
    assert player.id == "p1"
    assert player.name == "Mike"
    assert player.color == "red"
    assert player.token == "tok"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_new_player_starts_idle")


# %%
def test_player_repr_shows_name_and_hides_token():
    player = Player("p1", "Mike", "red", "secret-token")

    print("test_player.py: Taking the repr of a player")
    text = repr(player)
    print(f"test_player.py: Repr is: {text}")

    assert "Mike" in text
    # The token is a secret, so it must never end up in printed output.
    assert "secret-token" not in text


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_player_repr_shows_name_and_hides_token")

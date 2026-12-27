from app.lobby.player import Player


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


def test_player_repr_shows_name_and_hides_token():
    player = Player("p1", "Mike", "red", "secret-token")

    print("test_player.py: Taking the repr of a player")
    text = repr(player)
    print(f"test_player.py: Repr is: {text}")

    assert "Mike" in text
    # The token is a secret, so it must never end up in printed output.
    assert "secret-token" not in text

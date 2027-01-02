# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402

from app.lobby.player import Player  # noqa: E402
from app.main import app  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# A reminder for every test below: receive_json waits forever if the server
# never replies, so a missing reply HANGS the test. Run these with a timeout
# (rmt does this for you).


# %%
def test_hello_gets_welcome(client: TestClient):
    print("test_join.py: This test checks that a hello gets a welcome")
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        print(f'test_join.py: Asserting if `reply["type"]`: {reply["type"]!r} equals "welcome"')
        assert reply["type"] == "welcome"

        print(f'test_join.py: Asserting if `reply["player_id"]`: {reply["player_id"]!r} is not ""')
        assert reply["player_id"] != ""

        print(f'test_join.py: Asserting if `reply["session_token"] != ""`: {reply["session_token"] != ""}')
        assert reply["session_token"] != ""
        # This is a fresh join, not a resumed seat.
        print(f'test_join.py: Asserting if `reply["resumed"]`: {reply["resumed"]!r} is False')
        assert reply["resumed"] is False
        # The client needs the rules to show the real ones before any match.
        print(
            f'test_join.py: Asserting if `reply["rules"]`: {reply["rules"]!r} equals {{"points_to_win": 11, '
            '"win_margin": 2}'
        )
        assert reply["rules"] == {"points_to_win": 11, "win_margin": 2}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_hello_gets_welcome")


# %%
def test_second_client_with_taken_name_gets_name_taken(client: TestClient):
    print("test_join.py: This test checks that a second client with a taken name gets name_taken")
    # Two connections open at the same time, as two real players would be.
    with client.websocket_connect("/ws") as first:
        with client.websocket_connect("/ws") as second:
            print("test_join.py: First client sends hello as Mike")
            first.send_json({"type": "hello", "name": "Mike", "color": "red"})
            first_reply = first.receive_json()
            print(f"test_join.py: First client received: {first_reply}")

            print("test_join.py: Second client sends hello as mike")
            second.send_json({"type": "hello", "name": "mike", "color": "black"})
            second_reply = second.receive_json()
            print(f"test_join.py: Second client received: {second_reply}")

            # The lobby is shared, so the second socket sees the first one's
            # player. One lobby per socket would have accepted it.
            print(f'test_join.py: Asserting if `first_reply["type"]`: {first_reply["type"]!r} equals "welcome"')
            assert first_reply["type"] == "welcome"

            print(f'test_join.py: Asserting if `second_reply["type"]`: {second_reply["type"]!r} equals "error"')
            assert second_reply["type"] == "error"

            print(f'test_join.py: Asserting if `second_reply["code"]`: {second_reply["code"]!r} equals "name_taken"')
            assert second_reply["code"] == "name_taken"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_second_client_with_taken_name_gets_name_taken")


# %%
def test_refused_hello_does_not_add_a_player(client: TestClient):
    print("test_join.py: This test checks that a refused hello does not add a player")
    with client.websocket_connect("/ws") as first:
        with client.websocket_connect("/ws") as second:
            first.send_json({"type": "hello", "name": "Mike", "color": "red"})
            first.receive_json()

            print("test_join.py: Second client sends the taken name mike")
            second.send_json({"type": "hello", "name": "mike", "color": "black"})
            second.receive_json()

            print(f"test_join.py: Players: {app.state.lobby.players}")
            # Only the first Mike is online. The refused one was never stored.
            print(f"test_join.py: Asserting if `len(app.state.lobby.players)`: {len(app.state.lobby.players)!r} equals 1")
            assert len(app.state.lobby.players) == 1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_refused_hello_does_not_add_a_player")


# %%
def test_bad_name_gets_invalid_name(client: TestClient):
    print("test_join.py: This test checks that a bad name gets invalid_name")
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello with the invalid name !!!")
        ws.send_json({"type": "hello", "name": "!!!", "color": "red"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        print(f'test_join.py: Asserting if `reply["type"]`: {reply["type"]!r} equals "error"')
        assert reply["type"] == "error"

        print(f'test_join.py: Asserting if `reply["code"]`: {reply["code"]!r} equals "invalid_name"')
        assert reply["code"] == "invalid_name"

        print(f"test_join.py: Asserting if `len(app.state.lobby.players)`: {len(app.state.lobby.players)!r} equals 0")
        assert len(app.state.lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_bad_name_gets_invalid_name")


# %%
def test_unknown_color_is_stored_as_red(client: TestClient):
    print("test_join.py: This test checks that an unknown color is stored as red")
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello with the color chartreuse")
        ws.send_json({"type": "hello", "name": "Mike", "color": "chartreuse"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        print(f'test_join.py: Asserting if `reply["type"]`: {reply["type"]!r} equals "welcome"')
        assert reply["type"] == "welcome"
        stored: list[Player] = list(app.state.lobby.players.values())
        print(f"test_join.py: Stored players: {stored}")
        # The server never stores a value the client invented.
        print(f"test_join.py: Asserting if `len(stored)`: {len(stored)!r} equals 1")
        assert len(stored) == 1

        print(f'test_join.py: Asserting if `stored[0].color`: {stored[0].color!r} equals "red"')
        assert stored[0].color == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_unknown_color_is_stored_as_red")


# %%
def test_message_before_hello_gets_not_joined(client: TestClient):
    print("test_join.py: This test checks that a message before hello gets not_joined")
    with client.websocket_connect("/ws") as ws:
        # swing needs no fields, so the message is valid and only the missing
        # hello is the problem.
        print("test_join.py: Sending swing before any hello")
        ws.send_json({"type": "swing"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        print(f'test_join.py: Asserting if `reply["type"]`: {reply["type"]!r} equals "error"')
        assert reply["type"] == "error"

        print(f'test_join.py: Asserting if `reply["code"]`: {reply["code"]!r} equals "not_joined"')
        assert reply["code"] == "not_joined"
        # Nothing changed: no player was added.
        print(f"test_join.py: Asserting if `len(app.state.lobby.players)`: {len(app.state.lobby.players)!r} equals 0")
        assert len(app.state.lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_message_before_hello_gets_not_joined")


# %%
def test_not_joined_keeps_the_connection_open(client: TestClient):
    print("test_join.py: This test checks that the connection stays open after not_joined")
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending swing before any hello")
        ws.send_json({"type": "swing"})
        refusal = ws.receive_json()
        print(f"test_join.py: Received reply: {refusal}")

        # The same connection must still be usable, so a mistake before
        # joining does not end it.
        print("test_join.py: Sending hello on the same connection")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        print(f'test_join.py: Asserting if `refusal["code"]`: {refusal["code"]!r} equals "not_joined"')
        assert refusal["code"] == "not_joined"

        print(f'test_join.py: Asserting if `reply["type"]`: {reply["type"]!r} equals "welcome"')
        assert reply["type"] == "welcome"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_not_joined_keeps_the_connection_open")


# %%
def test_second_hello_on_a_joined_connection_is_refused(client: TestClient):
    print("test_join.py: This test checks that a second hello on one connection is refused")
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        first = ws.receive_json()
        print(f"test_join.py: Received reply: {first}")
        # After welcome the server sends the lobby list. Read it here, or it
        # would be mistaken for the reply to the second hello.
        lobby_list = ws.receive_json()
        print(f"test_join.py: Received the lobby list: {lobby_list['type']}")

        # A DIFFERENT name: with the same name, name_taken would be the reply
        # and would hide the bug.
        print("test_join.py: Sending a second hello as Ann on the same connection")
        ws.send_json({"type": "hello", "name": "Ann", "color": "pink"})
        second = ws.receive_json()
        print(f"test_join.py: Received reply: {second}")

        print(f'test_join.py: Asserting if `first["type"]`: {first["type"]!r} equals "welcome"')
        assert first["type"] == "welcome"

        print(f'test_join.py: Asserting if `second["type"]`: {second["type"]!r} equals "error"')
        assert second["type"] == "error"

        print(f'test_join.py: Asserting if `second["code"]`: {second["code"]!r} equals "bad_message"')
        assert second["code"] == "bad_message"

        # One socket is one player, so no orphan player was added.
        stored: list[Player] = list(app.state.lobby.players.values())
        print(f"test_join.py: Stored players: {stored}")

        print(f"test_join.py: Asserting if `len(stored)`: {len(stored)!r} equals 1")
        assert len(stored) == 1

        print(f'test_join.py: Asserting if `stored[0].name`: {stored[0].name!r} equals "Mike"')
        assert stored[0].name == "Mike"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_join.py", "test_second_hello_on_a_joined_connection_is_refused")

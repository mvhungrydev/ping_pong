# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.main import app  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# A reminder for every test below: receive_json waits forever if the server
# never replies, so a missing reply HANGS the test. Run these with a timeout
# (rmt does this for you).


# %%
def test_hello_gets_welcome(client):
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        assert reply["type"] == "welcome"
        assert reply["player_id"] != ""
        assert reply["session_token"] != ""
        # This is a fresh join, not a resumed seat.
        assert reply["resumed"] is False
        # The client needs the rules to show the real ones before any match.
        assert reply["rules"] == {"points_to_win": 11, "win_margin": 2}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_hello_gets_welcome")


# %%
def test_second_client_with_taken_name_gets_name_taken(client):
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
            assert first_reply["type"] == "welcome"
            assert second_reply["type"] == "error"
            assert second_reply["code"] == "name_taken"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_second_client_with_taken_name_gets_name_taken")


# %%
def test_refused_hello_does_not_add_a_player(client):
    with client.websocket_connect("/ws") as first:
        with client.websocket_connect("/ws") as second:
            first.send_json({"type": "hello", "name": "Mike", "color": "red"})
            first.receive_json()

            print("test_join.py: Second client sends the taken name mike")
            second.send_json({"type": "hello", "name": "mike", "color": "black"})
            second.receive_json()

            print(f"test_join.py: Players: {app.state.lobby.players}")
            # Only the first Mike is online. The refused one was never stored.
            assert len(app.state.lobby.players) == 1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_refused_hello_does_not_add_a_player")


# %%
def test_bad_name_gets_invalid_name(client):
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello with the invalid name !!!")
        ws.send_json({"type": "hello", "name": "!!!", "color": "red"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        assert reply["type"] == "error"
        assert reply["code"] == "invalid_name"
        assert len(app.state.lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_bad_name_gets_invalid_name")


# %%
def test_unknown_color_is_stored_as_red(client):
    with client.websocket_connect("/ws") as ws:
        print("test_join.py: Sending hello with the color chartreuse")
        ws.send_json({"type": "hello", "name": "Mike", "color": "chartreuse"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        assert reply["type"] == "welcome"
        stored = list(app.state.lobby.players.values())
        print(f"test_join.py: Stored players: {stored}")
        # The server never stores a value the client invented.
        assert len(stored) == 1
        assert stored[0].color == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_unknown_color_is_stored_as_red")


# %%
def test_message_before_hello_gets_not_joined(client):
    with client.websocket_connect("/ws") as ws:
        # swing needs no fields, so the message is valid and only the missing
        # hello is the problem.
        print("test_join.py: Sending swing before any hello")
        ws.send_json({"type": "swing"})

        print("test_join.py: Waiting for the reply")
        reply = ws.receive_json()
        print(f"test_join.py: Received reply: {reply}")

        assert reply["type"] == "error"
        assert reply["code"] == "not_joined"
        # Nothing changed: no player was added.
        assert len(app.state.lobby.players) == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_message_before_hello_gets_not_joined")


# %%
def test_not_joined_keeps_the_connection_open(client):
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

        assert refusal["code"] == "not_joined"
        assert reply["type"] == "welcome"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_not_joined_keeps_the_connection_open")


# %%
def test_second_hello_on_a_joined_connection_is_refused(client):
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

        assert first["type"] == "welcome"
        assert second["type"] == "error"
        assert second["code"] == "bad_message"

        # One socket is one player, so no orphan player was added.
        stored = list(app.state.lobby.players.values())
        print(f"test_join.py: Stored players: {stored}")
        assert len(stored) == 1
        assert stored[0].name == "Mike"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test(_this_file, "test_second_hello_on_a_joined_connection_is_refused")

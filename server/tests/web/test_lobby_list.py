# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402
from starlette.testclient import WebSocketTestSession  # noqa: E402

from tests.adhoc import run_test  # noqa: E402

# Reminder for every test below: receive_json waits forever if the server never
# sends the message, so a missing list HANGS the test. Run these with a timeout
# (rmt does this for you). Use the `client` fixture from tests/conftest.py.
#
# Order of messages after a successful hello: welcome first, THEN the list.
# Everyone already online gets the new list too. A refused hello broadcasts
# nothing.


# %%
def test_next_message_after_welcome_is_the_list_with_the_joiner(client: TestClient):
    print("test_lobby_list.py: This test checks that the message after welcome is the list with the joiner")
    with client.websocket_connect("/ws") as ws:
        print("test_lobby_list.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        welcome = ws.receive_json()
        print(f"test_lobby_list.py: Received welcome: {welcome['type']}")

        print("test_lobby_list.py: Waiting for the next message")
        after = ws.receive_json()
        print(f"test_lobby_list.py: Received the next message: {after}")

        print(f'test_lobby_list.py: Asserting if `welcome["type"]`: {welcome["type"]!r} equals "welcome"')
        assert welcome["type"] == "welcome"
        # The ordering rule: the list comes right after welcome, not before.
        print(f'test_lobby_list.py: Asserting if `after["type"]`: {after["type"]!r} equals "lobby"')
        assert after["type"] == "lobby"
        # The list includes the joiner themselves.
        ids = [entry["player_id"] for entry in after["players"]]

        print(f'test_lobby_list.py: Asserting if `welcome["player_id"]`: {welcome["player_id"]!r} is in the `ids`: {ids!r}')
        assert welcome["player_id"] in ids


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_next_message_after_welcome_is_the_list_with_the_joiner")


# %%
def test_everyone_already_online_gets_the_new_list(client: TestClient):
    print("test_lobby_list.py: This test checks that everyone already online gets the new list")
    with client.websocket_connect("/ws") as a:
        with client.websocket_connect("/ws") as b:
            print("test_lobby_list.py: A sends hello as Mike")
            a.send_json({"type": "hello", "name": "Mike", "color": "red"})
            a.receive_json()
            a.receive_json()

            print("test_lobby_list.py: B sends hello as Ann")
            b.send_json({"type": "hello", "name": "Ann", "color": "pink"})

            print("test_lobby_list.py: Waiting for A's next message")
            a_next = a.receive_json()
            print(f"test_lobby_list.py: A received: {a_next}")
            print("test_lobby_list.py: Waiting for B's two messages")
            b_welcome = b.receive_json()
            b_list = b.receive_json()
            print(f"test_lobby_list.py: B received: {b_welcome['type']}, {b_list}")

            # A, who was already online, is told about the new player.
            print(f'test_lobby_list.py: Asserting if `a_next["type"]`: {a_next["type"]!r} equals "lobby"')
            assert a_next["type"] == "lobby"

            print(f'test_lobby_list.py: Asserting if `len(a_next["players"])`: {len(a_next["players"])!r} equals 2')
            assert len(a_next["players"]) == 2
            # B gets welcome first and then the list, in that order.
            print(f'test_lobby_list.py: Asserting if `b_welcome["type"]`: {b_welcome["type"]!r} equals "welcome"')
            assert b_welcome["type"] == "welcome"

            print(f'test_lobby_list.py: Asserting if `b_list["type"]`: {b_list["type"]!r} equals "lobby"')
            assert b_list["type"] == "lobby"

            print(f'test_lobby_list.py: Asserting if `len(b_list["players"])`: {len(b_list["players"])!r} equals 2')
            assert len(b_list["players"]) == 2


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_everyone_already_online_gets_the_new_list")


# %%
def test_list_entries_have_only_the_four_fields(client: TestClient):
    print("test_lobby_list.py: This test checks that list entries have only the four fields")
    with client.websocket_connect("/ws") as ws:
        print("test_lobby_list.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        ws.receive_json()

        print("test_lobby_list.py: Waiting for the list")
        lobby_list = ws.receive_json()
        entry = lobby_list["players"][0]
        print(f"test_lobby_list.py: First entry: {entry}")

        # No token and no match data: only what other players may see.
        print(
            f'test_lobby_list.py: Asserting if `set(entry.keys())`: {set(entry.keys())!r} equals {{"player_id", "name", '
            '"color", "status"}'
        )
        assert set(entry.keys()) == {"player_id", "name", "color", "status"}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_list_entries_have_only_the_four_fields")


# %%
def test_a_refused_hello_does_not_broadcast(client: TestClient):
    print("test_lobby_list.py: This test checks that a refused hello does not broadcast")
    with client.websocket_connect("/ws") as a:
        with client.websocket_connect("/ws") as b:
            with client.websocket_connect("/ws") as c:
                print("test_lobby_list.py: A sends hello as Mike")
                a.send_json({"type": "hello", "name": "Mike", "color": "red"})
                a.receive_json()
                a.receive_json()

                print("test_lobby_list.py: B sends the taken name mIKE")
                b.send_json({"type": "hello", "name": "mIKE", "color": "red"})
                refusal = b.receive_json()
                print(f"test_lobby_list.py: B received: {refusal}")

                print("test_lobby_list.py: C sends hello as Cleo")
                c.send_json({"type": "hello", "name": "Cleo", "color": "green"})

                print("test_lobby_list.py: Waiting for A's next message")
                a_next = a.receive_json()
                print(f"test_lobby_list.py: A received: {a_next}")

                print(f'test_lobby_list.py: Asserting if `refusal["type"]`: {refusal["type"]!r} equals "error"')
                assert refusal["type"] == "error"
                # If B's refusal had broadcast, A would have received an extra
                # list first. A's next list holds exactly A and C.
                print(f'test_lobby_list.py: Asserting if `a_next["type"]`: {a_next["type"]!r} equals "lobby"')
                assert a_next["type"] == "lobby"
                names = sorted(entry["name"] for entry in a_next["players"])

                print(f'test_lobby_list.py: Asserting if `names`: {names!r} equals ["Cleo", "Mike"]')
                assert names == ["Cleo", "Mike"]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_a_refused_hello_does_not_broadcast")


# %%
def test_when_a_player_leaves_the_others_get_a_list_without_them(client: TestClient):
    print("test_lobby_list.py: This test checks that when a player leaves, the others get a list without them")
    # Ben is the outer block and stays. Ann is the inner block and leaves: the
    # inner block closes first, while Ben is still connected.
    with client.websocket_connect("/ws") as ben:
        print("test_lobby_list.py: Ben sends hello")
        ben.send_json({"type": "hello", "name": "Ben", "color": "red"})
        ben.receive_json()
        ben.receive_json()

        with client.websocket_connect("/ws") as ann:
            print("test_lobby_list.py: Ann sends hello")
            ann.send_json({"type": "hello", "name": "Ann", "color": "pink"})
            ann.receive_json()
            ann.receive_json()

            # Ann's join also sent Ben a list. Read it here, or Ben's next read
            # below would return it instead of the message about Ann leaving.
            print("test_lobby_list.py: Ben reads the list sent because Ann joined")
            ben.receive_json()

            print("test_lobby_list.py: Ann leaves the lobby")
        # Leaving Ann's block closed her socket.

        print("test_lobby_list.py: Waiting for Ben's next message")
        after_leave = ben.receive_json()
        print(f"test_lobby_list.py: Ben received: {after_leave}")

        print(f'test_lobby_list.py: Asserting if `after_leave["type"]`: {after_leave["type"]!r} equals "lobby"')
        assert after_leave["type"] == "lobby"
        # Only Ben is left in the list.
        names = [entry["name"] for entry in after_leave["players"]]

        print(f'test_lobby_list.py: Asserting if `names`: {names!r} equals ["Ben"]')
        assert names == ["Ben"]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_when_a_player_leaves_the_others_get_a_list_without_them")


# %%
def test_a_connection_that_never_joined_leaving_changes_nothing(client: TestClient):
    print("test_lobby_list.py: This test checks that a connection that never joined changes nothing when it leaves")
    # Ben is the outer block and stays. The visitor and Cleo are opened inside
    # it, one after the other.
    with client.websocket_connect("/ws") as ben:
        print("test_lobby_list.py: Ben sends hello")
        ben.send_json({"type": "hello", "name": "Ben", "color": "red"})
        ben.receive_json()
        ben.receive_json()

        # The visitor never sends hello, so ws.py has no player for it. When its
        # block ends, the socket closes and the finally in ws.py runs with
        # player = None. Without the `player is not None` guard, the error
        # surfaces here, when this block ends.
        with client.websocket_connect("/ws"):
            print("test_lobby_list.py: A visitor connects and sends nothing")
        print("test_lobby_list.py: The visitor has left")

        with client.websocket_connect("/ws") as cleo:
            print("test_lobby_list.py: Cleo sends hello")
            cleo.send_json({"type": "hello", "name": "Cleo", "color": "green"})
            cleo.receive_json()
            cleo.receive_json()

            # receive_json cannot prove that nothing arrived: it would wait
            # forever. So Cleo's join is the message that IS expected, and the
            # first message Ben gets must be hers. If the visitor's close had
            # broadcast, Ben would get a stale list with only Ben first.
            print("test_lobby_list.py: Waiting for Ben's next message")
            after = ben.receive_json()
            print(f"test_lobby_list.py: Ben received: {after}")

            print(f'test_lobby_list.py: Asserting if `after["type"]`: {after["type"]!r} equals "lobby"')
            assert after["type"] == "lobby"
            names = sorted(entry["name"] for entry in after["players"])

            print(f'test_lobby_list.py: Asserting if `names`: {names!r} equals ["Ben", "Cleo"]')
            assert names == ["Ben", "Cleo"]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_a_connection_that_never_joined_leaving_changes_nothing")


# %%
def say_hello(ws: WebSocketTestSession, name: str, color: str):
    # Sends hello and reads what the joiner gets back: welcome first, then the
    # list. Returns the list. Only the type of the welcome is printed, because a
    # welcome carries the session token.
    print(f"test_lobby_list.py: {name} sends hello")
    ws.send_json({"type": "hello", "name": name, "color": color})
    welcome = ws.receive_json()
    print(f"test_lobby_list.py: {name} received {welcome['type']}")
    return ws.receive_json()


# %%
def test_four_players_each_receive_all_four_entries(client: TestClient):
    print("test_lobby_list.py: This test checks that four players each receive all four entries")
    with client.websocket_connect("/ws") as ann:
        with client.websocket_connect("/ws") as ben:
            with client.websocket_connect("/ws") as cleo:
                with client.websocket_connect("/ws") as dan:
                    # Every join sends a list to everyone online, so each read
                    # below clears exactly one message. The joiner reads welcome
                    # and the list; everyone already online reads one list.
                    say_hello(ann, "Ann", "pink")

                    say_hello(ben, "Ben", "red")
                    ann.receive_json()

                    say_hello(cleo, "Cleo", "green")
                    ann.receive_json()
                    ben.receive_json()

                    # Dan's join sends the list with all four players. These
                    # four lists are the ones the test checks.
                    dan_list = say_hello(dan, "Dan", "black")
                    print("test_lobby_list.py: Reading the list the other three received")
                    ann_list = ann.receive_json()
                    ben_list = ben.receive_json()
                    cleo_list = cleo.receive_json()

                    final_lists = [ann_list, ben_list, cleo_list, dan_list]
                    for lobby_list in final_lists:
                        print(f"test_lobby_list.py: A final list: {lobby_list}")

                    # Everyone should get the same snapshot, so every list must hold
                    # the same four ids as Ann's.
                    first_ids = {entry["player_id"] for entry in ann_list["players"]}

                    for lobby_list in final_lists:
                        print(
                            f'test_lobby_list.py: Asserting if `lobby_list["type"]`: {lobby_list["type"]!r} equals '
                            '"lobby"'
                        )
                        assert lobby_list["type"] == "lobby"
                        names = sorted(entry["name"] for entry in lobby_list["players"])

                        print(f'test_lobby_list.py: Asserting if `names`: {names!r} equals ["Ann", "Ben", "Cleo", "Dan"]')
                        assert names == ["Ann", "Ben", "Cleo", "Dan"]
                        for entry in lobby_list["players"]:
                            # Only what other players may see: no token and no
                            # match data.
                            print(
                                f"test_lobby_list.py: Asserting if `set(entry.keys())`: {set(entry.keys())!r} equals "
                                '{"player_id", "name", "color", "status"}'
                            )
                            assert set(entry.keys()) == {"player_id", "name", "color", "status"}

                            print(f'test_lobby_list.py: Asserting if `entry["status"]`: {entry["status"]!r} equals "idle"')
                            assert entry["status"] == "idle"

                        ids = {entry["player_id"] for entry in lobby_list["players"]}

                        print(f"test_lobby_list.py: Asserting if `ids`: {ids!r} equals `first_ids`: {first_ids!r}")
                        assert ids == first_ids


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_lobby_list.py", "test_four_players_each_receive_all_four_entries")

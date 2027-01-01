# Reminder for every test below: receive_json waits forever if the server never
# sends the message, so a missing list HANGS the test. Run these with a timeout
# (rmt does this for you). Use the `client` fixture from tests/conftest.py.
#
# Order of messages after a successful hello: welcome first, THEN the list.
# Everyone already online gets the new list too. A refused hello broadcasts
# nothing.


def test_next_message_after_welcome_is_the_list_with_the_joiner(client):
    with client.websocket_connect("/ws") as ws:
        print("test_lobby_list.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        welcome = ws.receive_json()
        print(f"test_lobby_list.py: Received welcome: {welcome['type']}")

        print("test_lobby_list.py: Waiting for the next message")
        after = ws.receive_json()
        print(f"test_lobby_list.py: Received the next message: {after}")

        assert welcome["type"] == "welcome"
        # The ordering rule: the list comes right after welcome, not before.
        assert after["type"] == "lobby"
        # The list includes the joiner themselves.
        ids = [entry["player_id"] for entry in after["players"]]
        assert welcome["player_id"] in ids


def test_everyone_already_online_gets_the_new_list(client):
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
            assert a_next["type"] == "lobby"
            assert len(a_next["players"]) == 2
            # B gets welcome first and then the list, in that order.
            assert b_welcome["type"] == "welcome"
            assert b_list["type"] == "lobby"
            assert len(b_list["players"]) == 2


def test_list_entries_have_only_the_four_fields(client):
    with client.websocket_connect("/ws") as ws:
        print("test_lobby_list.py: Sending hello as Mike")
        ws.send_json({"type": "hello", "name": "Mike", "color": "red"})
        ws.receive_json()

        print("test_lobby_list.py: Waiting for the list")
        lobby_list = ws.receive_json()
        entry = lobby_list["players"][0]
        print(f"test_lobby_list.py: First entry: {entry}")

        # No token and no match data: only what other players may see.
        assert set(entry.keys()) == {"player_id", "name", "color", "status"}


def test_a_refused_hello_does_not_broadcast(client):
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

                assert refusal["type"] == "error"
                # If B's refusal had broadcast, A would have received an extra
                # list first. A's next list holds exactly A and C.
                assert a_next["type"] == "lobby"
                names = sorted(entry["name"] for entry in a_next["players"])
                assert names == ["Cleo", "Mike"]

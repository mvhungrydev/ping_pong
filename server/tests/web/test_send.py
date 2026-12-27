import asyncio
import json

from app.protocol.messages import Error, InviteIncoming, Lobby, LobbyPlayer
from app.protocol.send_message import send_message


class FakeWebSocket:
    """Stands in for a real WebSocket. Records what the helper sends."""

    def __init__(self):
        self.sent = []

    async def send_text(self, text: str):
        print(f"FakeWebSocket: recording text: {text}")
        self.sent.append(text)

def test_send_message_sends_error_as_json():
    print("test_send.py: Building an error message and a fake websocket")
    fake = FakeWebSocket()
    error = Error(code="bad_message", message="Message was not valid")

    print("test_send.py: Sending the error through send_message")
    asyncio.run(send_message(fake, error))

    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    # type == "error" and code == "bad_message".
    message_data = json.loads(fake.sent[0])
    print(f"test_send.py: Parsed message data: {message_data}")
    assert (message_data["type"] == "error"
            ), f"Expected type 'error', got {message_data['type']}"
    assert (message_data["code"] == "bad_message"
            ), f"Expected code 'bad_message', got {message_data['code']}"



def test_send_message_writes_from_not_from_id():
    print("test_send.py: Building an invite_incoming message")
    fake = FakeWebSocket()
    print("test_send.py: Creating invite_incoming message with from_id='abc'")
    invite = InviteIncoming(from_id="abc", name="Mike", expires_in=30)
    asyncio.run(send_message(fake, invite))
    # Count first, so an empty list fails with this message and not IndexError.
    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    data = json.loads(fake.sent[0])
    assert (
        data["from"] == "abc"
    ), f"Expected 'from' to be 'abc', got {data['from']}"
    # The comma goes AFTER the closing parenthesis. Inside it, this would be a
    # tuple, which is always true, and the assert could never fail.
    assert (
        "from_id" not in data
    ), f"Expected 'from_id' not in data, but it was present: {data}"


def test_send_message_sends_lobby_with_nested_players():
    print("test_send.py: Building a lobby message and a fake websocket")
    fake = FakeWebSocket()
    print("test_send.py: Creating a lobby with one nested player")
    player = LobbyPlayer(player_id="p1", name="Mike", color="red", status="idle")
    lobby = Lobby(players=[player])

    print("test_send.py: Sending the lobby through send_message")
    asyncio.run(send_message(fake, lobby))

    # Count first, so an empty list fails with this message and not IndexError.
    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    data = json.loads(fake.sent[0])
    print(f"test_send.py: Parsed lobby data: {data}")
    assert (
        data["type"] == "lobby"
    ), f"Expected type 'lobby', got {data['type']}"
    assert (
        len(data["players"]) == 1
    ), f"Expected 1 player, got {len(data['players'])}"
    # The nested model came out as a plain dict, and its allowed values
    # (color, status) reached the JSON as strings.
    first = data["players"][0]
    assert first["name"] == "Mike", f"Expected name 'Mike', got {first['name']}"
    assert first["color"] == "red", f"Expected color 'red', got {first['color']}"
    assert (
        first["status"] == "idle"
    ), f"Expected status 'idle', got {first['status']}"

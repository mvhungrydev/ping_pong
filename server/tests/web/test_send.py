# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import asyncio  # noqa: E402
import json  # noqa: E402

from app.protocol.messages import Error, InviteIncoming, Lobby, LobbyPlayer  # noqa: E402
from app.protocol.send_message import send_message  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
class FakeWebSocket:
    """Stands in for a real WebSocket. Records what the helper sends."""

    def __init__(self):
        self.sent = []

    async def send_text(self, text: str):
        print(f"FakeWebSocket: recording text: {text}")
        self.sent.append(text)


# %%
def test_send_message_sends_error_as_json():
    print("test_send.py: This test checks that send_message sends an error as JSON")
    print("test_send.py: Building an error message and a fake websocket")
    fake = FakeWebSocket()
    error = Error(code="bad_message", message="Message was not valid")

    print("test_send.py: Sending the error through send_message")
    asyncio.run(send_message(fake, error))

    print(f"test_send.py: Asserting if `len(fake.sent)`: {len(fake.sent)!r} equals 1")
    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    # type == "error" and code == "bad_message".
    message_data = json.loads(fake.sent[0])
    print(f"test_send.py: Parsed message data: {message_data}")

    print(f'test_send.py: Asserting if `message_data["type"]`: {message_data["type"]!r} equals "error"')
    assert (message_data["type"] == "error"
            ), f"Expected type 'error', got {message_data['type']}"

    print(f'test_send.py: Asserting if `message_data["code"]`: {message_data["code"]!r} equals "bad_message"')
    assert (message_data["code"] == "bad_message"
            ), f"Expected code 'bad_message', got {message_data['code']}"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_send.py", "test_send_message_sends_error_as_json")


# %%
def test_send_message_writes_from_not_from_id():
    print("test_send.py: This test checks that send_message writes from, not from_id")
    print("test_send.py: Building an invite_incoming message")
    fake = FakeWebSocket()
    print("test_send.py: Creating invite_incoming message with from_id='abc'")
    invite = InviteIncoming(from_id="abc", name="Mike", expires_in=30)
    asyncio.run(send_message(fake, invite))
    # Count first, so an empty list fails with this message and not IndexError.
    print(f"test_send.py: Asserting if `len(fake.sent)`: {len(fake.sent)!r} equals 1")
    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    data = json.loads(fake.sent[0])

    print(f'test_send.py: Asserting if `data["from"]`: {data["from"]!r} equals "abc"')
    assert (
        data["from"] == "abc"
    ), f"Expected 'from' to be 'abc', got {data['from']}"
    # The comma goes AFTER the closing parenthesis. Inside it, this would be a
    # tuple, which is always true, and the assert could never fail.
    print(f'test_send.py: Asserting if "from_id" is not in the `data`: {data!r}')
    assert (
        "from_id" not in data
    ), f"Expected 'from_id' not in data, but it was present: {data}"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_send.py", "test_send_message_writes_from_not_from_id")


# %%
def test_send_message_sends_lobby_with_nested_players():
    print("test_send.py: This test checks that send_message sends a lobby with its players")
    print("test_send.py: Building a lobby message and a fake websocket")
    fake = FakeWebSocket()
    print("test_send.py: Creating a lobby with one nested player")
    player = LobbyPlayer(player_id="p1", name="Mike", color="red", status="idle")
    lobby = Lobby(players=[player])

    print("test_send.py: Sending the lobby through send_message")
    asyncio.run(send_message(fake, lobby))

    # Count first, so an empty list fails with this message and not IndexError.
    print(f"test_send.py: Asserting if `len(fake.sent)`: {len(fake.sent)!r} equals 1")
    assert len(fake.sent) == 1, f"Expected 1 message sent, got {len(fake.sent)}"
    data = json.loads(fake.sent[0])
    print(f"test_send.py: Parsed lobby data: {data}")

    print(f'test_send.py: Asserting if `data["type"]`: {data["type"]!r} equals "lobby"')
    assert (
        data["type"] == "lobby"
    ), f"Expected type 'lobby', got {data['type']}"

    print(f'test_send.py: Asserting if `len(data["players"])`: {len(data["players"])!r} equals 1')
    assert (
        len(data["players"]) == 1
    ), f"Expected 1 player, got {len(data['players'])}"
    # The nested model came out as a plain dict, and its allowed values
    # (color, status) reached the JSON as strings.
    first = data["players"][0]

    print(f'test_send.py: Asserting if `first["name"]`: {first["name"]!r} equals "Mike"')
    assert first["name"] == "Mike", f"Expected name 'Mike', got {first['name']}"

    print(f'test_send.py: Asserting if `first["color"]`: {first["color"]!r} equals "red"')
    assert first["color"] == "red", f"Expected color 'red', got {first['color']}"

    print(f'test_send.py: Asserting if `first["status"]`: {first["status"]!r} equals "idle"')
    assert (
        first["status"] == "idle"
    ), f"Expected status 'idle', got {first['status']}"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_send.py", "test_send_message_sends_lobby_with_nested_players")

import asyncio
import json

from app.protocol.messages import Error
from app.protocol.send_message import send_message


class FakeWebSocket:
    """Stands in for a real WebSocket. Records what the helper sends."""

    def __init__(self):
        self.sent = []

    async def send_text(self, text: str):
        # TODO: print what is being recorded, then append `text` to self.sent.
        # This must be `async def`: the helper will `await` it.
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


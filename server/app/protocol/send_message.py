from app.protocol.messages import ServerMessage
from app.protocol.sender import Sender


# `websocket` is a Sender, not FastAPI's WebSocket: protocol/ must not depend on
# web code, and the fake in the tests works too.
async def send_message(websocket: Sender, message: ServerMessage) -> None:
    # model_dump_json writes the alias, so `from_id` goes out as "from". This is
    # the one place that decides how a server message becomes JSON.
    text = message.model_dump_json()
    print(f"send_message.py: Sending message: {text}")
    await websocket.send_text(text)

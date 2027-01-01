from app.protocol.messages import ServerMessage


# `websocket` has no type on purpose: the only thing used is `send_text`, so
# anything with that method works (a real WebSocket, or the fake in the tests).
# Importing FastAPI's WebSocket here would make protocol/ depend on web code.
async def send_message(websocket, message: ServerMessage) -> None:
    # model_dump_json writes the alias, so `from_id` goes out as "from". This is
    # the one place that decides how a server message becomes JSON.
    text = message.model_dump_json()
    print(f"send_message.py: Sending message: {text}")
    await websocket.send_text(text)

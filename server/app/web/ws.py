from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.protocol.messages import Error
from app.protocol.parse import BadMessage, parse_client_message
from app.protocol.send_message import send_message

router = APIRouter()


# `async def`, unlike /health: receiving from a socket waits on the network, and
# `await` lets the event loop serve other connections while it waits.
@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # The handshake is only finished once the server accepts. Nothing can be
    # sent or received before this.
    print("Accepting WebSocket connection")
    await websocket.accept()

    try:
        # The receive loop: later stories hang their behaviour on it.
        while True:
            print("Waiting for a message from the client")
            text = await websocket.receive_text()
            print(f"ws.py: Received message: {text}")

            # This try is INSIDE the loop, so a bad message gets an error reply
            # and the loop carries on. Wrapped around the whole loop, the first
            # bad message would end the connection.
            try:
                message = parse_client_message(text)
                # A valid message needs no reply yet. Later stories add
                # behaviour for each message type here.
                print(f"ws.py: Parsed message: {message}")
            except BadMessage:
                print("ws.py: Sending bad_message error to the client")
                # A fixed sentence, so nothing the client sent is echoed back.
                error = Error(code="bad_message", message="Message was not valid")
                await send_message(websocket, error)
    except WebSocketDisconnect:
        # The client went away. That is normal, not an error, so end quietly.
        print("WebSocket connection closed")
        pass

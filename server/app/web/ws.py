from fastapi import APIRouter, WebSocket, WebSocketDisconnect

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
            await websocket.receive_text()
    except WebSocketDisconnect:
        # The client went away. That is normal, not an error, so end quietly.
        print("WebSocket connection closed")
        pass

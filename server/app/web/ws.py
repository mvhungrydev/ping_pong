from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.lobby.heartbeat import Heartbeat
from app.lobby.lobby import Lobby
from app.lobby.player import Player
from app.protocol.messages import Error
from app.protocol.parse import BadMessage, parse_client_message
from app.protocol.send_message import send_message
from app.web.origins import is_origin_allowed

router = APIRouter()


# `async def`, unlike /health: receiving from a socket waits on the network, and
# `await` lets the event loop serve other connections while it waits.
@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # The origin check comes BEFORE accept. Closing before accept makes the
    # handshake itself fail, so the browser never gets a socket. A missing
    # header gives None, which is refused too. Only the origin is printed:
    # other headers can carry cookies or tokens.
    origin = websocket.headers.get("origin")
    print(f"ws.py: Checking the origin of the connection: {origin!r}")
    if not is_origin_allowed(origin, websocket.app.state.config.allowed_origins):
        print("ws.py: Refusing the connection: origin is not allowed")
        await websocket.close(code=1008)
        # Without this return the handler would carry on and read from a
        # closed socket.
        return

    # The handshake is only finished once the server accepts. Nothing can be
    # sent or received before this.
    print("ws.py: Accepting WebSocket connection")
    await websocket.accept()

    # : the connection's own state. Make `player` here, set to None: "no
    #       player yet". It lives outside the loop so it survives between
    #       messages, and it is how the loop tells a joined connection from one
    #       that has not sent hello. Do not store it on the app: every
    #       connection has its own.

    print("ws.py: Starting the connection with no player")
    player: Player | None = None

    # : get the shared lobby once, from websocket.app.state.lobby.
    print("ws.py: Getting the shared lobby")
    shared_lobby: Lobby = websocket.app.state.lobby
    print("ws.py: Getting the shared heartbeat")
    heartbeat: Heartbeat = websocket.app.state.heartbeat

    try:
        # The receive loop: later stories hang their behaviour on it.
        while True:
            print("ws.py: Waiting for a message from the client")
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

                if player is not None:
                    print(f"ws.py: received message from {player}: {message}")
                    heartbeat.record_message(player, message.type)

                # if the message is a Hello:
                #   - call lobby.join(message.name, message.color). It is a
                #     plain def, so do NOT await it.
                #   - send result.reply with send_message (this one is awaited).
                #   - if result.player is not None, keep it in `player`.
                # A second hello on a connection that has already joined is
                # refused (story 1.3 Notes): one socket is one player, so no
                # orphan player can be added to the lobby.
                if message.type == "hello" and player is not None:
                    print("ws.py: Refusing a second hello on a joined connection")
                    error = Error(code="bad_message", message="Already joined")
                    await send_message(websocket, error)
                elif message.type == "hello":
                    # join is a plain def, so it is not awaited. The websocket is
                    # passed as the player's sender: it is what broadcast sends
                    # to later.
                    print(f"ws.py: Joining the lobby as {message.name!r}")
                    result = shared_lobby.join(message.name, message.color, websocket)
                    # Right after join and BEFORE any await: until track runs the
                    # timestamps are 0.0, and a check running during an await
                    # would take the new player for a silent one and drop them.
                    if result.player is not None:
                        print(f"ws.py: Starting to track {result.player}")
                        heartbeat.track(result.player)
                    # Only the type is printed: a welcome carries the session
                    # token, which is a secret and must not reach the output.
                    print(f"ws.py: Sending {result.reply.type} to the client")
                    await send_message(websocket, result.reply)
                    if result.player is not None:
                        # The player's repr leaves the token out.
                        print(f"ws.py: Connection joined as {result.player}")
                        print("ws.py: Keeping the player for this connection")
                        player = result.player

                        # AFTER the reply, so the joiner gets welcome first and
                        # the list second. Only a successful join broadcasts: a
                        # refusal changes nothing, so there is nothing to
                        # announce. The list goes to everyone online, the
                        # joiner included.
                        print("ws.py: Broadcasting the lobby list to everyone")
                        await shared_lobby.broadcast()
                # otherwise, if `player` is still None, send an Error
                #       with code "not_joined" and a fixed sentence, and change
                #       nothing.
                # Messages from a joined player need no reply yet; later
                # stories add them.
                elif player is None:
                    print("ws.py: Sending not_joined error to the client")
                    error = Error(
                        code="not_joined",
                        message="Send hello before any other message",
                    )
                    await send_message(websocket, error)
            except BadMessage:
                print("ws.py: Sending bad_message error to the client")
                # A fixed sentence, so nothing the client sent is echoed back.
                error = Error(code="bad_message", message="Message was not valid")
                await send_message(websocket, error)
    except WebSocketDisconnect:
        # The client went away. That is normal, not an error, so end quietly.
        print("WebSocket connection closed")
        pass
    finally:
        # finally runs however the try ended: a normal disconnect (the except
        # above), or any other exception on its way out. The clean-up must not
        # depend on the client leaving politely.
        #
        # A connection that never joined (or whose hello was refused) has no
        # player, and there is nothing to remove or announce for it.
        if player is not None:
            # The player's repr leaves the token out.
            print(f"ws.py: Connection ended, removing {player}")
            # remove is a plain def, so it is not awaited.
            shared_lobby.remove(player.id)

            # AFTER the removal, so the list the others get no longer has this
            # player. The dead socket is gone from players, so broadcast never
            # tries to send to it.
            print("ws.py: Broadcasting the lobby list to everyone who is left")
            await shared_lobby.broadcast()

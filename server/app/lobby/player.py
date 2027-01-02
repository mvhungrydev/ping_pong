from app.protocol.messages import Color, PlayerStatus
from app.protocol.sender import Sender


class Player:
    def __init__(
        self,
        id: str,
        name: str,
        color: Color,
        token: str,
        sender: Sender | None = None,
    ):
        print(f"player.py: Creating the player {name}")
        self.id: str = id  # random id, key in Lobby.players, i.e id="Xa9kQ2f8Lw4"
        self.name: str = name  # cleaned, unique ignoring case, i.e name="Ann"
        self.color: Color = color  # from the palette, i.e color="red"
        self.token: str = (
            token  # secret, never printed or listed, i.e token="k3J9xQ2mZ7..."
        )
        # What this player's messages are sent to: a websocket, or a fake with
        # an async send_text. None means there is nothing to send to.
        self.sender = sender  # This is the websocket, i.e sender=<Ann's websocket>,
        self.status: PlayerStatus = (
            "idle"  # idle, inviting, invited or playing, i.e status="idle"
        )
        self.last_heard: float = (
            0.0  # last time the player sent a message, i.e last_heard=14.9
        )
        self.last_active: float = (
            0.0  # last message other than pong, for the idle rule, i.e last_active=14.9
        )
        self.last_ping_sent: float = (
            0.0  # last time the server sent a ping to the player, i.e last_ping_sent=14.9
        )

    def __repr__(self) -> str:
        return f"Player(id={self.id}, name={self.name}, status={self.status})"

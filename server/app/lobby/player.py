class Player:
    def __init__(self, id, name, color, token, sender=None):
        self.id = id  # random id, key in Lobby.players, i.e id="Xa9kQ2f8Lw4"
        self.name = name  # cleaned, unique ignoring case, i.e name="Ann"
        self.color = color  # from the palette, i.e color="red"
        self.token = token  # secret, never printed or listed, i.e token="k3J9xQ2mZ7..."
        # What this player's messages are sent to: a websocket, or a fake with
        # an async send_text. None means there is nothing to send to.
        self.sender = sender  # This is the websocket, i.e sender=<Ann's websocket>,
        self.status = "idle"  # idle, inviting, invited or playing, i.e status="idle"

    def __repr__(self):
        return f"Player(id={self.id}, name={self.name}, status={self.status})"

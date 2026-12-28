class Player:
    def __init__(self, id, name, color, token):
        self.id = id
        self.name = name
        self.color = color
        self.token = token
        self.status = "idle"

    def __repr__(self):
        return f"Player(id={self.id}, name={self.name}, status={self.status})"

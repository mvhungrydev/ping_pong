class Player:
    # TODO: __init__(self, id, name, color, token) that stores the four fixed
    #       fields, and sets status to "idle" (it changes later, so it is not
    #       an argument).
    # TODO: __repr__ that returns a readable text with at least the id, name
    #       and status, so a print of a player tells you something. The token
    #       must NOT be in it: it is a secret and would end up in the output.
    def __init__(self, id, name, color, token):
        self.id = id
        self.name = name
        self.color = color
        self.token = token
        self.status = "idle"

    def __repr__(self):
        return f"Player(id={self.id}, name={self.name}, status={self.status})"

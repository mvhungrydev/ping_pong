import secrets

from app.config import Config
from app.lobby.colors import clean_color
from app.lobby.names import clean_name
from app.lobby.player import Player
from app.protocol.messages import Error, LobbyPlayer, Rules, Welcome
from app.protocol.messages import Lobby as LobbyMessage
from app.protocol.send_message import send_message
from app.protocol.sender import Sender


class JoinResult:
    # __init__(self, reply, player) that stores both.
    #   reply is a Welcome or an Error; the endpoint sends it.
    #   player is the new Player, or None when the join was refused.
    def __init__(self, reply: Welcome | Error, player: Player | None):
        self.reply: Welcome | Error = reply  # Welcome or Error, i.e Error(code="name_taken")
        self.player: Player | None = player  # new Player or None if refused, i.e Player(name=Ann)


class Lobby:
    def __init__(self, config: Config):
        print("lobby.py: Creating an empty lobby")
        self.config = config  # shared settings, i.e Config(max_name_length=16)
        self.players: dict[str, Player] = {}  # id -> Player, i.e {"Xa9": Player(Ann), "Qe2": Player(Ben)}

    # join(self, raw_name, raw_color) -> JoinResult. A plain def, NOT
    #       async: nothing between the name check and the store may await.
    #   1. Clean the name with clean_name(raw_name, config.max_name_length).
    #      If None: return JoinResult(Error invalid_name, None).
    #   2. If a player already online has the same name (compare with
    #      casefold(), on the cleaned names): return name_taken, None.
    #   3. Pick the color with clean_color(raw_color, config.palette,
    #      config.default_color).
    #   4. Make a player id and a token (secrets.token_urlsafe for the token).
    #   5. Build the Player, store it, and return JoinResult(Welcome(...,
    #      resumed=False, rules=Rules from config), player).
    # Error messages are fixed sentences: never echo the client's name.
    def join(self, raw_name: str, raw_color: str | None, sender: Sender | None = None) -> JoinResult:
        print(f"lobby.py: Joining with name {raw_name!r}")
        cleaned_name = clean_name(raw_name, self.config.max_name_length)
        if cleaned_name is None:
            print(f"lobby.py: Refusing invalid name {raw_name!r}")
            return JoinResult(Error(code="invalid_name", message="Invalid name"), None)

        print(f"lobby.py: Checking if the name {cleaned_name!r} is taken")
        for player in self.players.values():
            if player.name.casefold() == cleaned_name.casefold():
                print(f"lobby.py: Refusing taken name {cleaned_name!r}")
                return JoinResult(
                    Error(code="name_taken", message="Name already taken"), None
                )

        print(f"lobby.py: Choosing the color for {cleaned_name!r}")
        color = clean_color(raw_color, self.config.palette, self.config.default_color)
        print("lobby.py: Making a player id and a session token")
        player_id = secrets.token_urlsafe(8)
        token = secrets.token_urlsafe(16)
        new_player = Player(
            id=player_id, name=cleaned_name, color=color, token=token, sender=sender
        )
        # The repr leaves the session token out.
        print(f"lobby.py: Adding player {new_player}")
        self.players[player_id] = new_player

        print(f"lobby.py: Building the welcome for player {player_id}")
        welcome_message = Welcome(
            player_id=player_id,
            session_token=token,
            resumed=False,
            rules=Rules(
                points_to_win=self.config.points_to_win,
                win_margin=self.config.win_margin,
            ),
        )
        return JoinResult(reply=welcome_message, player=new_player)

    # A plain def, like join: nothing in it waits. It only removes. It does NOT
    # broadcast: the endpoint awaits broadcast() after it, so this stays easy to
    # test without an event loop.
    def remove(self, player_id: str) -> None:
        print(f"lobby.py: Removing player {player_id}")
        # pop with a second argument returns that value instead of raising when
        # the key is missing. A failed send and a closed socket can both try to
        # remove the same player, so the second call must do nothing.
        self.players.pop(player_id, None)

    def snapshot(self) -> LobbyMessage:
        # The protocol message is imported as LobbyMessage, because this class
        # is also called Lobby.
        print(f"lobby.py: Taking a snapshot of {len(self.players)} players")
        # A NEW LobbyPlayer for each player, with only the four fields a
        # client may see (the session token and, later, the sender stay out).
        # Building new objects makes the snapshot a copy: a list already on
        # its way out does not change when a player changes afterwards. Player
        # calls it id, the message calls it player_id.
        entries = [
            LobbyPlayer(
                player_id=player.id,
                name=player.name,
                color=player.color,
                status=player.status,
            )
            for player in self.players.values()
        ]
        return LobbyMessage(players=entries)

    async def broadcast(self) -> None:
        # One snapshot, taken before sending, so everyone gets the same list.
        snapshot = self.snapshot()
        print(f"lobby.py: Broadcasting the lobby to {len(self.players)} players")

        # A copy of the players: every await below lets another task run, and
        # another player could join meanwhile. Looping over the dict itself
        # would then raise "dictionary changed size during iteration".
        for player in list(self.players.values()):
            if player.sender is None:
                print(f"lobby.py: {player.name} has no sender, skipping")
                continue

            # Each send has its own try, so one dead socket cannot stop the
            # others. Exception, not BaseException: task cancellation must pass
            # through. The player is not removed here: a dead socket also ends
            # its own receive loop, and that path does the cleanup (step 4).
            try:
                await send_message(player.sender, snapshot)
            except Exception as error:
                print(f"lobby.py: Sending to {player.name} failed: {error!r}")


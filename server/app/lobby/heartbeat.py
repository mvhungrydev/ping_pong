from collections.abc import Callable

from app.config import Config
from app.lobby.lobby import Lobby
from app.lobby.player import Player


class Heartbeat:
    # Decides who to ping, who to drop and who is idle. It never reads the real
    # clock: it is given a function that returns the time, so a test can move the
    # time by hand and a 30-second rule becomes a test that runs in milliseconds.
    # In production the clock is time.monotonic.
    #
    # The lobby is passed in so it can remove players and broadcast when needed.
    def __init__(self, lobby: Lobby, config: Config, clock: Callable[[], float]):
        self.lobby: Lobby = lobby  # Lobby(...)
        self.config: Config = config  # Config(ping_interval=15)
        self.clock: Callable[[], float] = clock  # time.monotonic

    # Called once, right after the player joins. Without it a new player's
    # timestamps would be empty, and the first check would see a player who has
    # been silent since time zero and drop them at once.
    def track(self, player: Player) -> None:
        # The clock is read ONCE and the value is used for all three, so the three
        # timestamps are exactly the same moment, not three slightly different ones.
        now: float = self.clock()
        player.last_heard: float = (
            now  # the last time the player sent a message, i.e 14.9
        )
        player.last_active: float = (
            now  # the last time the player sent a message or received a ping, i.e 14.9
        )
        player.last_ping_sent: float = (
            now  # the last time the server sent a ping to the player, i.e 14.9
        )
        print(f"heartbeat.py: Tracking player {player.name} at time {now}")

    # async because it sends and closes, and both wait on the network. In
    # production a background task calls it about once a second; a test calls it
    # directly after moving a fake clock.
    async def check(self) -> None:
        # The clock is read ONCE per check, so every player and every rule is
        # compared against the same moment. Reading it again per player would let
        # the time drift during the loop, because each send below awaits.
        now: float = self.clock()
        print(f"heartbeat.py: Checking at time {now}")
        # The ids of the players to remove, collected during the loop and removed
        # after it. The loop stays about deciding, and one broadcast at the end can
        # tell everyone about all of them in a single list.
        removed_players: list[str] = []  # i.e ['player_id1', 'player_id2']
        # A COPY of the players: every await below lets another task run, and
        # another player could join or leave meanwhile. Looping over the dict
        # itself could raise "dictionary changed size during iteration".
        lobby_players_copy: list[tuple[str, Player]] = list(
            self.lobby.players.items()
        )  # i,e [('player_id1', Player(...)), ('player_id2', Player(...))]

        for player_id, player in lobby_players_copy:
            # How long each timer has been running. Each rule below compares one of
            # these with its limit from the config.
            time_since_last_active: float = now - player.last_active
            time_since_last_heard: float = now - player.last_heard
            time_since_last_ping_sent: float = now - player.last_ping_sent

            # The rules run in this order with elif, so a player gets at most ONE
            # action per check. Idle comes first: a player who is both idle and
            # silent should be told why (idle_timeout) and not just dropped, and a
            # player who is being removed must not also be pinged. The comparison is
            # >=, so at exactly the limit the rule fires (14.9 s no, 15.0 s yes).
            if time_since_last_active >= self.config.idle_timeout:
                print(f"heartbeat.py: Player {player.name} is idle, removing")
                # The error goes BEFORE the close: once the socket is closed
                # nothing can be sent, and the client needs the reason to show its
                # message and the Rejoin button.
                await player.sender.send_text(
                    '{"type":"error","code":"idle_timeout","message":"Idle timeout"}'
                )
                # Closing matters: if only the lobby entry were removed, the
                # connection's handler would stay waiting for a message forever and
                # the socket would leak.
                await player.sender.close()
                removed_players.append(player_id)
            elif time_since_last_heard >= self.config.drop_after:
                print(f"heartbeat.py: Player {player.name} is silent, removing")
                await player.sender.close()
                removed_players.append(player_id)
            elif time_since_last_ping_sent >= self.config.ping_interval:
                print(f"heartbeat.py: Sending ping to player {player.name}")
                # The client answers with pong, and that answer is what keeps
                # last_heard fresh for the silent-drop rule.
                await player.sender.send_text('{"type":"ping"}')
                # Recorded so the next ping waits a full interval. Without this line
                # the player would be pinged again on every check.
                player.last_ping_sent = now

        # Removal comes BEFORE the broadcast, so the list the others get no longer
        # has these players (the same order as the finally in ws.py). remove
        # ignores an id that is already gone, so a player whose own handler got
        # there first causes no error.
        for player_id in removed_players:
            self.lobby.remove(player_id)

        # Only when someone was removed, and once for all of them, not once per
        # player. With no removals nothing changed, so there is nothing to announce.
        if removed_players:
            print("heartbeat.py: Broadcasting lobby snapshot after removals")
            await self.lobby.broadcast()

# %%
import asyncio
import json
import sys
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Only matters when a cell runs in VS Code's interactive window: there the
# server/ folder is not on the import path. Under pytest, pytest.ini already
# puts it there and this line changes nothing. __file__ does not exist in a
# cell, so VS Code's __vsc_ipynb_file__ is used instead. parents[2] climbs
# lobby/ -> tests/ -> server/, so no personal path is written in the file.
_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
if _this_file:
    sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from app.config import Config  # noqa: E402
from app.lobby.heartbeat import Heartbeat  # noqa: E402
from app.lobby.lobby import Lobby  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
class RecordingSender:
    """Stands in for a websocket. Records every text sent to it."""

    # Copy of the one in test_lobby_broadcast.py: test file names must be unique,
    # so each file keeps its own fakes.
    def __init__(self):
        self.sent: list[str] = []  # every text sent to it, i.e ['{"type":"ping"}']
        self.closed: bool = False  # True once close() is called, i.e False

    async def send_text(self, text: str) -> None:
        print(f"RecordingSender: recording text: {text}")
        self.sent.append(text)

    async def close(self) -> None:
        print("RecordingSender: closing the sender")
        self.closed = True


# %%
class FakeClock:
    """A clock a test moves by hand. Called like a function, it returns the time."""

    def __init__(self, start: float = 0.0):
        self.now: float = start  # the time in seconds, i.e 14.9

    def __call__(self) -> float:
        # Being callable is what makes a FakeClock usable as the `clock`
        # argument of Heartbeat: Heartbeat calls clock() like a function.
        return self.now

    def advance(self, seconds: float) -> None:
        print(f"FakeClock: moving the time forward by {seconds} from {self.now}")
        self.now += seconds


# %%
def run(coroutine: Coroutine) -> None:
    # asyncio.run refuses to start inside a running event loop, and VS Code's
    # interactive window always has one. In that case the coroutine runs in a
    # worker thread, which gets its own loop. Under pytest there is no loop and
    # plain asyncio.run is used, so the tests behave exactly as before.
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        print("test_heartbeat.py: No event loop is running, using asyncio.run")
        asyncio.run(coroutine)
        return
    print("test_heartbeat.py: An event loop is already running, using a worker thread")
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(asyncio.run, coroutine).result()


# %%
def test_no_ping_before_the_interval():
    print("test_heartbeat.py: This test checks that no ping is sent before 15 seconds")
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    sender = RecordingSender()

    ann = lobby.join("Ann", "pink", sender)
    heartbeat = Heartbeat(lobby, config, clock)
    # track comes AFTER the join and BEFORE the clock moves: it starts Ann's
    # timestamps at time 0.
    print("test_heartbeat.py: Tracking Ann at time 0")
    heartbeat.track(ann.player)

    # 14.9 s is just short of the 15 s ping interval.
    clock.advance(14.9)
    print("test_heartbeat.py: Checking at 14.9 seconds")
    run(heartbeat.check())
    print(f"test_heartbeat.py: Ann's sender received: {sender.sent}")

    print(f"test_heartbeat.py: Asserting if `sender.sent`: {sender.sent!r} equals []")
    assert sender.sent == []


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_no_ping_before_the_interval")


# %%
def test_a_ping_is_sent_at_the_interval():
    print("test_heartbeat.py: This test checks that one ping is sent at 15 seconds")
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    sender = RecordingSender()

    ann = lobby.join("Ann", "pink", sender)
    heartbeat = Heartbeat(lobby, config, clock)
    print("test_heartbeat.py: Tracking Ann at time 0")
    heartbeat.track(ann.player)

    # One advance of exactly 15.0: several small advances can add up to
    # 14.999999999999998 and test the float arithmetic instead of the rule.
    # 15 s is the boundary: the rule uses >=, so a ping is due right now. Idle
    # (600 s) and silent (30 s) are far away, so only the ping rule can fire.
    clock.advance(15.0)
    print("test_heartbeat.py: Checking at 15 seconds")
    run(heartbeat.check())
    print(f"test_heartbeat.py: Ann's sender received: {sender.sent}")

    print(
        f"test_heartbeat.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1"
    )
    assert len(sender.sent) == 1
    # Parse the text instead of comparing the raw string, so the test still
    # passes when check() later builds the ping with send_message.
    print(
        f'test_heartbeat.py: Asserting if `json.loads(sender.sent[0])["type"]`: {json.loads(sender.sent[0])["type"]!r} '
        'equals "ping"'
    )
    assert json.loads(sender.sent[0])["type"] == "ping"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_a_ping_is_sent_at_the_interval")


# %%
def test_only_one_ping_per_interval():
    print("test_heartbeat.py: This test checks that only one ping is sent per interval")
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    sender = RecordingSender()

    ann = lobby.join("Ann", "pink", sender)
    heartbeat = Heartbeat(lobby, config, clock)
    print("test_heartbeat.py: Tracking Ann at time 0")
    heartbeat.track(ann.player)

    # First ping, due at 15 s.
    clock.advance(15.0)
    print("test_heartbeat.py: Checking at 15 seconds")
    run(heartbeat.check())
    print(f"test_heartbeat.py: Ann's sender received: {sender.sent}")

    print(
        f"test_heartbeat.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1"
    )
    assert len(sender.sent) == 1

    # 5 s after the ping: the next one is not due for another 10 s.
    clock.advance(5.0)
    print("test_heartbeat.py: Checking at 20 seconds")
    run(heartbeat.check())
    print(f"test_heartbeat.py: Ann's sender received: {sender.sent}")

    print(
        f"test_heartbeat.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1"
    )
    assert len(sender.sent) == 1

    # 29.9 s is the last moment before the silent rule (30 s) would drop Ann,
    # and 0.1 s before the next ping would be due. Going to 30 would remove her,
    # because she never answers: a second ping needs a pong, which comes later.
    clock.advance(9.9)
    print("test_heartbeat.py: Checking at 29.9 seconds")
    run(heartbeat.check())
    print(f"test_heartbeat.py: Ann's sender received: {sender.sent}")

    print(
        f"test_heartbeat.py: Asserting if `len(sender.sent)`: {len(sender.sent)!r} equals 1"
    )
    assert len(sender.sent) == 1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_only_one_ping_per_interval")


# %%
def test_a_silent_player_is_removed():
    print(
        "test_heartbeat.py: This test checks that a silent player is removed and the others are told"
    )
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    ann_sender = RecordingSender()
    ben_sender = RecordingSender()

    print("test_heartbeat.py: Joining Ann and Ben")
    ann = lobby.join("Ann", "pink", ann_sender)
    ben = lobby.join("Ben", "black", ben_sender)
    heartbeat = Heartbeat(lobby, config, clock)
    print("test_heartbeat.py: Tracking Ann and Ben at time 0")
    heartbeat.track(ann.player)
    heartbeat.track(ben.player)

    # Exactly the drop_after limit: the rule uses >=, so Ann is dropped now.
    clock.advance(30.0)
    # Stands in for a pong from Ben, which is not handled yet. It comes AFTER the
    # advance: before it, Ben would be as silent as Ann.
    print("test_heartbeat.py: Marking Ben as heard from at 30 seconds")
    ben.player.last_heard = clock()

    print("test_heartbeat.py: Checking at 30 seconds")
    run(heartbeat.check())
    print(
        f"test_heartbeat.py: Players left in the lobby: {list(lobby.players.values())}"
    )

    print(
        f"test_heartbeat.py: Asserting if `ann.player.id`: {ann.player.id!r} is not in the `lobby.players`: {lobby.players}"
    )
    assert ann.player.id not in lobby.players

    print(
        f"test_heartbeat.py: Asserting if `ben.player.id`: {ben.player.id!r} is in the `lobby.players`: {lobby.players}"
    )
    assert ben.player.id in lobby.players

    print(
        f"test_heartbeat.py: Asserting if `ann_sender.closed`: {ann_sender.closed} is True"
    )
    assert ann_sender.closed is True

    print(
        f"test_heartbeat.py: Asserting if `ben_sender.closed`: {ben_sender.closed} is False"
    )
    assert ben_sender.closed is False

    # The LAST message: Ben is pinged during the loop, and the list is broadcast
    # after it.
    last_message = json.loads(ben_sender.sent[-1])
    print(
        f"test_heartbeat.py: Asserting if `last_message['type']`: {last_message['type']!r} equals 'lobby'"
    )
    assert last_message["type"] == "lobby"

    names = [entry["name"] for entry in last_message["players"]]
    print(f"test_heartbeat.py: Asserting if `names`: {names} equals ['Ben']")
    assert names == ["Ben"]


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_a_silent_player_is_removed")


# %%
def test_a_pong_updates_last_heard_only():
    print("test_heartbeat.py: This test checks that a pong updates last_heard only")
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    sender = RecordingSender()

    print("test_heartbeat.py: Joining Ann")
    ann = lobby.join("Ann", "pink", sender)
    heartbeat = Heartbeat(lobby, config, clock)
    print("test_heartbeat.py: Tracking Ann at time 0")
    heartbeat.track(ann.player)

    # Advance BEFORE recording: at time 0 every timestamp would be the same and
    # the test would prove nothing.
    clock.advance(20.0)
    print("test_heartbeat.py: Recording a pong from Ann at 20 seconds")
    heartbeat.record_message(ann.player, "pong")

    print(f"test_heartbeat.py: Asserting if `ann.player.last_heard`: {ann.player.last_heard} equals `clock()`: {clock()}")
    assert ann.player.last_heard == clock()

    # Still the time from track: a pong must not reset the idle clock.
    print(f"test_heartbeat.py: Asserting if `ann.player.last_active`: {ann.player.last_active} equals 0")
    assert ann.player.last_active == 0


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_a_pong_updates_last_heard_only")


# %%
def test_another_message_updates_both_times():
    print("test_heartbeat.py: This test checks that any other message updates last_heard and last_active")
    config = Config()
    lobby = Lobby(config)
    clock = FakeClock()
    sender = RecordingSender()

    print("test_heartbeat.py: Joining Ann")
    ann = lobby.join("Ann", "pink", sender)
    heartbeat = Heartbeat(lobby, config, clock)
    print("test_heartbeat.py: Tracking Ann at time 0")
    heartbeat.track(ann.player)

    # Advance BEFORE recording: at time 0 every timestamp would be the same and
    # the test would prove nothing.
    clock.advance(20.0)
    print("test_heartbeat.py: Recording a swing from Ann at 20 seconds")
    heartbeat.record_message(ann.player, "swing")

    print(f"test_heartbeat.py: Asserting if `ann.player.last_heard`: {ann.player.last_heard} equals `clock()`: {clock()}")
    assert ann.player.last_heard == clock()

    print(f"test_heartbeat.py: Asserting if `ann.player.last_active`: {ann.player.last_active} equals `clock()`: {clock()}")
    assert ann.player.last_active == clock()


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_heartbeat.py", "test_another_message_updates_both_times")

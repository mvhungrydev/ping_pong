from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, TypeAdapter

# ---------------------------------------------------------------------------
# Shared value types. Each one is a closed set of allowed values, so Pydantic
# rejects anything else instead of us checking by hand.
# ---------------------------------------------------------------------------

# The six paddle colors. The server stores the name only.
Color = Literal["red", "black", "green", "purple", "orange", "pink"]

# Lobby status of a player (Solution Design, "Players and invite flow").
PlayerStatus = Literal["idle", "inviting", "invited", "playing"]

# Which player: 1 is the inviter (defends the bottom end), 2 the other one.
Side = Literal[1, 2]

# Every code the `error` message may carry.
ErrorCode = Literal[
    "name_taken",
    "invalid_name",
    "player_busy",
    "lobby_full",
    "session_replaced",
    "rate_limited",
    "bad_message",
    "not_joined",
    "invalid_target",
    "no_invite",
    "not_in_match",
    "idle_timeout",
]

# The five phases of a match, sent in every `state` message.
Phase = Literal["countdown", "serve", "rally", "point_pause", "paused"]


class Message(BaseModel):
    """Base for every protocol message.

    `from` is a Python keyword, so models name that field `from_id` and give it
    the alias "from". These three settings make the alias work in both
    directions: JSON using "from" is accepted, the Python name also works in
    code and tests, and model_dump / model_dump_json write "from" back out.
    """

    model_config = ConfigDict(
        validate_by_name=True,  # accept the Python name, i.e from_id="Xa9kQ2f8Lw4"
        validate_by_alias=True,  # accept the JSON name, i.e {"from": "Xa9kQ2f8Lw4"}
        serialize_by_alias=True,  # write the JSON name, i.e "from", not "from_id"
    )


# ---------------------------------------------------------------------------
# Client to server (9 messages)
#
# `type` has one allowed value per class and a default of that value, so the
# server can build a message without repeating it, and Pydantic can use it to
# pick the class when parsing the union at the bottom of this section.
# ---------------------------------------------------------------------------


class Hello(Message):
    type: Literal["hello"] = "hello"  # tag that picks this class
    name: str  # as typed, cleaned by clean_name, i.e "Ann"
    # Any text, or missing. The parser does not check it against the palette:
    # the lobby replaces an unknown or missing color with the default.
    color: str | None = None  # i.e "red", or missing
    # Present only when resuming a seat or rejoining after a dropped socket.
    session_token: str | None = None  # i.e "k3J9xQ2mZ7...", missing on a first join


class Invite(Message):
    type: Literal["invite"] = "invite"  # tag that picks this class
    to: str  # player_id of the invited player, i.e "Qe2mZ7p1Rt5"


class InviteCancel(Message):
    type: Literal["invite_cancel"] = "invite_cancel"  # tag that picks this class


class InviteResponse(Message):
    type: Literal["invite_response"] = "invite_response"  # tag that picks this class
    from_id: str = Field(alias="from")  # player_id of the inviter, i.e "Xa9kQ2f8Lw4"
    accept: bool  # True accepts, False declines


class Move(Message):
    type: Literal["move"] = "move"  # tag that picks this class
    # As seen on the sender's own screen; the server flips it for player 2.
    # StrictInt refuses true, false and 1.0, which a Literal[-1, 0, 1] let
    # through as 1, 0 and 1. ge/le keep the value to -1, 0 or 1.
    dir: Annotated[StrictInt, Field(ge=-1, le=1)]  # i.e -1 (left), 0 (stop), 1 (right)


class Swing(Message):
    type: Literal["swing"] = "swing"  # tag that picks this class


class Rematch(Message):
    type: Literal["rematch"] = "rematch"  # tag that picks this class


class LeaveMatch(Message):
    type: Literal["leave_match"] = "leave_match"  # tag that picks this class


class Pong(Message):
    type: Literal["pong"] = "pong"  # tag that picks this class


# Pydantic reads the "type" field and picks the matching class by itself.
ClientMessage = Annotated[
    Hello
    | Invite
    | InviteCancel
    | InviteResponse
    | Move
    | Swing
    | Rematch
    | LeaveMatch
    | Pong,
    Field(discriminator="type"),
]

client_message_adapter: TypeAdapter[ClientMessage] = TypeAdapter(ClientMessage)


# ---------------------------------------------------------------------------
# Nested shapes used inside server messages
# ---------------------------------------------------------------------------


class Rules(BaseModel):
    """What the lobby texts need; sent in `welcome`."""

    points_to_win: int  # i.e 11
    win_margin: int  # i.e 2


class LobbyPlayer(BaseModel):
    player_id: str  # i.e "Xa9kQ2f8Lw4" (Player calls it id)
    name: str  # i.e "Ann"
    color: Color  # i.e "red"
    status: PlayerStatus  # i.e "idle"


class MatchConfig(BaseModel):
    """Every game constant the client needs (Solution Design, "Game spec values").

    The client hardcodes none of these, so any of them can change on the
    server alone. Units: lengths in table units, speeds in units/s, times as
    named in each field.
    """

    table_width: float  # i.e 100.0
    table_length: float  # i.e 150.0
    paddle_width: float  # i.e 14.0
    paddle_speed: float  # i.e 100.0 units/s
    ball_radius: float  # i.e 2.5
    ball_start_speed: float  # i.e 80.0 units/s
    speed_up: float  # fraction added per return, 0.08 = 8%
    max_ball_speed: float  # i.e 200.0 units/s
    swing_window_ms: int  # i.e 150
    swing_cooldown_ms: int  # i.e 300
    hit_reach: float  # i.e 10.0
    max_return_angle: float  # degrees from straight, i.e 55.0
    timing_bonus: float  # fraction, 0.10 = up to +10% speed
    paddle_line_1: float  # y of player 1's paddle line, i.e 135.0
    paddle_line_2: float  # y of player 2's paddle line, i.e 15.0
    serve_offset: float  # i.e 8.0
    serve_timeout_s: float  # i.e 10.0
    point_pause_s: float  # i.e 1.0
    points_to_win: int  # i.e 11
    win_margin: int  # i.e 2
    countdown_s: int  # i.e 3


class Ball(BaseModel):
    x: float  # across the table, 0 to 100, i.e 50.0
    y: float  # down the table, 0 to 150, i.e 127.0


class Paddle(BaseModel):
    x: float  # centre, clamped to 7 to 93, i.e 50.0
    swinging: bool  # True while the hit window is open


class Paddles(BaseModel):
    p1: Paddle  # bottom player, i.e Paddle(x=50.0, swinging=False)
    p2: Paddle  # top player, i.e Paddle(x=42.5, swinging=True)


class Score(BaseModel):
    p1: int  # i.e 7
    p2: int  # i.e 5


# ---------------------------------------------------------------------------
# Server to client (15 messages)
# ---------------------------------------------------------------------------


class Welcome(Message):
    type: Literal["welcome"] = "welcome"  # tag that picks this class
    player_id: str  # i.e "Xa9kQ2f8Lw4"
    session_token: str  # secret, i.e "k3J9xQ2mZ7...", never print it
    resumed: bool  # True if a seat was taken back, False for a new join
    rules: Rules  # i.e Rules(points_to_win=11, win_margin=2)


class Error(Message):
    type: Literal["error"] = "error"  # tag that picks this class
    code: ErrorCode  # i.e "name_taken"
    message: str  # fixed sentence, i.e "Name already taken"


class Lobby(Message):
    type: Literal["lobby"] = "lobby"  # tag that picks this class
    players: list[LobbyPlayer]  # everyone online, i.e [LobbyPlayer(name="Ann", ...)]


class InviteSent(Message):
    type: Literal["invite_sent"] = "invite_sent"  # tag that picks this class
    to: str  # player_id of the invited player, i.e "Qe2mZ7p1Rt5"
    expires_in: float  # seconds, i.e 15


class InviteIncoming(Message):
    type: Literal["invite_incoming"] = "invite_incoming"  # tag that picks this class
    from_id: str = Field(alias="from")  # player_id of the inviter, i.e "Xa9kQ2f8Lw4"
    name: str  # the inviter's display name, i.e "Ann"
    expires_in: float  # seconds, i.e 15


class InviteUpdate(Message):
    type: Literal["invite_update"] = "invite_update"  # tag that picks this class
    status: Literal["declined", "expired", "cancelled"]  # i.e "declined"


class MatchStart(Message):
    type: Literal["match_start"] = "match_start"  # tag that picks this class
    opponent: str  # the opponent's display name, i.e "Ben"
    your_side: Side  # 1 = the inviter (bottom), 2 = the other (top)
    your_color: Color  # i.e "red"
    opponent_color: Color  # i.e "black"
    config: MatchConfig  # every game constant, so the client hardcodes none


class Countdown(Message):
    type: Literal["countdown"] = "countdown"  # tag that picks this class
    n: int  # i.e 3, then 2, then 1


class State(Message):
    type: Literal["state"] = "state"  # tag that picks this class
    t: float  # server time in seconds, i.e 12.35
    ball: Ball  # i.e Ball(x=50.0, y=75.0)
    paddles: Paddles  # both paddles, and whether each is swinging
    score: Score  # i.e Score(p1=7, p2=5)
    serving: Side  # who serves this point, i.e 1
    phase: Phase  # i.e "rally"


class Point(Message):
    type: Literal["point"] = "point"  # tag that picks this class
    winner: Side  # i.e 1
    score: Score  # the new score, i.e Score(p1=8, p2=5)


class Hit(Message):
    type: Literal["hit"] = "hit"  # tag that picks this class
    by: Side  # who returned the ball, i.e 2
    x: float  # contact point, canonical view (not turned for P2), i.e 61.2
    y: float  # i.e 15.0
    speed: float  # ball speed after the return, i.e 86.4


class OpponentStatus(Message):
    type: Literal["opponent_status"] = "opponent_status"  # tag that picks this class
    connected: bool  # False while the opponent's socket is dropped
    grace: float  # seconds left for them to return, i.e 10.0


class MatchEnd(Message):
    type: Literal["match_end"] = "match_end"  # tag that picks this class
    winner: Side  # i.e 1
    reason: Literal["score", "forfeit", "timeout"]  # i.e "score"
    score: Score  # the final score, i.e Score(p1=11, p2=8)


class RematchUpdate(Message):
    type: Literal["rematch_update"] = "rematch_update"  # tag that picks this class
    status: Literal["offered", "left", "expired"]  # i.e "offered"


class Ping(Message):
    type: Literal["ping"] = "ping"  # tag that picks this class


ServerMessage = Annotated[
    Welcome
    | Error
    | Lobby
    | InviteSent
    | InviteIncoming
    | InviteUpdate
    | MatchStart
    | Countdown
    | State
    | Point
    | Hit
    | OpponentStatus
    | MatchEnd
    | RematchUpdate
    | Ping,
    Field(discriminator="type"),
]

server_message_adapter: TypeAdapter[ServerMessage] = TypeAdapter(ServerMessage)

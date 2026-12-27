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
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=True,
    )


# ---------------------------------------------------------------------------
# Client to server (9 messages)
#
# `type` has one allowed value per class and a default of that value, so the
# server can build a message without repeating it, and Pydantic can use it to
# pick the class when parsing the union at the bottom of this section.
# ---------------------------------------------------------------------------


class Hello(Message):
    type: Literal["hello"] = "hello"
    name: str
    # Any text, or missing. The parser does not check it against the palette:
    # the lobby replaces an unknown or missing color with the default.
    color: str | None = None
    # Present only when resuming a seat or rejoining after a dropped socket.
    session_token: str | None = None


class Invite(Message):
    type: Literal["invite"] = "invite"
    to: str  # player_id of the invited player


class InviteCancel(Message):
    type: Literal["invite_cancel"] = "invite_cancel"


class InviteResponse(Message):
    type: Literal["invite_response"] = "invite_response"
    from_id: str = Field(alias="from")  # player_id of the inviter
    accept: bool


class Move(Message):
    type: Literal["move"] = "move"
    # As seen on the sender's own screen; the server flips it for player 2.
    # StrictInt refuses true, false and 1.0, which a Literal[-1, 0, 1] let
    # through as 1, 0 and 1. ge/le keep the value to -1, 0 or 1.
    dir: Annotated[StrictInt, Field(ge=-1, le=1)]


class Swing(Message):
    type: Literal["swing"] = "swing"


class Rematch(Message):
    type: Literal["rematch"] = "rematch"


class LeaveMatch(Message):
    type: Literal["leave_match"] = "leave_match"


class Pong(Message):
    type: Literal["pong"] = "pong"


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

    points_to_win: int
    win_margin: int


class LobbyPlayer(BaseModel):
    player_id: str
    name: str
    color: Color
    status: PlayerStatus


class MatchConfig(BaseModel):
    """Every game constant the client needs (Solution Design, "Game spec values").

    The client hardcodes none of these, so any of them can change on the
    server alone. Units: lengths in table units, speeds in units/s, times as
    named in each field.
    """

    table_width: float
    table_length: float
    paddle_width: float
    paddle_speed: float
    ball_radius: float
    ball_start_speed: float
    speed_up: float  # fraction added per return, 0.08 = 8%
    max_ball_speed: float
    swing_window_ms: int
    swing_cooldown_ms: int
    hit_reach: float
    max_return_angle: float  # degrees from straight
    timing_bonus: float  # fraction, 0.10 = up to +10% speed
    paddle_line_1: float  # y of player 1's paddle line
    paddle_line_2: float  # y of player 2's paddle line
    serve_offset: float
    serve_timeout_s: float
    point_pause_s: float
    points_to_win: int
    win_margin: int
    countdown_s: int


class Ball(BaseModel):
    x: float
    y: float


class Paddle(BaseModel):
    x: float
    swinging: bool


class Paddles(BaseModel):
    p1: Paddle
    p2: Paddle


class Score(BaseModel):
    p1: int
    p2: int


# ---------------------------------------------------------------------------
# Server to client (15 messages)
# ---------------------------------------------------------------------------


class Welcome(Message):
    type: Literal["welcome"] = "welcome"
    player_id: str
    session_token: str
    resumed: bool
    rules: Rules


class Error(Message):
    type: Literal["error"] = "error"
    code: ErrorCode
    message: str


class Lobby(Message):
    type: Literal["lobby"] = "lobby"
    players: list[LobbyPlayer]


class InviteSent(Message):
    type: Literal["invite_sent"] = "invite_sent"
    to: str
    expires_in: float  # seconds


class InviteIncoming(Message):
    type: Literal["invite_incoming"] = "invite_incoming"
    from_id: str = Field(alias="from")  # player_id of the inviter
    name: str  # the inviter's display name
    expires_in: float  # seconds


class InviteUpdate(Message):
    type: Literal["invite_update"] = "invite_update"
    status: Literal["declined", "expired", "cancelled"]


class MatchStart(Message):
    type: Literal["match_start"] = "match_start"
    opponent: str  # the opponent's display name
    your_side: Side
    your_color: Color
    opponent_color: Color
    config: MatchConfig


class Countdown(Message):
    type: Literal["countdown"] = "countdown"
    n: int


class State(Message):
    type: Literal["state"] = "state"
    t: float  # server time in seconds
    ball: Ball
    paddles: Paddles
    score: Score
    serving: Side
    phase: Phase


class Point(Message):
    type: Literal["point"] = "point"
    winner: Side
    score: Score


class Hit(Message):
    type: Literal["hit"] = "hit"
    by: Side
    x: float  # contact point, canonical view (not turned for player 2)
    y: float
    speed: float  # ball speed after the return


class OpponentStatus(Message):
    type: Literal["opponent_status"] = "opponent_status"
    connected: bool
    grace: float  # seconds left for the dropped player to return


class MatchEnd(Message):
    type: Literal["match_end"] = "match_end"
    winner: Side
    reason: Literal["score", "forfeit", "timeout"]
    score: Score


class RematchUpdate(Message):
    type: Literal["rematch_update"] = "rematch_update"
    status: Literal["offered", "left", "expired"]


class Ping(Message):
    type: Literal["ping"] = "ping"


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

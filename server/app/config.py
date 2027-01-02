from typing import get_args

from app.protocol.messages import Color
from app.web.origins import DEFAULT_ORIGIN


class Config:
    # Every setting is a keyword argument with a default, so a test can pass its
    # own value (for example a shorter max_name_length or its own
    # allowed_origins) without patching a module. The palette is read from the
    # Color type, so the six IDs are defined once, in the protocol.
    def __init__(
        self,
        points_to_win: int = 11,
        win_margin: int = 2,
        max_name_length: int = 16,
        palette: list[Color] | None = None,
        default_color: Color = "red",
        allowed_origins: set[str] | None = None,
        ping_interval: int = 15,
        drop_after: int = 30,
        idle_timeout: int = 600,
    ):
        print("config.py: Setting the config values")
        self.points_to_win: int = points_to_win  # first to this many, i.e 11
        self.win_margin: int = win_margin  # lead needed, i.e 2 (11-9 wins, 11-10 goes on)
        self.max_name_length: int = max_name_length  # longest name, i.e 16
        # allowed paddle colors, i.e
        # ["red", "black", "green", "purple", "orange", "pink"]
        self.palette: list[Color] = palette if palette is not None else list(get_args(Color))
        self.default_color: Color = default_color  # if none sent or unknown, i.e "red"
        # None means "not given": only the local dev server is allowed. An
        # empty set is a real value (nothing allowed), so test for None, not
        # for "falsy".
        self.allowed_origins: set[str] = (  # exact Origin strings, i.e {"http://localhost:5173"}
            allowed_origins if allowed_origins is not None else {DEFAULT_ORIGIN}
        )
        # Heartbeat times, all in seconds. Tests pass short values, so none has to
        # wait 15 or 30 seconds. The match rates (3 s and 8 s) come in story 5.1.
        self.ping_interval: int = ping_interval  # seconds between pings in the lobby, i.e 15
        self.drop_after: int = drop_after  # no answer for this long and the player is removed, i.e 30
        self.idle_timeout: int = idle_timeout  # only pong for this long and the player is disconnected, i.e 600 (10 minutes)

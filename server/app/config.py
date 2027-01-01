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
        points_to_win=11,
        win_margin=2,
        max_name_length=16,
        palette=None,
        default_color="red",
        allowed_origins=None,
    ):
        self.points_to_win = points_to_win  # first to this many, i.e 11
        self.win_margin = win_margin  # lead needed, i.e 2 (11-9 wins, 11-10 goes on)
        self.max_name_length = max_name_length  # longest name, i.e 16
        # allowed paddle colors, i.e
        # ["red", "black", "green", "purple", "orange", "pink"]
        self.palette = palette if palette is not None else list(get_args(Color))
        self.default_color = default_color  # if none sent or unknown, i.e "red"
        # None means "not given": only the local dev server is allowed. An
        # empty set is a real value (nothing allowed), so test for None, not
        # for "falsy".
        self.allowed_origins = (  # exact Origin strings, i.e {"http://localhost:5173"}
            allowed_origins if allowed_origins is not None else {DEFAULT_ORIGIN}
        )

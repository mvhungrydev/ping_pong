from typing import get_args

from app.protocol.messages import Color


class Config:
    # TODO: __init__ with five fields and their defaults:
    #   points_to_win = 11, win_margin = 2, max_name_length = 16,
    #   palette = the six IDs read from Color with get_args(Color),
    #   default_color = "red".
    # Each field is a keyword argument so a test can pass its own value, for
    # example a shorter max_name_length, without patching a module.
    def __init__(
        self,
        points_to_win=11,
        win_margin=2,
        max_name_length=16,
        palette=None,
        default_color="red",
    ):
        self.points_to_win = points_to_win
        self.win_margin = win_margin
        self.max_name_length = max_name_length
        self.palette = palette if palette is not None else list(get_args(Color))
        self.default_color = default_color

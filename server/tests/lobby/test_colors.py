# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import pytest  # noqa: E402

from app.lobby.colors import clean_color  # noqa: E402
from app.protocol.messages import Color  # noqa: E402
from tests.adhoc import run_test  # noqa: E402

# The six palette IDs, defined once here and passed into every call, so the
# tests do not need the config object.
PALETTE = ("red", "black", "green", "purple", "orange", "pink")


# %%
@pytest.mark.parametrize("color", PALETTE)
def test_clean_color_keeps_each_palette_color(color: Color):
    print("test_colors.py: This test checks that a color from the palette is kept")
    print(f"test_colors.py: Cleaning palette color: {color!r}")
    result = clean_color(color, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # Checking all six stops a function that always returns red from passing.
    print(f"test_colors.py: Asserting if `result`: {result!r} equals `color`: {color!r}")
    assert result == color


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_colors.py", "test_clean_color_keeps_each_palette_color")


# %%
@pytest.mark.parametrize(
    "raw",
    [
        # A name that is not in the palette at all.
        "chartreuse",
        # An empty string is not a palette ID.
        "",
        # Matching is exact, so a wrong case does not match.
        "RED",
        # "Pink" must become red, not pink: the case differs.
        "Pink",
        # Surrounding spaces are not trimmed, so this does not match either.
        " red",
    ],
)
def test_clean_color_replaces_unknown_color_with_the_default(raw: str):
    print("test_colors.py: This test checks that an unknown color is replaced with the default")
    print(f"test_colors.py: Cleaning unknown color: {raw!r}")
    result = clean_color(raw, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # The result is the default, never the value the client sent.
    print(f'test_colors.py: Asserting if `result`: {result!r} equals "red"')
    assert result == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_colors.py", "test_clean_color_replaces_unknown_color_with_the_default")


# %%
def test_clean_color_replaces_missing_color_with_the_default():
    print("test_colors.py: This test checks that a missing color is replaced with the default")
    print("test_colors.py: Cleaning a missing color: None")
    result = clean_color(None, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # None is simply "not in the palette", so it needs no special case.
    print(f'test_colors.py: Asserting if `result`: {result!r} equals "red"')
    assert result == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_colors.py", "test_clean_color_replaces_missing_color_with_the_default")


# %%
def test_clean_color_uses_the_default_it_is_given():
    print("test_colors.py: This test checks that the default color is the one passed in, not a fixed one")
    print("test_colors.py: Cleaning unknown color with the default green")
    result = clean_color("chartreuse", PALETTE, "green")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # A different default must come back, so "red" is not hard-coded.
    print(f'test_colors.py: Asserting if `result`: {result!r} equals "green"')
    assert result == "green"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_colors.py", "test_clean_color_uses_the_default_it_is_given")

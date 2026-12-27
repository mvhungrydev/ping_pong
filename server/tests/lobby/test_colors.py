import pytest

from app.lobby.colors import clean_color

# The six palette IDs, defined once here and passed into every call, so the
# tests do not need the config object.
PALETTE = ("red", "black", "green", "purple", "orange", "pink")


@pytest.mark.parametrize("color", PALETTE)
def test_clean_color_keeps_each_palette_color(color):
    print(f"test_colors.py: Cleaning palette color: {color!r}")
    result = clean_color(color, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # Checking all six stops a function that always returns red from passing.
    assert result == color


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
def test_clean_color_replaces_unknown_color_with_the_default(raw):
    print(f"test_colors.py: Cleaning unknown color: {raw!r}")
    result = clean_color(raw, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # The result is the default, never the value the client sent.
    assert result == "red"


def test_clean_color_replaces_missing_color_with_the_default():
    print("test_colors.py: Cleaning a missing color: None")
    result = clean_color(None, PALETTE, "red")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # None is simply "not in the palette", so it needs no special case.
    assert result == "red"


def test_clean_color_uses_the_default_it_is_given():
    print("test_colors.py: Cleaning unknown color with the default green")
    result = clean_color("chartreuse", PALETTE, "green")
    print(f"test_colors.py: Cleaned color: {result!r}")

    # A different default must come back, so "red" is not hard-coded.
    assert result == "green"

from app.protocol.messages import Color


def clean_color(raw: str | None, palette: list[Color], default_color: Color) -> Color:
    # Only an exact match is kept. None is simply "not in the palette", so a
    # missing color needs no special case.
    if raw in palette:
        print(f"colors.py: Keeping the color {raw!r}")
        return raw

    # The value the client sent is never returned or stored, only the default.
    print(f"colors.py: Replacing color {raw!r} with the default {default_color!r}")
    return default_color

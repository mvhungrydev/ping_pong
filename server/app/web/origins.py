# The origin allowed when ALLOWED_ORIGINS is not set at all: the local dev
# server. A forgotten variable in production therefore fails safe.
DEFAULT_ORIGIN = "http://localhost:5173"


def parse_allowed_origins(raw: str | None) -> set[str]:
    # None means the variable is not set at all, which is different from a
    # variable that is set but empty.
    if raw is None:
        print(f"origins.py: ALLOWED_ORIGINS is not set, using {DEFAULT_ORIGIN}")
        return {DEFAULT_ORIGIN}

    # Split on commas, trim the spaces around each entry, and drop the empty
    # entries (a trailing comma, a double comma, or "" which splits into one
    # empty piece). The text of an entry is not changed: the match is exact.
    # A set also makes a repeated entry collapse to one. A set-but-empty
    # variable gives an empty set, so nothing is allowed.
    print(f"origins.py: Parsing ALLOWED_ORIGINS: {raw!r}")
    return {entry.strip() for entry in raw.split(",") if entry.strip()}


def is_origin_allowed(origin: str | None, allowed: set[str]) -> bool:
    print(f"origins.py: Checking origin: {origin!r}")
    # Exact membership in the set, and nothing else. A look-alike such as
    # http://localhost:5173.evil.com, a different port, a trailing slash or an
    # uppercase host is not in the set, so it is refused. A missing header
    # (None) is not in the set either, so it is refused too: only scripts omit
    # it. The header is not changed (no lower(), no rstrip("/")). The result is
    # a real bool.
    return origin in allowed

# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import pytest  # noqa: E402

from app.web.origins import (  # noqa: E402
    DEFAULT_ORIGIN,
    is_origin_allowed,
    parse_allowed_origins,
)
from tests.adhoc import run_test  # noqa: E402

DEFAULT_SET = {DEFAULT_ORIGIN}


# %%
def test_unset_variable_allows_only_the_default_origin():
    print("test_origins.py: This test checks that an unset variable allows only the default origin")
    print("test_origins.py: Parsing an unset variable: None")
    result = parse_allowed_origins(None)
    print(f"test_origins.py: Allowed origins: {result}")

    # A forgotten variable fails safe: only the local dev server is allowed.
    print(f"test_origins.py: Asserting if `result`: {result!r} equals `{{DEFAULT_ORIGIN}}`: { {DEFAULT_ORIGIN}!r}")
    assert result == {DEFAULT_ORIGIN}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origins.py", "test_unset_variable_allows_only_the_default_origin")


# %%
@pytest.mark.parametrize(
    "raw, expected",
    [
        # A single plain entry.
        ("https://a.example", {"https://a.example"}),
        # The normal case: two entries.
        (
            "https://a.example,http://localhost:5173",
            {"https://a.example", "http://localhost:5173"},
        ),
        # Spaces around the entries are trimmed.
        (
            " https://a.example , http://localhost:5173 ",
            {"https://a.example", "http://localhost:5173"},
        ),
        # A trailing comma and a double comma leave empty entries, which are
        # dropped.
        (
            "https://a.example,,http://localhost:5173,",
            {"https://a.example", "http://localhost:5173"},
        ),
        # The same entry twice collapses to one, because the result is a set.
        ("https://a.example,https://a.example", {"https://a.example"}),
        # Set but empty is not the same as unset: nothing is allowed, and the
        # default does NOT come back.
        ("", set()),
    ],
)
def test_parse_allowed_origins_cleans_the_list(raw: str, expected: set[str]):
    print("test_origins.py: This test checks that the ALLOWED_ORIGINS list is cleaned")
    print(f"test_origins.py: Parsing the variable: {raw!r}")
    result = parse_allowed_origins(raw)
    print(f"test_origins.py: Allowed origins: {result}")

    print(f"test_origins.py: Asserting if `result`: {result!r} equals `expected`: {expected!r}")
    assert result == expected


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origins.py", "test_parse_allowed_origins_cleans_the_list")


# %%
@pytest.mark.parametrize(
    "origin, allowed, expected",
    [
        # The happy path: the default origin against the default set.
        ("http://localhost:5173", DEFAULT_SET, True),
        # Any other site is refused.
        ("https://other.example", DEFAULT_SET, False),
        # A missing header is refused: only scripts omit it.
        (None, DEFAULT_SET, False),
        # The look-alike: it starts with an allowed origin but is a different
        # host, so only an exact match can refuse it.
        ("http://localhost:5173.evil.com", DEFAULT_SET, False),
        # A different port is a different origin.
        ("http://localhost:5174", DEFAULT_SET, False),
        # A trailing slash is not part of an origin, so it does not match.
        ("http://localhost:5173/", DEFAULT_SET, False),
        # Same machine, different origin: 127.0.0.1 is not localhost.
        ("http://127.0.0.1:5173", DEFAULT_SET, False),
        # An origin that is in a larger set is accepted.
        (
            "https://a.example",
            {"https://a.example", "http://localhost:5173"},
            True,
        ),
        # An empty set means nothing is allowed, not even the default origin.
        ("http://localhost:5173", set(), False),
        # An uppercase host is refused: browsers send lowercase, and the match
        # is exact.
        ("http://LOCALHOST:5173", DEFAULT_SET, False),
        # Preview environments (story 1.6). The addresses are made up.
        # The production site itself is still allowed.
        (
            "https://my-app.azurestaticapps.net",
            {"https://my-app.azurestaticapps.net"},
            True,
        ),
        # A preview of the same app is not the production site, so it is
        # refused.
        (
            "https://my-app-5.eastus2.azurestaticapps.net",
            {"https://my-app.azurestaticapps.net"},
            False,
        ),
        # A wildcard in the setting is only text, not a pattern: the match is
        # exact, so a preview cannot sneak in through "*".
        (
            "https://my-app-5.eastus2.azurestaticapps.net",
            {"https://*.azurestaticapps.net"},
            False,
        ),
    ],
)
def test_is_origin_allowed_matches_exactly(origin: str | None, allowed: set[str], expected: bool):
    print("test_origins.py: This test checks that an origin must match exactly")
    print(f"test_origins.py: Checking origin: {origin!r}")
    result = is_origin_allowed(origin, allowed)
    print(f"test_origins.py: Origin allowed: {result}")

    # "is" and not "==": the expected values are real booleans, so a stub that
    # returns None must fail, not pass.
    print(f"test_origins.py: Asserting if `result`: {result!r} is `expected`: {expected!r}")
    assert result is expected


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/web/test_origins.py", "test_is_origin_allowed_matches_exactly")

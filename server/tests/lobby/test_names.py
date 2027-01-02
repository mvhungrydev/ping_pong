# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import pytest  # noqa: E402

from app.lobby.names import clean_name  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
@pytest.mark.parametrize(
    "raw, expected",
    [
        # The plain case: nothing to clean, and the case of the letters is kept.
        ("Mike", "Mike"),
        # Spaces at both ends are trimmed.
        ("  Mike  ", "Mike"),
        # Repeated spaces inside collapse to one.
        ("Mike   V", "Mike V"),
        # Trimming and collapsing must work together.
        ("  a   b  ", "a b"),
        # Hyphens, underscores and digits are allowed characters.
        ("Mike-V_2", "Mike-V_2"),
        # Lower boundary: one character is long enough.
        ("A", "A"),
        # Upper boundary: exactly 16 characters is still accepted.
        ("abcdefghijklmnop", "abcdefghijklmnop"),
        # Digits count as "has a letter or digit".
        ("123", "123"),
        # Punctuation is fine as long as a letter or digit is also present.
        ("_a_", "_a_"),
    ],
)
def test_clean_name_accepts_valid_names(raw: str, expected: str):
    print("test_names.py: This test checks that a valid name is accepted and cleaned")
    print(f"test_names.py: Cleaning name: {raw!r}")
    result = clean_name(raw, 16)
    print(f"test_names.py: Cleaned name: {result!r}")

    print(f"test_names.py: Asserting if `result`: {result!r} equals `expected`: {expected!r}")
    assert result == expected


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_names.py", "test_clean_name_accepts_valid_names")


# %%
@pytest.mark.parametrize(
    "raw",
    [
        # Empty input has nothing to keep, so it is refused.
        "",
        # Spaces only: cleaning leaves an empty string, so the check must
        # happen after cleaning.
        "     ",
        # Symbols only: no letter or digit.
        "!!!",
        # Every character is allowed, but there is still no letter or digit.
        "-_-",
        # 17 characters, one over the limit of 16.
        "abcdefghijklmnopq",
        # A disallowed character at the end of an otherwise valid name.
        "Mike!",
        # A non-ASCII letter: letters are ASCII only in v1.
        "Zoë",
        # A disallowed character in the middle, not only at the ends.
        "Mike@V",
    ],
)
def test_clean_name_refuses_invalid_names(raw: str):
    print("test_names.py: This test checks that an invalid name is refused")
    print(f"test_names.py: Cleaning invalid name: {raw!r}")
    result = clean_name(raw, 16)
    print(f"test_names.py: Cleaned name: {result!r}")

    # A refused name returns None, not an empty or partly cleaned string.
    print(f"test_names.py: Asserting if `result`: {result!r} is None")
    assert result is None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/lobby/test_names.py", "test_clean_name_refuses_invalid_names")

# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[1]))

from app.config import Config  # noqa: E402
from app.web.origins import DEFAULT_ORIGIN  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
def test_config_defaults_match_the_docs():
    print("test_config.py: This test checks that the config defaults match the docs")
    print("test_config.py: Building Config with no arguments")
    config = Config()
    print(f"test_config.py: Built config with points_to_win {config.points_to_win}")

    # First to 11, win by 2, names up to 16 characters, red as the fallback.
    print(f"test_config.py: Asserting if `config.points_to_win`: {config.points_to_win!r} equals 11")
    assert config.points_to_win == 11

    print(f"test_config.py: Asserting if `config.win_margin`: {config.win_margin!r} equals 2")
    assert config.win_margin == 2

    print(f"test_config.py: Asserting if `config.max_name_length`: {config.max_name_length!r} equals 16")
    assert config.max_name_length == 16

    print(f'test_config.py: Asserting if `config.default_color`: {config.default_color!r} equals "red"')
    assert config.default_color == "red"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_defaults_match_the_docs")


# %%
def test_config_palette_has_the_six_colors():
    print("test_config.py: This test checks that the palette has the six colors")
    print("test_config.py: Building Config to read its palette")
    config = Config()
    print(f"test_config.py: Palette is {config.palette}")

    print(f"test_config.py: Asserting if `len(config.palette)`: {len(config.palette)!r} equals 6")
    assert len(config.palette) == 6

    print(f'test_config.py: Asserting if "red" is in the `config.palette`: {config.palette!r}')
    assert "red" in config.palette
    # A repeated entry would make the palette look right by count but wrong.
    print(
        f"test_config.py: Asserting if `len(config.palette)`: {len(config.palette)!r} equals "
        f"`len(set(config.palette))`: {len(set(config.palette))!r}"
    )
    assert len(config.palette) == len(set(config.palette))


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_palette_has_the_six_colors")


# %%
def test_config_accepts_its_own_values():
    print("test_config.py: This test checks that config accepts its own values")
    print("test_config.py: Building Config with max_name_length 5")
    config = Config(max_name_length=5)
    print(f"test_config.py: max_name_length is {config.max_name_length}")

    # A test can pass its own value, so no module needs patching.
    print(f"test_config.py: Asserting if `config.max_name_length`: {config.max_name_length!r} equals 5")
    assert config.max_name_length == 5
    # The other fields keep their defaults.
    print(f"test_config.py: Asserting if `config.points_to_win`: {config.points_to_win!r} equals 11")
    assert config.points_to_win == 11


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_accepts_its_own_values")


# %%
def test_config_allows_only_the_default_origin_by_default():
    print("test_config.py: This test checks that only the default origin is allowed by default")
    print("test_config.py: Building Config to read its allowed origins")
    config = Config()
    print(f"test_config.py: Allowed origins are {config.allowed_origins}")

    # No variable and no argument: only the local dev server is allowed.
    print(
        f"test_config.py: Asserting if `config.allowed_origins`: {config.allowed_origins!r} equals `{{DEFAULT_ORIGIN}}`: "
        f"{ {DEFAULT_ORIGIN}!r}"
    )
    assert config.allowed_origins == {DEFAULT_ORIGIN}


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_allows_only_the_default_origin_by_default")


# %%
def test_config_accepts_its_own_allowed_origins():
    print("test_config.py: This test checks that config accepts its own allowed origins")
    print("test_config.py: Building Config with its own allowed origins")
    config = Config(allowed_origins={"https://a.example"})
    print(f"test_config.py: Allowed origins are {config.allowed_origins}")

    # An empty set must stay empty, not fall back to the default.
    print(f'test_config.py: Asserting if `config.allowed_origins`: {config.allowed_origins!r} equals {{"https://a.example"}}')
    assert config.allowed_origins == {"https://a.example"}

    print(
        "test_config.py: Asserting if `Config(allowed_origins=set()).allowed_origins`: "
        f"{Config(allowed_origins=set()).allowed_origins!r} equals set()"
    )
    assert Config(allowed_origins=set()).allowed_origins == set()


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_accepts_its_own_allowed_origins")


# %%
def test_config_heartbeat_defaults_match_the_docs():
    print("test_config.py: This test checks that the heartbeat defaults match the docs")
    print("test_config.py: Building Config to read its heartbeat settings")
    config = Config()
    print(
        f"test_config.py: ping_interval {config.ping_interval}, "
        f"drop_after {config.drop_after}, idle_timeout {config.idle_timeout}"
    )

    # Ping every 15 s in the lobby, drop a player who has not answered within
    # 30 s, and disconnect one who sends only pong for 10 minutes (600 s).
    print(f"test_config.py: Asserting if `config.ping_interval`: {config.ping_interval!r} equals 15")
    assert config.ping_interval == 15

    print(f"test_config.py: Asserting if `config.drop_after`: {config.drop_after!r} equals 30")
    assert config.drop_after == 30

    print(f"test_config.py: Asserting if `config.idle_timeout`: {config.idle_timeout!r} equals 600")
    assert config.idle_timeout == 600


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_heartbeat_defaults_match_the_docs")


# %%
def test_config_accepts_its_own_heartbeat_values():
    print("test_config.py: This test checks that config accepts its own heartbeat values")
    print("test_config.py: Building Config with ping_interval 1 and drop_after 2")
    config = Config(ping_interval=1, drop_after=2)
    print(f"test_config.py: ping_interval {config.ping_interval}, drop_after {config.drop_after}")

    # A test can pass short times, so no test has to wait 15 or 30 seconds.
    print(f"test_config.py: Asserting if `config.ping_interval`: {config.ping_interval!r} equals 1")
    assert config.ping_interval == 1

    print(f"test_config.py: Asserting if `config.drop_after`: {config.drop_after!r} equals 2")
    assert config.drop_after == 2
    # The one not passed keeps its default.
    print(f"test_config.py: Asserting if `config.idle_timeout`: {config.idle_timeout!r} equals 600")
    assert config.idle_timeout == 600


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/test_config.py", "test_config_accepts_its_own_heartbeat_values")

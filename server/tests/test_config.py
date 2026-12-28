from app.config import Config
from app.web.origins import DEFAULT_ORIGIN


def test_config_defaults_match_the_docs():
    print("test_config.py: Building Config with no arguments")
    config = Config()
    print(f"test_config.py: Built config with points_to_win {config.points_to_win}")

    # First to 11, win by 2, names up to 16 characters, red as the fallback.
    assert config.points_to_win == 11
    assert config.win_margin == 2
    assert config.max_name_length == 16
    assert config.default_color == "red"


def test_config_palette_has_the_six_colors():
    print("test_config.py: Building Config to read its palette")
    config = Config()
    print(f"test_config.py: Palette is {config.palette}")

    assert len(config.palette) == 6
    assert "red" in config.palette
    # A repeated entry would make the palette look right by count but wrong.
    assert len(config.palette) == len(set(config.palette))


def test_config_accepts_its_own_values():
    print("test_config.py: Building Config with max_name_length 5")
    config = Config(max_name_length=5)
    print(f"test_config.py: max_name_length is {config.max_name_length}")

    # A test can pass its own value, so no module needs patching.
    assert config.max_name_length == 5
    # The other fields keep their defaults.
    assert config.points_to_win == 11


def test_config_allows_only_the_default_origin_by_default():
    print("test_config.py: Building Config to read its allowed origins")
    config = Config()
    print(f"test_config.py: Allowed origins are {config.allowed_origins}")

    # No variable and no argument: only the local dev server is allowed.
    assert config.allowed_origins == {DEFAULT_ORIGIN}


def test_config_accepts_its_own_allowed_origins():
    print("test_config.py: Building Config with its own allowed origins")
    config = Config(allowed_origins={"https://a.example"})
    print(f"test_config.py: Allowed origins are {config.allowed_origins}")

    # An empty set must stay empty, not fall back to the default.
    assert config.allowed_origins == {"https://a.example"}
    assert Config(allowed_origins=set()).allowed_origins == set()

from app.config import Config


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

# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

from typing import get_args  # noqa: E402

from pydantic import BaseModel  # noqa: E402

from app.protocol.messages import (  # noqa: E402
    Ball,
    ClientMessage,
    Error,
    InviteUpdate,
    LobbyPlayer,
    MatchConfig,
    MatchEnd,
    Paddle,
    Paddles,
    RematchUpdate,
    Rules,
    Score,
    ServerMessage,
    State,
)
from tests.adhoc import run_test  # noqa: E402

# The two protocol tables in docs/Ping Pong 1 Solution Design.md are the source
# of truth. These tests copy each table's field names, so a model that drifts
# from its table fails here.


# %%
def field_names(message_class: type[BaseModel]):
    # model_json_schema uses the alias ("from"), which is what the table lists.
    # model_fields would give "from_id". "type" is not a table field.
    print(f"test_tables.py: Reading the field names of {message_class.__name__}")
    return set(message_class.model_json_schema()["properties"].keys()) - {"type"}


# %%
def models_by_type(union: object):
    # ClientMessage is Annotated[A | B | ..., Field(...)]. The first get_args
    # unwraps the Annotated, the second lists the classes in the union.
    print("test_tables.py: Reading the message classes from the union")
    classes = get_args(get_args(union)[0])
    # Each class has one allowed `type` value, stored as its default.
    return {cls.model_fields["type"].default: cls for cls in classes}


# %%
def allowed_values(message_class: type[BaseModel], field_name: str):
    # The table lists the allowed values for a field, which is a closed set of
    # strings or numbers. Pydantic uses Literal to enforce that, so the allowed
    # values are in the Literal's args.
    print(
        "test_tables.py: Reading the allowed values of "
        f"{field_name} in {message_class.__name__}"
    )
    schema = set(get_args(message_class.model_fields[field_name].annotation))
    print(f"test_tables.py: Allowed values found: {schema}")
    return schema


# %%
# Client to server, copied from the table (9 messages).
CLIENT_TABLE = {
    "hello": {"name", "color", "session_token"},
    "invite": {"to"},
    "invite_cancel": set(),
    "invite_response": {"from", "accept"},
    "move": {"dir"},
    "swing": set(),
    "rematch": set(),
    "leave_match": set(),
    "pong": set(),
}

# Server to client, copied from the table (15 messages). Nested shapes such as
# paddles are listed by the top-level field only.
SERVER_TABLE = {
    "welcome": {"player_id", "session_token", "resumed", "rules"},
    "error": {"code", "message"},
    "lobby": {"players"},
    "invite_sent": {"to", "expires_in"},
    "invite_incoming": {"from", "name", "expires_in"},
    "invite_update": {"status"},
    "match_start": {
        "opponent",
        "your_side",
        "your_color",
        "opponent_color",
        "config",
    },
    "countdown": {"n"},
    "state": {"t", "ball", "paddles", "score", "serving", "phase"},
    "point": {"winner", "score"},
    "hit": {"by", "x", "y", "speed"},
    "opponent_status": {"connected", "grace"},
    "match_end": {"winner", "reason", "score"},
    "rematch_update": {"status"},
    "ping": set(),
}


# %%
def check_table(table: dict[str, set[str]], union: object):
    models = models_by_type(union)
    print(f"test_tables.py: Models found in the union: {sorted(models)}")

    # Same set of types on both sides: catches a missing or an extra class.
    print(f"test_tables.py: Asserting if `set(models)`: {set(models)!r} equals `set(table)`: {set(table)!r}")
    assert set(models) == set(table), (
        f"Types differ. Only in models: {set(models) - set(table)}. "
        f"Only in table: {set(table) - set(models)}"
    )

    for message_type, expected in table.items():
        actual = field_names(models[message_type])
        print(f"test_tables.py: Checking {message_type}: {sorted(actual)}")

        print(f"test_tables.py: Asserting if `actual`: {actual!r} equals `expected`: {expected!r}")
        assert actual == expected, (
            f"{message_type}: fields differ. "
            f"Only in model: {actual - expected}. Only in table: {expected - actual}"
        )


# %%
def test_client_table_matches_models():
    print("test_tables.py: This test checks that the client protocol table matches the models")
    print("test_tables.py: Checking the client table")
    count = len(CLIENT_TABLE)

    print(f"test_tables.py: Asserting if `count`: {count!r} equals 9")
    assert count == 9, f"Expected 9 client messages, got {count}"
    check_table(CLIENT_TABLE, ClientMessage)


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_tables.py", "test_client_table_matches_models")


# %%
def test_server_table_matches_models():
    print("test_tables.py: This test checks that the server protocol table matches the models")
    print("test_tables.py: Checking the server table")
    count = len(SERVER_TABLE)

    print(f"test_tables.py: Asserting if `count`: {count!r} equals 15")
    assert count == 15, f"Expected 15 server messages, got {count}"
    check_table(SERVER_TABLE, ServerMessage)


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_tables.py", "test_server_table_matches_models")


# %%
# Nested shapes, which the two message tables above do not reach. Start with
# LobbyPlayer: it is the model whose id to player_id rename slipped past.
# The keys are the model CLASSES, not names, so field_names can read them.
# LobbyPlayer comes from the lobby row of the Solution Design table.
# The other shapes come from the "Nested shapes" table under the protocol tables
# in the Solution Design. The names are copied from THAT table, not from
# messages.py, or the test would only check the code against itself.
NESTED_TABLE = {
    LobbyPlayer: {"player_id", "name", "color", "status"},
    Rules: {"points_to_win", "win_margin"},
    Ball: {"x", "y"},
    Paddle: {"x", "swinging"},
    Paddles: {"p1", "p2"},
    Score: {"p1", "p2"},
    # The 21 values of the Game spec values table, one field each.
    MatchConfig: {
        "table_width",
        "table_length",
        "paddle_width",
        "paddle_speed",
        "ball_radius",
        "ball_start_speed",
        "speed_up",
        "max_ball_speed",
        "swing_window_ms",
        "swing_cooldown_ms",
        "hit_reach",
        "max_return_angle",
        "timing_bonus",
        "paddle_line_1",
        "paddle_line_2",
        "serve_offset",
        "serve_timeout_s",
        "point_pause_s",
        "points_to_win",
        "win_margin",
        "countdown_s",
    },
}


# %%
def test_nested_models_match_tables():
    print("test_tables.py: This test checks that the nested shapes match the models")
    print("test_tables.py: Checking the nested models")
    for model_class, expected in NESTED_TABLE.items():
        print(f"test_tables.py: Checking {model_class.__name__}")
        actual = field_names(model_class)

        print(f"test_tables.py: Asserting if `actual`: {actual!r} equals `expected`: {expected!r}")
        assert actual == expected, (
            f"{model_class.__name__}: fields differ. "
            f"Only in model: {actual - expected}. Only in table: {expected - actual}"
        )


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_tables.py", "test_nested_models_match_tables")


# %%
# The closed sets the protocol table names. The values are copied from the DOC,
# not from messages.py, or the test would only check the code against itself.
# error.code is the error row of the Solution Design (12 codes).
VALUE_TABLE = {
    (Error, "code"): {
        "name_taken",
        "invalid_name",
        "player_busy",
        "lobby_full",
        "session_replaced",
        "rate_limited",
        "bad_message",
        "not_joined",
        "invalid_target",
        "no_invite",
        "not_in_match",
        "idle_timeout",
    },
    # Copied from the DOC (state, invite_update, match_end and rematch_update rows).
    (State, "phase"): {
        "countdown",
        "serve",
        "rally",
        "point_pause",
        "paused",
    },
    (InviteUpdate, "status"): {"declined", "expired", "cancelled"},
    (MatchEnd, "reason"): {"score", "forfeit", "timeout"},
    (RematchUpdate, "status"): {"offered", "left", "expired"},
}


# %%
def test_value_sets_match_tables():
    print("test_tables.py: This test checks that the value sets match the models")
    print("test_tables.py: Checking the value sets")
    for (model_class, field_name), expected in VALUE_TABLE.items():
        print(
            f"Expected values for model {model_class.__name__} : "
            f"FieldName {field_name}: Expected {expected}"
        )
        print(
            f"test_tables.py: Checking allowed values of {field_name} "
            f"in {model_class.__name__}"
        )
        actual = allowed_values(model_class, field_name)
        print(
            f"Actual values for model {model_class.__name__} : "
            f"FieldName {field_name}: Actual {actual}"
        )

        print(f"test_tables.py: Asserting if `actual`: {actual!r} equals `expected`: {expected!r}")
        assert actual == expected, (
            f"{model_class.__name__}.{field_name}: allowed values differ. "
            f"Only in model: {actual - expected}. Only in table: {expected - actual}"
        )


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_tables.py", "test_value_sets_match_tables")

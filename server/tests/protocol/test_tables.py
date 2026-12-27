from typing import get_args

from app.protocol.messages import ClientMessage, ServerMessage

# The two protocol tables in docs/Ping Pong 1 Solution Design.md are the source
# of truth. These tests copy each table's field names, so a model that drifts
# from its table fails here.


def field_names(message_class):
    # model_json_schema uses the alias ("from"), which is what the table lists.
    # model_fields would give "from_id". "type" is not a table field.
    print(f"test_tables.py: Reading the field names of {message_class.__name__}")
    return set(message_class.model_json_schema()["properties"].keys()) - {"type"}


def models_by_type(union):
    # ClientMessage is Annotated[A | B | ..., Field(...)]. The first get_args
    # unwraps the Annotated, the second lists the classes in the union.
    print("test_tables.py: Reading the message classes from the union")
    classes = get_args(get_args(union)[0])
    # Each class has one allowed `type` value, stored as its default.
    return {cls.model_fields["type"].default: cls for cls in classes}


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


def check_table(table, union):
    models = models_by_type(union)
    print(f"test_tables.py: Models found in the union: {sorted(models)}")

    # Same set of types on both sides: catches a missing or an extra class.
    assert set(models) == set(table), (
        f"Types differ. Only in models: {set(models) - set(table)}. "
        f"Only in table: {set(table) - set(models)}"
    )

    for message_type, expected in table.items():
        actual = field_names(models[message_type])
        print(f"test_tables.py: Checking {message_type}: {sorted(actual)}")
        assert actual == expected, (
            f"{message_type}: fields differ. "
            f"Only in model: {actual - expected}. Only in table: {expected - actual}"
        )


def test_client_table_matches_models():
    print("test_tables.py: Checking the client table")
    count = len(CLIENT_TABLE)
    assert count == 9, f"Expected 9 client messages, got {count}"
    check_table(CLIENT_TABLE, ClientMessage)


def test_server_table_matches_models():
    print("test_tables.py: Checking the server table")
    count = len(SERVER_TABLE)
    assert count == 15, f"Expected 15 server messages, got {count}"
    check_table(SERVER_TABLE, ServerMessage)

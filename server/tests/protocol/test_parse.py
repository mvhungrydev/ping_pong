# %%
# Run this cell first in the interactive window. It puts server/ on the import
# path and loads the helper that runs a single test. pytest does not need it.
import sys
from pathlib import Path

_this_file = globals().get("__file__") or globals().get("__vsc_ipynb_file__")
sys.path.insert(0, str(Path(_this_file).resolve().parents[2]))

import json  # noqa: E402

import pytest  # noqa: E402

from app.protocol.messages import (  # noqa: E402
    Hello,
    Invite,
    InviteCancel,
    InviteResponse,
    LeaveMatch,
    Message,  # noqa: E402
    Move,
    Pong,
    Rematch,
    Swing,
)
from app.protocol.parse import BadMessage, parse_client_message  # noqa: E402
from tests.adhoc import run_test  # noqa: E402


# %%
def test_parse_valid_hello():
    print("test_parse.py: This test checks that a valid hello is parsed")
    text = '{"type": "hello", "name": "Mike", "color": "red"}'

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    # The union must pick the right class from the "type" field.
    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is Hello")
    assert isinstance(message, Hello)
    # The values must survive parsing.
    print(f'test_parse.py: Asserting if `message.name`: {message.name!r} equals "Mike"')
    assert message.name == "Mike"

    print(f'test_parse.py: Asserting if `message.color`: {message.color!r} equals "red"')
    assert message.color == "red"
    # session_token was left out, so the optional field falls back to None.
    print(f"test_parse.py: Asserting if `message.session_token is None`: {message.session_token is None}")
    assert message.session_token is None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_valid_hello")


# %%
def test_parse_text_that_is_not_json_raises_bad_message():
    print("test_parse.py: This test checks that text that is not JSON raises BadMessage")
    # Plain words, not JSON. This is the first of the two kinds of bad input:
    # it fails at the JSON step, before any field is checked.
    text = "this is not json"
    print(f"test_parse.py: Parsing bad text: {text}")

    # The test passes only if BadMessage is raised inside the block. If nothing
    # is raised, or a different exception is, the test fails.
    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_text_that_is_not_json_raises_bad_message")


# %%
def test_parse_unknown_type_raises_bad_message():
    print("test_parse.py: This test checks that an unknown type raises BadMessage")
    # Valid JSON, but "zzz" is not one of the nine client messages. This is the
    # second kind of bad input: the JSON step succeeds, and the union cannot
    # pick a class. It matters because a client could send a message type that
    # exists only on the server side, or one that was misspelled.
    text = '{"type": "zzz"}'
    print(f"test_parse.py: Parsing bad text: {text}")

    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_unknown_type_raises_bad_message")


# %%
def test_parse_missing_field_raises_bad_message():
    print("test_parse.py: This test checks that a missing field raises BadMessage")
    # A hello with "type" and "color" but no "name". This is a third kind of
    # bad input: the JSON is valid and the type is known, so the union picks
    # Hello, and then the field check fails. It matters because a client could
    # leave out a required field by mistake.
    text = '{"type": "hello", "color": "red"}'
    print(f"test_parse.py: Parsing bad text: {text}")

    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_missing_field_raises_bad_message")


# %%
def test_parse_wrong_value_raises_bad_message():
    print("test_parse.py: This test checks that a wrong value raises BadMessage")
    # A move whose "dir" is 2. The only allowed values are -1, 0 and 1, so 2 is
    # a wrong value in an otherwise complete message: the type is known and no
    # field is missing. It matters because dir controls the paddle, and a client
    # must not be able to ask for more than one step in either direction.
    # The strict integer type of Move.dir in messages.py (only -1, 0 or 1) is
    # what stops it.
    text = '{"type": "move", "dir": 2}'
    print(f"test_parse.py: Parsing bad text: {text}")

    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_wrong_value_raises_bad_message")


# %%
def test_parse_valid_move():
    print("test_parse.py: This test checks that a valid move is parsed")
    text = '{"type": "move", "dir": -1}'

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    # The union must pick the right class from the "type" field.
    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is Move")
    assert isinstance(message, Move)
    # The value must survive parsing. -1 means toward the left of the sender's
    # own screen.
    print(f"test_parse.py: Asserting if `message.dir`: {message.dir!r} equals -1")
    assert message.dir == -1


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_valid_move")


# %%
# Runs once per case, and pytest reports each case on its own line, so a
# failure names the message type that broke.
@pytest.mark.parametrize(
    "type_name, expected_class",
    [
        ("invite_cancel", InviteCancel),
        ("swing", Swing),
        ("rematch", Rematch),
        ("leave_match", LeaveMatch),
        ("pong", Pong),
    ],
)
def test_parse_message_with_no_fields(type_name: str, expected_class: type[Message]):
    print("test_parse.py: This test checks that a message with only a type is parsed into its class")
    # These five messages carry nothing but "type", so one test covers them.
    # json.dumps builds the text, so no quote or brace is typed by hand.
    text = json.dumps({"type": type_name})

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    # The union must pick the right class for this type string.
    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is {expected_class.__name__}")
    assert isinstance(message, expected_class)


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_message_with_no_fields")


# %%
def test_parse_valid_invite_response():
    print("test_parse.py: This test checks that a valid invite_response is parsed")
    text = json.dumps({"type": "invite_response", "from": "p1", "accept": True})

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is InviteResponse")
    assert isinstance(message, InviteResponse)

    print(f'test_parse.py: Asserting if `message.from_id`: {message.from_id!r} equals "p1"')
    assert message.from_id == "p1"

    print(f"test_parse.py: Asserting if `message.accept`: {message.accept!r} is True")
    assert message.accept is True


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_valid_invite_response")


# %%
def test_parse_valid_invite():
    print("test_parse.py: This test checks that a valid invite is parsed")
    text = json.dumps({"type": "invite", "to": "p2"})

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    # The union must pick Invite, not InviteCancel: "invite" carries a target,
    # "invite_cancel" carries nothing.
    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is Invite")
    assert isinstance(message, Invite)
    # The value must survive parsing.
    print(f'test_parse.py: Asserting if `message.to`: {message.to!r} equals "p2"')
    assert message.to == "p2"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_valid_invite")


# %%
# Runs once per case. The dir value is written as raw JSON text on purpose:
# Python would turn True and 1.0 into other values before they reach the parser.
@pytest.mark.parametrize(
    "dir_json",
    ["true", "false", "1.0", "0.0"],
    ids=["true", "false", "float_one", "float_zero"],
)
def test_parse_move_dir_that_is_not_an_integer_raises_bad_message(dir_json: str):
    print("test_parse.py: This test checks that a move dir that is not an integer raises BadMessage")
    # An f-string, not json.dumps: json.dumps would take a Python value, and
    # the whole point is to send these exact characters.
    text = f'{{"type": "move", "dir": {dir_json}}}'
    print(f"test_parse.py: Parsing bad text: {text}")

    # Why this matters: true, false and 1.0 look like 1, 0 and 1 to Python, but
    # a real client only ever sends integers, so anything else is a buggy or
    # hostile client.
    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_move_dir_that_is_not_an_integer_raises_bad_message")


# %%
def test_parse_hello_without_color_gives_none():
    print("test_parse.py: This test checks that a hello without a color gives None")
    # The color is optional: a client may leave it out, and the palette
    # function picks the default later.
    text = '{"type": "hello", "name": "Mike"}'

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is Hello")
    assert isinstance(message, Hello)

    print(f"test_parse.py: Asserting if `message.color`: {message.color!r} is None")
    assert message.color is None


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_hello_without_color_gives_none")


# %%
def test_parse_hello_with_unknown_color_keeps_the_value():
    print("test_parse.py: This test checks that the parser keeps an unknown color")
    # The parser only accepts the text. Replacing an unknown color with the
    # default is the job of the palette function, not the parser.
    text = '{"type": "hello", "name": "Mike", "color": "chartreuse"}'

    print(f"test_parse.py: Parsing text: {text}")
    message = parse_client_message(text)
    print(f"test_parse.py: Parsed message: {message}")

    print(f"test_parse.py: Asserting if the type of `message`: {type(message).__name__} is Hello")
    assert isinstance(message, Hello)

    print(f'test_parse.py: Asserting if `message.color`: {message.color!r} equals "chartreuse"')
    assert message.color == "chartreuse"


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_hello_with_unknown_color_keeps_the_value")


# %%
def test_parse_hello_with_non_string_color_raises_bad_message():
    print("test_parse.py: This test checks that a color that is not a string raises BadMessage")
    # A number is not text at all, so it is still refused. Pydantic does not
    # turn an int into a string, and this guards the loosened type.
    text = '{"type": "hello", "name": "Mike", "color": 5}'

    print(f"test_parse.py: Parsing bad text: {text}")
    print(f"test_parse.py: Asserting if parsing `text`: {text} raises BadMessage")
    with pytest.raises(BadMessage):
        parse_client_message(text)

    print("test_parse.py: BadMessage was raised as expected")


# Runs this test when the cell is run in the interactive window.
if __name__ == "__main__":
    run_test("tests/protocol/test_parse.py", "test_parse_hello_with_non_string_color_raises_bad_message")

from pydantic import ValidationError

from app.protocol.messages import ClientMessage, client_message_adapter


class BadMessage(Exception):
    """Text from a client that is not a valid protocol message.

    Callers catch this one type, so they never need to know about Pydantic.
    """


def parse_client_message(text: str) -> ClientMessage:
    # validate_json does both steps at once: it reads the JSON text, then
    # checks it against the union and picks the class from the "type" field.
    print(f"parse.py: Parsing client message: {text}")
    try:
        return client_message_adapter.validate_json(text)
    except ValidationError as error:
        # Both kinds of bad input end up here: text that is not JSON, and JSON
        # with an unknown type or wrong fields. `from error` keeps the original
        # Pydantic error attached, so it still shows up when debugging.
        print(f"parse.py: Bad message: {text}")
        raise BadMessage("not a valid message") from error

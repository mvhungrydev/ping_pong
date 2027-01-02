from typing import Protocol


class Sender(Protocol):
    """What the server needs from a connection: send text and close.

    A Protocol lists methods only. Anything that has them counts, without
    inheriting from this class: FastAPI's WebSocket, or a fake in a test. It is
    here for the editor, so hovering shows what a sender can do. Nothing checks
    it while the program runs.
    """

    # The `/` makes the argument positional, so a fake may name it differently.
    async def send_text(self, data: str, /) -> None: ...

    async def close(self) -> None: ...

"""One error type shared by validation, the chat manager and the TCP server."""


class ChatError(ValueError):
    """A problem caused by the client's input. Safe to show to the client.

    `code` is a short machine-readable name, `message` is for people.
    Subclassing ValueError lets pydantic turn it into a 422 response as well.
    """

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def as_frame(self) -> dict:
        return {"type": "error", "code": self.code, "message": self.message}

"""Exit codes and the one exception every command raises to stop with a plain message."""

DONE = 0
REFUSED = 1
CONNECTION = 2
UNEXPECTED_STATE = 3
USAGE = 64


class DashError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message

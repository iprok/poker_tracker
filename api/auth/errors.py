class LoginError(Exception):
    """A login attempt failed; `code` is shown to the user on the login page."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code

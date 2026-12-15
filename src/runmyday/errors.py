class RunMyDayError(Exception):
    """An error whose message is safe to show in the briefing."""

    def __init__(self, safe_message: str) -> None:
        super().__init__(safe_message)
        self.safe_message = safe_message


class SoqlRejected(RunMyDayError):
    """The statement was not a single read-only SELECT."""


class SourceError(RunMyDayError):
    """A source failed in a way the rest of the briefing can survive."""


class ConfigError(RunMyDayError):
    """A connector is switched on but its credentials are missing or rejected."""


def public_detail(exc: BaseException) -> str:
    """Return text that can be shown in the UI.

    Messages from unexpected exceptions are dropped. They can contain tokens,
    queries, or mailbox contents.
    """

    if isinstance(exc, RunMyDayError):
        return exc.safe_message
    return exc.__class__.__name__

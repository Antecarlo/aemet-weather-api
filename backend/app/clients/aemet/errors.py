"""Failures of the AEMET source, split by what the caller can do about them."""


class AemetError(Exception):
    """Base class for every AEMET failure."""


class AemetUnavailableError(AemetError):
    """AEMET is down, slow or rate limiting: worth trying again later.

    `retry_after_seconds` is a hint for the caller's `Retry-After` header.
    """

    def __init__(self, message: str, retry_after_seconds: float) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class AemetRejectedError(AemetError):
    """AEMET refused the request, or sent something unusable: retrying will not help.

    It points to a problem on this side (wrong API key, a bug in the request).
    """

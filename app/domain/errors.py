"""Domain exceptions. create_app maps both to HTTP 503 with an ErrorOut body."""


class AIUnavailableError(Exception):
    """Every provider failed, the daily cap was hit, or output was invalid after one retry."""


class AIRequiredError(Exception):
    """Replay mode has no stored answer for this input."""


class NotFoundError(Exception):
    """An id in the URL does not exist in this session. create_app maps it to HTTP 404."""

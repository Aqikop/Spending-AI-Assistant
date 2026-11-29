"""Domain exceptions. create_app maps the two AI errors to HTTP 503 with an ErrorOut body,
and NotFoundError to 404."""


class AIUnavailableError(Exception):
    """Every provider failed, the daily cap was hit, or output was invalid after one retry."""


class AIRequiredError(Exception):
    """Replay mode has no stored answer for this input."""


class NotFoundError(Exception):
    """An id in the URL does not exist in this session."""

"""Service-level errors. The routes turn them into HTTP responses."""


class NotFoundError(Exception):
    """An id in the URL does not exist in this session."""

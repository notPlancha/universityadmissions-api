"""Custom exceptions for the UniversityAdmissions.se API wrapper."""

from __future__ import annotations


class UniversityAdmissionsError(Exception):
    """Base exception for all UniversityAdmissions.se client errors."""


class APIError(UniversityAdmissionsError):
    """Raised when an API endpoint returns a non-success HTTP status."""

    def __init__(self, status_code: int, url: str, detail: str = "") -> None:
        self.status_code = status_code
        self.url = url
        self.detail = detail
        message = f"HTTP {status_code} for {url}"
        if detail:
            message = f"{message}: {detail}"
        super().__init__(message)


class QueueItError(UniversityAdmissionsError):
    """Raised when the request is intercepted by the Queue-it virtual waiting room."""

    def __init__(self, url: str) -> None:
        self.url = url
        super().__init__(f"Request redirected to Queue-it waiting room: {url}")


class DecodeError(UniversityAdmissionsError):
    """Raised when an API response cannot be parsed as valid JSON."""

    def __init__(self, url: str, detail: str = "") -> None:
        self.url = url
        self.detail = detail
        message = f"Failed to decode JSON response from {url}"
        if detail:
            message = f"{message}: {detail}"
        super().__init__(message)


class ResolutionError(UniversityAdmissionsError, ValueError):
    """Raised when a human-readable lookup fails to uniquely match an item."""

    def __init__(self, kind: str, query: str, candidates: list[str] | None = None) -> None:
        self.kind = kind
        self.query = query
        self.candidates = candidates or []
        if not self.candidates:
            message = f"No {kind} matched {query!r}"
        else:
            preview = ", ".join(self.candidates[:8])
            suffix = "..." if len(self.candidates) > 8 else ""
            message = f"Ambiguous {kind} {query!r}; matches: {preview}{suffix}"
        super().__init__(message)

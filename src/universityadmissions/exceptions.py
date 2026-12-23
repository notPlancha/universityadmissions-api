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

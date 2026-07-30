"""Exceptions for pseudohub."""
from __future__ import annotations


class PseudoHubError(Exception):
    """Base exception for the package."""


class InvalidParameterError(PseudoHubError):
    """Raised when a requested parameter combination doesn't exist for a
    provider. Carries `.suggestions` -- a list of close valid parameter
    strings -- so callers (and the CLI) can print "did you mean...".
    """

    def __init__(self, message: str, suggestions: list[str] | None = None):
        super().__init__(message)
        self.suggestions = suggestions or []

    def __str__(self) -> str:
        base = super().__str__()
        if self.suggestions:
            base += "\ndid you mean one of:\n" + "\n".join(
                f"  - {s}" for s in self.suggestions
            )
        return base


class PseudoNotFoundError(PseudoHubError):
    """Raised when a specific file (e.g. an element within an otherwise
    valid table) can't be found -- typically an HTTP 404."""


class DownloadError(PseudoHubError):
    """Wraps a network/IO failure during download."""

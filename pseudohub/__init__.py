"""pseudohub -- fetch pseudopotential files from Pseudo-Dojo (and,
eventually, other providers), usable as a library or CLI."""

from .core import get_hints, get_pseudo, get_pseudo_table
from .exceptions import (
    DownloadError,
    InvalidParameterError,
    PseudoHubError,
    PseudoNotFoundError,
)

__version__ = "0.1.0"

__all__ = [
    "get_pseudo",
    "get_pseudo_table",
    "get_hints",
    "PseudoHubError",
    "InvalidParameterError",
    "PseudoNotFoundError",
    "DownloadError",
]

"""Abstract base class for pseudopotential providers.

Each provider only understands its own parameters -- Pseudo-Dojo's
nc/paw, sr/fr, version, generator, accuracy are not forced onto other
providers. `pseudohub.get_pseudo()` is a thin dispatcher; passing a
provider-specific kwarg to a provider that doesn't support it simply
raises a normal TypeError.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class Provider(ABC):
    name: str

    @abstractmethod
    def get_pseudo(
        self,
        element,
        *,
        cache: bool = True,
        cache_dir=None,
        **kwargs,
    ) -> Path:
        """Download (or return the cached path to) a single
        pseudopotential file."""

    def get_table(self, *, cache: bool = True, cache_dir=None, **kwargs) -> Path:
        """Download a full table archive. Optional -- not every provider
        publishes bulk tables."""
        raise NotImplementedError(f"{self.name} does not support get_table()")

    def get_hints(self, element, **kwargs) -> dict:
        """Recommended energy cutoffs / hints for an element. Optional."""
        raise NotImplementedError(f"{self.name} does not support get_hints()")

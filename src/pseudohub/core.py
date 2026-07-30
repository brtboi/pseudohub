"""Provider-agnostic entry points."""
from __future__ import annotations

from pathlib import Path

from .exceptions import PseudoHubError
from .providers import PROVIDER_REGISTRY


def _get_provider(name: str):
    try:
        return PROVIDER_REGISTRY[name]()
    except KeyError:
        raise PseudoHubError(
            f"Unknown provider {name!r}; available providers: "
            f"{sorted(PROVIDER_REGISTRY)}"
        ) from None


def get_pseudo(element, provider: str = "pseudo-dojo", **kwargs) -> Path:
    """Fetch one pseudopotential file and return its local path.

    Common kwargs: cache=True, cache_dir=None, force=False.

    Pseudo-Dojo-specific kwargs: kind="nc"/"paw", relativity="sr"/"fr",
    generator="pbe"/"pbesol"/"lda"/"pw", accuracy="standard"/"stringent",
    version=None (auto-picks newest), format="upf"/"psp8"/"xml"/"psml"/
    "djrepo", extract=True, output=None (a directory or file path to also
    copy the result to, e.g. output="." or output="Si.upf").

    Passing a kwarg a provider doesn't support raises a normal TypeError
    (parameters are never silently ignored across providers).
    """
    return _get_provider(provider).get_pseudo(element, **kwargs)


def get_pseudo_table(provider: str = "pseudo-dojo", **kwargs) -> Path:
    """Fetch a full table archive covering every element. See
    Provider.get_table / PseudoDojoProvider.get_table for kwargs."""
    return _get_provider(provider).get_table(**kwargs)


def get_hints(element, provider: str = "pseudo-dojo", **kwargs) -> dict:
    """Fetch recommended energy cutoffs / hints for an element. See
    Provider.get_hints / PseudoDojoProvider.get_hints for kwargs."""
    return _get_provider(provider).get_hints(element, **kwargs)

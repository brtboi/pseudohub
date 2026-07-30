from .base import Provider
from .pseudodojo import PseudoDojoProvider

# Add new providers here as they're implemented, e.g.:
#   from .sssp import SSSPProvider
#   PROVIDER_REGISTRY["sssp"] = SSSPProvider
PROVIDER_REGISTRY: dict[str, type[Provider]] = {
    "pseudo-dojo": PseudoDojoProvider,
}

__all__ = ["Provider", "PseudoDojoProvider", "PROVIDER_REGISTRY"]

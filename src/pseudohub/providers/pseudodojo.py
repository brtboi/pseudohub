"""Pseudo-Dojo (pseudo-dojo.org) provider."""
from __future__ import annotations

import difflib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from ..cache import cached_download, gunzip, untar
from ..elements import is_lanthanide, normalize_element
from ..exceptions import InvalidParameterError, PseudoNotFoundError
from .base import Provider

BASE_URL = "https://www.pseudo-dojo.org"

VALID_FORMATS = {"upf", "psp8", "xml", "psml", "djrepo"}
VALID_KINDS = {"nc", "paw"}
VALID_RELATIVITIES = {"sr", "fr"}
VALID_GENERATORS = {"pbe", "pbesol", "lda", "pw"}
VALID_ACCURACIES = {"standard", "stringent"}


@dataclass(frozen=True)
class TableSpec:
    """One published Pseudo-Dojo table, e.g. what
    'nc-sr-04_pbe_standard.json' decomposes into."""

    kind: str  # "nc" | "paw"
    relativity: str  # "sr" | "fr"
    version: Optional[str]  # "04", "05", "11", "04-3plus", or None (unversioned)
    generator: str  # "pbe" | "pbesol" | "lda" | "pw"
    accuracy: str  # "standard" | "stringent"

    @property
    def param_string(self) -> str:
        core = self.kind
        # 'fr' is always shown explicitly; 'sr' is only shown when paired
        # with an explicit version number (matches Dojo's own naming,
        # e.g. "nc-sr-04_..." vs the older bare "nc-sr_...").
        if self.relativity != "sr" or self.version is not None:
            core += f"-{self.relativity}"
        if self.version is not None:
            core += f"-{self.version}"
        return f"{core}_{self.generator}_{self.accuracy}"


# ---------------------------------------------------------------------
# Every (kind, relativity, version, generator, accuracy) combination
# Pseudo-Dojo currently publishes, parsed 1:1 from their *.json table
# names. This is the single source of truth for both URL-building and
# validation/suggestions -- an unknown combo is caught here, before any
# network call is made.
# ---------------------------------------------------------------------
KNOWN_TABLES: list[TableSpec] = [
    TableSpec("paw", "sr", None, "pw", "stringent"),
    TableSpec("nc", "sr", "04", "pbesol", "stringent"),
    TableSpec("paw", "sr", "11", "pbe", "stringent"),
    TableSpec("nc", "sr", None, "pw", "stringent"),
    TableSpec("nc", "fr", "04", "pbesol", "standard"),
    TableSpec("nc", "sr", "04", "pbe", "standard"),
    TableSpec("paw", "sr", "11", "lda", "stringent"),
    TableSpec("nc", "fr", "04", "pbe", "standard"),
    TableSpec("nc", "sr", "04-3plus", "pbe", "standard"),
    TableSpec("nc", "sr", "05", "pbe", "standard"),
    TableSpec("nc", "sr", "04", "pw", "standard"),
    TableSpec("paw", "sr", "11", "lda", "standard"),
    TableSpec("nc", "fr", "04", "pbesol", "stringent"),
    TableSpec("paw", "sr", "11", "pbesol", "stringent"),
    TableSpec("nc", "sr", "05", "pbe", "stringent"),
    TableSpec("nc", "sr", "04", "pbesol", "standard"),
    TableSpec("paw", "sr", None, "pbe", "standard"),
    TableSpec("paw", "sr", "11", "pbesol", "standard"),
    TableSpec("paw", "sr", None, "pw", "standard"),
    TableSpec("nc", "sr", None, "pbesol", "stringent"),
    TableSpec("nc", "sr", None, "pbesol", "standard"),
    TableSpec("nc", "sr", None, "pbe", "standard"),
    TableSpec("nc", "sr", "04", "pw", "stringent"),
    TableSpec("paw", "sr", None, "pbe", "stringent"),
    TableSpec("paw", "sr", "11", "pbe", "standard"),
    TableSpec("nc", "sr", "04", "pbe", "stringent"),
    TableSpec("nc", "sr", None, "pw", "standard"),
    TableSpec("nc", "fr", "04", "pbe", "stringent"),
    TableSpec("nc", "sr", None, "pbe", "stringent"),
]

# Table-archive formats available per table (from the sample .tgz listing);
# used only to sanity-check get_table() format choices with a suggestion.
KNOWN_TABLE_FORMATS = {"upf", "psp8", "psml", "xml", "djrepo"}


def _select_table(
    kind: str,
    relativity: str,
    generator: str,
    accuracy: str,
    version: Optional[str],
) -> Optional[TableSpec]:
    """Pick the TableSpec matching the request. If version is None, picks
    the highest real version among matches, preferring a versioned table
    over the older bare (unversioned) one. '04-3plus' is a supplementary
    lanthanide-only table and is *never* chosen automatically -- only
    when version='04-3plus' is passed explicitly."""
    candidates = [
        t
        for t in KNOWN_TABLES
        if t.kind == kind
        and t.relativity == relativity
        and t.generator == generator
        and t.accuracy == accuracy
        and (version is None or t.version == version)
    ]
    if not candidates:
        return None
    if version is not None:
        return candidates[0]

    def sort_key(t: TableSpec):
        # bare/unversioned sorts last; real versions sort descending
        return (1, "") if t.version is None else (0, t.version)

    ranked = sorted((t for t in candidates if t.version != "04-3plus"), key=sort_key)
    return ranked[0] if ranked else None


def _suggest(attempted: TableSpec, n: int = 3) -> list[str]:
    all_strings = [t.param_string for t in KNOWN_TABLES]
    return difflib.get_close_matches(
        attempted.param_string, all_strings, n=n, cutoff=0.3
    )


def _check_choice(value: str, valid: set[str], label: str) -> None:
    if value not in valid:
        raise InvalidParameterError(
            f"{label}={value!r} not recognized; expected one of {sorted(valid)}"
        )


class PseudoDojoProvider(Provider):
    name = "pseudo-dojo"

    def _resolve_spec(self, kind, relativity, generator, accuracy, version, element_symbol=None):
        _check_choice(kind, VALID_KINDS, "kind")
        _check_choice(relativity, VALID_RELATIVITIES, "relativity")
        _check_choice(generator, VALID_GENERATORS, "generator")
        _check_choice(accuracy, VALID_ACCURACIES, "accuracy")

        if version == "04-3plus" and element_symbol is not None and not is_lanthanide(
            element_symbol
        ):
            raise InvalidParameterError(
                f"version='04-3plus' is a lanthanide-only supplementary table "
                f"(got element={element_symbol})."
            )

        spec = _select_table(kind, relativity, generator, accuracy, version)
        if spec is None:
            attempted = TableSpec(kind, relativity, version, generator, accuracy)
            raise InvalidParameterError(
                f"No Pseudo-Dojo table for kind={kind!r}, relativity={relativity!r}, "
                f"version={version!r}, generator={generator!r}, accuracy={accuracy!r}.",
                suggestions=_suggest(attempted),
            )
        return spec

    def get_pseudo(
        self,
        element,
        *,
        kind: str = "nc",
        relativity: str = "sr",
        generator: str = "pbe",
        accuracy: str = "standard",
        version: Optional[str] = None,
        format: str = "upf",
        cache: bool = True,
        cache_dir=None,
        extract: bool = True,
        force: bool = False,
        output: Optional[Union[str, Path]] = None,
    ) -> Path:
        """Fetch a single pseudopotential file for one element.

        The file is always downloaded into the cache first (so repeat
        calls stay cheap even if you also pass `output=`). If `output`
        is given, the file is additionally copied there and that path is
        returned; otherwise the cached path is returned.

        `output` may be an existing directory (the original filename is
        kept) or a full file path (e.g. "Si.upf" to rename on the way
        out). A directory that doesn't exist yet must end with "/" (or
        os.sep) to be recognized as a directory rather than a filename.
        """
        symbol = normalize_element(element)
        _check_choice(format, VALID_FORMATS, "format")
        spec = self._resolve_spec(kind, relativity, generator, accuracy, version, symbol)

        url = f"{BASE_URL}/pseudos/{spec.param_string}/{symbol}.{format}.gz"
        gz_path = cached_download(url, cache=cache, cache_dir=cache_dir, force=force)
        result_path = gunzip(gz_path, force=force) if extract else gz_path

        if output is not None:
            output = Path(output)
            if output.is_dir() or str(output).endswith(("/", "\\")):
                output.mkdir(parents=True, exist_ok=True)
                dest = output / result_path.name
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                dest = output
            shutil.copy2(result_path, dest)
            return dest

        return result_path

    def get_table(
        self,
        *,
        kind: str = "nc",
        relativity: str = "sr",
        generator: str = "pbe",
        accuracy: str = "standard",
        version: Optional[str] = None,
        table_format: str = "upf",
        cache: bool = True,
        cache_dir=None,
        extract: bool = True,
        force: bool = False,
    ) -> Path:
        """Fetch a full table archive (.tgz) covering every element.

        Returns the extracted directory path (extract=True, default) or
        the raw .tgz path (extract=False).
        """
        _check_choice(table_format, KNOWN_TABLE_FORMATS, "table_format")
        spec = self._resolve_spec(kind, relativity, generator, accuracy, version)

        url = f"{BASE_URL}/pseudos/{spec.param_string}_{table_format}.tgz"
        tgz_path = cached_download(url, cache=cache, cache_dir=cache_dir, force=force)
        return untar(tgz_path, force=force) if extract else tgz_path

    def get_hints(
        self,
        element,
        *,
        kind: str = "nc",
        relativity: str = "sr",
        generator: str = "pbe",
        accuracy: str = "standard",
        version: Optional[str] = None,
        level: str = "normal",
        cache: bool = True,
        cache_dir=None,
        force: bool = False,
    ) -> dict:
        """Fetch recommended energy cutoffs for `element` from
        pseudo-dojo.org/{parameters}.json.

        `level` selects which cutoff field becomes the convenience
        "ecut" key:
            "low"    -> hl (hint low)
            "normal" -> hn (hint normal)   [default]
            "high"   -> hh (hint high)
        The full raw record (nv, hh, hl, hn, d, dp, gb) is always
        included under "raw".
        """
        if level not in {"low", "normal", "high"}:
            raise InvalidParameterError(
                f"level={level!r} not recognized; expected one of "
                f"['low', 'normal', 'high']"
            )
        symbol = normalize_element(element)
        spec = self._resolve_spec(kind, relativity, generator, accuracy, version, symbol)

        url = f"{BASE_URL}/{spec.param_string}.json"
        json_path = cached_download(url, cache=cache, cache_dir=cache_dir, force=force)
        table = json.loads(json_path.read_text())

        if symbol not in table:
            raise PseudoNotFoundError(
                f"{symbol!r} not present in {spec.param_string}.json"
            )
        record = table[symbol]
        field = {"low": "hl", "normal": "hn", "high": "hh"}[level]
        ecut = record.get(field)

        return {
            "element": symbol,
            "n_valence": record.get("nv"),
            "ecut": ecut,
            "ecut_unit": "Ha",
            "level": level,
            "raw": record,
        }

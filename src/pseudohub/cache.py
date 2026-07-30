"""Download-with-cache helpers.

Caching defaults to ON, using a per-user cache directory (same approach
pip/black/etc. use via `platformdirs`), so repeated calls -- even across
different projects/scripts -- reuse downloads instead of re-fetching.
"""
from __future__ import annotations

import gzip
import hashlib
import shutil
import tarfile
import tempfile
from pathlib import Path

import platformdirs
import requests

from .exceptions import DownloadError, PseudoNotFoundError

DEFAULT_CACHE_DIR = Path(platformdirs.user_cache_dir("pseudohub"))


def resolve_cache_dir(cache_dir: str | Path | None) -> Path:
    d = Path(cache_dir).expanduser() if cache_dir else DEFAULT_CACHE_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def _key_for_url(url: str) -> str:
    # human-readable filename + short hash of the full url, to avoid
    # collisions between providers/tables that happen to share a filename.
    tail = url.rstrip("/").rsplit("/", 1)[-1]
    h = hashlib.sha1(url.encode()).hexdigest()[:8]
    return f"{h}_{tail}"


def cached_download(
    url: str,
    *,
    cache: bool = True,
    cache_dir: str | Path | None = None,
    force: bool = False,
    timeout: float = 30.0,
) -> Path:
    """Download `url` to a local file and return its path.

    cache=True  -> file lives under resolve_cache_dir(cache_dir) and is
                   reused on subsequent calls unless force=True.
    cache=False -> downloaded into a fresh temp directory. The returned
                   path is only guaranteed to exist for the lifetime of
                   the current process -- fine for one-off use, but if
                   you need it to persist, use cache=True with an
                   explicit cache_dir instead.
    """
    if cache:
        dest = resolve_cache_dir(cache_dir) / _key_for_url(url)
        if dest.exists() and not force:
            return dest
    else:
        dest = Path(tempfile.mkdtemp(prefix="pseudohub_")) / _key_for_url(url)

    try:
        resp = requests.get(url, stream=True, timeout=timeout)
    except requests.RequestException as exc:
        raise DownloadError(f"Failed to reach {url}: {exc}") from exc

    if resp.status_code == 404:
        raise PseudoNotFoundError(f"Nothing found at {url} (404)")
    try:
        resp.raise_for_status()
    except requests.HTTPError as exc:
        raise DownloadError(f"Error downloading {url}: {exc}") from exc

    tmp_dest = dest.with_suffix(dest.suffix + ".part")
    with open(tmp_dest, "wb") as f:
        for chunk in resp.iter_content(1 << 16):
            f.write(chunk)
    tmp_dest.replace(dest)
    return dest


def gunzip(path: Path, *, force: bool = False) -> Path:
    """Gunzip a .gz file next to itself (same cache dir), returning the
    path to the decompressed file. Reuses an existing extraction unless
    force=True."""
    if path.suffix != ".gz":
        return path
    out_path = path.with_suffix("")
    if out_path.exists() and not force:
        return out_path
    with gzip.open(path, "rb") as fin, open(out_path, "wb") as fout:
        shutil.copyfileobj(fin, fout)
    return out_path


def untar(path: Path, *, force: bool = False) -> Path:
    """Extract a .tgz/.tar.gz archive into a sibling directory named after
    the archive (minus extension). Reuses the extracted directory unless
    force=True."""
    name = path.name
    for ext in (".tgz", ".tar.gz", ".tar"):
        if name.endswith(ext):
            name = name[: -len(ext)]
            break
    out_dir = path.parent / name
    if out_dir.exists() and not force:
        return out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "r:*") as tf:
        try:
            tf.extractall(out_dir, filter="data")
        except TypeError:
            # Python < 3.12 doesn't support the `filter` kwarg
            tf.extractall(out_dir)
    return out_dir

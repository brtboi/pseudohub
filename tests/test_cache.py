import gzip
import io
import tarfile

import pytest

from pseudohub.cache import cached_download, gunzip, resolve_cache_dir, untar
from pseudohub.exceptions import DownloadError, PseudoNotFoundError


class _FakeResponse:
    def __init__(self, status_code=200, chunks=(b"hello world",)):
        self.status_code = status_code
        self._chunks = chunks

    def iter_content(self, chunk_size):
        yield from self._chunks

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(f"{self.status_code} error")


def test_resolve_cache_dir_creates_directory(tmp_path):
    d = resolve_cache_dir(tmp_path / "mycache")
    assert d.exists()
    assert d.is_dir()


def test_cached_download_writes_and_reuses(tmp_path, monkeypatch):
    calls = []

    def fake_get(url, stream, timeout):
        calls.append(url)
        return _FakeResponse()

    monkeypatch.setattr("pseudohub.cache.requests.get", fake_get)

    path1 = cached_download(
        "https://example.com/foo.gz", cache=True, cache_dir=tmp_path
    )
    assert path1.exists()
    assert path1.read_bytes() == b"hello world"
    assert len(calls) == 1

    # second call should hit the cache, not the network
    path2 = cached_download(
        "https://example.com/foo.gz", cache=True, cache_dir=tmp_path
    )
    assert path2 == path1
    assert len(calls) == 1


def test_cached_download_force_redownloads(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "pseudohub.cache.requests.get",
        lambda url, stream, timeout: (calls.append(url), _FakeResponse())[1],
    )
    cached_download("https://example.com/foo.gz", cache=True, cache_dir=tmp_path)
    cached_download(
        "https://example.com/foo.gz", cache=True, cache_dir=tmp_path, force=True
    )
    assert len(calls) == 2


def test_cached_download_no_cache_still_downloads(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "pseudohub.cache.requests.get",
        lambda url, stream, timeout: _FakeResponse(),
    )
    path = cached_download("https://example.com/foo.gz", cache=False)
    assert path.exists()


def test_cached_download_404_raises_not_found(monkeypatch):
    monkeypatch.setattr(
        "pseudohub.cache.requests.get",
        lambda url, stream, timeout: _FakeResponse(status_code=404),
    )
    with pytest.raises(PseudoNotFoundError):
        cached_download("https://example.com/missing.gz", cache=False)


def test_cached_download_500_raises_download_error(monkeypatch):
    monkeypatch.setattr(
        "pseudohub.cache.requests.get",
        lambda url, stream, timeout: _FakeResponse(status_code=500),
    )
    with pytest.raises(DownloadError):
        cached_download("https://example.com/broken.gz", cache=False)


def test_gunzip_roundtrip(tmp_path):
    gz_path = tmp_path / "data.txt.gz"
    with gzip.open(gz_path, "wb") as f:
        f.write(b"pseudopotential contents")
    out = gunzip(gz_path)
    assert out.name == "data.txt"
    assert out.read_bytes() == b"pseudopotential contents"


def test_untar_extracts_directory(tmp_path):
    tgz_path = tmp_path / "table.tgz"
    inner = tmp_path / "inner.txt"
    inner.write_text("member file")
    with tarfile.open(tgz_path, "w:gz") as tf:
        tf.add(inner, arcname="inner.txt")
    out_dir = untar(tgz_path)
    assert out_dir.is_dir()
    assert (out_dir / "inner.txt").read_text() == "member file"

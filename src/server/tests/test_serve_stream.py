"""Streaming an original never keeps the file open between chunks (a paused player must not block deleting it)."""

from __future__ import annotations

from pathlib import Path

from mosaicwave.library import serve
from mosaicwave.storage.filestore import LocalFileStore


class _Counting:
    """A FileStore wrapper that counts the handles that are open right now."""

    def __init__(self, inner: LocalFileStore) -> None:
        self.inner = inner
        self.open_now = 0

    def open_read(self, rel: str):  # type: ignore[no-untyped-def]
        from contextlib import contextmanager

        @contextmanager
        def _cm():  # type: ignore[no-untyped-def]
            with self.inner.open_read(rel) as handle:
                self.open_now += 1
                try:
                    yield handle
                finally:
                    self.open_now -= 1

        return _cm()


def test_no_handle_stays_open_while_the_client_is_slow(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(serve, "CHUNK", 4)
    data = bytes(range(30))
    (tmp_path / "v.mov").write_bytes(data)
    store = _Counting(LocalFileStore(tmp_path))

    stream = serve._iter_file(store, "v.mov", 0, None)  # type: ignore[arg-type]
    first = next(stream)
    assert first == data[:4]
    assert store.open_now == 0  # paused here: nothing is held
    (tmp_path / "v.mov").unlink()  # fails on Windows if a handle were still open
    stream.close()


def test_ranges_and_the_whole_file_are_read_correctly(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(serve, "CHUNK", 4)
    data = bytes(range(30))
    (tmp_path / "v.mov").write_bytes(data)
    store = LocalFileStore(tmp_path)

    assert b"".join(serve._iter_file(store, "v.mov", 0, None)) == data
    assert b"".join(serve._iter_file(store, "v.mov", 5, 11)) == data[5:16]
    assert b"".join(serve._iter_file(store, "v.mov", 26, 4)) == data[26:]
    assert b"".join(serve._iter_file(store, "v.mov", 12, None)) == data[12:]

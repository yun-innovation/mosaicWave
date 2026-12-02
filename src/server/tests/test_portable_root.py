"""A user's own library is stored as `mw-data:libraries/{user_id}`, so moving the data folder never leaves
it pointing at a folder that is gone (doc/storage.md, doc/per-library-db.md)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from authutil import library_dir, me_id
from test_backup import _seed, _settings
from test_library_backup import _add_photo, _backup, _restore

from mosaicwave import archive
from mosaicwave.library import ownership
from mosaicwave.library.ownership import portable_form, portable_library_root, source_root
from mosaicwave.models import Source


def _source(uri: str) -> Source:
    return Source(owner_user_id="u1", root_uri=uri, kind="folder")


def _root_uri(settings, client) -> str:
    con = sqlite3.connect(settings.accounts_dir / me_id(client) / "library.db")
    try:
        return con.execute("SELECT root_uri FROM source").fetchone()[0]
    finally:
        con.close()


def test_the_prefix_matches_the_one_in_backup_archives() -> None:
    assert ownership.DATA_PREFIX == archive.DATA_PREFIX


def test_a_portable_root_follows_whichever_data_folder_is_in_use(tmp_path: Path) -> None:
    source = _source(portable_library_root("u1"))
    first, second = tmp_path / "one", tmp_path / "two" / "deeper"
    assert source_root(source, first) == (first / "libraries" / "u1").resolve()
    assert source_root(source, second) == (second / "libraries" / "u1").resolve()


def test_a_host_path_is_used_as_it_is(tmp_path: Path) -> None:
    other = tmp_path / "pictures"
    assert source_root(_source(str(other)), tmp_path / "data") == other


def test_portable_form_only_for_folders_under_libraries(tmp_path: Path) -> None:
    data = tmp_path / "data"
    assert portable_form(data / "libraries" / "u1", data) == "mw-data:libraries/u1"
    assert portable_form(data / "libraries" / "u1" / "sub", data) == "mw-data:libraries/u1/sub"
    assert portable_form(data / "libraries", data) is None
    assert portable_form(tmp_path / "pictures", data) is None


def test_a_new_library_is_stored_portable_and_works(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = _seed(settings)
    assert _root_uri(settings, client) == portable_library_root(me_id(client))
    _add_photo(settings, client)
    first = client.get("/api/v1/assets").json()["items"][0]
    assert client.get(f"/api/v1/assets/{first['id']}/thumb").status_code == 200
    assert (library_dir(settings, client) / "late.jpg").is_file()


def test_a_backup_and_restore_keep_the_library_portable(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = _seed(settings)
    name = _backup(client)
    assert _restore(client, name)["status"] == "done"
    assert _root_uri(settings, client) == portable_library_root(me_id(client))
    _add_photo(settings, client)
    assert len(client.get("/api/v1/assets").json()["items"]) == 3


def test_resolving_without_a_data_folder_is_an_error_not_a_wrong_path() -> None:
    saved = ownership._data_dir
    ownership._data_dir = None
    try:
        with pytest.raises(RuntimeError):
            source_root(_source(portable_library_root("u1")))
        assert portable_form(Path("anything")) is None
    finally:
        ownership._data_dir = saved

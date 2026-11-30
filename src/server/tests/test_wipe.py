from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from mosaicwave.config import Settings
from mosaicwave.wipe import (
    EXPECTED_TABLES,
    init_library_db,
    main,
    table_names,
    wipe_storage,
)


def test_init_library_db_creates_tables(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", takeout_dir=None, source_dir=None)
    path = init_library_db(settings)
    assert path == tmp_path / "data" / "library.db"
    assert path.is_file()
    assert EXPECTED_TABLES <= table_names(path)


def test_init_reset_drops_rows_keeps_schema(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", takeout_dir=None, source_dir=None)
    path = init_library_db(settings)
    con = sqlite3.connect(path)
    con.execute(
        "INSERT INTO user (id, provider, provider_subject, display_name, role, rev, updated_at) "
        "VALUES ('u1', 'local', 'pat', 'Pat', 'member', 1, '2026-01-01T00:00:00Z')"
    )
    con.commit()
    con.close()
    init_library_db(settings, reset=True)
    con = sqlite3.connect(path)
    count = con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
    con.close()
    assert count == 0
    assert EXPECTED_TABLES <= table_names(path)


def test_wipe_storage_removes_libraries_and_blobs(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    (data_dir / "libraries" / "u1").mkdir(parents=True)
    (data_dir / "libraries" / "u1" / "photo.jpg").write_bytes(b"x")
    (data_dir / "blobs" / "ab").mkdir(parents=True)
    (data_dir / "blobs" / "ab" / "thumb.jpg").write_bytes(b"y")
    wipe_storage(data_dir)
    assert not (data_dir / "libraries").exists()
    assert not (data_dir / "blobs").exists()


def test_wipe_storage_missing_dirs_is_noop(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    wipe_storage(data_dir)  # does not raise


def test_init_library_db_wipe_leaves_db_rows_unless_reset(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", takeout_dir=None, source_dir=None)
    path = init_library_db(settings)
    (settings.data_dir / "libraries" / "u1").mkdir(parents=True)
    con = sqlite3.connect(path)
    con.execute(
        "INSERT INTO user (id, provider, provider_subject, display_name, role, rev, updated_at) "
        "VALUES ('u1', 'local', 'pat', 'Pat', 'member', 1, '2026-01-01T00:00:00Z')"
    )
    con.commit()
    con.close()
    init_library_db(settings, wipe=True)
    assert not (settings.data_dir / "libraries").exists()
    con = sqlite3.connect(path)
    count = con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
    con.close()
    assert count == 1


def test_wipe_cli_no_flags_wipes_both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = tmp_path / "lib"
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(dest))
    # Seed: db row + storage files, as if the app had already run.
    assert main([]) == 0
    con = sqlite3.connect(dest / "library.db")
    con.execute(
        "INSERT INTO user (id, provider, provider_subject, display_name, role, rev, updated_at) "
        "VALUES ('u1', 'local', 'pat', 'Pat', 'member', 1, '2026-01-01T00:00:00Z')"
    )
    con.commit()
    con.close()
    (dest / "blobs").mkdir(parents=True)
    (dest / "blobs" / "x.jpg").write_bytes(b"z")

    assert main([]) == 0  # no flags: wipe both

    assert not (dest / "blobs").exists()
    con = sqlite3.connect(dest / "library.db")
    count = con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
    con.close()
    assert count == 0


def test_wipe_cli_db_only_keeps_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = tmp_path / "lib"
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(dest))
    assert main([]) == 0
    (dest / "blobs").mkdir(parents=True)
    (dest / "blobs" / "x.jpg").write_bytes(b"z")

    assert main(["--db"]) == 0

    assert (dest / "blobs" / "x.jpg").is_file()


def test_wipe_cli_storage_only_keeps_db_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "lib"
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(dest))
    assert main([]) == 0
    con = sqlite3.connect(dest / "library.db")
    con.execute(
        "INSERT INTO user (id, provider, provider_subject, display_name, role, rev, updated_at) "
        "VALUES ('u1', 'local', 'pat', 'Pat', 'member', 1, '2026-01-01T00:00:00Z')"
    )
    con.commit()
    con.close()
    (dest / "blobs").mkdir(parents=True)
    (dest / "blobs" / "x.jpg").write_bytes(b"z")

    assert main(["--storage"]) == 0

    assert not (dest / "blobs").exists()
    con = sqlite3.connect(dest / "library.db")
    count = con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
    con.close()
    assert count == 1


def test_wipe_cli_has_no_data_dir_flag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(tmp_path / "lib"))
    with pytest.raises(SystemExit):
        main(["--data-dir", str(tmp_path / "elsewhere")])


def _seed_leftovers(app: Path, data: Path) -> None:
    for name in (
        "library.db.pre-v1",
        "library.db.pre-v7",
        "library.db-wal",
        "library.db-shm",
        "library.db.split-report.json",
        "data-dir-move.json",
        "library-swap-u1.json",
        "restore-pending.json",
        "restore-result.json",
    ):
        (app / name).write_text("x")
    (app / "accounts" / "u1").mkdir(parents=True)
    for name in ("library.db", "library.db.pre-v1", "library.db-wal"):
        (app / "accounts" / "u1" / name).write_text("x")
    for folder in (app, data):
        (folder / "before-restore" / "s-u1-files").mkdir(parents=True, exist_ok=True)
        (folder / ".restore-staging-data-s").mkdir(parents=True, exist_ok=True)
    for name in ("session.key", "instance.id", "config.json", "web.port"):
        (app / name).write_text("keep")
    (app / "library.db.before-restore-20260101").mkdir()


def test_wipe_resets_to_a_new_install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = tmp_path / "lib"
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(dest))
    assert main([]) == 0
    _seed_leftovers(dest, dest)

    assert main([]) == 0

    left = {p.name for p in dest.iterdir()}
    assert left == {
        "library.db",
        "session.key",
        "instance.id",
        "config.json",
        "web.port",
        "library.db.before-restore-20260101",
    }
    assert (dest / "session.key").read_text() == "keep"
    assert (dest / "instance.id").read_text() == "keep"


def test_wipe_db_only_clears_app_state_not_data_dir_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = tmp_path / "app"
    data = tmp_path / "data"
    settings = Settings(data_dir=data, takeout_dir=None, source_dir=None)
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(tmp_path / "unused"))
    app.mkdir()
    data.mkdir()
    _seed_leftovers(app, data)
    from mosaicwave.wipe import reset_library_db

    (app / "library.db").write_text("x")
    reset_library_db(app / "library.db")

    assert not (app / "before-restore").exists()
    assert not (app / "data-dir-move.json").exists()
    assert (data / "before-restore").is_dir()  # storage side is only for --storage
    assert settings.data_dir == data


def test_wiped_server_gets_a_new_id_and_epoch_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.orm import Session

    from mosaicwave import identity
    from mosaicwave.db import make_engine

    dest = tmp_path / "lib"
    monkeypatch.setenv("MOSAICWAVE_DATA_DIR", str(dest))
    assert main([]) == 0
    settings = Settings.from_env()
    engine = make_engine(settings)
    with Session(engine) as session:
        old_id, _ = identity.reset(session)
    engine.dispose()

    assert main([]) == 0

    engine = make_engine(settings)
    with Session(engine) as session:
        new_id, epoch = identity.ensure(session)
    engine.dispose()
    assert new_id != old_id
    assert epoch == 1

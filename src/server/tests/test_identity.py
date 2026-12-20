"""Server identity: server_id, data_epoch and instance_id (doc/mobile.md § Server identity)."""

from __future__ import annotations

import sqlite3
import time
import uuid
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mosaicwave import identity, schema
from mosaicwave.backup import backup_site
from mosaicwave.config import Settings
from mosaicwave.db import make_engine
from mosaicwave.main import create_app
from mosaicwave.restore import apply_pending, restore_site, stage_site, write_pending
from mosaicwave.schema.steps import STEPS
from tests.authutil import ADMIN_PASS, ADMIN_USER, authed_client, setup_admin


def _settings(root: Path) -> Settings:
    return Settings(data_dir=root / "data", takeout_dir=None, source_dir=None)


def _status(client: TestClient) -> dict:
    res = client.get("/api/v1/auth/status")
    assert res.status_code == 200, res.text
    return res.json()


def _dispose(client: TestClient) -> None:
    client.app.state.library_dbs.dispose_all()
    client.app.state.engine.dispose()


def _maintenance_on(client: TestClient) -> None:
    res = client.put("/api/v1/maintenance", json={"enabled": True, "reason": "new server id"})
    assert res.status_code == 200, res.text


def _stored(settings: Settings) -> tuple[str | None, int]:
    con = sqlite3.connect(settings.database_path)
    try:
        return identity.read_raw(con)
    finally:
        con.close()


def identity_of(settings: Settings) -> str | None:
    return _stored(settings)[0]


def test_new_server_has_ids_and_status_reports_them(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    status = _status(client)
    assert str(uuid.UUID(status["server_id"])) == status["server_id"]
    assert str(uuid.UUID(status["instance_id"])) == status["instance_id"]
    assert status["data_epoch"] == 1
    assert status["server_id"] != status["instance_id"]
    assert _status(client) == status | {"me": status["me"]}
    # Public: the same answer without signing in.
    anonymous = TestClient(client.app)
    seen = _status(anonymous)
    assert (seen["server_id"], seen["instance_id"], seen["data_epoch"]) == (
        status["server_id"],
        status["instance_id"],
        1,
    )


def test_instance_id_lives_in_a_file_and_survives_restart(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    first = authed_client(settings)
    instance = _status(first)["instance_id"]
    boot = Path(settings.bootstrap_dir or settings.data_dir)
    assert (boot / identity.INSTANCE_FILE).read_text(encoding="utf-8").strip() == instance
    _dispose(first)
    second = TestClient(create_app(settings))
    again = _status(second)
    assert again["instance_id"] == instance
    assert again["server_id"] == identity_of(settings)


def test_upgrade_adds_ids_and_keeps_them_afterwards(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db = settings.database_path
    db.parent.mkdir(parents=True)
    con = sqlite3.connect(db)
    try:
        for step in STEPS[:7]:  # a v7 database: site_setting exists, holds a setting, has no identity
            step.apply(con)
        con.execute("PRAGMA user_version = 7")
        con.execute(
            "INSERT INTO site_setting (key, value, updated_at) VALUES ('session_days_app', '30', '2026-01-01')"
        )
        con.commit()
    finally:
        con.close()
    assert _stored(settings) == (None, 0)

    make_engine(settings).dispose()
    server_id, epoch = _stored(settings)
    assert server_id is not None and str(uuid.UUID(server_id)) == server_id
    assert epoch == 1
    con = sqlite3.connect(db)
    try:
        assert con.execute("SELECT value FROM site_setting WHERE key='session_days_app'").fetchone() == ("30",)
        assert con.execute("PRAGMA user_version").fetchone() == (schema.CURRENT_VERSION,)
    finally:
        con.close()

    make_engine(settings).dispose()  # a second start changes nothing
    assert _stored(settings) == (server_id, 1)


def test_site_archive_carries_the_ids_and_never_the_instance(tmp_path: Path) -> None:
    settings = _settings(tmp_path / "a")
    client = authed_client(settings)
    status = _status(client)
    archive = backup_site(settings, tmp_path / "out").path
    with zipfile.ZipFile(archive) as zf:
        assert not [n for n in zf.namelist() if n.endswith(identity.INSTANCE_FILE)]
        zf.extract("library.db", tmp_path / "unzipped")
    con = sqlite3.connect(tmp_path / "unzipped" / "library.db")
    try:
        assert identity.read_raw(con) == (status["server_id"], 1)
    finally:
        con.close()


def test_restore_gives_a_new_id_by_default_and_raises_the_epoch(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    before = _status(client)
    archive = backup_site(settings, tmp_path / "out").path
    _dispose(client)

    restore_site(archive, settings)
    assert _stored(settings)[0] != before["server_id"]
    assert _stored(settings)[1] == before["data_epoch"] + 1
    after = _status(authed_client(settings))
    assert after["server_id"] != before["server_id"]
    assert after["data_epoch"] == before["data_epoch"] + 1


def test_restore_that_replaces_the_original_keeps_the_id(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    before = _status(client)
    archive = backup_site(settings, tmp_path / "out").path
    _dispose(client)

    restore_site(archive, settings, keep_site_id=True)
    after = _status(authed_client(settings))
    assert after["server_id"] == before["server_id"]
    assert after["data_epoch"] == before["data_epoch"] + 1


def test_restore_onto_new_hardware_keeps_the_id_and_the_epoch_rises(tmp_path: Path) -> None:
    source = _settings(tmp_path / "a")
    client = authed_client(source)
    before = _status(client)
    archive = backup_site(source, tmp_path / "out").path

    fresh = _settings(tmp_path / "b")  # nothing there: no live epoch to compare with
    restore_site(archive, fresh, keep_site_id=True)
    assert _stored(fresh) == (before["server_id"], before["data_epoch"] + 1)
    kept = _status(authed_client(fresh))
    assert kept["server_id"] == before["server_id"]
    assert kept["data_epoch"] == before["data_epoch"] + 1


def test_epoch_goes_above_the_live_servers_epoch(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    archive = backup_site(settings, tmp_path / "out").path
    _maintenance_on(client)
    client.post("/api/v1/site/id/reset")  # the live server moves on: epoch 2
    setup_admin(client)  # a reset ends every sign-in, this one too
    client.post("/api/v1/site/id/reset")  # epoch 3
    live = _status(client)["data_epoch"]
    assert live == 3
    _dispose(client)

    restore_site(archive, settings, keep_site_id=True)
    assert _stored(settings)[1] == live + 1


def test_online_restore_remembers_the_choice_until_start(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    before = _status(client)
    archive = backup_site(settings, tmp_path / "out").path
    _dispose(client)

    staged = stage_site(archive, settings)
    staged.keep_site_id = True
    write_pending(settings, staged, archive.name)
    assert apply_pending(settings) == "done"
    assert _stored(settings) == (before["server_id"], before["data_epoch"] + 1)

    staged = stage_site(archive, settings)  # the default again: a new id
    write_pending(settings, staged, archive.name)
    assert apply_pending(settings) == "done"
    assert _stored(settings)[0] != before["server_id"]


def test_restore_choice_is_offered_by_the_api(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    archive = backup_site(settings, tmp_path / "out").path
    on = client.put("/api/v1/maintenance", json={"enabled": True, "reason": "restoring"})
    assert on.status_code == 200, on.text
    posted = client.post("/api/v1/backups/restore", json={"path": str(archive), "keep_site_id": True})
    assert posted.status_code == 200, posted.text
    deadline = time.monotonic() + 20
    state: dict = {}
    while time.monotonic() < deadline:
        state = client.get("/api/v1/backups/restore").json()
        if state["pending"]:
            break
        time.sleep(0.05)
    assert state["pending"]["keep_site_id"] is True


def test_swap_waits_while_a_file_is_still_in_use(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from mosaicwave import restore

    src = tmp_path / "library.db"
    src.write_text("x")
    real = Path.rename
    calls = {"n": 0}

    def busy_twice(self: Path, target: Path):  # type: ignore[no-untyped-def]
        calls["n"] += 1
        if calls["n"] <= 2:
            raise PermissionError(32, "The process cannot access the file")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", busy_twice)
    restore._rename_when_free(src, tmp_path / "library.db.aside", wait=5, pause=0.01)
    assert calls["n"] == 3 and (tmp_path / "library.db.aside").is_file()

    calls["n"] = -10_000  # never frees up: gives up with a message that names the file
    other = tmp_path / "other.db"
    other.write_text("y")
    with pytest.raises(PermissionError, match="another process may still be using other.db"):
        restore._rename_when_free(other, tmp_path / "other.aside", wait=0.05, pause=0.01)


def test_admin_can_make_this_a_new_server(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    before = _status(client)
    _maintenance_on(client)
    res = client.post("/api/v1/site/id/reset")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["server_id"] != before["server_id"]
    assert body["data_epoch"] == before["data_epoch"] + 1
    after = _status(client)
    assert (after["server_id"], after["data_epoch"]) == (body["server_id"], body["data_epoch"])
    assert after["instance_id"] == before["instance_id"]
    setup_admin(client)  # the reset ended this sign-in too
    shown = client.get("/api/v1/settings").json()
    assert (shown["server_id"], shown["data_epoch"]) == (body["server_id"], body["data_epoch"])


def test_reset_ends_every_sign_in_but_a_new_one_works(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    admin = authed_client(settings)
    token = admin.post(
        "/api/v1/auth/login",
        json={"username": ADMIN_USER, "password": ADMIN_PASS, "token": True},
    ).json()["session_token"]
    bearer = {"Authorization": f"Bearer {token}"}
    assert admin.get("/api/v1/me", headers=bearer).status_code == 200

    _maintenance_on(admin)
    assert admin.post("/api/v1/site/id/reset").status_code == 200

    # Maintenance mode is on, so a caller with no valid sign-in is refused as "not an admin" (503) first;
    # once maintenance ends the same calls get 401.
    assert admin.get("/api/v1/me").status_code == 503  # the browser session
    assert TestClient(admin.app).get("/api/v1/me", headers=bearer).status_code == 503  # the app token
    off = admin.put("/api/v1/maintenance", json={"enabled": False})
    assert off.status_code == 401  # the admin is signed out too
    setup_admin(admin)  # an admin can sign in during maintenance
    assert admin.put("/api/v1/maintenance", json={"enabled": False}).status_code == 200
    assert admin.get("/api/v1/me").status_code == 200
    assert TestClient(admin.app).get("/api/v1/me", headers=bearer).status_code == 401  # the old app token


def _sign_in_count(settings: Settings) -> int:
    con = sqlite3.connect(settings.database_path)
    try:
        return con.execute("SELECT COUNT(*) FROM user_session").fetchone()[0]
    finally:
        con.close()


@pytest.mark.parametrize("keep_id", [True, False])
def test_restore_ends_every_sign_in(tmp_path: Path, keep_id: bool) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    archive = backup_site(settings, tmp_path / "out").path
    assert _sign_in_count(settings) >= 1  # the archive carries this sign-in
    _dispose(client)

    restore_site(archive, settings, keep_site_id=keep_id)
    assert _sign_in_count(settings) == 0

    again = TestClient(create_app(settings))
    assert again.get("/api/v1/me").status_code == 401
    setup_admin(again)
    assert again.get("/api/v1/me").status_code == 200


def test_reset_needs_maintenance_mode(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    before = _status(client)
    res = client.post("/api/v1/site/id/reset")
    assert res.status_code == 409, res.text
    assert res.json()["code"] == "maintenance_required"
    assert _status(client)["server_id"] == before["server_id"]
    assert client.get("/api/v1/me").status_code == 200  # nothing was signed out


def test_reset_needs_an_admin(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    client = authed_client(settings)
    anonymous = TestClient(client.app)
    assert anonymous.post("/api/v1/site/id/reset").status_code in (401, 403)
    assert _status(client)["data_epoch"] == 1

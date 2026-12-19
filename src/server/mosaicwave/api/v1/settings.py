from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from mosaicwave import identity, maintenance
from mosaicwave.api.errors import ApiError, wrapped
from mosaicwave.api.v1.library import ImportOut, _job_out
from mosaicwave.auth.deps import require_admin
from mosaicwave.db import get_session
from mosaicwave.config import (
    data_dir_env_override,
    data_dir_occupied,
    ensure_writable_dir,
    preflight_move,
    read_data_dir_mount,
    read_data_dir_smb,
    schedule_api_restart,
)
from mosaicwave.storage.smbpath import (
    coerce_host_folder,
    last_mount_notice,
    nsmb_username_for_share,
    parse_remote_share,
    prepare_smb_url,
    share_mount_dest,
    smb_url_for_host_path,
)
from mosaicwave.library.importjob import ImportBusy, ImportJobRunner
from mosaicwave.models import User
from mosaicwave.runtime import switch_data_dir

router = APIRouter()
_log = logging.getLogger(__name__)


class HostSettingsOut(BaseModel):
    data_dir: str
    default_data_dir: str
    app_dir: str
    backup_dir: str
    data_dir_smb: str | None = None
    data_dir_mount: str | None = None
    smb_user: str | None = None
    env_override: bool
    schema_version: int
    server_id: str
    data_epoch: int
    instance_id: str
    restarting: bool = False
    notice: str | None = None


class SiteIdOut(BaseModel):
    server_id: str
    data_epoch: int


class HostSettingsIn(BaseModel):
    data_dir: str
    smb_user: str | None = None
    smb_password: str | None = None
    mount_point: str | None = None


def _bad_request(exc: BaseException) -> ApiError:
    _log.warning("PUT /settings: %s", exc)
    return wrapped(400, "data_dir_rejected", exc)


def _smb_user_from_settings(smb_url: str | None) -> str | None:
    share = parse_remote_share(smb_url or "")
    if share is None:
        return None
    if share.user:
        return share.user
    user = nsmb_username_for_share(share)
    return user or None


def _out(
    request: Request, *, restarting: bool = False, notice: str | None = None
) -> HostSettingsOut:
    settings = request.app.state.settings
    boot_path = Path(settings.bootstrap_dir or settings.data_dir).expanduser().resolve()
    boot = str(boot_path)
    smb = read_data_dir_smb(boot_path)
    engine = request.app.state.engine
    if engine is None:
        # The library is detached while the data folder is being moved.
        raise ApiError(503, "data_dir_moving", "the library is being moved; try again shortly")
    with engine.connect() as conn:
        schema_version = int(conn.exec_driver_sql("PRAGMA user_version").scalar_one())
    with request.app.state.session_factory() as db:
        server_id, data_epoch = identity.ensure(db)
    return HostSettingsOut(
        server_id=server_id,
        data_epoch=data_epoch,
        instance_id=request.app.state.instance_id,
        data_dir=str(settings.data_dir.expanduser().resolve()),
        default_data_dir=boot,
        app_dir=boot,
        backup_dir=str(settings.backup_dir.expanduser().resolve()),
        data_dir_smb=smb,
        data_dir_mount=read_data_dir_mount(boot_path),
        smb_user=_smb_user_from_settings(smb),
        env_override=data_dir_env_override(),
        schema_version=schema_version,
        restarting=restarting,
        notice=notice,
    )


@router.get("/settings", response_model=HostSettingsOut)
def get_settings(request: Request, _admin: User = Depends(require_admin)) -> HostSettingsOut:
    return _out(request)


@router.post("/site/id/reset", response_model=SiteIdOut)
def reset_site_id(
    request: Request,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
) -> SiteIdOut:
    """Make this a new server: a new ``server_id`` and a higher ``data_epoch``.

    For a database copied by hand (file copy, VM clone) that must not be taken for the original. Apps
    that knew the old id see a different server and sign in again: every sign-in ends, the caller's too,
    so it needs maintenance mode (``409 maintenance_required`` otherwise).
    """
    if maintenance.read(request.app.state.settings) is None:
        raise ApiError(409, "maintenance_required", "Turn maintenance mode on first")
    server_id, data_epoch = identity.reset(session)
    return SiteIdOut(server_id=server_id, data_epoch=data_epoch)


@router.put("/settings", response_model=ImportOut)
def put_settings(
    request: Request,
    body: HostSettingsIn,
    admin: User = Depends(require_admin),
) -> ImportOut:
    """Start moving the data folder as a job (needs maintenance mode); follow it with ``GET /jobs/{id}``."""
    if data_dir_env_override():
        raise ApiError(
            409,
            "data_dir_env_locked",
            "MOSAICWAVE_DATA_DIR is set; the data folder cannot be changed in Settings",
        )
    if maintenance.read(request.app.state.settings) is None:
        # Moving copies the whole library; nobody else may be using it meanwhile (milestone 13).
        raise ApiError(409, "maintenance_required", "Turn maintenance mode on first")
    typed = (body.data_dir or "").strip()
    smb_user = (body.smb_user or "").strip()
    smb_password = body.smb_password or ""
    mount_point = (body.mount_point or "").strip()
    try:
        dest = coerce_host_folder(
            typed,
            mount=True,
            user=smb_user,
            password=smb_password,
            mount_point=mount_point,
        )
    except ValueError as exc:
        raise _bad_request(exc) from exc
    mount_notice = last_mount_notice() or None
    if not dest.is_absolute():
        raise _bad_request(ValueError("data_dir must be an absolute path"))
    dest = dest.expanduser().resolve()
    src = request.app.state.settings.data_dir.expanduser().resolve()
    boot = Path(request.app.state.settings.bootstrap_dir or src).expanduser().resolve()
    smb = smb_url_for_host_path(prepare_smb_url(typed, user=smb_user)) or (
        smb_url_for_host_path(dest)
    )
    stored_mount: str | None = None
    if dest == boot:
        smb = None
    elif smb:
        stored_mount = share_mount_dest() or mount_point or None
    if dest != src and dest != boot and data_dir_occupied(dest):
        raise ApiError(409, "data_dir_occupied", "destination already has a mosaicWave library")
    if dest != src:
        try:
            ensure_writable_dir(dest)
        except ValueError as exc:
            raise _bad_request(exc) from exc
    try:
        preflight_move(src, dest)
    except ValueError as exc:
        raise _bad_request(exc) from exc
    app = request.app

    def mover(on_progress, check):  # type: ignore[no-untyped-def]
        try:
            switch_data_dir(
                app, dest, smb_url=smb, mount_point=stored_mount, on_progress=on_progress, check=check
            )
        finally:
            app.state.moving = False
        # Keep a live SMB mount. Killing the API here remounts from config and, when
        # that fails, leaves Settings on the app folder. Local-folder moves still restart.
        restarting = False if smb else schedule_api_restart(boot)
        return {"restarting": restarting, "notice": mount_notice}

    runner: ImportJobRunner = app.state.import_jobs
    if app.state.moving:  # a second request must not end the first one's protection
        raise ApiError(
            409, "data_dir_job_running", "cannot move the data folder while a job is running"
        )
    app.state.moving = True  # library requests wait from here until the job ends (api/v1/moving.py)
    try:
        view = runner.start_move(user_id=admin.id, mover=mover)
    except ImportBusy:
        app.state.moving = False
        raise ApiError(
            409, "data_dir_job_running", "cannot move the data folder while a job is running"
        ) from None
    except BaseException:
        app.state.moving = False
        raise
    return _job_out(view)

"""One private library (source) per user. Others see it only via source_grant."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from mosaicwave.models import Source, User, new_id

# A user's own library is stored as this prefix plus a path under the data folder
# (`mw-data:libraries/{user_id}`), not as a host path, so moving the data folder, restoring on another
# host, or a NAS volume change can never leave it pointing at a folder that is gone. The same prefix is
# used inside backup archives (`archive.DATA_PREFIX`). Any other `root_uri` (a folder outside
# `libraries/`, a Takeout dump) is still an absolute host path.
DATA_PREFIX = "mw-data:"

_data_dir: Path | None = None


def set_data_dir(data_dir: Path) -> None:
    """The folder `mw-data:` paths are relative to. Set when a runtime attaches (and again after a move)."""
    global _data_dir
    _data_dir = Path(data_dir)


def current_data_dir() -> Path:
    if _data_dir is None:
        raise RuntimeError("the data folder is not set; attach_runtime sets it at start-up")
    return _data_dir


def library_root(data_dir: Path, user_id: str) -> Path:
    return (data_dir / "libraries" / user_id).resolve()


def portable_library_root(user_id: str) -> str:
    return f"{DATA_PREFIX}libraries/{user_id}"


def source_root(source: Source, data_dir: Path | None = None) -> Path:
    """The folder a source's files are in: `mw-data:` expands against the data folder, a host path is as is."""
    uri = source.root_uri
    if uri.startswith(DATA_PREFIX):
        parts = [part for part in uri[len(DATA_PREFIX) :].split("/") if part]
        return (data_dir or current_data_dir()).joinpath(*parts).resolve()
    return Path(uri)


def portable_form(root: Path, data_dir: Path | None = None) -> str | None:
    """`mw-data:libraries/...` for a folder under the data folder's `libraries/`, else None.

    None too while no data folder is set (a script that never attached a runtime keeps host paths).
    """
    data_dir = data_dir or _data_dir
    if data_dir is None:
        return None
    base = data_dir / "libraries"
    try:
        rel = root.resolve().relative_to(base.resolve())
    except (ValueError, OSError):
        return None
    if not rel.parts:
        return None
    return f"{DATA_PREFIX}libraries/{rel.as_posix()}"


def user_library(session: Session, user: User) -> Source | None:
    return session.scalar(
        select(Source).where(
            Source.owner_user_id == user.id,
            Source.deleted_at.is_(None),
        )
    )


def ensure_user_library(session: Session, user: User, data_dir: Path) -> Source:
    existing = user_library(session, user)
    if existing is not None:
        source_root(existing, data_dir).mkdir(parents=True, exist_ok=True)
        return existing
    root = library_root(data_dir, user.id)
    root.mkdir(parents=True, exist_ok=True)
    source = Source(
        id=new_id(),
        owner_user_id=user.id,
        backend="local",
        root_uri=portable_library_root(user.id),
        kind="folder",
    )
    session.add(source)
    session.flush()
    return source

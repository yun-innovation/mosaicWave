# Data schema (SQLite)

**Implemented in Phase 2.** This is the physical schema in `library.db`. Source of truth in code: `src/server/mosaicwave/models.py`. A new database is built with SQLAlchemy `create_all`; an existing one is upgraded by numbered steps ([§ Schema versions](#schema-versions)).

Client replica + sync HTTP remain **Phase 7**. Sync columns (`id`, `rev`, `updated_at`, `deleted_at`) are already on every syncable table so we do not migrate later.

Related: [filestore.md](filestore.md), [storage.md](storage.md), [takeout.md](takeout.md), [architecture.md](architecture.md).

## File location

| Host | Default path |
| --- | --- |
| Windows MSI | `%PROGRAMDATA%\mosaicWave\library.db` (typically `C:\ProgramData\mosaicWave`) |
| Windows debug | `%PROGRAMDATA%\mosaicWave-dev\library.db` (`scripts\start.cmd`) |
| Linux packaged | `~/.local/share/mosaicWave/library.db` (or `$XDG_DATA_HOME/mosaicWave`) |
| Linux debug | `~/.local/share/mosaicWave-dev/library.db` (`scripts/start.sh`) |
| macOS packaged | `/Library/Application Support/mosaicWave/library.db` |
| macOS debug | `/Library/Application Support/mosaicWave-dev/library.db` (`scripts/start.sh`) |
| Admin Server page | Path in `{bootstrap}/config.json` (`data_dir`, plus `data_dir_smb` / `data_dir_mount` when on a share). Photos/thumbs follow `{data_dir}`; SQLite stays at `{bootstrap}/library.db`. UNC / `smb://`: [smb-paths.md](smb-paths.md) |
| Override | `$MOSAICWAVE_DATA_DIR/library.db` when that env is set (QPKG). Wins over Settings. |
| QNAP | `{volume}/.mosaicWave/library.db` (example `/share/CACHEDEV1_DATA/.mosaicWave`; `MOSAICWAVE_DATA_DIR`; survives QPKG Remove) |

The API creates this file on first start and upgrades an older one ([§ Schema versions](#schema-versions)). To create or upgrade tables **without** uvicorn:

```
scripts\wipe.cmd
scripts\wipe.cmd --db
scripts\wipe.cmd --storage
sh scripts/wipe.sh
sh scripts/wipe.sh --db
sh scripts/wipe.sh --storage
```

No flags: wipes both — deletes `library.db` (and WAL and the `library.db.pre-v*` upgrade copies) **and** `libraries/` (originals) **and** `blobs/` (thumbs), then recreates an empty schema. Pass one flag alone to wipe only that: `--db` (DB only) or `--storage` (originals + thumbs only). Neither touches `{data_dir}/tmp` (Takeout upload staging). `--db` also deletes the maintenance leftovers beside the database (`data-dir-move.json`, `library-swap-*.json`, `restore-pending.json`, `restore-result.json`, `before-restore/`, `.restore-staging-*`) so the result looks like a new install; `--storage` deletes `before-restore/` and `.restore-staging-*` in the data folder. **The rule:** wipe resets data and the state that describes it (databases, per-user libraries, originals, thumbnails, and restore, swap and move journals). It never resets configuration or identity: it keeps `config.json` (bind address, port, library folder), `session.key`, `instance.id` and `web.port`, plus any `*.before-restore-{time}` folder of an offline restore (the admin's own safety copy). The one identity that changes is `server_id` and `data_epoch`, because they live in the database. A wiped server is a new server to the apps: the new database gets a new `server_id` and a `data_epoch` of 1 the first time `/auth/status` is read ([mobile.md § After a reset](mobile.md#after-a-reset-or-replaced-server)). There is no `--data-dir` override — this tool always targets the same folder the API itself uses (`Settings.from_env()`); to point it elsewhere, set `MOSAICWAVE_DATA_DIR` (the one override the API honors too). Stop the API first (`scripts\stop-api.cmd` / `sh scripts/stop-api.sh`). macOS debug `sh scripts/wipe.sh` re-execs with sudo (like `start.sh`) so an SMB-configured data dir can mount under `/Volumes`. Same Python: `cd src/server` then `python -m mosaicwave.wipe`. Does not create users (that is `POST /auth/setup`). Packaged installs have the same tool: `wipe.cmd` (MSI folder), `wipe.sh` or `mosaicWave.sh wipe` (posix tarball / QPKG) — [deployment.md](deployment.md).

Open with [DB Browser for SQLite](https://sqlitebrowser.org/) or [DBeaver](https://dbeaver.io/). Stop the API before **writing** rows, or work on a copy — SQLite is one-writer; editing while uvicorn runs can lock or corrupt.

`PRAGMA foreign_keys=ON` is set on every connection (`db.py`). Inspectors that open the file without that pragma will not enforce FKs.

Clients (web/mobile) **never** mount this file. They will use a replica over HTTP in Phase 7.

## What is stored where

| Kind | Where | Offline on client |
| --- | --- | --- |
| Original photo/video | FileStore (v1: local folder / QNAP share; not a DB blob) | Optional **pin/download**; not the whole library by default |
| Metadata (date, album, size, mime, GPS extras) | Server SQLite `asset` / `album` | **Yes** — replica of rows |
| Thumbnails | BlobStore (under the host data dir) | **Yes** — cache thumbs the user has seen or pinned |
| User/session | Auth provider identity; mosaicWave `user` row + session | Login required to sync; replica may stay readable until expiry policy |
| Who may see a library | Its owner only: each library is its own SQLite file. No admin bypass | Sync payload is already filtered |

Do **not** put original JPEG/MP4 bytes into SQLite. That fights File Station/SMB/Explorer and blows up the database. “Store media data” means **metadata + pointers** (`relative_path`, size, hash), plus derived thumbs in the BlobStore. Host `root_uri` is never synced to clients. **Password hashes** stay on the server (`local_credential`); they are not replica entities. **Jobs** (`job` / `job_event`) are server audit only ([workflow.md](workflow.md)).

There is **no `folder` table**. Subdirectories exist only as segments of `asset.relative_path`. Unique identity on disk is `(source_id, relative_path)`.

## When we design vs implement

| When | What |
| --- | --- |
| **Phase 0 (this doc’s logical model)** | IDs, sync fields, conflict rules, what is not in the DB |
| **Phase 2 (done)** | Server SQLite from this doc; Takeout and folder scan fill it |
| **Phase 3** | `job` (+ optional `job_event`) — server audit, not synced ([workflow.md](workflow.md)) |
| **Phase 4** | Thumb files keyed by `asset.id`; `thumb_rev` already on `asset` |
| **Phase 7** | `GET /api/v1/sync/changes` pull; client local DB. Album push is Phase 8 (`base_rev`) |

## Identity and sync fields (every syncable row)

Public ids are **UUID strings** (API and clients). Do not use filesystem paths as primary keys (Takeout duplicates and renames).

On `asset`, `album`, `album_asset`, `source`, `user`:

| Column | Role |
| --- | --- |
| `id` | UUID, stable across sync |
| `rev` | Per-library change clock on syncable rows (each user's library file has its own); insert/update sets `max(rev)+1` so `since_rev` pull sees new rows |
| `updated_at` | UTC timestamp |
| `deleted_at` | NULL or tombstone; sync **keeps** deleted rows until clients have seen them |

`content_hash` on `asset` is SHA-256 hex of file bytes (64 chars). **Required** for Takeout import — that is the Takeout dedupe key, not the public id. Enforced in `import_takeout` (lookup by hash), **not** a SQLite `UNIQUE` constraint yet. Folder scan also stores the hash but does **not** merge two paths with the same bytes.

## Tables

```mermaid
erDiagram
  user ||--o| source : owns
  source ||--o{ asset : contains
  source ||--o{ album : albums
  user ||--o| local_credential : standalone
  user ||--o{ job : runs
  user ||--o{ user_session : signed in
  album ||--o{ album_asset : members
  asset ||--o{ album_asset : in
  asset ||--o| album : cover
```

### `user`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `provider` | TEXT | `qnap` \| `local` \| `stub` |
| `provider_subject` | TEXT | Identity from the auth provider |
| `display_name` | TEXT | |
| `role` | TEXT | `admin` \| `member` (default `member`) |
| `locale` | VARCHAR(16) NULL | `en` \| `zh-Hant` \| `zh-Hans`; NULL = follow the browser ([i18n.md](i18n.md)) |
| `time_zone` | VARCHAR(64) NULL | IANA name times are shown in (`Asia/Taipei`); NULL = UTC, the default. Stored times stay UTC ([i18n.md](i18n.md#api-language-milestone-8)) |
| `use_dst` | BOOLEAN NOT NULL DEFAULT 0 | Follow the zone's summer time; 0 = its standard time all year |
| `rev`, `updated_at`, `deleted_at` | | Sync fields |

Auth is enforced from Phase 5. DDL exists since Phase 2.

### `source`

One indexed tree. `root_uri` is the FileStore root on **this host**.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `owner_user_id` | TEXT FK → `user.id` | One live library per user (`uq_source_owner_live`) |
| `backend` | TEXT | FileStore id. v1: `local` |
| `root_uri` | TEXT | A user's own library: `mw-data:libraries/{user_id}`, relative to the current data folder ([storage.md](storage.md)); older rows hold the absolute `{data_dir}/libraries/{user_id}` and still work. **Never** sent to web/mobile |
| `kind` | TEXT | `folder` (live FileStore root). Do not store a Takeout dump as a source; import copies into the owner's library. Legacy `takeout` rows (dump indexed in place) may still exist |
| `last_scan_at` | DATETIME | Last successful walk |
| `error` | TEXT | Last scan/import failure, or NULL |
| `rev`, `updated_at`, `deleted_at` | | Sync fields |

Created on first login / `/me` (`ensure_user_library`). Takeout dump path lives on the import **job** (`input_json`), not here.

### `local_credential`

Standalone-only. Not a replica entity. Not used when `platform=qnap`.

| Column | Type | Notes |
| --- | --- | --- |
| `user_id` | TEXT PK, FK → `user.id` | |
| `password_hash` | TEXT | |

### `user_session`

One sign-in of a browser or an app (site database, not replicated). The signed session value a client sends names a row; the row decides whether it still works ([architecture.md § App sign-in](architecture.md#app-sign-in-bearer-header)).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | The subject of the signed value |
| `user_id` | TEXT, FK → `user.id` | Indexed |
| `kind` | TEXT | `browser` or `app` |
| `device_name` | TEXT null | What the app sent, or the browser's User-Agent; at most 100 characters |
| `created_at`, `last_seen_at`, `expires_at` | DATETIME | UTC. `last_seen_at` is written at most every 5 minutes |
| `revoked_at` | DATETIME null | Set by sign out; the session is dead from then on. Rows expired or revoked for over a day are deleted at the next sign-in |

### `site_setting`

Server-wide settings an admin changes while the server runs: `key` (TEXT PK), `value` (TEXT), `updated_at`. Today only `session_days_browser` (default 14) and `session_days_app` (default 90), each 1 to 365.

### `job`

Phase 3. Server audit of task runs. **Not** a replica entity.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `kind` | TEXT | `takeout_import` (later `folder_scan`, `thumb_batch`) |
| `status` | TEXT | `queued` \| `running` \| `done` \| `error` \| `cancelled` |
| `created_at`, `started_at`, `finished_at` | DATETIME | UTC |
| `user_id` | TEXT FK → `user.id` | Owner of the job; list/status filter to this user |
| `input_json` | TEXT | Path and options |
| `result_json` | TEXT | Counts, `source_id`, warnings |
| `error` | TEXT | Last error, in English |
| `error_code`, `error_params` | TEXT | The error as a code + JSON params (NULL for a plain text); the API renders it in the response language. Assigning `error` alone clears them |
| `processed`, `total` | INTEGER | Progress |
| `current` | TEXT | Virtual path being hashed, or a short English line such as `importing` |
| `current_code`, `current_params` | TEXT | Same as `error_code` / `error_params`, for `current` |

A row with `status=running` at process start is marked `error` (`interrupted (process stopped)`).

### `job_event`

Append-only audit lines for one job.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `job_id` | TEXT FK → `job.id` | Indexed |
| `at` | DATETIME | UTC |
| `level` | TEXT | `info` \| `error` |
| `message` | TEXT | Short line, in English |
| `code`, `params` | TEXT | The line as a code + JSON params (NULL for plain text); rendered in the response language when read |

API: [workflow.md](workflow.md).

### `asset`

One row per indexed media file (folder scan) or per unique hash (Takeout).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID — public id |
| `source_id` | TEXT FK → `source.id` | |
| `relative_path` | TEXT | Virtual `/` path inside the FileStore. See [filestore.md](filestore.md) |
| `size` | INTEGER | Bytes |
| `mtime` | FLOAT | POSIX mtime from FileStore `stat` |
| `mime` | TEXT | Guessed from extension |
| `width`, `height` | INTEGER | Pixel size from thumb generation (Phase 4) |
| `taken_at` | DATETIME | Sidecar → EXIF → file mtime |
| `duration` | FLOAT | Video; unused until later |
| `extra_json` | TEXT | Takeout GPS/caption and odd EXIF until promoted |
| `content_hash` | TEXT | SHA-256 hex; NULL allowed |
| `thumb_rev` | INTEGER | Bump when thumb file regenerated (Phase 4) |
| `rev`, `updated_at`, `deleted_at` | | Tombstone if the file disappears on rescan |

Unique `(source_id, relative_path)` — `uq_asset_source_path`.

Folder scan: two copies of the same bytes in `a/` and `b/` → **two** assets. Takeout: same SHA-256 → **one** asset; `relative_path` prefers a `Photos from YYYY` path when present.

A large pile of photos in **one directory** is many `asset` rows sharing a path prefix (`IMG_0001.jpg`, …). No extra folder rows, no automatic album (except Takeout non-date parent folders).

### `album`

Metadata only — not a directory. Takeout import creates rows from album folders. **Manual albums** use the same tables (`POST /api/v1/albums`); files are not moved. Deleting an album tombstones it; creating the same name again revives that row (SQLite unique `(source_id, name)` includes tombstones).

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `source_id` | TEXT FK → `source.id` | Owner's library; unique with `name` (`uq_album_source_name`) |
| `name` | TEXT | Takeout: immediate parent folder name |
| `cover_asset_id` | TEXT FK → `asset.id` | First member if unset |
| `sort` | INTEGER | Default 0 |
| `rev`, `updated_at`, `deleted_at` | | Sync fields |

Unique `(source_id, name)` among live rows so two users can both have “Trip to Kyoto”.

### `album_asset`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | TEXT PK | UUID |
| `album_id` | TEXT FK → `album.id` | |
| `asset_id` | TEXT FK → `asset.id` | |
| `position` | INTEGER | Default 0 |
| `rev`, `updated_at`, `deleted_at` | | Sync fields |

Unique `(album_id, asset_id)` — `uq_album_asset`.

## Indexes

Today: primary keys plus the unique constraints above. `GET /api/v1/assets` orders by `taken_at DESC, id DESC` with a cursor; a dedicated index on `(taken_at, id)` is not created yet. Tens/hundreds of thousands of rows is the NAS/PC target; add indexes when list/sync is measured slow.

## Schema versions

Milestone 5. Code: `src/server/mosaicwave/schema/` (runner in `__init__.py`, steps in `steps.py`, frozen v1 tables in `v1.py`). Coding rule: `.cursor/rules/schema.mdc`.

| Version | Shape |
| --- | --- |
| 0 | Pre-release databases: no `source.owner_user_id`, `album.source_id`, `job.user_id` |
| 1 | Shipped in v0.1.0 and v0.1.1 |
| 2 | Adds `user.locale` (milestone 3) |
| 3 | Per-library databases: the site database drops the moved tables (milestone 6) |
| 4 | Adds `job.error_code/error_params/current_code/current_params` and `job_event.code/params` (milestone 8) |
| 5 | Adds `user.time_zone` (milestone 8) |
| 6 | Adds `user.use_dst` (milestone 8) |
| 7 | Adds `user_session` and `site_setting` (milestone 14). Sign-ins from before this step (signed values with no row) stop working once |
| 8 | Writes `server_id` and `data_epoch` into `site_setting` (server identity, [mobile.md](mobile.md#server-identity)). Current. A new database gets them when it is created |

The number is SQLite's `PRAGMA user_version`. Each change also adds a row to `schema_history`:

| Column | Notes |
| --- | --- |
| `version` | Version after the step |
| `applied_at` | UTC, ISO 8601 |
| `app_version` | mosaicWave version that ran it |
| `note` | Step description, or `created` for a new database |

`schema_history` is server-only (not synced, not in `models.py`).

### At startup

`make_engine()` (API start, data-folder switch, `wipe`) runs this before anything else touches the database:

1. **Newer than the app:** read `user_version` over a plain connection; if it is above the app's version, stop with `SchemaTooNew` (names both versions and the `library.db.pre-v{N}` copy to restore). Nothing is written.
2. **No tables:** `create_all`, then record the current version (`created`).
3. **Older:** copy the file to `library.db.pre-v{N}` with the SQLite backup API (`N` = version before the upgrade; an older copy for the same `N` is replaced). Then apply each step above `N` in its own `BEGIN IMMEDIATE` transaction together with its `user_version` and `schema_history` update. A failed step rolls back and leaves the database at the last good version.
4. **Same version:** nothing.

Databases from before schema versions have `user_version = 0`. They run every step from 1; steps 1 and 2 are written to be safe on a database that already has part of them (`CREATE … IF NOT EXISTS`, add a column only if missing). The column check (`guess_version`) only names the backup copy and the history note ("looked like v1"). Pre-release databases also get the indexes and foreign keys they were missing.

An old app (v0.1.1 or earlier) cannot refuse a newer database; it ignores columns it does not know.

The upgrade copies stay next to `library.db` until `wipe --db`. The admin Server page shows the version ("Database schema: v2", `schema_version` on `GET /api/v1/settings`).

### Adding a step

1. Change `models.py`.
2. Append `Step(N+1, "what changed", fn)` to `STEPS` with plain SQL for the change, and data backfill if needed. Never edit a shipped step or `v1.py`.
3. Beyond `ADD COLUMN`: `rebuild_table(...)` in a step with `foreign_keys_off=True` (SQLite's create-copy-drop-rename), then recreate the table's indexes. The runner runs `PRAGMA foreign_key_check` before commit.
4. `pytest tests/test_schema.py`: the drift test compares `create_all` with v1 + every step (columns, foreign keys, indexes). Add an upgrade test from version N with a few rows.
5. Update the version table above.

### Library track (milestone 6, foundations)

The photos live in a second, independent track, the per-user library databases (milestone 6): `schema/library.py` (`LIBRARY_STEPS`, `create_library_schema`). It describes `source`, `asset`, `album` and `album_asset` with no foreign key to another file (`source.owner_user_id` is a plain id). `library/dbs.py` (`LibraryDbs`) opens `accounts/{user_id}/library.db` next to `library.db` (`Settings.accounts_dir`), creating or upgrading it lazily with its own `user_version`, `schema_history` and `library.db.pre-v{N}` copy. The site database (`library.db`, schema v3) keeps only `user`, `local_credential`, `job` and `job_event`; `models.SITE_TABLES` and `models.LIBRARY_TABLES` record which database each table is in. A database from before v3 is split at startup by `schema/split.py` (see below); step 3 of `STEPS` drops the moved tables only after every library was copied and verified.

A change to a library table (`source`, `asset`, `album`, `album_asset`) needs a step in `LIBRARY_STEPS` only (the site file no longer has these tables, but a pre-v3 file still builds them in steps 1-2, which are frozen). `tests/test_library_dbs.py::test_library_schema_matches_the_models` fails when the models and the library DDL drift.

A restored site backup runs the same upgrades when the API next starts ([backup.md](backup.md)). Milestone 6 split the single database into a site DB and one library DB per user, each with its own versions and `rev` clock ([per-library-db.md](per-library-db.md)). The table definitions below are unchanged; read them as "in the owner's library file" for `source`, `asset`, `album` and `album_asset`, and "in the site file" for the rest.

## Browse the live DB

Useful checks (skip tombstones with `deleted_at IS NULL`):

```sql
SELECT kind, root_uri, last_scan_at, error FROM source;

SELECT COUNT(*) FROM asset WHERE deleted_at IS NULL;

SELECT filename, taken_at FROM (
  SELECT relative_path AS filename, taken_at
  FROM asset
  WHERE deleted_at IS NULL
  ORDER BY taken_at DESC
  LIMIT 50
);

SELECT a.name, COUNT(*) AS n
FROM album a
JOIN album_asset m ON m.album_id = a.id AND m.deleted_at IS NULL
WHERE a.deleted_at IS NULL
GROUP BY a.id;
```

API list is a **timeline** (default 50, max 200), not a folder listing. The web UI currently loads the first page only.

## Client replica (web + mobile)

Same **entity names and ids**. Omit `root_uri` / `backend` / credentials. Keep `relative_path` only if the UI shows folders. Sync **only** assets (and albums those assets belong to) in sources the user may read.

| Client | Local store |
| --- | --- |
| Mobile | SQLite (or equivalent) on device |
| Web | IndexedDB (metadata + thumb blobs); optional later SQLite-WASM |

Replica is a **cache**. If it disagrees with the server after sync, **the server wins** for file identity and bytes. Album edits from a replica use `base_rev`; stale JSON is **409**, not a silent overwrite. Live web UI may omit `base_rev` (last write wins). See **Sync protocol** below.

Offline UI may:

- Show timeline/albums from replica
- Show cached thumbs
- Queue **uploads** and album edits to push when online

Offline UI must not pretend a missing original is on disk; show “not downloaded”.

## Sync protocol (Phase 7 pull; Phase 8 album push)

This is **replica sync**, not a backup. Pull/push copy **metadata** (ids, names, membership, `rev`, tombstones). Originals stay in FileStore. Do not replay sync JSON to restore a library.

**Product backup / restore / export** is milestone 7 ([roadmap.md](roadmap.md), [backup.md](backup.md)): an archive of the site database, every library database and the FileStore originals (BlobStore thumbs optional), plus restore of that archive, plus export (selected albums/assets as ordinary files, later). Stop the API or use SQLite backup APIs before copying the DB. Host-level copies of the data folder remain valid.

### `rev` handling

- Library-wide integer clock on `asset` / `album` / `album_asset`. Insert, update, and **delete** all set `rev = max(rev)+1`.
- **Pull:** `GET /api/v1/sync/changes?since_rev=&cursor=&limit=`. `since_rev` is exclusive (default `0`). Response `assets`, `albums`, `album_assets` (including rows with `deleted_at` set), `server_rev`, `next_cursor`. Client upserts by `id`. If `deleted_at` is set, hide/remove locally. `cursor` continues a truncated page (`rev|kind|id`). `limit` default 200, max 500.
- **Delete does not DROP the row.** Tombstone + new `rev` so other replicas still see the change. Gallery list APIs omit tombstones; only sync returns them.
- **Push albums:** there is no `POST /sync/changes`. Use `/api/v1/albums`. Send `base_rev` equal to the album’s `rev` from the last pull. **409** if the server `rev` differs (outdated JSON) — pull and retry. Omit `base_rev` only for the live web UI (last write wins).
- Uploads: `POST /api/v1/assets` (bytes in FileStore), then pull the new row. Errors: `{ "detail": "…", "code": "…", "params": {} }` (400 invalid cursor, 401 no session, 409 stale or name clash).

### v1 covered (API in; simple Postman done)

User-tested: pull → PATCH album `{ name, base_rev }` → 200 and a higher `rev`. 409 on a stale `base_rev` is the outdated-JSON case.

Also implemented (pytest; not required in that smoke test): `POST /albums` with a client `id`; membership add/remove with `base_rev`; `DELETE` album/`album_asset` with `?base_rev=`; pull of tombstones.

### Not covered in v1 — when we enhance

| Gap | When |
| --- | --- |
| Postman recipes for create-`id`, membership `base_rev`, delete + tombstone pull | Folder **Sync replica** in `postman/` (run 1–6 after Login + List assets) |
| Push a whole pull JSON blob / `POST /sync/changes` | **Not planned.** Shape stays per-album routes |
| Asset metadata-only push (rename/caption without a file) | After **share**, if a client needs it. Today: upload file or rescan |
| `DELETE /assets` (tombstone from API, not only rescan) | After **share** or with a recycle-bin UI — not a backup restore |
| Two-device merge / CRDT | **Not v1.** 409 + pull; no automatic merge |
| Treat sync JSON as a library backup | **Never.** Use **backup / restore / export** (milestone 7): the site archive, not this protocol |

Auth: same mosaicWave session as the rest of `/api/v1`. No anonymous sync. Do not use Google Photos APIs as a sync engine.

## Conflict and scope (v1)

- **Originals:** server FileStore wins. Client cannot “overwrite” a server file via metadata sync.
- **Metadata/albums:** higher `rev` wins; push with stale `base_rev` fails.
- **No multi-device CRDT** in v1. Replica push with a stale `base_rev` is **409** (pull and retry). Live web UI without `base_rev` is last-write-wins.
- Sync the **caller's own library**, not the whole disk. A `since_rev` ahead of the library's clock (a restored or rebuilt library) is answered with a full pull.

## Out of schema

- Face embeddings
- Original media blobs in SQLite
- A `folder` table (paths live on `asset.relative_path`)
- Password hashes in the client replica
- Per-client schema that does not map 1:1 to these ids
- Mongo or a second server database for “flex sync”

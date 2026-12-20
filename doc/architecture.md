# Architecture

This document describes the technical split: what runs where, how clients talk to the **Python service**, and how hosts (QNAP QPKG, Windows, Linux) are packaged. Product intent is in [system overview](system-overview.md). Delivery order is in [roadmap](roadmap.md). **File and blob I/O:** [storage.md](storage.md).

## Goals

- Run the **same Python service** on **QNAP (QPKG)**, **Windows**, and **Linux**. QPKG is a packaging target, not the only runtime.
- Expose a **versioned HTTP API** (OpenAPI) for web and mobile.
- Ship the web app as **static files** (Next.js export), not a Node server — on every host.
- Keep **original media in a FileStore** (v1: local folders / QNAP shares); the app stores **index and thumbs** (thumbs in a BlobStore), not a second copy of the library.

## High-level architecture

```mermaid
flowchart LR
  subgraph clients [Clients]
    Web[Web UI\nNext.js static export]
    Mobile[Mobile later\nsame OpenAPI]
  end

  subgraph app [Python service]
    API[FastAPI\nuvicorn]
    Idx[Indexer worker]
    St[Storage module\nFileStore + BlobStore]
    DB[(SQLite)]
    Static[Exported web assets]
  end

  subgraph hosts [Host packaging]
    Qpkg[QNAP QPKG]
    Standalone[Windows / Linux]
  end

  subgraph bytes [Bytes]
    Folders[Local folders / shares]
    Blobs[Thumb blobs]
  end

  Qpkg --> API
  Standalone --> API
  API --> Idx
  API --> St
  API --> DB
  API --> Static
  St --> Folders
  St --> Blobs
  Web -->|HTTPS JSON + files| API
  Mobile -->|HTTPS JSON + files| API
```

On QNAP, a QPKG script only starts and stops the Python process and registers the web path. On standalone Windows, the MSI can install a WinSW service that launches the same uvicorn process (optional on the first wizard page; on by default). Linux/macOS packaged install is a tarball plus `install.sh` (optional systemd user unit or launchd). Application logic lives in Python. All original and derived I/O goes through the [storage module](storage.md).

## Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| API | Python, **FastAPI**, uvicorn | User preference; OpenAPI; photo libraries (Pillow, EXIF) |
| Indexer | Same process or a Python worker thread/process | Scan via FileStore, write DB, generate thumbs into BlobStore |
| Storage | **FileStore** + **BlobStore** | Virtual paths and derived blobs; v1 local disk ([storage.md](storage.md)) |
| Web | **Next.js**, App Router, **`output: 'export'`** | TypeScript UI; no Node on any product host |
| QPKG glue | **BusyBox `/bin/sh`**, QDK | QNAP packaging only, not the app language |
| Standalone | uvicorn + data dir + config/env; Windows MSI + service (`publish-msi`); Linux/macOS tarball (`publish-posix`) | Windows, Linux, macOS |
| Mobile | Deferred; any client that speaks the API | Native, Flutter, or PWA later |
| DB | **SQLite** in the **data dir** | One file, no extra daemon; albums/assets via tables + JSON for messy EXIF. **Not MongoDB** (see [Database](#database)) |
| Thumbs | BlobStore keys, URLs via API | Do not depend on Next `next/image` optimizer |

Python on QNAP will be **bundled in the QPKG** or declared as a QPKG dependency. Standalone uses the host’s Python (or a bundled runtime later). We will not assume App Center Node.js.

### What static export means

- **Build machine (Windows/dev):** TypeScript + React compile to HTML/JS/CSS.
- **Browser:** Runs that JavaScript. Dynamic photo lists are `fetch` + React state.
- **Host (QNAP / Windows / Linux):** Serves files and `/api/*`. It does not run `next start`.

Dynamic routes like `/photos/<uuid>` are handled as **client routing** and/or query params, with FastAPI serving `index.html` for unknown UI paths if needed (SPA fallback).

## Logical components

```mermaid
flowchart TB
  subgraph api [FastAPI application]
    Auth[Auth]
    Lib[Library API\nfolders, assets, thumbs]
    Media[Media IO\nupload, download, range]
    Admin[Settings\ncontent sources]
    Takeout[Takeout import]
  end

  subgraph workers [Background]
    Scan[Folder scan]
    Meta[EXIF / ffprobe / Takeout JSON]
    Deriv[Thumbnails]
  end

  subgraph persist [Persistence]
    SQLite[(Index DB)]
    FS[FileStore]
    BS[BlobStore]
  end

  Auth --> Lib
  Lib --> SQLite
  Lib --> BS
  Media --> FS
  Admin --> SQLite
  Takeout --> FS
  Takeout --> Scan
  Scan --> FS
  Scan --> SQLite
  Meta --> SQLite
  Deriv --> BS
```

| Component | Responsibility |
| --- | --- |
| Auth | **Identity** (who you are) + **authorization** (what you may see/do). See [Authentication](#authentication) |
| Storage | FileStore (originals) + BlobStore (thumbs). Callers do not use host paths. [storage.md](storage.md) |
| Library API | List timeline, asset detail, folder tree |
| Media IO | Stream originals, accept uploads into a chosen source (via FileStore) |
| Settings | Which sources to index; scan status |
| Indexer | Discover files via FileStore, skip non-media, update DB, enqueue thumbs |
| Takeout import | Phase 2: Google Takeout (zips in place or extract) → same index; **one asset per content hash** (see [takeout.md](takeout.md)) |
| Jobs | Phase 3: persist task runs for audit ([workflow.md](workflow.md)); Takeout import is the first kind |
| Thumb cache | Bounded BlobStore cache; regenerate if missing (Phase 4) |

## HTTP API (contract)

The API is the product boundary. Web and mobile must not read the SQLite file or the host filesystem except through this API (admins using File Station or Explorer are outside the app).

Illustrative v1 surface (names can change; behavior should not):

| Method | Path | Role |
| --- | --- | --- |
| POST | `/api/v1/auth/login` | Check identity with the **auth provider** (QNAP or local); return mosaicWave session (cookie). `{"token": true, "device_name"}` (apps): no cookie, the answer also holds `session_token` and `expires_in` |
| POST | `/api/v1/auth/refresh` | A fresh `session_token` for the calling session (bearer or cookie), expiry moved on |
| GET | `/api/v1/me/sessions` | Your live sign-ins (`id`, `kind`, `device_name`, `created_at`, `last_seen_at`, `expires_at`, `current`) |
| DELETE | `/api/v1/me/sessions/{id}` | Sign one of your sessions out (`404 session_not_found` for another's) |
| POST | `/api/v1/me/sessions/revoke-others` | Sign out everywhere except this session |
| GET/PUT | `/api/v1/settings/sessions` | **Admin.** `{browser_days, app_days}` (1 to 365): how long new sign-ins last |
| POST | `/api/v1/auth/setup` | First standalone admin (`local_credential`) |
| GET | `/api/v1/auth/status` | `platform`, `needs_setup`, `locales`, `server_version`, `api_version` (`v1`), `min_app_version` (an older app asks to update), `server_id` / `instance_id` / `data_epoch` ([mobile.md § Server identity](mobile.md#server-identity)), current `me` if signed in (cookie or bearer) |
| POST | `/api/v1/auth/logout` | Clear session cookie |
| GET | `/api/v1/me` | Current user, role, private library id, `locale` |
| GET | `/api/v1/time-zones` | The IANA zone names a user can pick (`{version, zones}`), from the server's own `tzdata` ([i18n.md](i18n.md#api-language-milestone-8)) |
| PATCH | `/api/v1/me` | Set `locale` (`en`, `zh-Hant`, `zh-Hans`, or `null` for automatic; a wider tag such as `zh-TW` is saved as the code it maps to, an unsupported one is `400 invalid_locale`); answers in the new language. Also `time_zone` (an IANA name such as `Asia/Taipei`, or `null` for the default, UTC; unknown is `400 invalid_time_zone`); [i18n.md](i18n.md) |
| GET | `/api/v1/users` | List app users (any signed-in user; for share picker). Create members is still **admin** `PUT` |
| PUT | `/api/v1/users` | Create/update local user or role (**admin**) |
| GET | `/api/v1/settings` | Host **App data folder** (`app_dir`) and **Library folder** (`data_dir`) (**admin**). `backup_dir` is where site backups are written. `data_dir_smb` is the durable `smb://` URL when the library is on a NAS. `data_dir_mount` is the macOS share-root dest. `env_override` is true when `MOSAICWAVE_DATA_DIR` is set |
| GET | `/api/v1/settings/network` | **Admin.** Bind address and port: saved `{mode, addresses}`, the `effective` addresses and their `source` (`startup`, `saved`, `default`), `startup_locked` (an explicit startup address is in force); `port` (saved, else offered), `effective_port`, `port_source`, `port_startup_locked`; and the last bind `failure` from `bind-failure.json` (or null). Rules and failure handling: [deployment.md § Bind address](deployment.md#bind-address) |
| POST | `/api/v1/site/id/reset` | **Admin.** Make this a new server: a new `server_id` and a higher `data_epoch`; returns both; needs maintenance mode (`409 maintenance_required`) and ends every sign-in ([mobile.md § Server identity](mobile.md#server-identity)) |
| PUT | `/api/v1/settings/network` | **Admin.** Body `{mode?: "local"\|"all"\|"list", addresses?, port?}`; send only what changes. Saves `web_bind` and `web_port` in the bootstrap `config.json` and restarts the API (`restarting: true`). **409** `maintenance_required` (maintenance mode must be on), `bind_startup_locked`, `port_startup_locked`; **400** `bind_invalid`, `bind_not_local`, `port_invalid`, `port_in_use` |
| PUT | `/api/v1/settings` | Move libraries + blobs + backups + exports (**admin**; the databases stay in the app data folder). Starts a cancellable `data_dir_move` job and returns it; follow with `GET /jobs/{id}` (`restarting`, `notice` in the result). App data folder (`app_dir`) keeps `session.key` / `config.json`. Returning to `app_dir` replaces leftover library files. Pointer in bootstrap `config.json` (`data_dir` plus `data_dir_smb` / `data_dir_mount` when on a share — remounted at process start). Optional `mount_point` with `smb://`. `smb://` / UNC: [smb-paths.md](smb-paths.md). NAS save keeps the live mount (`restarting` false). A local-folder save ends with `restarting: true` on the job and the API process exits. **409** if env is set, maintenance mode is not on (`maintenance_required`), a job is running, or dest already has a library (not when dest is the app data folder). While it runs, library requests answer `503 data_dir_moving` ([maintenance.md](maintenance.md)) |
| GET | `/api/v1/sources` | Own library first (`owned=true`, `perm=write`), then libraries shared with the caller |
| POST | `/api/v1/sources` | **409** — each user already has one library |
| DELETE | `/api/v1/sources/{id}` | **400** — cannot delete your library |
| POST | `/api/v1/sources/{id}/scan` | Re-index the **owner’s** library |
| GET | `/api/v1/assets` | Timeline/list (cursor pagination; `album_id` filters membership; `before` = ISO 8601 instant starts the list at photos taken before it, for the timeline scrubber; `q` = file or folder name contains the text, any case; `taken_from` inclusive and `taken_to` exclusive instants; search filters hold on every page) |
| GET | `/api/v1/assets/months` | Photos per month in the user's display zone, newest first, plus `undated` (`{months: [{month, count}], undated}`; `album_id` optional; `time_zone` and `use_dst` default to the account's saved values, an unknown zone is `400 invalid_time_zone`). Feeds the timeline scrubber |
| GET | `/api/v1/albums` | Virtual albums in sources the caller may read (`rev` included) |
| POST | `/api/v1/albums` | Create a manual album (optional replica `id`; 409 if the name exists) |
| GET | `/api/v1/albums/{id}` | One album |
| PATCH | `/api/v1/albums/{id}` | Rename or set cover. Replica: `base_rev`; **409** if server `rev` differs |
| DELETE | `/api/v1/albums/{id}` | Tombstone album + memberships. Replica: `?base_rev=` |
| POST | `/api/v1/albums/{id}/assets` | Add members (`asset_ids`). Replica: `base_rev` |
| DELETE | `/api/v1/albums/{id}/assets/{asset_id}` | Remove a member. Replica: `?base_rev=` |
| GET | `/api/v1/assets/{id}` | Metadata |
| DELETE | `/api/v1/assets/{id}` | Delete one photo from your own folder library: the original and its thumbnails are deleted, albums lose it, and the row stays as a tombstone (`deleted_at`) **with its `content_hash`** (computed first if the scan never stored one) so an app can be told it was removed ([mobile.md](mobile.md)). `400 delete_folder_only` for other sources, `409 asset_delete_failed` if the file cannot be deleted (nothing changes), `404` when already gone |
| GET | `/api/v1/assets/{id}/thumb` | JPEG thumb |
| GET | `/api/v1/assets/{id}/preview` | JPEG display (HEIC/TIFF/DNG and other originals the browser cannot paint) |
| GET | `/api/v1/assets/{id}/file` | Original (so the player can skip in time) |
| POST | `/api/v1/uploads/check` | Body `{items: [{content_hash, size}]}` (≤ 500) → `{known, removed}`: hashes the library has, and hashes of photos the user deleted on the server (an app does not send those again) |
| POST | `/api/v1/uploads` | Start a resumable upload `{filename, size, content_hash, taken_at?, mime?}`: `201` new, `200` the same open upload again, `200 {state: "exists", asset_id}` when the library already has the hash. `415 unsupported_media_type`, `413 upload_too_large` (64 GiB), `429 upload_limit` (100 open), `507 insufficient_storage` |
| HEAD, GET | `/api/v1/uploads/{id}` | Where it stands: `Upload-Offset` / `Upload-Length` headers (HEAD) or JSON `offset`, `size`, `chunk_size`, `expires_at` (GET) |
| PATCH | `/api/v1/uploads/{id}` | Raw bytes (`application/offset+octet-stream`) at header `Upload-Offset`; `409 upload_offset_mismatch` carries the true offset, `400 upload_too_long` changes nothing, `409 upload_busy` for a concurrent writer. The last byte verifies SHA-256 (`422 upload_hash_mismatch` deletes the upload) and answers `{state: "done", asset}` with the file under `Uploads/{year}/` of the user's library |
| DELETE | `/api/v1/uploads/{id}` | Abort and delete the bytes sent so far |
| POST | `/api/v1/thumbs/generate` | Start `thumb_batch` job (one in-process job at a time) |
| POST | `/api/v1/assets` | Upload into the caller's library |
| GET | `/api/v1/fs/list` | Host folder picker. `kind=backup` (admin only) lists any `.zip` file for choosing a backup to restore. Other users' `{data_dir}/libraries/{id}` and `backups/users/{id}` dirs are hidden. Optional `warning` when this process cannot list a folder (does not retry as the Mac GUI user). `smb://` and UNC: [smb-paths.md](smb-paths.md) |
| POST | `/api/v1/import/takeout/inspect` | Verify Takeout download/extract (missing zips, oversized files) |
| POST | `/api/v1/import/takeout` | Start deduping Takeout import from a **host path** into the caller's library (`dest` ignored); [takeout-dump.md](takeout-dump.md) |
| POST | `/api/v1/import/takeout/push` | Start a **client upload** session (mobile / this device / cloud Files). Dump is not a server folder |
| PUT | `/api/v1/import/takeout/push/{id}/file` | Upload one dump file (query `relative_path`, raw bytes). Refresh does not cancel |
| POST | `/api/v1/import/takeout/push/{id}/finish` | Run the same Takeout ingest on the uploaded dump, then delete staging |
| POST | `/api/v1/import/takeout/push/{id}/cancel` | Abort a receiving push job |
| GET | `/api/v1/import/takeout/status` | Latest Takeout job for this user (alias; Phase 3: `GET /jobs/{id}`) |
| GET | `/api/v1/jobs` | The caller's task runs; [workflow.md](workflow.md) |
| POST | `/api/v1/jobs/{id}/cancel` | Stop a running job (owner, or an admin for any job); it ends as `cancelled`; [workflow.md](workflow.md) |
| GET | `/api/v1/jobs/running` | **Admin.** The one running job on the server, any owner, without file names; [maintenance.md](maintenance.md) |
| GET | `/api/v1/jobs/{id}` | One job + progress / result (own jobs only) |
| GET | `/api/v1/jobs/{id}/events` | Job audit log (own jobs only) |
| POST | `/api/v1/backups` | **Admin.** Start a site backup job (`include_thumbs` and `split_gb` optional; a big backup is written as several zips, [backup.md](backup.md#split-backups-milestone-7-pr-5)) |
| GET | `/api/v1/backups` | **Admin.** List site archives in the data folder's `backups/`; a split backup is one entry (`parts`, `part_files`, `missing`) |
| GET | `/api/v1/backups/{name}` | **Admin.** Download one archive (one part of a split backup) |
| DELETE | `/api/v1/backups/{name}` | **Admin.** Delete one archive (every part of a split backup) |
| POST | `/api/v1/backups/{name}/restore` | **Admin.** Stage an online restore as a cancellable `site_restore` job; needs maintenance mode (`maintenance_required`) |
| POST | `/api/v1/backups/restore` | **Admin.** `{path}`: stage a restore from a zip anywhere on the server (maintenance mode required) |
| PUT | `/api/v1/backups/upload` | **Admin.** Raw zip body from the browser into `backups/`; checked and stored under the standard name (a part of a split backup is stored as `-NNN.zip`; send every part; a `…-NNN.big` file is sent with `?name=` after a zip of its backup) |
| GET | `/api/v1/backups/restore` | **Admin.** `{pending, result}`: the staged restore and the last start-up swap |
| POST | `/api/v1/backups/restore/apply` | **Admin.** Restart the API; the staged restore is swapped in at start-up |
| DELETE | `/api/v1/backups/restore` | **Admin.** Discard the staged restore and clear the result |
| POST | `/api/v1/me/backups` | Start a backup of **your own** library (job `library_backup`; optional `split_gb`); [backup.md](backup.md) |
| GET | `/api/v1/me/backups` | List your library archives (kept in `backups/users/{your id}/`) |
| GET | `/api/v1/me/backups/{name}` | Download one of your archives |
| DELETE | `/api/v1/me/backups/{name}` | Delete one of your archives |
| PUT | `/api/v1/me/backups/upload` | Raw zip body from the browser; `400 backup_wrong_kind` for a site archive |
| POST | `/api/v1/me/backups/restore` | **Admin.** `{path}`: replace your library from a zip anywhere on the server; refuses other users' library and archive folders (`403 folder_not_allowed`) |
| POST | `/api/v1/me/backups/{name}/restore` | Replace your library with this archive while the server runs (job `library_restore`: stage, then swap; no maintenance mode, other users unaffected, `503 library_restoring` for your own requests during the swap) |
| POST | `/api/v1/me/exports` | Start an export of **your own** photos as ordinary files (job `export`): `{all}` or `{album_ids, asset_ids}`, `layout` `plain`\|`takeout`, `split_gb`; [backup.md](backup.md) |
| GET | `/api/v1/me/exports` | List your exports (kept in `exports/{your id}/`) with their files |
| GET | `/api/v1/me/exports/{name}/files/{path}` | Download one file of an export (a zip part, or a file too big to zip) |
| DELETE | `/api/v1/me/exports/{name}` | Delete an export |
| GET | `/api/v1/maintenance` | **Public.** `{state: off\|draining\|on, reason, since}`; [maintenance.md](maintenance.md) |
| PUT | `/api/v1/maintenance` | **Admin.** `{enabled, reason}`: switch maintenance mode. While it is on, everyone but an admin gets `503 maintenance` |
| GET | `/api/v1/sync/changes` | Metadata pull (`since_rev`, tombstones). Push is `/albums` + `base_rev`, not this URL. Covered vs later: [schema.md](schema.md) Sync protocol |
| GET | `/api/v1/health` | Process / load balancer health |

Errors are `{ "detail": "…", "code": "…", "params": {…} }`: `code` is stable `snake_case` that the UI translates; `detail` is English unless the request names another language with the `X-MosaicWave-Language` header or `?lang=` (else the caller's saved `locale`), then it is written in that language and the answer carries `Content-Language` ([i18n.md](i18n.md#api-language-milestone-8)). `Accept-Language` is never read. `GET /api/v1/auth/status` lists the supported `locales`.

FastAPI generates **OpenAPI** (`/docs`, `/openapi.json`) as the living spec. The web app uses **hand-written** `fetch` + types. **Published copy:** [`openapi/openapi.json`](../openapi/openapi.json) is committed for the mobile repository to pin. `python -m mosaicwave.openapi_export` (in `src/server`) rewrites it and `--check` tests it; `tests/test_openapi_file.py` fails in CI when an API change did not update the file, so **an API change updates the file in the same PR**. Do **not** generate an SDK. Manual API tests use the Postman collection: import [`postman/mosaicwave.postman_collection.json`](../postman/mosaicwave.postman_collection.json) plus a `postman/*.postman_environment.json`. Login stores cookie `mw_session`. A Postman **workspace** is created in the Postman app (not a file). Regenerate the JSON with `python postman/build_collection.py` if routes change.

### Dev vs production routing

| Environment | Web | API |
| --- | --- | --- |
| Local Windows | `next dev` (or preview of export) | uvicorn on another port; Next **rewrites** `/api` → FastAPI |
| QNAP QPKG | FastAPI mounts exported `out/` at `/` (or `/mosaicWave/`) | FastAPI `/api/v1` |
| Standalone | Same: FastAPI serves export + `/api/v1` | Same origin |

CORS is only needed if the web origin and API origin differ (local `next dev`). Packaged hosts share origin. The API allows `http://127.0.0.1:3000` and `http://localhost:3000`; when the debug scripts set `MOSAICWAVE_DEV_HOST` (to test from a phone) it also allows private-network origins (`192.168.x.x`, `10.x.x.x`, `172.16-31.x.x`) on port 3000. The native apps send no `Origin` and need no CORS.

## Database

Photo **files** stay in a FileStore (v1: local folders / QNAP shares). The database holds **info about** those files: virtual path, dates, EXIF, album membership, scan state. That is a classic index plus relations — not a document store problem.

**Choice: SQLite.** FastAPI talks to it through SQLAlchemy (or similar). One file in the **data directory** next to the blob root. Milestone 6 split it into a site DB plus one library DB per user ([per-library-db.md](per-library-db.md)). Site backup and restore (offline, or staged online and swapped in at restart) are in [backup.md](backup.md); a host-level copy of the data dir also works (stop the API or use the SQLite backup API). Do not restore from sync JSON.

**Schema versions.** `library.db` records its schema version (`PRAGMA user_version`). At startup the server applies numbered upgrade steps in order, keeps a copy of the file from before the upgrade, and refuses a database newer than the app. See [schema.md § Schema versions](schema.md#schema-versions).

### Why not MongoDB

MongoDB can store photo documents and album arrays. It is still the wrong default for mosaicWave.

| | SQLite | MongoDB |
| --- | --- | --- |
| QPKG / standalone | Library inside the Python process | Separate `mongod` (RAM, start/stop, upgrades, x86 vs ARM) |
| Home NAS / PC | Tens/hundreds of thousands of rows is easy | WiredTiger wants RAM; another 24/7 service |
| Albums | `album` + `album_asset` tables (many-to-many) | Arrays of ids; no real foreign keys; easy to orphan |
| Timeline queries | Indexes on `taken_at`, `source_id` | Possible, but you reinvent SQL |
| Messy EXIF | SQLite **JSON** column for leftovers | Natural documents — the only real Mongo win |
| Ops | No extra database server | Community Mongo QPKG, Docker, or a Windows service; fights “Python-only runtime” |
| Local Windows | `library.db` in the app data folder | Install Mongo or run Docker just to develop |

There is no supported **embedded Mongo** we would ship in a QPKG or a small standalone install. “Use Mongo” in practice means **a second server**, closer to the Immich/Docker stack we are not building.

Revisit Mongo (or PostgreSQL) only if we drop the single-process product and run a container stack, or we outgrow SQLite with **measured** pain (not hypothetical). Until then, do not add Mongo.

### Schema intent (logical)

**Source of truth for tables and sync:** [schema.md](schema.md) (server DDL implemented Phase 2). Originals I/O: [filestore.md](filestore.md). Job audit: [workflow.md](workflow.md) (Phase 3). Client replica + sync HTTP in Phase 7.

Originals are **not** blobs in the DB (they live in FileStore). Clients keep a **replica** of metadata (and cached thumbs) for offline use. They never open the server SQLite file.

```
user            id, provider, provider_subject, role, ...
source          id, owner_user_id, backend, root_uri, kind, last_scan, error, rev, updated_at, deleted_at
asset           id, source_id, relative_path, size, mtime, mime,
                width, height, taken_at, duration, extra_json, content_hash,
                thumb_rev, rev, updated_at, deleted_at
album           id, source_id, name, cover_asset_id, rev, updated_at, deleted_at
album_asset     id, album_id, asset_id, position, rev, updated_at, deleted_at
job             id, kind, status, user_id, ...
```

- IDs are **UUIDs** so web/mobile can sync.
- Takeout import fills `asset` and albums **without duplicate hashes**; same tables, not a side database.
- `extra_json` holds odd EXIF/sidecar fields until promoted.

## Data

### Originals

- Live in a **FileStore** (v1: user-selected local folders; on QNAP those are shared folders).
- mosaicWave does not move them for indexing.
- Uploads write **into** a configured source so Explorer / SMB / File Station still see new files **when the backend is local disk**.

### Index

Same SQLite file as above. `taken_at` prefers **Takeout sidecar** `photoTakenTime`, then EXIF/video metadata, then file mtime.

### Derived files

Thumbnails (and later optional transcodes) live in the **BlobStore**, keyed by asset id + version. They can be deleted and rebuilt.

### What we do not store in v1

- Face embeddings / people clusters
- A duplicate of every original inside the data directory or SQLite

## Web client

- Next.js App Router, TypeScript, `"use client"` where the UI must fetch.
- One page with a top bar, a sidebar and one view at a time, addressed by hash URLs (`#/photos`, `#/albums/{id}`, …) so the static export needs no server fallback. Layout and views: [web-ui.md](web-ui.md).
- Photo grids, infinite scroll, detail view: **client-side** against FastAPI (later: replica when offline).
- Video in the detail view: **Play / Pause**, a time bar, and **−10s / +10s**. People see clocks (`1:23 / 4:56`), not file offsets.
- `next/image`: `unoptimized` or raw `<img src={thumbUrl}>` pointing at the API.
- No Next Route Handlers in production; they would require Node on the host.

## Mobile client

Out of the first QPKG milestones; planned as **milestone 14** ([roadmap.md](roadmap.md)). The iOS and Android apps live in a **separate repository** (`mosaicWave-mobile`); this repo owns the server, the API contract (OpenAPI, Postman) and its compatibility. Design and order of work: [mobile.md](mobile.md) (Flutter, private repository first). When started:

- Same `/api/v1` and auth model
- Local **replica** of metadata + cached thumbs for offline ([schema.md](schema.md)); server SQLite remains canonical
- Background upload is an OS problem (especially iOS); the API needs upload + album push (`base_rev`)

## Host packaging

**QNAP** is one install shape. **Standalone** (Windows / Linux / macOS) is the same app with a data directory and config/env.

## QPKG packaging

```
src/qpkg/
  qpkg.cfg
  package_routines
  icons/                  # mosaicWave.png, _80.png, _gray.png (QDK App Center icons)
  shared/mosaicWave.sh    # start / stop / status (BusyBox)
  shared/requirements.txt
src/brand/                # mosaicWave-icon.png (master); scripts/export-icons.py → QPKG / favicon / .ico / .icns
src/server/               # Python package, copied into QPKG by pack script
src/web/                  # Next app; pack script runs next build → shared/web
```

Publish: `scripts/publish-qpkg.ps1` (or `.sh`) → `dist/qpkg/mosaicWave/`. Pack: `scripts/pack-qpkg.ps1` (or `.sh`) runs **QDK `qbuild`** (WSL on Windows). Procedure: [deployment.md](deployment.md).

Start script:

1. Set `MOSAICWAVE_PLATFORM=qnap`, data dir `{volume}/.mosaicWave`, bind `0.0.0.0`, port from `Web_Port` (default 8090, configurable), `MOSAICWAVE_WEB_ROOT`.
2. Create a venv and pip-install requirements if needed; launch uvicorn; record PID.
3. Stop: kill PID, wait.

CPU: `pack-qpkg` with no args builds **x86_64** and **arm_64**. 32-bit ARM (`arm-x31`) is a separate `qbuild` arch; QTS **5.0+** is required (`QTS_MINI_VERSION`). A TS-431 on QTS 4.3.6 cannot install this QPKG. Python is a **NAS dependency** (3.10+), not bundled in v1.

## Windows MSI packaging

```
src/msi/
  mosaicWave.wxs          # WiX Package; optional WinSW service
  WixUI_mosaicWave.wxs    # Wizard: folder → Web/API port + Windows service
  shared/mosaicWave.xml   # WinSW 2 config
  shared/mosaicWave.ico   # ARP / shortcut icon (from src/brand)
  shared/ensure-venv.cmd
  shared/mosaicWave-run.cmd
```

Publish: `scripts/publish-msi.ps1` → `dist/msi/mosaicWave/`. Pack: `scripts/pack-msi.ps1` (WiX) → `dist/msi/mosaicWave_0.1.1_x64.msi`. Bind `127.0.0.1` and installer **PORT** (default 8090, Web / API page). **INSTALLSERVICE** (default 1) installs the WinSW service; 0 is files only. Start Menu + desktop shortcuts follow that port. `MOSAICWAVE_PROFILE=prod` (library `%PROGRAMDATA%\mosaicWave`). Do **not** set `MOSAICWAVE_DATA_DIR` so Settings can still move it; uninstall leaves ProgramData. Local debug is `%PROGRAMDATA%\mosaicWave-dev`. Python 3.10+ is a host dependency. Procedure: [deployment.md](deployment.md).

## Linux / macOS packaging

```
src/posix/
  mosaicWave.sh                 # run | start | stop | restart | status | deps | port
  install.sh                    # Linux: ~/.local/lib/mosaicWave; macOS: /Applications/mosaicWave.app (sudo)
  uninstall.sh                  # does not delete the library
  mosaicWave.service            # systemd user unit (@PREFIX@)
  com.mosaicwave.app.plist      # launchd LaunchDaemon (@PREFIX@, @DATA@, @PROFILE@)
  macos-Info.plist / macos-open.sh / macos-open.c  # Finder bundle; native launcher on install
  mosaicWave.icns / mosaicWave-icon.png  # Finder app icon (iconutil on install)
```

Publish: `scripts/publish-posix.ps1` (or `.sh`) → `dist/posix/mosaicWave/`. Pack: `scripts/pack-posix.ps1` (or `.sh`) → `dist/posix/mosaicWave_0.1.1_posix.tar.gz`. On the target: `sh install.sh` (macOS: `sudo sh install.sh`; LaunchDaemon — do not run `mosaicWave.sh start` as a normal user). Bind `127.0.0.1:8090`. Do **not** set `MOSAICWAVE_DATA_DIR` so Settings can still move it. Data: Linux `~/.local/share/mosaicWave` (debug `mosaicWave-dev`); macOS packaged `/Library/Application Support/mosaicWave` (`MOSAICWAVE_PROFILE=prod`); local Mac debug `/Library/Application Support/mosaicWave-dev`. Python 3.10+ is a host dependency. Procedure: [deployment.md](deployment.md).

## Authentication

**Decision:** Auth is a **provider**. FastAPI always issues its **own** `/api/v1` session after the provider accepts the user. The public contract is **`/api/v1/auth/*`**.

| Profile | Identity |
| --- | --- |
| **`qnap`** (QPKG on QTS) | **QNAP accounts only.** No mosaicWave password table on this profile. A `user` row still exists (id, role) keyed by QNAP username. First QNAP login creates that row (admin if first). |
| **`standalone`** (Windows / Linux / macOS product) | **Local auth provider** (hashed passwords in a credential table, not synced to clients). Required because there is no QTS. Gated off when `platform=qnap`. |

| Client | How identity is established |
| --- | --- |
| Web opened from **QTS desktop** (`qnap`) | User is already logged into QTS. FastAPI **validates that QTS session** (SID / NAS cookie). No second password prompt if the session is valid. |
| **Mobile** or browser **not** inside QTS (`qnap`) | Client sends username/password (or later SSO) to `POST /api/v1/auth/login`. The **server** checks them with QNAP. Client then uses the mosaicWave token/cookie. |
| Standalone web / mobile | Same `POST /api/v1/auth/login` against the **local** provider. First-run: `POST /api/v1/auth/setup`. |

**Do not:** copy `/etc/shadow`, skip QNAP auth on a QPKG install, or teach clients to call undocumented CGI as the public API.

### App sign-in (bearer header)

A sign-in is a **stored session** (`user_session`, [schema.md](schema.md#user_session)): a row with its user, kind (`browser` or `app`), device name, last use, expiry and revoked time. The client holds a **signed value** (`session_id.expiry.signature`) that names the row: browsers keep it in the `mw_session` cookie, apps send `Authorization: Bearer <session_token>`. The header wins over the cookie; a bearer that does not verify is **not** rescued by a cookie, and another scheme (`Basic`) is ignored. A request works only while the signature is good **and** the row is not revoked, not expired, and its user exists.

- **Lifetime is an admin setting** (`site_setting`): new browser sessions last 14 days and app sessions 90 by default, each 1 to 365 days (`GET/PUT /settings/sessions`, Settings page). `POST /auth/refresh` moves the calling session's expiry to now plus the current lifetime and returns a fresh value for the same row.
- **Revocable:** `GET /me/sessions` lists your live sessions (marking the one in use), `DELETE /me/sessions/{id}` ends one, `POST /me/sessions/revoke-others` ends all but this one, and `POST /auth/logout` ends the calling session. A revoked or expired session answers `401 not_authenticated` at once, even for a value whose signature and date are still good.
- **Device name:** an app sends `device_name` on login; a browser gets its User-Agent (100 characters at most).
- Changing the server's session secret, or removing the account, also ends sessions. The upgrade to schema 7 ends every older sign-in (people sign in again).

## Authorization

**Decision:** Each user has **one private library** (`source.owner_user_id`). Login is not enough to see another user's photos. Each library is its **own SQLite file** (`accounts/{user_id}/library.db`), so there is no code path that can read another user's rows. **Admin has no bypass.** Sharing with other people is planned as **share links** (milestone 11, deferred until SaaS), not user-to-user grants. “Every logged-in user sees every source” is **rejected**. Admin may create **local** members on standalone only (not on QNAP).

The QPKG/uvicorn process is a **service account**. It cannot use the caller’s OS file ACL by default. Per-user access is therefore **in SQLite**, not `chmod`.

| Role | Who | May |
| --- | --- | --- |
| **admin** | First-run user; QNAP administrators group can map to admin on `qnap` | Own library (read/write, Takeout, scan, upload, jobs). Create/update **members** on standalone. No access to other libraries |
| **member** | Everyone else with a `user` row | Own library (same photo rights as admin). No access to other libraries |

The old `source_grant` table and `GET`/`PUT /sources/{id}/grants` were removed in milestone 6. Takeout import, scan, and Settings data-dir stay on the **owner**. `POST /sources` returns **409**. `DELETE` of a library returns **400**.

Rules:

1. Unauthenticated → 401 on all library routes (health stays open).
2. Asset ids outside the caller's own library → **404** (do not leak that the asset exists).
3. List, thumb, file, and sync read only the caller's own library database. No admin bypass.
4. Takeout import writes into `{data_dir}/libraries/{user_id}`. `dest` on the import body is ignored.
5. Jobs are filtered by `job.user_id`.
6. First standalone user (or first QNAP admin to open the app) is **admin** and has only their own library, like everyone else.

Phases 1–4 used an unauthenticated stub so import/scan/jobs could land. **Phase 5** enforced login. Grants were the Phase 5 access model, then private-library-only; milestone 6 removed grants for per-user library files, and share links (milestone 11) will replace them.

## Security (baseline)

- API is not public to the internet by default; reverse proxy (QNAP myQNAPcloud, Caddy/nginx on standalone) is the user’s choice later.
- Authenticate all library routes except health. **Authorize** by library ownership (each user's library is its own database file; no admin bypass).
- FileStore must not follow symlinks/junctions out of the source root ([storage.md](storage.md)).
- Path traversal: asset ids in the API, never raw user paths in query strings.
- Uploads: size limits, allowed extensions, write only via FileStore under the caller's library.

## Local development architecture

Two processes on the developer PC (this **is** a supported standalone host, not a fake NAS):

1. FastAPI on e.g. `http://127.0.0.1:8000`
2. Next.js on e.g. `http://127.0.0.1:3000` with rewrite to `:8000`

Optional later: a small script or compose file that only mimics ports. Production on every host remains **Python-only** for the API and static file serving.

## Explicit non-goals (architecture)

- Next.js SSR / `output: 'standalone'` as the product runtime (any host)
- Node.js QPKG or App Center Node as a runtime dependency
- Reading QuMagie’s database
- Using Google Photos APIs as a library sync engine
- MongoDB (or any extra database server) for v1
- mosaicWave password table **on QNAP** (QNAP accounts only on that profile)
- FUSE/WinFsp library mounts; original bytes inside SQLite
- “All logged-in users see all sources” — one private library per user; others only via **share**

# Progress — archive

Dated milestones and decisions. Day-to-day process notes: [process.md](process.md).

| Date | Type | Note |
| --- | --- | --- |
| 2026-08-28 | Decision | Native QPKG; Python FastAPI; Next.js static export; one `/api/v1` |
| 2026-08-28 | Decision | No Node SSR on the NAS |
| 2026-08-28 | Decision | No Google Photos API full-library sync; Takeout later |
| 2026-08-28 | Decision | SQLite for photo index and albums; MongoDB rejected |
| 2026-08-28 | Milestone | Phase 0 docs + agent onboarding (`index.md`, `status.md`, always-on rule) |
| 2026-08-29 | Decision | Auth = QNAP users via QTS session or server-side QNAP check; no mosaicWave password store |
| 2026-08-29 | Decision | Takeout import in Phase 2 to seed sample SQLite; Photos APIs still out of scope |
| 2026-08-29 | Decision | Schema now: files on disk, SQLite metadata, client replica + sync in Phase 6 |
| 2026-08-29 | Milestone | Phase 0 complete — docs, schema, agent onboarding, `src/` layout |
| 2026-08-31 | Decision | Multi-platform runtime (QPKG + Windows/Linux standalone). FileStore + BlobStore required (`storage.md`). Auth: QNAP on QTS, local users on standalone. `source.root_path` → `backend` + `root_uri` |
| 2026-08-31 | Decision | User authorization: `user` + `source_grant` (admin/member, read/write). Not all-users-all-sources. Takeout import dedupes by SHA-256; re-import is idempotent |
| 2026-08-31 | Milestone | Phase 1: FastAPI health + OpenAPI, FileStore/BlobStore + pytest, Next static export, `/api` rewrite, health OK/fail UI |
| 2026-08-31 | Milestone | Local start/stop shortcuts (`scripts/start.cmd`, `scripts/stop.cmd`) — one PowerShell 7 window |
| 2026-08-31 | Milestone | Phase 2: SQLite DDL, FileStore scan, Takeout hash dedup + idempotent re-import, `GET /api/v1/assets`, web list |
| 2026-09-02 | Docs | Takeout download layout + inspect API (`takeout-dump.md`; zip parts, oversized files, metadata.json) |
| 2026-09-02 | Feature | Takeout import reads `takeout-*.zip` in place; unzip not required (`TakeoutZipStore`) |
| 2026-09-02 | Feature | Web Browse… picker for Takeout path (`GET /api/v1/fs/list`) |
| 2026-09-02 | Fix | Takeout import is a background job + progress poll (Next `/api` proxy was resetting the hash request) |
| 2026-09-02 | Decision | Phase complete only on user command `phase N done`; wrap-up does not close a phase |
| 2026-09-02 | Decision | Phase 3 = job workflow/audit (`workflow.md`); gallery becomes Phase 4; sync HTTP is Phase 7 |
| 2026-09-02 | Milestone | Phase 2 complete — library + Takeout zip import (user-tested); next is Phase 3 jobs |
| 2026-09-03 | Docs | Roadmap **Brainstorm** section (not a phase); item 1 = user’s own cloud drive as FileStore |
| 2026-09-03 | Feature | Phase 3 start: `job` / `job_event` persist Takeout import; `GET /api/v1/jobs` |
| 2026-09-03 | Milestone | Phase 3 complete — job audit; next is Phase 4 gallery |
| 2026-09-03 | Milestone | Phase 4 complete — gallery thumbs, timeline, detail; next is Phase 5 auth |
| 2026-09-04 | Milestone | Phase 5 complete — standalone login, `source_grant`, upload, Settings; next is Phase 6 QPKG |
| 2026-09-05 | Milestone | Phase 6 packaging: `publish-qpkg` / `pack-qpkg` (`qbuild` via WSL + QDK `.deb`), LF `qpkg.cfg`, App Center icons, Notification Center + QTS desktop window (`QPKG_DESKTOP_APP`) |
| 2026-09-07 | Fix | QTS `authLogin.cgi` over HTTPS/CGI; HEIC lightbox via `GET …/preview`; video thumbs (`-update 1`, `imageio-ffmpeg`); idle CPU (one ffmpeg, no placeholder retry) |
| 2026-09-07 | Milestone | Phase 6 complete — QPKG + standalone; QNAP sideload (scan share, reboot); next is Phase 7 sync HTTP |
| 2026-09-07 | Feature | `GET /api/v1/sync/changes` metadata pull (`since_rev` / `cursor`; grants + tombstones) |
| 2026-09-08 | Docs | FileStore v1 local done; BYO Drive/OneDrive parked in `filestore-later.md` (not Phase 7) |
| 2026-09-08 | Decision | Phase 7 OpenAPI is a living FastAPI spec, not a freeze; freeze when the product stops, not mid-development |
| 2026-09-08 | Decision | API tests in Postman (`postman/`); no generated OpenAPI client |
| 2026-09-09 | Decision | Takeout dump is not a `source`; inspect uses the selected folder only. Import writes into the caller's private library |
| 2026-09-09 | Decision | Each user has one private library. No one else (including admin) may read or write it until a later share feature. `source_grant` unused; grant APIs 403 |
| 2026-09-09 | Decision | Windows FileStore + BlobStore default under `%PROGRAMDATA%\mosaicWave` (not `%LOCALAPPDATA%`) |
| 2026-09-09 | Feature | Admin Settings can move the data folder; pointer in bootstrap `config.json`; `MOSAICWAVE_DATA_DIR` still wins |
| 2026-09-09 | Feature | Takeout push job: client/mobile uploads dump files; host-path import unchanged |
| 2026-09-09 | Fix | Takeout push streams raw file bytes (`?relative_path=`); Starlette multipart 1MB part cap was HTTP 400 |
| 2026-09-10 | Fix | Takeout push size cap 4GB rejected leftover 4K videos from a 4GB zip split; cap is now 256GB |
| 2026-09-10 | Feature | Manual/virtual albums: `GET/POST /albums`, membership, `GET /assets?album_id=`; same SQLite tables as Takeout |
| 2026-09-10 | Milestone | Device Takeout push user-tested on a large dump |
| 2026-09-10 | Fix | Web gallery: swallow AbortError from Strict Mode remount / album tab (`page.tsx`) |
| 2026-09-10 | Decision | Video playback is a time bar (play / skip). People never see bytes; that is only how the file is fetched |
| 2026-09-10 | Feature | Gallery video player: Play/Pause, clock, −10s/+10s, time bar |
| 2026-09-10 | Milestone | Video time-bar playback user-tested |
| 2026-09-10 | Fix | Drop `proxyClientMaxBodySize` from `next.config.ts` — not in Next 15.5; blocked QPKG `next build` |
| 2026-09-10 | Fix | Next `middlewareClientMaxBodySize` 4GB was too small (same leftover-video case as the push cap); now 256GB |
| 2026-09-11 | Feature | Windows MSI scripts: `publish-msi` / `get-winsw` / `pack-msi` / `install-msi`; data stays in ProgramData on uninstall |
| 2026-09-11 | Feature | `pack-qpkg` with no args builds x86_64 and arm_64; pass an arch for one platform |
| 2026-09-11 | Feature | Product icon: blue mosaic ocean wave (`src/brand/mosaicWave-icon.png`) for QPKG, favicon, and Windows ARP icon |
| 2026-09-11 | Fix | `pack-msi`: WiX 7 harvest cannot Exclude `**` paths; copy `src/msi/shared` (including `.ico`) at pack time |
| 2026-09-11 | Fix | `install-msi` / `uninstall-msi` pass a resolved full path; msiexec cannot open `..\dist\msi\...` |
| 2026-09-12 | Feature | MSI Start Menu + all-users desktop shortcuts open http://127.0.0.1:8000/ |
| 2026-09-12 | Fix | MSI venv is `%PROGRAMDATA%\mosaicWave\runtime` — Program Files is not writable for a normal user |
| 2026-09-12 | Decision | Windows debug data is `%PROGRAMDATA%\mosaicWave-dev`; MSI production is `%PROGRAMDATA%\mosaicWave` |
| 2026-09-12 | Feature | MSI Listen port: WixUI wizard (license → folder → port); silent `PORT=` /qb; shortcuts and service use that port |
| 2026-09-13 | Decision | MSI default Web / API port is **8090** (local debug stays 8000) |
| 2026-09-13 | Decision | ARM QPKG sideload skipped (no ARM NAS). x86_64 QPKG + Windows MSI tested. Next is album push |
| 2026-09-13 | Milestone | Album pull Postman-tested (`GET /api/v1/sync/changes` albums / album_assets) |
| 2026-09-13 | Decision | Phase 8 todo: Linux and macOS packaged deployment (same Python app) |
| 2026-09-14 | Feature | Album push: `POST /albums` optional replica `id`; `PATCH`/`DELETE` `base_rev` → 409 if server `rev` differs |
| 2026-09-14 | Milestone | Simple album push Postman-tested (pull `rev` → PATCH `base_rev`). Sync is not a backup; remaining recipes in schema.md |
| 2026-09-14 | Decision | Phase 8 plan includes product **backup / restore / export** (data dir archive). Sync JSON is never a backup |
| 2026-09-14 | Decision | **Share** is a Phase 8 todo; **backup / restore / export** moved to **Phase 9** (`progress-todo.md`). Sync JSON is never a backup |
| 2026-09-14 | Docs | Postman **Sync replica** folder: create-id, membership `base_rev`, 409 stale, delete + tombstone pull |
| 2026-09-14 | Feature | **Share:** owner `PUT /sources/{id}/grants` (`read`/`write`); no admin bypass; Settings picker |
| 2026-09-14 | Milestone | Share user-tested (owner grant; other user reads/writes that library) |
| 2026-09-14 | Tooling | `scripts/init-db` — create/migrate `library.db` without starting the API (`python -m mosaicwave.initdb`) |
| 2026-09-15 | Decision | QPKG requires QTS **5.0+**. TS-431 (ARMv7 / QTS 4.3.6, arch `arm-x31`) cannot install; `arm_64` is a different CPU |
| 2026-09-15 | Docs | No official QTS ARM VM. Docker `linux/arm64` pytest is wheel smoke only, not App Center |
| 2026-09-15 | Feature | Linux/macOS tarball: `publish-posix` / `pack-posix`, `install.sh`, optional systemd user unit / launchd |
| 2026-09-15 | Tooling | `publish.cmd` / `pack.cmd` dispatch `msi` / `qpkg` / `posix` (no arg = all) |
| 2026-09-16 | Feature | macOS packaged install is `/Applications/mosaicWave.app` + `/Library/Application Support/mosaicWave` + LaunchDaemon |
| 2026-09-16 | Fix | Settings Save folder: skip `.DS_Store`/WAL; checkpoint then byte-copy; rewrite `source.root_uri` on a local tempfile (dest SQLite CANTOPEN rolled back to empty) |
| 2026-09-16 | Tooling | `scripts/port-who` and `port-kill` (port may be 8090, 8000, `web.port`, MSI `PORT`, QPKG `Web_Port`) |
| 2026-09-16 | Fix | `/api/v1/fs/list` on Darwin lists `/Volumes` NAS mounts as the folder owner / console user (root LaunchDaemon cannot `listdir` user SMB) |
| 2026-09-17 | Fix | LaunchDaemon SMB: pass Settings/keychain password as `//user:pass@HOST` (percent-encoded); Terminal `sudo mount_smbfs -N` keychain ACL does not apply to the service |
| 2026-09-17 | Fix | Save folder SMB: require NAS password when Finder already has the share; try `host._smb._tcp.local`; error tells the user to eject if the NAS allows one connection per user |
| 2026-09-17 | Fix | `mount_smbfs` exit 0: keep the volume (umount deletes `/Volumes/mosaicWave-…`); recreate dest between specs; redact `//user:pass@` in errors; do not call a missing mount point an auth failure |
| 2026-09-17 | Fix | LaunchDaemon SMB write: `-f/-d 0777 -o nostreams,noquarantine,nobrowse`; remount if listdir works but create file EPERM; non-dot write probe |
| 2026-09-17 | Fix | QNAP SMB reserved `.` prefix: FileStore/BlobStore temps are `mw-*.tmp`; write probe `mosaicwave-write-test.tmp` |
| 2026-09-17 | Docs | Fictional SMB examples (`fileserver` / `nasuser`); drop lab hostname, personal username, and Takeout library counts from the public tree |
| 2026-09-17 | Fix | Unique SMB mount success is listable `/Volumes/mosaicWave-…`, not a file create on the share root; do not unmount to retry extra specs |
| 2026-09-17 | Fix | Save folder SMB: `//user:pass@HOST/share` first; save nsmb.conf + System keychain only after that works; remount `//HOST/share`; then write-probe the library folder. Stored URL has no `user@` |
| 2026-09-17 | Tooling | `publish-posix`: `npm install` in `src/web` when `node_modules` is missing |
| 2026-09-18 | Fix | macOS/Linux debug data dir is `mosaicWave-dev` (same split as Windows `%PROGRAMDATA%\mosaicWave-dev`) |
| 2026-09-18 | Tooling | macOS/Linux `scripts/start.sh` / `stop.sh` / Finder `.command` (ports 8000/3000), like Windows `start.cmd` |
| 2026-09-18 | Fix | SQLite `NullPool` so overlapping `/assets` + `/sources` sessions do not hit a closed database; Next `app/` icons only (no `public/favicon.ico` / `public/icon.png`) |
| 2026-09-19 | Feature | Settings SMB: keep `smb://` source and a browsable mount point (`data_dir_smb` / `data_dir_mount`); username/password still nsmb.conf + System keychain |
| 2026-09-19 | Fix | Failed SMB remount falls back to the app folder so Settings stays reachable |
| 2026-09-23 | Fix | Save folder NAS keeps the live mount (no API kill); leftover app-folder `library.db` is removed once the dest has it |
| 2026-09-24 | Fix | Boot remount reads System keychain once (no login keychain / host-alias loop that prompted Keychain Access) |
| 2026-09-25 | Fix | Takeout help text: device uploads go to the job tmp folder; Save folder does not copy `{data_dir}/tmp` |
| 2026-09-25 | Fix | Takeout device file/finish close SQLite before streaming or inspecting the dump (NAS `library.db` disk I/O) |
| 2026-10-02 | Fix | `library.db` stays in the app folder; Save folder does not copy SQLite onto SMB |
| 2026-10-02 | Fix | Boot remount skips System keychain find/add when the unique volume is already mounted |
| 2026-10-02 | Fix | Takeout dest names replace SMB-illegal characters (`:`); job error keeps the dump relative path |
| 2026-10-02 | Fix | Receiving-push 409: Click Cancel upload (web FileList cannot resume after reload) |
| 2026-10-02 | Fix | `GET /thumb` JPEG placeholder when SQLite is locked during import |
| 2026-10-03 | Fix | Save folder prepares unique dest (`.DS_Store`, leftover `mosaicWave-*`); mount at the volume not `{volume}/mosaicWave` |
| 2026-10-03 | Fix | Save folder keeps the user Mount point; does not unmount a shared live dest |
| 2026-10-03 | Fix | Leftover mount dest: delete Finder junk only; do not stash mosaicWave files |
| 2026-10-03 | Fix | Settings SMB: host / share / folder; dest is `/Volumes` + mount name + folder |
| 2026-10-03 | Fix | Browse lists as this process only; no GUI-user `/Volumes` retry |
| 2026-10-04 | Feature | `init-db --wipe-storage` (deletes `libraries/`+`blobs/`, separate from `--reset`) |
| 2026-10-04 | Tooling | `init-db` shipped in packages: `init-db.cmd` (MSI), `mosaicWave.sh initdb` (posix tarball + QPKG) |
| 2026-10-05 | Fix | Renamed `init-db` → `init-data`; dropped `--data-dir` (could target the wrong/live folder); no flags now runs a full wipe |
| 2026-10-05 | Fix | Renamed `init-data` → `wipe`; flags `--reset`/`--wipe-storage` → `--db`/`--storage` |
| 2026-10-07 | Decision | Public GitHub release; license **FSL-1.1-Apache-2.0** (source-available: self-host OK, no competing hosted use or resale; becomes Apache-2.0 after 2 years). Issues only, no code contributions |
| 2026-10-07 | Decision | Roadmap reset: old Phase 0–9 plan archived in `roadmap-archive.md`; `progress-todo.md` trimmed to open items; no phase marked done |
| 2026-10-07 | Docs | AI-assisted project notice in `README.md`, `doc/README.md`, `NOTICE`; added `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github` templates and Dependabot |
| 2026-10-07 | Fix | Personal data removal: deleted `exception.rtf`, untracked `.wix` DLLs, fictional `fileserver` in Postman env and a test |
| 2026-10-07 | Decision | Counsel review of the license and name waived by the owner (re-check before SaaS launch). No CI workflow for now |
| 2026-10-07 | Tooling | Private backup bundle of the Azure repo; local orphan branch `public-release` (single commit) for the GitHub push |
| 2026-10-08 | Milestone | Published: `yun-innovation/mosaicWave` on GitHub, single commit plus tag `v0.1.0`, repo made public. Author uses a GitHub no-reply address (GitHub blocked the personal email). Azure remote renamed `azure-archive`; global `http.sslVerify` restored to true |
| 2026-10-09 | Decision | Branch/commit policy written into `process.md`: never work on `main`; branch, PR, squash-merge; Conventional Commits kept as written (guidance, not enforced) |
| 2026-10-09 | Milestone | Dependabot PRs merged: Next 16.3.8, React, TypeScript 7, `@types/node` 26, react-dom. Merged by the owner; Next and React were tested locally, the rest not verified here (no CI). Release assets still to be built from the `v0.1.0` tag |
| 2026-10-10 | Milestone | Version bumped to `0.1.1` (#8); tag `v0.1.1` pushed at `f4697e4`. MSI, QPKG x86_64 and posix tarball built from a clean clone of the tag, with SHA-256 sums; ARM64 QPKG skipped. Personal-string scan of the staged files clean (the only hit was a false positive inside the bundled WinSW binary). Installers not yet run on a test machine; GitHub pre-release not yet published |
| 2026-10-12 | Milestone | GitHub pre-release `v0.1.1` published (MSI, QPKG x86_64, posix tarball, `SHA256SUMS.txt`). Roadmap rebuilt as ordered milestones 1–4 (AI rules/docs → packaging verify → backup/export → ARM64 QPKG). Agent onboarding switched from phases to milestones; session start **must** read `doc/index.md` before code |
| 2026-10-12 | Docs | Milestone 1 deliverables: thin `doc/naming.md`; always-on `.cursor/rules/docs-before-code.mdc`; deduped `no-personal-info.mdc`; `process.md` gate → `milestone N done`; GitHub as daily remote |
| 2026-10-13 | Milestone | **Milestone 1 — done** (AI rules + doc structure). Next is milestone 2 — packaging verify |
| 2026-10-13 | Fix | Next 16 web config: commit `tsconfig` / `next-env.d.ts`; `proxyClientMaxBodySize` (replaces deprecated `middlewareClientMaxBodySize`); `output: export` only when `NODE_ENV=production` so `next dev` rewrites do not warn |
| 2026-10-13 | Decision | Bulk ship workflow: local commits on one topic branch; agent pushes / opens a PR only on **`push`** / **`ship`** / **`bulk ship`** (`.cursor/rules/bulk-ship.mdc`) |
| 2026-10-16 | Fix | Posix `mosaicWave.sh`: `ensurepip` before pip (Debian/Ubuntu venvs often lack pip); document `python3-venv` / `python3-pip` |
| 2026-10-16 | Milestone | Linux posix tarball verified on an Ubuntu test host: unpack, `install.sh`, start after host `python3-venv` / `python3-pip` |
| 2026-10-16 | Fix | Posix `mosaicWave.sh`: honour `MOSAICWAVE_HOST` for uvicorn bind (default `127.0.0.1`) |
| 2026-10-17 | Milestone | Milestone 2 packaging verify deliverables complete: MSI, QPKG x86_64, Linux + macOS posix tarballs. ARM64 QPKG remains milestone 4 |
| 2026-10-17 | Milestone | **Milestone 2 — done** (packaging verify). Next is milestone 3 — backup / restore / export |
| 2026-10-18 | Decision | Milestone order: 3 i18n/l10n, 4 advanced UI (top bar and sidebar), 5 backup / restore / export, 6 ARM64 QPKG |
| 2026-10-19 | Decision | i18n design (`doc/i18n.md`): react-i18next, `en` + `zh-Hant` + `zh-Hans`, `user.locale` on the server, error `code` next to `detail`. Rule `.cursor/rules/i18n.mdc` for `src/` edits |
| 2026-10-19 | Feature | i18n implemented: react-i18next with bundled `en` / `zh-Hant` / `zh-Hans`; Settings language menu saved as `user.locale` (`PATCH /api/v1/me`); API errors carry `code` + `params`; Takeout warnings carry `params`; `npm run i18n-check` before build also checks server codes. Chinese strings are first-pass |
| 2026-10-19 | Milestone | **Milestone 3 — done** (i18n and l10n). Next is milestone 4 — advanced UI (top bar and sidebar) |
| 2026-10-19 | Decision | New milestone 5 — schema maintenance (versioned `library.db` upgrades), ahead of backup / restore so old archives can be upgraded. Backup is now 6, ARM64 QPKG 7 |
| 2026-10-20 | Decision | New milestone 8 — multilingual API: requests carry a language code; responses give translated messages and locale date/time; sync and ordering timestamps stay UTC |
| 2026-10-20 | Decision | Milestone 4 scope: top bar, sidebar (slide-over panel on phones), one view at a time, hash URLs (`#/albums/{id}`; no server fallback needed). Select many, timeline scrubber, search and light theme split out as milestone 9 — gallery tools |
| 2026-10-20 | Work | Milestone 4 built on `feature/advanced-ui`: app shell (top bar, account menu, sidebar, phone panel), hash-routed views, `page.tsx` split into views and hooks; Generate thumbs moved to Activity, Upload to the top bar ([web-ui.md](web-ui.md)) |
| 2026-10-21 | Milestone | **Milestone 4 — done** (advanced UI, PR #24; Chinese strings accepted as shipped). Next is milestone 5 — schema maintenance |
| 2026-10-21 | Decision | `mosaic done` and `milestone N done` status edits reuse the unmerged topic branch or open status PR instead of each opening a PR (`bulk-ship.mdc` § Status edits) |
| 2026-10-21 | Work | Milestone 5 built on `feature/schema-versions`: `library.db` schema v2 in `PRAGMA user_version` + `schema_history`, ordered steps, pre-upgrade copy, newer database refused; replaces `_migrate_schema` ([schema.md](schema.md#schema-versions)) |
| 2026-10-21 | Milestone | **Milestone 5 — done** (schema maintenance, PR #27). Next is milestone 6 — backup / restore / export |
| 2026-10-21 | Work | The 12 tests that always failed on Windows (11 macOS mount/keychain tests, 1 colon-filename test) are skipped on Windows with a reason; Windows now runs 0 failed. [testing.md](testing.md) lists them and how to reproduce and check them on macOS. Branch `fix/skip-platform-tests` |
| 2026-10-23 | Work | Milestone 6 cutover built on `feature/per-library-cutover`: site schema v3, startup split into `accounts/{id}/library.db`, per-request library sessions, jobs/sync on the library DB, grants removed ([per-library-db.md](per-library-db.md)). Share links (PR 3) next |
| 2026-10-24 | Decision | Share links moved out of milestone 6 into new milestone 11 (SaaS, deferred): no value while self-hosted installs are not reachable from the internet |
| 2026-10-24 | Milestone | **Milestone 6 — done** (per-library databases, PRs #37 and #38). Next is milestone 7 — backup / restore / export |
| 2026-10-21 | Work | macOS check of `fix/skip-platform-tests` ([testing.md](testing.md) § Check on macOS): macOS 27.0.1, Python 3.14.7. Full suite 208 passed, 4 skipped (unrelated: 3 Windows-data-dir tests, 1 ffmpeg-not-on-PATH), 0 failed. All 12 previously-Windows-skipped tests run (not skipped) and pass individually. `npm run build` in `src/web` succeeds (`i18n-check` OK); `next-env.d.ts` restored after |


---

Historical checklist, moved here from progress-todo.md when the roadmap was reset. Phase numbers refer to [roadmap-archive.md](roadmap-archive.md).

## Checklist at pause (2026-10-07)

Tick when the **exit criteria** for that item are met. Phase order: [roadmap.md](roadmap.md).

## Phase 0 — Foundation

- [x] System overview, architecture, process, roadmap under `doc/`
- [x] Stack locked (FastAPI, Next static export, SQLite, QPKG **and** standalone)
- [x] Agent onboarding: `index.md` For AI Agents, `status.md`, `mosaicwave-status.mdc`
- [x] Schema + offline sync model: `doc/schema.md`
- [x] Virtual file/blob + multi-platform requirements: `doc/storage.md`
- [x] User authorization model (`user` / `source_grant`) and Takeout hash dedup in schema + takeout docs
- [x] `src/` layout exists (`server/`, `web/`, `qpkg/`) even if empty placeholders

## Phase 1 — Local skeleton

- [x] FastAPI `/api/v1/health` and OpenAPI `/docs`
- [x] FileStore + BlobStore local backends and pytest fakes ([storage.md](storage.md))
- [x] Next.js `output: 'export'`; `next build` succeeds
- [x] Dev `/api` rewrite to uvicorn
- [x] Placeholder page shows health OK/fail

## Phase 2 — Library core + Takeout sample DB

- [x] Server SQLite DDL from [schema.md](schema.md) (UUIDs, `rev`, tombstones, `source.backend` / `root_uri`, `user` / `source_grant`)
- [x] One content source (path/env → LocalFileStore)
- [x] Scan image/video extensions into SQLite via FileStore (skip `*.json`)
- [x] Takeout sidecar parse → `taken_at` / `extra_json`
- [x] Takeout albums → `album` / `album_asset`
- [x] Takeout **dedup**: one `asset` per SHA-256; re-import idempotent; fixture with date+album copies
- [x] `POST /api/v1/import/takeout`
- [x] `GET /api/v1/assets` with cursor pagination
- [x] Web list: filename + date; empty and error states
- [x] Tiny fixture or local extract documented; no personal dumps in git
- [x] Implemented schema + FileStore docs (`schema.md`, `filestore.md`)
- [x] Takeout download inspect: zip parts, oversized files, `metadata.json` ([takeout-dump.md](takeout-dump.md))
- [x] Import reads Takeout zips in place (unzip not required)
- [x] Web folder picker for Takeout path (`GET /api/v1/fs/list`)
- [x] Takeout import runs in the background (`GET /api/v1/import/takeout/status`); incremental commit
- [x] Real Takeout download folder imported and tested (zips in place)

## Phase 3 — Job workflow + audit

- [x] `job` table in SQLite (kind, status, times, input/result, progress)
- [x] Takeout import persists a job (survives API restart)
- [x] `GET /api/v1/jobs` and `GET /api/v1/jobs/{id}`
- [x] Web: jobs list for audit; import progress uses job id
- [x] Optional `job_event` audit log

## Phase 4 — Gallery UX (done)

- [x] Python thumbs into BlobStore; `GET .../thumb`
- [x] Timeline grouping
- [x] Detail + original download
- [x] EXIF `taken_at` with mtime fallback

## Phase 5 — Auth and uploads (done)

- [x] Auth provider: QNAP users on QTS; local hashed users on standalone; stub only before Phase 5
- [x] `source_grant`: member cannot list/read ungranted sources; admin can grant
- [x] Upload into a source folder (write grant)
- [x] Settings: add/remove source and grants

## Phase 6 — Host packaging (QPKG + standalone) (done)

- [x] QDK start/stop, data dir, port; `platform=qnap`
- [x] Python bundled or documented dependency
- [x] Exported web packed into QPKG
- [x] Sideload test: scan a share; survives reboot
- [x] Standalone data dir / bind documented (Windows from Phase 1)

## Phase 7 — Mobile-ready API + sync

- [x] OpenAPI published for list/detail/thumb/file/upload/auth/sync (`/docs`; living spec, not frozen)
- [x] Pagination and error shape stable
- [x] `GET /api/v1/sync/changes` (metadata pull into client replica; albums included; Postman-tested)
- [x] Second client can list, fetch a thumb, and apply a sync pull (pytest replica upsert)
- [x] Postman collection for `/api/v1` (`postman/`; import, not a generated client)

## Phase 8 — Product depth

- [x] Virtual albums beyond Takeout (manual albums)
- [x] One private library per user (no share yet; admin cannot see others’ photos)
- [x] Admin Settings: change library data folder (`config.json`; `MOSAICWAVE_DATA_DIR` wins)
- [x] Takeout push from the client (phone / this device / cloud Files) — dump need not be a host path
- [x] Video playback (skip on a time bar; people never see bytes)
- [x] Windows MSI staging/pack scripts (WinSW service; uninstall leaves ProgramData)
- [x] MSI full UI: Web / API port page (default 8090) + optional Windows service; silent `PORT=` / `INSTALLSERVICE=`
- [x] Album push (client replica writes albums back: `base_rev` on PATCH/DELETE; optional create `id`; simple Postman PATCH tested)
- [x] Share (let another user read/write a library; `source_grant`) — user-tested
- [x] Sync Postman beyond simple PATCH: create-`id`, membership `base_rev`, delete + tombstone pull (collection folder **Sync replica**)
- [x] Linux and macOS packaged install (`publish-posix` / `pack-posix` tarball + `install.sh`; optional systemd user unit / launchd). `publish.cmd` / `pack.cmd` dispatch `msi` / `qpkg` / `posix`. macOS `.app` + `/Library/Application Support` + LaunchDaemon in user test; Linux unpack not user-tested.
- [x] macOS Settings Save folder: copy-then-commit; skip Finder junk and SQLite WAL sidecars; rewrite `library.db` on a local tempfile
- [x] Settings App folder vs Library folder; Save folder can return the library to `{bootstrap}` even when that folder still has `session.key` / leftover `library.db`
- [x] macOS remounts a saved `smb://` library (`data_dir_smb` in `config.json`) at LaunchDaemon start after reboot
- [x] Finder `/Volumes` NAS mounts stay with the Mac user; mosaicWave mounts its own `/Volumes/mosaicWave-…` copy because the LaunchDaemon cannot read the user mount
- [x] UNC / `smb://` path handling documented ([smb-paths.md](smb-paths.md))
- [x] `port-who` / `port-kill` (argument, `MOSAICWAVE_PORT`, `web.port`, MSI registry, QPKG `Web_Port`; packaged default 8090)
- [x] Folder picker lists as this process (debug and installer are system services); does not retry as the GUI user
- [x] macOS LaunchDaemon SMB: unique `/Volumes/mosaicWave-…`; connect `//user:pass@HOST/share` (percent-encode `@` `:` `/`); on success write `[HOST] username=` and System keychain (`-A -U`); remount `//HOST/share`; then library write probe. `data_dir_smb` is host-only (`SessionCreate`; no `user@` in the stored URL)
- [x] Save folder prepares the unique dest (`.DS_Store` / leftover `mosaicWave-*`); mount at the volume, not `{volume}/mosaicWave`
- [x] Save folder keeps the user Mount point; does not unmount a dest another process may be using
- [x] Leftover mount dest: delete Finder junk only; do not stash or delete mosaicWave files
- [x] Settings NAS username/password; `PUT /settings` keeps the password on the mount (not in `config.json`); first Save folder must include the NAS password; nsmb/keychain only after a live credentialed mount
- [x] Settings SMB source + browsable mount point (`data_dir_smb` / `data_dir_mount` kept after Save folder; username/password still nsmb.conf + System keychain)
- [x] Settings SMB split: host / share / folder; dest is `/Volumes` + mount name + folder (not pre-filled)
- [x] Save folder skips `{data_dir}/tmp` (Takeout upload leftovers)
- [x] Takeout device upload / finish do not hold SQLite open across the file stream or dump inspect
- [x] `library.db` stays in the app folder (not on SMB); Save folder moves photos/thumbs only
- [x] Takeout dest names replace SMB-illegal characters (`:` and others); job error keeps the dump relative path
- [x] Boot remount does not rewrite the System keychain when the unique volume is already mounted
- [x] Receiving-push 409 tells the web to Click Cancel upload (FileList cannot resume after reload)
- [x] `GET /thumb` returns a JPEG placeholder when SQLite is locked during import
- [x] Device Takeout `Failed to fetch`: clearer connection-dropped message only (do not move tmp)
- [x] macOS/Linux debug start/stop (`scripts/start.sh` / `stop.sh` / Finder `.command`; ports 8000/3000) like Windows `start.cmd`. Mac debug re-execs `sudo` so the API can `mount_smbfs` under `/Volumes`.
- [x] Save folder NAS keeps the live mount (Settings still shows the share, not `/Library/Application Support/mosaicWave-dev`). User-tested on Mac debug `:3000` / `:8000` (`sudo sh scripts/start.sh`): Takeout import into an SMB-mounted folder succeeded.
- [x] Debug data dir `mosaicWave-dev` (macOS `/Library/Application Support/mosaicWave-dev`, Linux `~/.local/share/mosaicWave-dev`; does not share the packaged library)
- [ ] ARM64 QPKG — pack still emits `arm_64`. TS-431 (ARMv7 / QTS 4.3.6) is **not** that arch and cannot run QTS 5; install correctly rejected. Sideload on a QTS 5 ARM64 NAS still open.
- [x] `wipe` (renamed from `init-db`/`init-data`): no `--data-dir` (always this app's own folder, no override footgun); no flags = wipes both DB + `libraries/`+`blobs/`; `--db` / `--storage` alone wipes just one
- [x] `wipe` utility shipped in every package: `wipe.cmd` (MSI), standalone `wipe.sh` + `mosaicWave.sh wipe` (posix tarball + QPKG) — not just the debug scripts

## Phase 9 — Backup / restore / export

- [ ] Backup / restore / export (library archive of SQLite + FileStore + thumbs; not sync JSON)
| 2026-10-26 | Work | Split backups (milestone 7 PR 5): a set of zips with an all-parts check; a file bigger than a part (a long video, a very large database) is copied beside the zips as `-NNN.big` with its size and SHA-256 in the manifests, not cut; what counts against a part is the size a file takes in a zip (raw for media, deflated for databases) |
| 2026-10-26 | Decision | Every time is stored in UTC, in databases and files; the time zone is chosen only when a time is shown to a person. Backup zip entries are written in UTC with an exact extended timestamp (they were local time, which restore read back shifted by the zone). Display time zone setting goes with milestone 8 |
| 2026-10-27 | Milestone | **Milestones 7 and 12 — done** (backup / restore / export in five PRs, and maintenance mode). Next is milestone 8 — multilingual API |
| 2026-10-27 | Decision | Milestone 8 response language: a request names it only with the `X-MosaicWave-Language` header or `?lang=` (never `Accept-Language`, which browsers send on their own); a supported value, then `user.locale`, then `en`; never saved. The server renders `detail` from a catalog generated from the web `errors.json` (one place the texts are written) |
| 2026-10-27 | Work | Milestone 8 PR 1 (response language): `mosaicwave/i18n.py`, `LanguageMiddleware` (`Content-Language`, `Vary`), translated `detail` in the error handlers, `auth/status.locales`, `PATCH /me` tag normalization, `npm run sync-locales` + stale check in `i18n-check`, web header on every request, tests in `tests/test_api_language.py` |
| 2026-10-27 | Work | Merged milestone 8 PR 1 ([#47](https://github.com/yun-innovation/mosaicWave/pull/47), squash `8faf62b` on `main`). Next: PR 2 job text and warnings on branch `feature/api-job-language` |
| 2026-11-08 | Work | Milestone 8 PR 2 (job text): `mosaicwave/jobtext.py` (`jt`, `failure`, `set_error`, `set_current`, `add_event`, warning sentence recognition); schema step 4 adds `job.error_code/error_params/current_code/current_params` and `job_event.code/params`; every job line in `importjob.py` is a code + params, rendered in the response language when read; Takeout, backup and export warnings follow; tests in `tests/test_job_language.py` |
| 2026-11-08 | Work | Milestone 8 PR 3 (display time zone): `user.time_zone` (schema step 5), `PATCH /me` `time_zone` checked against IANA names (`mosaicwave/timezone.py`, `tzdata` dependency, `400 invalid_time_zone`), web `TimeZoneSelect` in Settings only, `user.use_dst` (schema step 6; summer time is off by default, a zone is held at its standard offset until the user turns it on), `format.ts` formats and groups days in the chosen zone (stored and sent times stay UTC); tests in `tests/test_time_zone.py`; `GET /time-zones` gives the picker its list; decision: no saved zone means UTC (not the device's or the server's zone) |
| 2026-11-08 | Work | Merged milestone 8 PR 3 ([#49](https://github.com/yun-innovation/mosaicWave/pull/49), squash `938f939` on `main`). Milestone 8 done (user said `milestone 8 done`). Next: milestone 9 gallery tools |
| 2026-11-08 | Decision | New milestone 14 (iOS and Android clients, planned after 9), in a separate repository `mosaicWave-mobile`; this repo publishes the OpenAPI schema and the endpoints the apps need. Roadmap Current line corrected to milestone 9 |
| 2026-11-08 | Work | Milestone 9 plan: four PRs in this order: 1 light theme, 2 timeline scrubber, 3 search (new API), 4 select many; each designs its docs inside its own PR. PR 1 on `feature/gallery-tools`: every colour in `globals.css` is a CSS variable, dark default plus light theme, Settings Theme select (Dark / Light / Follow this device), choice kept per browser in `localStorage`, boot script avoids a flash (`theme.ts`, `ThemeSelect.tsx`) |
| 2026-11-08 | Work | Merged milestone 9 PR 1 ([#52](https://github.com/yun-innovation/mosaicWave/pull/52), squash `24514c1`). PR 2 timeline scrubber on `feature/timeline-scrubber`: `GET /assets/months` (month counts + undated, grouped in the user's zone: `time_zone` / `use_dst` default to the account's saved values), `GET /assets?before=` (start the list at an instant), `TimelineScrubber.tsx` rail with drag, keys and a current-month dot; a jump restarts the list at that month with a Back to newest line; tests in `tests/test_timeline.py` |
| 2026-11-08 | Work | UTC audit of Takeout, backup / restore and export (`tests/test_utc_contract.py`, runs in Pacific/Auckland on Linux). Fixed: job, job event, album and source times were naive ISO strings without a `Z` (now `iso_utc`); export zip entries now carry the exact UTC second (new `ziptime.py`, shared with backups) and Takeout zip reading honours it. Known limit documented: EXIF `DateTimeOriginal` has no zone and is read as UTC |
| 2026-11-08 | Work | EXIF capture time: `OffsetTimeOriginal` / `OffsetTimeDigitized` / `OffsetTime` make the instant exact; tags are now read from the Exif sub-IFD (the old reader only looked at the top-level table, so normal camera JPEGs fell back to the file time); a rescan corrects older assets; tests in `tests/test_exif_time.py` |
| 2026-11-08 | Work | Session end: `feature/timeline-scrubber` holds the scrubber, the zone-aware months, the UTC audit and the EXIF fix (commits through `c6143bf`), not yet pushed. Not checked in a browser: light theme, scrubber drag and keys. Next: `ship` PR, then milestone 9 PR 3 (search) |
| 2026-11-08 | Work | Milestone 9 PR 3: search. `GET /assets` takes `q` (path contains text, any case, LIKE wildcards escaped), `taken_from` (inclusive) and `taken_to` (exclusive); filters hold on every page; undated photos never match a date range. Web: search row with From/To calendar days in the display zone (`dateRangeInstants`); scrubber hidden while searching. `tests/test_search.py` (6). |
| 2026-11-09 | Work | Milestone 9 PR 4: select many. Select mode in the photo list (pick, day pick, select all shown), bar with add to album (chunks of 200), remove from album, export by ids (`POST /me/exports` `asset_ids`). No new API. Not checked in a browser. |
| 2026-11-09 | Milestone | Milestone 9 done (gallery tools: #52 light theme, #53 timeline scrubber + UTC audit, #54 search + album filter, #55 select many). Not checked in a browser: light theme, scrubber drag and keys, search row, selection bar. Next: milestone 14 (mobile clients, separate repo). |
| 2026-11-10 | Work | Created the private GitHub repo `yun-innovation/mosaicWave-mobile` (working copy `D:\mosaicWave\mw.mobile`) with a README and `.gitignore`. |
| 2026-11-10 | Decision | Milestone 14: Flutter for both apps; private GitHub repo `mosaicWave-mobile` first; browse before upload; design note `doc/mobile.md` (app sign-in by bearer header, published OpenAPI, resumable upload as later PRs). |
| 2026-11-10 | Work | Milestone 14 step C: `openapi/openapi.json` published from the code (`python -m mosaicwave.openapi_export`, `--check`); `tests/test_openapi_file.py` fails CI when an API change did not update it. |
| 2026-11-10 | Work | Milestone 14 step D: app sign-in. `Authorization: Bearer <signed session value>` accepted next to the cookie (header wins, a bad bearer is not rescued by the cookie); `POST /auth/login` with `token: true` returns `session_token` and sets no cookie; `POST /auth/refresh`; app token 90 days, cookie 14 days; no per-session revoke (stateless signed value). `tests/test_app_token.py`. |
| 2026-11-10 | Decision | Milestone 14 step D revised: sessions are **stored** (`user_session`, site schema step 7, plus `site_setting`) so they can be listed and revoked per device (`/me/sessions`), and the lifetimes are admin settings (`/settings/sessions`, default browser 14 / app 90 days, 1 to 365). Replaces the stateless signed value. Older sign-ins stop working at the upgrade. Settings → Signed-in devices. |
| 2026-11-10 | Work | Milestone 14 step 3 (server discovery): `GET /auth/status` also answers `server_version`, `api_version` and `min_app_version` (`MIN_APP_VERSION`, raised only with a breaking `/api/v1` change). |
| 2026-11-10 | Decision | Milestone 14 step G proposed in `doc/mobile.md` § Upload design: tus-shaped `/uploads` (check by hash, create idempotent per hash, HEAD/PATCH with `Upload-Offset`, hash verified on the last byte, finish into `Uploads/{year}`), staging in `tmp/uploads/{user}` with no schema step, 7-day clean-up. Decided with the owner: a removed photo is not uploaded again (refine after the Flutter client works); the uploading device is not tracked, so no device album and everything goes to `Uploads/{year}`.a file whose EXIF does not name the device goes into an album named after the uploading device. |
| 2026-11-10 | Work | Milestone 14 PR 7: `DELETE /assets/{id}` (own folder library only): deletes the original and thumbnails, removes it from albums, keeps the row as a tombstone with `content_hash` (hashed first when the scan stored none). Viewer Delete and selection-bar Delete (confirm; permanent, no trash). `tests/test_asset_delete.py` (6). |
| 2026-11-10 | Work | Milestone 14 PR 8: `/api/v1/uploads` (check, create, HEAD/GET/PATCH/DELETE). Staged in `data/tmp/uploads/{user}/{id}.part` + `.json` (no schema step), 7-day clean-up at start-up and at create; the last byte verifies SHA-256 and files the photo under `Uploads/{year}/`. Error codes in 3 languages, openapi and Postman updated. `tests/test_uploads.py` (14). |
| 2026-11-19 | Work | Debug scripts no longer expose the web dev server on VPN or LAN addresses (`next dev --hostname 127.0.0.1`); `MOSAICWAVE_DEV_HOST` picks the address the debug API binds (default `127.0.0.1`, warning for `0.0.0.0`), and the web dev proxy follows it. For testing the app from a phone. |
| 2026-11-24 | Work | Upgrade fixes (#67), found on a NAS, a Windows PC and a Linux VM: an upgraded install keeps its Python environment, so a dependency added later (`tzdata`) was never installed and the QNAP time zone picker showed only `UTC`; QPKG, posix and MSI now save `requirements.txt` after a good pip install and run pip again when it differs (MSI runs pip through the venv, warns instead of failing offline); a same-version MSI reinstall replaces the old install (`AllowSameVersionUpgrades`); WinSW 2.12 crashed on stop with `stopparentprocessfirst=true` (first start after install or repair failed), now `false`. Decision: Linux and macOS listen on `127.0.0.1` by default, so a public host sets `MOSAICWAVE_HOST=0.0.0.0` behind TLS. Server identity proposal drafted on `docs/server-id-proposal`, not merged |
| 2026-11-26 | Work | Server identity (#69): site schema step 8 writes `server_id` (UUID, moves with the data) and `data_epoch` into `site_setting`; `instance_id` is the file `instance.id` beside `session.key` (never archived). `GET /auth/status` returns all three. A site restore asks whether the server replaces the original (keep the id) or runs next to it (new id, the default): `keep_site_id` on the API, a choice on the Backup page, `--keep-site-id` offline; every restore raises `data_epoch`. `POST /site/id/reset` and **Make this a new server** on the Server page. Applying a restore retries moving the old data aside for 10 seconds on WinError 32 and says to close database tools (found when a database browser held `library.db`). Decisions: `data_epoch` stays off `/me`; default is a new id. `tests/test_identity.py` (13). |
| 2026-11-27 | Work | Web: **Photos per load** in Settings (50, 100 or 200, default 100, the same as the mobile app), kept in this browser's localStorage like the theme; the gallery uses it as the GET /assets limit instead of a fixed 50 (PageSizeSelect.tsx, pageSize.ts). |
| 2026-11-30 | Work | Debug servers (`MOSAICWAVE_PROFILE=dev`) save the bind choice **All interfaces** in `config.json` on first start when none is saved, so a phone on the LAN can reach the dev API; the admin Server page shows it as a normal saved setting, an existing choice is never overwritten, packaged installs are unchanged, and `wipe` leaves `config.json` alone. 5 tests in `tests/test_bind.py`. |
| 2026-11-30 | Work | `wipe` now also deletes the maintenance leftovers (`data-dir-move.json`, `library-swap-*.json`, `restore-pending.json`, `restore-result.json`, `before-restore/`, `.restore-staging-*`) so the result looks like a new install; it still keeps `config.json`, `session.key`, `instance.id`, `web.port` and offline-restore safety copies (the rule is in `doc/schema.md`). A wiped server gets a new `server_id` and `data_epoch` 1. `doc/mobile.md` gains the app rules for a reset or replaced server (upload ledger per server, ask before uploading, never delete a phone photo on the ledger's word). 4 new tests in `tests/test_wipe.py`. |
| 2026-12-01 | Work | The folder that holds `config.json`, the session key and the databases is now called the **app data folder** (it was "app folder") on the admin Server page (English, zh-Hant, zh-Hans), in the SMB error messages, the dev script output, the Postman descriptions and the docs; no behaviour change. |
| 2026-11-27 | Work | Found on a NAS: thumbnails and previews failed because a library database still named an old data folder (source.root_uri was an absolute host path that a past move or restore had left stale); the server hid it by saving a placeholder and answering 200. A user's own library is now stored portable, `mw-data:libraries/{user_id}`, and resolved against the current data folder (`ownership.source_root`), so it cannot go stale; backup and restore keep it portable. No schema step: existing absolute paths keep working. |
| 2026-12-02 | Work | Portable library path: a users own library is stored as mw-data:libraries/{user_id} and resolved against the current data folder, so a past move or restore cannot leave thumbnails and previews broken; no schema step; confirmed after a database reset. Same branch: doc/qpkg.md renamed to doc/deployment.md, doc/nginx-ubuntu.md (Ubuntu reverse proxy; do not listen on 8090), Windows QPKG and posix builds ship wipe.sh, and wipe.sh runs through sh when the execute bit is missing. Still open: a really missing original keeps getting a placeholder and a new 	humb_rev with no log line. |
| 2026-12-17 | Work | QNAP sign-in with a wrong password: QTS holds back every failed sign-in about 4 s, but the server waited only 2 s per call, retried every host, a plain password and the direct CGI, then answered `503 qnap_auth_unavailable` ("not reachable") after about 26 s. The password check now waits up to 12 s, a reply of not passed is final (`401 invalid_credentials`, about 4 s), the working CGI address is remembered, and the unreachable message is a plain sentence in `en`, `zh-Hant` and `zh-Hans`. Confirmed on a NAS. Dropped: the plain-password retry after a base64 reject. |
| 2026-12-17 | Work | Next.js upgraded from 16.4.6 to 16.5.2 (security update) in `src/web`; the lock file also gains the platform packages that Next now ships for image handling. Static export builds. |
| 2026-12-17 | Work | Build scripts re-run `npm install` when `package-lock.json` changed: after a pull with a new Next.js, `publish-*` kept the old `node_modules` and built with 16.4.6. A stamp file in `node_modules` records the last good install; the same idea as the pip rule for `requirements.txt`. |
| 2026-12-17 | Work | `src/web/next-env.d.ts` untracked and added to `.gitignore`: `next dev` and `next build` rewrite it between two forms, so every build left a modified file that had to be restored by hand. Next creates it on the first run; the October 2026 decision to commit it is reversed. |
| 2026-12-20 | Work | Reviewing the Members page showed that accounts do not survive a move between QNAP and standalone: a restore does not check the platform, QNAP accounts have no stored password, a QNAP archive on a standalone server leaves nobody who can sign in, a standalone archive on a QNAP leaves no admin, and a renamed QNAP user gets a new empty library. Written down as planned milestone 15 (ccounts-and-platforms.md); nothing fixed, the Sign-in column was dropped from the Members table |
| 2026-12-19 | Work | QPKG upgrade checked on a real NAS: upgraded to the latest server version (schema step 8), and the iPhone app signed in to it |
| 2026-12-20 | Work | Admin Members page: a table of accounts (username, display name, role) and the add-member form, moved off the Server page; new members strings in en, zh-Hant, zh-Hans |
| 2026-12-20 | Work | Backup page: the restore section shows only the maintenance notice and its link until maintenance mode is on; the source form appears once it is |
| 2026-12-20 | Work | Every restore and Make this a new server ends every sign-in; a new server needs maintenance mode and the web goes to the sign-in form after it; Move library, Network and Make this a new server show their forms only while maintenance is on; a running site restore is named as such; Discard marks the staging job cancelled and Activity no longer calls a staged restore done. Docs: the same server id on several servers cannot be detected; event log planned as milestone 16 |
| 2026-12-25 | Work | Delete and list freshness: a library change is saved before the answer is sent (a list reload right after a delete or upload saw the old list on a QNAP); a locked file answers 409 instead of 500; originals are read chunk by chunk so a paused player does not block deleting; FastAPI 0.121 or newer |
| 2026-12-26 | Work | An upload chunk cut off by the client is logged as an info line and answered with the kept offset, not an error with a traceback |
| 2026-12-26 | Work | Timeline scrubber: a month jump starts at the newest photo of the chosen month; it started one month early |
| 2026-12-26 | Work | Web timeline scrubber: after a jump to a month, scrolling up loads the newer months above it (taken_from and taken_to per month, scroll position kept); the Showing and Back to newest line is removed |
| 2026-12-26 | Decision | Milestone 17 added (planned, later; scope only): photo details (EXIF) shown read-only, in three steps (server endpoint, web panel, mobile sheet); fields and open questions in `doc/exif.md` |
| 2026-12-26 | Work | Web: deleting photos or removing them from an album keeps the page where it is (the deleted ids are dropped from the loaded list) instead of reloading from the scrubber's month; `SelectionBar` and `AssetViewer` report the ids that were removed |

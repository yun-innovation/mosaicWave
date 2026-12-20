# Status

**Updated:** 2026-12-20  
**Keep in sync with:** [`.cursor/rules/mosaicwave-status.mdc`](../.cursor/rules/mosaicwave-status.mdc) (same date, same next step).

Short onboarding snapshot for agents. **Session start:** always read [index.md](index.md) first (For AI Agents + Planning). Names: [naming.md](naming.md).

## Now

**v0.1.1 published** (GitHub pre-release with MSI, QPKG x86_64, posix tarball, `SHA256SUMS.txt`). Repo: https://github.com/yun-innovation/mosaicWave. License FSL-1.1-Apache-2.0. Never work on `main`: branch, push, PR, squash-merge ([process.md](process.md)). Roadmap uses **ordered milestones** ([roadmap.md](roadmap.md)); old Phase 0–9 plan: [roadmap-archive.md](roadmap-archive.md).

**Milestone 1 — done.** **Milestone 2 — done** (packaging verify: MSI, QPKG x86_64, Linux + macOS posix tarballs). **Milestone 3 — done** (i18n and l10n: `en`, `zh-Hant`, `zh-Hans`; [i18n.md](i18n.md)). **Milestone 4 — done** (advanced UI: top bar, sidebar, hash-routed views; [web-ui.md](web-ui.md)). **Milestone 5 — done** (schema maintenance: `library.db` schema v2, ordered upgrade steps; [schema.md § Schema versions](schema.md#schema-versions)). **Milestone 6 — done** (per-library databases: one SQLite file per user in `accounts/{user_id}/library.db`, site schema v3, grants removed; [per-library-db.md](per-library-db.md)). **Milestone 7 — done** (backup / restore / export: site and per-library backups, online restore, export, split backups; [backup.md](backup.md)). **Milestone 8 — done** (multilingual API: response language, translated job text and warnings, display time zone with summer-time switch; [i18n.md](i18n.md)). **Milestone 9 — done** (gallery tools: light theme, timeline scrubber, search, select many; `doc/web-ui.md`). **Milestone 12 — done** (maintenance mode; [maintenance.md](maintenance.md)). **Milestone 13 — done** (protected Move library: maintenance gate, cancellable job, verified copy, crash journal; [maintenance.md](maintenance.md#move-library-under-maintenance-milestone-13)). New UI strings must follow `.cursor/rules/i18n.mdc`.

## Next

Next is **milestone 14** (iOS and Android clients, Flutter, separate private repo `mosaicWave-mobile`; design note [mobile.md](mobile.md) #57, `openapi/openapi.json` #58, app sign-in with stored sessions #59, server discovery #60, upload design #61; `DELETE /assets/{id}` #62; the `/uploads` endpoints #63; the server's bind address and port are set on the admin Server page (Network section, maintenance mode, [deployment.md § Bind address](deployment.md#bind-address), #65; Linux and macOS listen on `127.0.0.1` unless `MOSAICWAVE_HOST` or that setting says otherwise, so a public host needs `0.0.0.0` behind TLS); Next.js is upgraded to 16.5.2 (#66, then the security update); upgrade fixes (#67): pip re-runs when `requirements.txt` changed since the last good install (QPKG, posix, MSI), a same-version MSI reinstall replaces the old one, and the Windows service stops children first. The Flutter skeleton is merged in `mosaicWave-mobile` and was tested on an iPhone and an Android phone against the dev API; the server identity is merged (#69: `server_id`, `instance_id`, `data_epoch` in `/auth/status`, schema step 8, a restore choice "replaces the original" or "runs next to it" with a new id by default, `POST /site/id/reset`, [mobile.md § Server identity](mobile.md#server-identity)); next: key servers, sessions and caches by `server_id` in the app, then browse in the app; the QPKG upgrade to schema step 8 was checked on a real NAS and an iPhone signs in to it). A debug server (`MOSAICWAVE_PROFILE=dev`) saves **All interfaces** as its bind address on first start, so a phone on the LAN can reach it (`doc/deployment.md` Bind address); packaged installs keep their defaults. `wipe` also removes the restore, library-swap and data-folder-move leftovers and keeps configuration and identity (`config.json`, `session.key`, `instance.id`; rule in `doc/schema.md`); a wiped server is a new server to the apps, and the rules for what the app does then are in `doc/mobile.md` (After a reset or replaced server). The Server page and the docs now call the folder that holds `config.json`, the session key and the databases the **app data folder** (it was "app folder"; in Chinese 應用程式資料目錄 and 应用程序数据目录). Since then: the web has an eye button on password fields (#70) and a **Photos per load** setting in Settings, 50/100/200, default 100, kept in the browser (#71). a user's own library is stored as `mw-data:libraries/{user_id}` and resolved against the current data folder ([#75](https://github.com/yun-innovation/mosaicWave/pull/75)), because a NAS library database still named an old data folder and every thumbnail and preview failed (the server hid it behind a placeholder and `200`); no schema step, old absolute paths still work; confirmed after a database reset. `doc/qpkg.md` is renamed to `doc/deployment.md`; `doc/nginx-ubuntu.md` is a short Ubuntu reverse-proxy guide (do not let nginx listen on 8090). Windows builds of the QPKG and posix packages now include `wipe.sh`, and `wipe.sh` runs `mosaicWave.sh` through `sh` so a tarball that lost its execute bits still works. A wrong QNAP password now answers `401` ("Wrong username or password.") in about 4 s, the NAS's own failed-sign-in delay; before, the server timed out after 2 s, retried everything and showed "not reachable" after about 26 s (`doc/deployment.md`). The publish and dev start scripts re-run `npm install` when `package-lock.json` changed since the last good install (stamp in `node_modules`; `doc/deployment.md`). `src/web/next-env.d.ts` is no longer committed; Next generates it and it is git-ignored, so builds no longer leave a modified file (`doc/testing.md`). On the Backup page the restore section shows only a notice with a link to Maintenance until maintenance mode is on; the source form appears once it is. The admin **Members** page (`#/members`, after Server in the sidebar, hidden in maintenance mode) holds the table of accounts (username, display name, role) and the add-member form, moved off the Server page; strings are in the new `members` namespace (`doc/web-ui.md`). **Milestone 15 (planned, later; understood, not fixed):** accounts across platforms. An account is `(provider, username)` and the library hangs off it, so moving between QNAP and standalone loses accounts (a restore does not check the platform; a QNAP archive on a standalone server leaves nobody who can sign in; a standalone archive on a QNAP leaves no admin; a renamed QNAP user gets a new empty library). A new design is needed (account plus login methods, verified linking, room for third-party sign-in, multi-factor and the whole account feature list); problem, pro and con, requirements and options are in `doc/accounts-and-platforms.md`. Nothing is built or decided. Making this a new server and every restore now end every sign-in, and a new server needs maintenance mode; Move library, Network and Make this a new server show their forms only while maintenance is on; a running site restore is named as such; Discard marks the staging job cancelled. The same server id on several servers or databases cannot be prevented or detected today (`doc/mobile.md`). **Milestone 16 (planned, later; scope only):** an event log in Activity for backup, restore, id reset and the like (`doc/event-log.md`). Still open: a photo whose original is really missing keeps getting a placeholder and a new `thumb_rev` on every visit, with no log line. 10 ARM64 QPKG is **frozen** (no ARM hardware) and 11 share links (SaaS) is **deferred**; both are skipped.

## Constraints

- **Multi-platform:** same Python app on QNAP (QPKG), Windows, Linux, and macOS. QPKG is packaging, not the only runtime
- **Python only** as product runtime (no Node, no Mongo daemon)
- Next.js **static export**; TypeScript compiles on the build machine
- **SQLite** for index and later albums
- One **`/api/v1`** for web and mobile
- Originals via **FileStore**; thumbs via **BlobStore**. On Windows MSI: `%PROGRAMDATA%\mosaicWave`; local debug: `%PROGRAMDATA%\mosaicWave-dev`. QNAP `{volume}/.mosaicWave` (survives QPKG Remove); Linux packaged `~/.local/share/mosaicWave`; Linux debug `~/.local/share/mosaicWave-dev`; macOS packaged `/Library/Application Support/mosaicWave`; macOS debug `/Library/Application Support/mosaicWave-dev`. The admin Server page can move the folder (`config.json`). `MOSAICWAVE_DATA_DIR` wins (QPKG sets it). No Google Photos Library/Picker full-library sync
- **Auth:** QNAP users on QTS; local hashed users on standalone (`local_credential`)
- **Authorization:** one private library per user (`source.owner_user_id`) in its own SQLite file (`accounts/{user_id}/library.db`). Admin does not see others’ photos; sharing returns as share links (milestone 11, deferred)
- **Takeout:** ingest unique files into the caller’s library (`{data_dir}/libraries/{user_id}`); dump may be deleted after import
- Client **offline** = replica of metadata/thumbs; originals stay in FileStore; sync **pull** is `GET /api/v1/sync/changes`. Album **push** is `POST`/`PATCH`/`DELETE /albums` with `base_rev`
- **Milestone complete:** only **`milestone N done`**. Wrap-up (`mosaic done`) does not mark a milestone done

## Read on demand

| Task | Document |
| --- | --- |
| What we are building | [system-overview.md](system-overview.md) |
| How it is split | [architecture.md](architecture.md) |
| Web UI layout / views / URLs | [web-ui.md](web-ui.md) |
| Product / path names | [naming.md](naming.md) |
| Virtual file / blob | [storage.md](storage.md) |
| UNC / `smb://` paths | [smb-paths.md](smb-paths.md) |
| FileStore (originals I/O) | [filestore.md](filestore.md) |
| FileStore later (BYO cloud) | [filestore-later.md](filestore-later.md) |
| How we work | [process.md](process.md) |
| Roadmap (milestones) | [roadmap.md](roadmap.md) |
| Checklists | [progress-todo.md](progress-todo.md) |
| Dated log | [progress-archive.md](progress-archive.md) |
| Takeout import | [takeout.md](takeout.md) |
| Takeout dump (zips / oversized) | [takeout-dump.md](takeout-dump.md) |
| Job workflow / audit | [workflow.md](workflow.md) |
| Schema / `library.db` | [schema.md](schema.md) |
| Deployment (QPKG, MSI, posix, nginx) | [deployment.md](deployment.md) |
| How to run locally | [README.md](README.md) |
| Postman `/api/v1` tests | [`postman/`](../postman/mosaicwave.postman_collection.json) |

# Process

How we work from idea to a running host (standalone or QPKG). Architecture is in [architecture.md](architecture.md); ordered milestones are in [roadmap.md](roadmap.md). Names: [naming.md](naming.md). Storage rules: [storage.md](storage.md).

## Principles

1. **API first.** If the web UI needs data, define or extend OpenAPI, then implement FastAPI, then the UI.
2. **PC first, QNAP when needed.** Prove a feature on standalone Windows (Python + Next), then package for QNAP. Linux standalone uses the same Python.
3. **Docs follow decisions.** If we change stack or product scope, update `doc/` in the same change. Session start/end for agents: [index.md](index.md) **For AI Agents**.
4. **One repo.** `src/` and `doc/` live together. GitHub `origin` (`yun-innovation/mosaicWave`) is the daily remote.
5. **No Node as product runtime.** Next.js is a build-time tool. Do not add a Node service “just for convenience” on QNAP, Windows, or Linux.
6. **No extra database server.** Photo metadata and albums live in **SQLite** inside the Python app. Do not add MongoDB/PostgreSQL “for flexibility.”
7. **Storage only through FileStore/BlobStore.** Do not `open()` library files in scan, Takeout, media, or thumb code. FileStore reference: [filestore.md](filestore.md).
8. **No personal lab details in the tree.** Docs, tests, and UI examples use fictional `fileserver` / `nasuser`. Do not commit NAS hostnames, personal usernames, emails, session secrets, or real library counts.

## Roles of folders

| Path | Owner | Change when |
| --- | --- | --- |
| `doc/` | Product and architecture | Scope, process, or roadmap changes |
| `src/server/` | Python API, indexer, **storage module** | Backend behavior |
| `src/web/` | Next.js | UI only; must keep using `/api/v1` |
| `src/qpkg/` | Install/start/stop | QNAP packaging, ports, QTS integration |

## Development loop

```mermaid
flowchart LR
  A[Issue or roadmap item] --> B[API sketch if data]
  B --> C[FastAPI + tests]
  C --> D[Next.js UI]
  D --> E[Local browser check]
  E --> F{Needs NAS?}
  F -->|No| G[PR / merge]
  F -->|Yes| H[QPKG build on NAS]
  H --> G
```

### Daily local work

1. Run FastAPI (reload).
2. Run Next.js dev server with `/api` proxied.
3. Exercise the flow in the browser (list, empty, error—not only the happy path), or the same `/api/v1` calls in Postman (`postman/`).
4. Keep web types aligned with OpenAPI by hand. Do not generate a client.

### Before calling a feature done

- Works against the API (not mocked-only).
- Empty library and failed scan/auth are visible in the UI.
- No new Next server-only feature that static export cannot build.

## Git and review

- **Never work on `main`.** It is protected and always releasable. `git switch main`, `git pull`, then `git switch -c <type>/<topic>` **before** editing.
- **Branch names:** `feature/<topic>`, `fix/<topic>`, `docs/<topic>`, `build/<topic>`. Dependabot branches keep their own names.
- **Bulk ship (default):** stay on one topic branch; **commit locally**. Do **not** push or open a PR after every small edit. Owner commands:
  - **`push`** — upload the branch only.
  - **`PR`** / **`ship`** / **`bulk ship`** — push (if needed) and open **one** PR for the whole branch (all local commits since `main`). Prefer GitHub CLI `gh pr create` when available and logged in; otherwise use the GitHub web “open a pull request” link.
- **Merge via PR on GitHub:** **Squash and merge**, delete the branch, then `git pull` on `main`. History stays linear.
- **CI:** `.github/workflows/ci.yml` runs `pytest` (Ubuntu, Python 3.12) and `npm run build` (Node 22) on every pull request, Dependabot's included. The `main` ruleset requires both checks (`server`, `web`) to pass before merging and has no bypass list. CI does not cover the UI, so look at the browser after a Next or React bump. To run the same checks by hand see [testing.md](testing.md).
- **Dependabot:** checks weekly but waits 28 days after a release (`cooldown`), skips patch releases, groups all npm updates into one PR and all pip updates into one PR, and keeps at most 2 open per ecosystem. Security updates are not affected by these settings: **Dependabot security updates are enabled** for the repo, so an advisory opens a PR even for a patch release (no cooldown, no patch-ignore). Check `npm audit` in `src/web` when `next dev` prints a security warning.
- **Commit messages:** Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `build:`, `test:`), imperative, summary under 72 characters. Focus on **why** (e.g. `feat: add cursor pagination so the timeline can scroll`).
- **Identity:** commit with the GitHub no-reply address (`git config user.email`), because GitHub blocks pushes that expose a private email.
- **Milestones:** only the owner's `milestone N done` message marks a milestone. A commit message never does. Wrap-up (`mosaic done`) is not a gate.
- **Status edits ride one PR:** `mosaic done` and `milestone N done` commit to the unmerged topic branch (or the open status PR's branch), not a new branch each. A new `docs/status-<topic>` branch only when everything is merged ([bulk-ship.mdc](../.cursor/rules/bulk-ship.mdc) § Status edits).
- **Tags and releases:** `vMAJOR.MINOR.PATCH`, protected. Build installers from a clean checkout of the tag and attach them to a GitHub Release. No binaries in git.
- Commit when asked or at a coherent checkpoint; do not commit secrets (`.env`, NAS passwords, certificates).
- Prefer small PRs: API slice, then UI slice, rather than a giant QPKG dump. Agent rule: [`.cursor/rules/bulk-ship.mdc`](../.cursor/rules/bulk-ship.mdc).

## Versioning

- **API:** URL prefix `/api/v1`. Breaking changes add `v2` or a compatibility window; do not silently break mobile later.
- **QPKG:** version in `qpkg.cfg` matches a release tag when we start shipping packages.
- **Web:** the exported assets are always built from the same git revision as the server they ship with.

## Testing

| Layer | v1 expectation |
| --- | --- |
| Python | pytest for API, **storage module**, and indexer (virtual paths, jail, EXIF fallbacks, pagination) |
| Web | Manual browser pass on changed flows; add component tests when UI stabilizes |
| API contract | `openapi/openapi.json` (generated; `cd src/server; python -m mosaicwave.openapi_export` after any route, parameter or model change; CI fails when stale) |
| API (manual) | Postman: import `postman/mosaicwave.postman_collection.json` |
| QPKG | Install, start, stop, restart on at least one QTS/QuTS box; web UI loads; API health |
| Standalone | Same API/UI checks on Windows (and later Linux) with a local data dir |

We do not treat “it compiled” as host verification.

## QPKG release process (Phase 6)

1. `scripts/publish.cmd qpkg` (or `publish-qpkg`): `next build`, copy export + `mosaicwave/` into `dist/qpkg/mosaicWave/`.
2. Once: `.\scripts\get-qdk.cmd` → `tools\qdk_*.deb`, then `apt-get install` that file in **WSL** ([deployment.md](deployment.md)).
3. `scripts/pack.cmd qpkg` (or `pack-qpkg`): runs `qbuild` (via WSL on this PC) for **x86_64 and arm_64**. Pass an arch to pack only that platform. Or pack on the NAS after installing the QDK QPKG.
4. Sideload the `.qpkg` that matches the NAS CPU in App Center; confirm start/stop/reboot and a scan of a sample share.
5. Only then consider App Center / internal distribution.

Python 3.12+ is a documented NAS dependency (venv on first start), not a bundled interpreter in v1. Intel and ARM QPKGs share the same payload; pip wheels are per-CPU on the NAS. Without ARM QTS hardware: Docker `--platform linux/arm64` can pytest wheels only ([deployment.md](deployment.md)); it is not an App Center test.

## Windows MSI (standalone)

Same Python app as `MOSAICWAVE_WEB_ROOT` one-process serve. Staging and pack live next to the QPKG scripts.

1. `scripts/publish.cmd msi` (or `publish-msi`): `next build`, copy export + `mosaicwave/` + service scripts into `dist/msi/mosaicWave/`.
2. Once: `.\scripts\get-winsw.cmd` → `tools\WinSW-x64.exe`; `dotnet tool install --global wix`. WiX 7: `wix eula accept wix7` (or rely on `pack-msi` `--acceptEula`).
3. `scripts/pack.cmd msi` (or `pack-msi`): WiX → `dist/msi/mosaicWave_0.1.1_x64.msi`.
4. Administrator: `.\scripts\install-msi.cmd` (optional port argument). Full UI: Web / API port and Windows service (first page). Start Menu + desktop shortcuts open `http://127.0.0.1:<port>/`. Confirm **Create admin**.
5. Uninstall does **not** delete `%PROGRAMDATA%\mosaicWave`.

Python 3.10+ on the target PC is a documented dependency (venv on first service start), not bundled in the MSI v1.

## Linux / macOS tarball (standalone)

Same app as MSI. Staging and pack:

1. `scripts/publish.cmd posix` (or `publish-posix`): `npm install` if needed, `next build`, copy export + `mosaicwave/` + `src/posix` scripts into `dist/posix/mosaicWave/`. Node.js is a build-host dependency, not on the install target.
2. `scripts/pack.cmd posix` (or `pack-posix`): `tar` → `dist/posix/mosaicWave_0.1.1_posix.tar.gz`.
3. On the target: `tar xf … && cd mosaicWave && sh install.sh` (macOS: `sudo sh install.sh`) then `mosaicWave start` if the service is not installed (Python 3.10+ on PATH). Optional `--systemd` / `--no-launchd`.
4. Uninstall does **not** delete `~/.local/share/mosaicWave` (Linux packaged), `~/.local/share/mosaicWave-dev` (Linux debug), `/Library/Application Support/mosaicWave` (macOS packaged), or `/Library/Application Support/mosaicWave-dev` (macOS debug).

## Tooling notes (this project)

- Develop on **Windows** (a supported standalone host). `publish-qpkg` stages the tree; `pack-qpkg` runs `qbuild` via WSL. Once: `scripts\get-qdk.cmd` → `tools\`, then **WSL** `apt-get install` ([deployment.md](deployment.md)).
- GitHub is `origin` (`yun-innovation/mosaicWave`). Do not require Cursor Origin for daily push.
- TLS/proxy settings are environment-specific; document ports per host when packaging exists.

## Decision log (lightweight)

When we reverse a decision in these docs, add a one-line note here.

| Date | Decision |
| --- | --- |
| 2026-08-28 | Native QPKG; Python FastAPI; Next.js static export; one API for web and mobile |
| 2026-08-28 | Full Next.js SSR / Node on NAS rejected for the product runtime |
| 2026-08-28 | Google Photos API full-library sync is not a feature; Takeout is later |
| 2026-08-28 | SQLite for photo index and albums; MongoDB rejected for native QPKG |
| 2026-08-28 | Agent onboarding via `doc/index.md` + always-on `mosaicwave-status.mdc`; wrap-up is `mosaic done` |
| 2026-09-02 | Phase complete only on **`phase N done`**. `mosaic done` is wrap-up, not a phase gate |
| 2026-10-12 | Gate language switched to **`milestone N done`** (roadmap is ordered milestones). Thin `doc/naming.md` added |
| 2026-10-13 | Bulk ship: local commits on one topic branch; push/PR only on owner **`push`** / **`ship`** / **`bulk ship`** (prefer `gh pr create`) |
| 2026-10-21 | `mosaic done` and `milestone N done` status edits reuse the unmerged branch or open status PR; no separate PR for each |
| 2026-10-23 | Dependabot security updates enabled (were off, so the patch-ignore rule could have hidden a security fix). Next.js 16.4.2 and sharp 0.35.5 for the advisories reported against Next 16.0.0-16.4.0 |
| 2026-10-23 | CI added (GitHub Actions on pull requests), reversing "no CI for now". Dependabot: weekly check, 28-day cooldown, patch bumps ignored, grouped, 2 open PRs max |
| 2026-10-23 | `main` ruleset now requires the `server` and `web` checks; bypass list cleared |
| 2026-10-26 | Split backups (milestone 7 PR 5): a backup too big for one file is a set of complete zips (format 2, `-NNN` names), always whole, no part bigger than the size asked for (what counts against a part is the size a file takes in a zip - raw for photos and videos, deflated for databases, as Takeout's limit is the archive size; one that does not fit the open zip starts the next, and one bigger than a part even so, a database included, is not zipped or cut: it is copied beside the zips as `<base>-NNN.big`, the same rule as an export, and the manifests list it with size and SHA-256); restore needs every part beside the one given. A plain single zip stays format 1 so an older app refuses a lone part |
| 2026-10-26 | Time zones: every time is stored in UTC, in the databases and in files (zip entries are written in UTC with an exact extended timestamp, replacing local-time entries that restore read back shifted by the zone). The time zone is chosen only when a time is presented to a person (planned, with the date/time formatting of milestone 8) |
| 2026-10-26 | New milestone 13, Protected Move library: moving the data folder requires maintenance mode, runs as a cancellable job and is journaled. Prompted by a move that copied for minutes with the library detached and answered `500` to the web page |
| 2026-11-08 | New milestone 14 (iOS and Android clients). The clients live in a **separate repository** (`mosaicWave-mobile`), not in this one: different toolchains, CI and release cadence, and this repo's packaging and CI stay free of Xcode and Android SDK. The contract between the repos is the versioned `/api/v1` plus the OpenAPI schema and Postman collection published from this repo; an API change here updates them in the same PR |
| 2026-11-10 | Milestone 14: apps are **Flutter**, in a **private GitHub repo** `mosaicWave-mobile` first; browse before upload; first PR here is the design note ([mobile.md](mobile.md)) |
| 2026-10-24 | Share links moved out of milestone 6 into new milestone 11 (SaaS, deferred): no value while self-hosted installs are not reachable from the internet. Milestone 6 is two PRs |
| 2026-10-23 | New milestone 6 per-library databases (SaaS isolation; own `rev` per user; share links replace `source_grant`). Backup/restore/export moves to 7. ARM64 QPKG moves to 10 and is frozen (no ARM hardware) |
| 2026-09-02 | Phase 3 is job workflow/audit (`workflow.md`). Gallery is Phase 4. Sync HTTP is Phase 7 |
| 2026-08-29 | NAS identity is QNAP accounts; FastAPI checks QTS/QNAP then issues `/api/v1` session |
| 2026-08-29 | Google Takeout import is Phase 2 (sample SQLite); not deferred to Phase 7 |
| 2026-08-29 | Schema + offline replica designed now (`schema.md`); sync HTTP in Phase 6 |
| 2026-08-31 | Multi-platform: QPKG is one packaging target. FileStore + BlobStore required (`storage.md`). Auth is QNAP on QTS, local users on standalone |
| 2026-08-31 | Authorization was `user` + `source_grant` (not all-users-all-sources). Takeout import: one asset per content hash; idempotent re-import |
| 2026-09-09 | Each user has one private library (`source.owner_user_id`). No admin bypass. **Share** is owner `source_grant` (`read`/`write`) |
| 2026-09-09 | Windows FileStore + BlobStore (and SQLite) default to `%PROGRAMDATA%\mosaicWave`, not `%LOCALAPPDATA%` |
| 2026-09-09 | Admin Settings can move the data folder; bootstrap `config.json` holds the path. `MOSAICWAVE_DATA_DIR` wins (QPKG sets it) |
| 2026-09-12 | Windows debug library is `%PROGRAMDATA%\mosaicWave-dev`; MSI production is `%PROGRAMDATA%\mosaicWave` |
| 2026-09-16 | macOS packaged install is `/Applications/mosaicWave.app` + `/Library/Application Support/mosaicWave` (ProgramData analogue). Linux stays per-user. |
| 2026-09-08 | Manual API tests via Postman collection (`postman/`). No generated OpenAPI client |
| 2026-09-17 | Public tree uses fictional SMB examples (`fileserver` / `nasuser`). No lab hostnames, personal names, emails, or real library stats |

## What “process” is not

- We do not require Docker to develop the API and UI.
- We do not block UI work on a finished QPKG if the API runs locally.
- We do not implement exploits, scanners, or NAS bypasses as “features.”

# Deployment: QPKG and standalone hosts

How to run the **same Python app** as a QNAP package or as a standalone process. Product runtime is Python only (no Node). Web UI is a Next.js **static export** served by FastAPI.

Sideload on a NAS is the Phase 6 exit test; this file is the procedure. Architecture tree: [architecture.md](architecture.md) QPKG packaging.

## Standalone (Windows / Linux / macOS)

Same API as the QPKG. Default `MOSAICWAVE_PLATFORM=standalone` (local hashed users).

| Env | Meaning | Default |
| --- | --- | --- |
| `MOSAICWAVE_DATA_DIR` | FileStore `libraries/`, BlobStore `blobs/`, and (when this env is set) SQLite `library.db` | Windows **MSI:** `%PROGRAMDATA%\mosaicWave`; **local debug** (`scripts\start.cmd`): `%PROGRAMDATA%\mosaicWave-dev`; Linux packaged: `~/.local/share/mosaicWave`; Linux debug: `~/.local/share/mosaicWave-dev`; macOS **packaged:** `/Library/Application Support/mosaicWave`; macOS **debug:** `/Library/Application Support/mosaicWave-dev`. Wins over Settings `config.json`. QPKG start sets this to `{volume}/.mosaicWave` (outside Install_Path so App Center Remove does not wipe photos). Settings folder picker is then read-only. Without this env, `library.db` stays in the app data folder when Save folder points `{data_dir}` at a NAS |
| `MOSAICWAVE_PROFILE` | Bootstrap folder. Windows: `dev` → `mosaicWave-dev`, `prod` → `mosaicWave`. macOS: `dev` → `/Library/Application Support/mosaicWave-dev`, `prod` → `/Library/Application Support/mosaicWave`. Linux: `dev` → `~/.local/share/mosaicWave-dev`, otherwise `~/.local/share/mosaicWave`. MSI / LaunchDaemon set `prod`. Unset: packaged install is prod, otherwise `dev` | unset |
| `MOSAICWAVE_PLATFORM` | `standalone` or `qnap` | `standalone` |
| `MOSAICWAVE_WEB_ROOT` | Directory of `next build` export (`out/`) | unset (API only; use `next dev` in development) |
| `MOSAICWAVE_HOST` | **Explicit startup bind choice**: one address or a comma-separated list (`127.0.0.1`, `localhost`, `0.0.0.0`, `192.0.2.10,192.0.2.11`). Beats the saved setting; see [Bind address](#bind-address) | unset (saved setting, then platform default) |
| `MOSAICWAVE_PORT` | **Explicit startup port.** Beats the saved port; see [Bind address](#bind-address) | unset |
| `MOSAICWAVE_PORT_DEFAULT` | Port the launcher offers when no port was saved or given: MSI registry `Port`, QPKG `Web_Port`, posix `web.port`. Launchers set it; you normally don't | `8000` (debug), `8090` (packaged launchers) |
| `MOSAICWAVE_SECRET` | Session HMAC | `{data_dir}/session.key` if unset |
| `MOSAICWAVE_TAKEOUT_DIR` | Default Takeout inspect/import path | unset |

**Development** (two processes): [README.md](README.md) `scripts\start.cmd` / `scripts/start.sh` — FastAPI `:8000`, Next `:3000`. **Mac debug:** `sudo sh scripts/start.sh` (API is root so `/Volumes` SMB mounts work; Next stays the invoking user so `src/web/.next` is not root-owned). Finder: `scripts/start.command`. If `publish-posix` hits `EACCES` on `.next`, `sudo rm -rf src/web/.next` and retry.

**One process** (packaged-style, after `npm run build` in `src/web`):

```text
set MOSAICWAVE_WEB_ROOT=<repo>\src\web\out
cd src\server
.venv\Scripts\python -m mosaicwave.serve --port 8000
```

`mosaicwave.serve` is the startup path every launcher uses ([Bind address](#bind-address)). A plain `uvicorn mosaicwave.main:app --host 127.0.0.1 --port 8000` still works, but it ignores the saved bind setting and has no bind-failure handling.

Open http://127.0.0.1:8000/ — UI and `/api/v1` on the same origin. First visit: **Create admin**. Each user gets one private library. Import Takeout into it.

### Shortcuts (`publish.cmd` / `pack.cmd`)

From the repo root:

```text
.\scripts\publish.cmd
.\scripts\pack.cmd
```

That runs every `publish-*` / `pack-*` (MSI, QPKG, Linux/macOS). One target: `.\scripts\publish.cmd msi` (or `qpkg`, `posix`) and the matching `pack.cmd`. QPKG arch still works: `.\scripts\pack.cmd qpkg x86_64`, or `.\scripts\pack.cmd x86_64` (all targets; the arch goes to `pack-qpkg`). The `publish-msi.cmd` / `pack-msi.cmd` (and qpkg/posix) names still work.

**npm packages:** `publish-*` and the dev start scripts run `npm install` in `src/web` when `node_modules` is missing or `package-lock.json` is newer than the stamp file `node_modules/.mosaicwave-npm-stamp` written after the last good install. So a `git pull` that changes the lock file (for example a Next.js upgrade) is picked up on the next run; the first run after this change installs once because there is no stamp yet. To force a clean install, delete `src/web/node_modules`.

### Windows MSI (`publish-msi` / `pack-msi`)

Same app as the one-process serve: static web + uvicorn, `platform=standalone`, library in `%PROGRAMDATA%\mosaicWave` (not inside Program Files). Uninstall removes the program and, if present, the Windows service; **it does not delete ProgramData**. Local `scripts\start.cmd` uses `%PROGRAMDATA%\mosaicWave-dev` so debug does not share the MSI library.

From the repo root **on Windows**:

```text
.\scripts\publish.cmd msi
.\scripts\get-winsw.cmd
.\scripts\pack.cmd msi
```

Same as `publish-msi.cmd` / `pack-msi.cmd`.

Once per machine: Python **3.10+** on PATH (`py -3` or `python`), and WiX CLI (`dotnet tool install --global wix`). WiX 7 asks you to accept the OSMF EULA once (`wix eula accept wix7`); `pack-msi` also passes `--acceptEula` so a fresh install still packs. `get-winsw` saves `tools\WinSW-x64.exe` (service wrapper).

`pack-msi` writes `dist\msi\mosaicWave_0.1.1_x64.msi`. Install on **this PC** (Administrator):

```text
.\scripts\install-msi.cmd
.\scripts\install-msi.cmd 8090
```

The script resolves `dist\msi\mosaicWave_0.1.1_x64.msi` to a full path (`msiexec` cannot open `..\`). Double-click the `.msi` (or `install-msi.cmd` with **no** argument) for the full wizard: license → install folder → **Web / API port** (same origin, default **8090**) and **Install Windows service** (on by default) → Install. Silent: `msiexec /i mosaicWave_0.1.1_x64.msi INSTALLSERVICE=1 /qb` (add `PORT=8100` to override). `INSTALLSERVICE=0` is files only (Start Menu **Start mosaicWave**). Start Menu and desktop URL shortcuts use that port (`http://127.0.0.1:<port>/`). After install, use the shortcut and **Create admin**. Remove: `.\scripts\uninstall-msi.cmd` or Settings → Apps. Uncheck the service only if you will start `mosaicWave-run.cmd` yourself.

Upgrade: install the new `.msi` over the old one (`MajorUpgrade`). Photos stay in ProgramData.

First service start creates a venv in `%PROGRAMDATA%\mosaicWave\runtime` (not Program Files) and `pip install`s (needs Python 3.10+ and PyPI). That can take a few minutes. Do not run `mosaicWave-run.cmd` from Program Files as a normal user — start the **mosaicWave** service, or use the Start Menu shortcut after the service is running. Uninstall leaves ProgramData (library **and** `runtime`); that is not a photo wipe.

**Reinstall and upgrade.** The MSI has a fixed `UpgradeCode` and `MajorUpgrade AllowSameVersionUpgrades="yes"`: installing any newer MSI, or another build of the **same** version, removes the previous install first, so Installed apps keeps one mosaicWave entry. An older version is refused. (Without that attribute Windows Installer treats a same-version MSI with a new product code as neither an upgrade nor a repair, and two entries can result.) Windows Installer reads only the first three version fields, so `0.1.1.5` is still `0.1.1`. Entries created by earlier builds are not merged; uninstall the extra ones once.

**Stopping the service.** `mosaicWave.xml` sets `stopparentprocessfirst` to `false`. With `true`, WinSW 2.12 stopped `cmd.exe` first (after the 15 s `stoptimeout`), then read the start time of that dead process to find its children and crashed with `Win32Exception: The handle is invalid` (an `APPCRASH` of `mosaicWave.exe` in the Application log, "Failed to stop service" in `mosaicWave.wrapper.log`). Install and repair stop the service, so the first start after them could fail, with python left running. Children first avoids it.

### Linux and macOS (`publish-posix` / `pack-posix`)

Same one-process app as the MSI: static web + uvicorn, `platform=standalone`. Python **3.10+** is a host dependency (venv under the data dir `runtime/`, not inside the app prefix). On Debian/Ubuntu also install **`python3-venv`** and **`python3-pip`** so the first start can bootstrap pip (`ensurepip`). Uninstall does **not** delete the library.

From the repo root:

```text
.\scripts\publish.cmd posix
.\scripts\pack.cmd posix
```

Same as `publish-posix.cmd` / `pack-posix.cmd`. On Linux/macOS: `sh scripts/publish-posix.sh` then `sh scripts/pack-posix.sh`. Output: `dist/posix/mosaicWave_0.1.1_posix.tar.gz`. Node.js is a **build host** dependency (`npm install` in `src/web` when `node_modules` is missing); the install target does not need Node.

On the target (Python 3.10+ on PATH; Debian/Ubuntu: `python3-venv` + `python3-pip`):

```sh
tar xf mosaicWave_0.1.1_posix.tar.gz
cd mosaicWave
sh install.sh
```

First `mosaicWave start` creates the venv and `pip install`s (needs HTTPS to PyPI). Log: `~/.local/share/mosaicWave/mosaicWave.log` (Linux) or `/Library/Application Support/mosaicWave/mosaicWave.log` (macOS packaged). If the log says the venv has no pip, install the host packages above, `rm -rf` that data dir’s `runtime/venv`, and start again.

Bind defaults to **127.0.0.1** unless an admin saved another address ([Bind address](#bind-address)). To listen on all interfaces without the admin page: `MOSAICWAVE_HOST=0.0.0.0 mosaicWave start` (or export it in the shell / systemd unit). Prefer nginx/Caddy + TLS in front of a public host; do not expose plain HTTP on a public IP without a firewall plan.

**macOS** (like the Windows MSI): app in `/Applications/mosaicWave.app`, library in `/Library/Application Support/mosaicWave` (machine-wide, same role as `%PROGRAMDATA%`). Local debug (`sudo sh scripts/start.sh`) uses `/Library/Application Support/mosaicWave-dev` (same parent, `-dev` suffix) with the API as **root** so Save folder can mount `/Volumes`. First debug start creates that data folder (`root:admin` `2775`). `sudo sh install.sh` installs a **LaunchDaemon** (disable with `--no-launchd`). After install, open http://127.0.0.1:8090/ — do not run `mosaicWave.sh start` as a normal user (that folder is root-owned). Manual start: `sudo /Applications/mosaicWave.app/mosaicWave.sh start`. If you already had a library under `~/Library/Application Support/mosaicWave`, that first sudo install copies it into the machine-wide folder. Python **3.10+** on PATH. Uninstall does **not** delete the library: `sudo sh /Applications/mosaicWave.app/uninstall.sh`. Settings and Browse `smb://` / UNC: [smb-paths.md](smb-paths.md). The service mounts its own `/Volumes/mosaicWave-…` (a second SMB session). First Save folder: `//user:pass@HOST/share` (escaped) → nsmb.conf `[HOST]` + System keychain → remount `//HOST/share` → write-probe the library folder. Store `smb://server/share/folder` with no `user@`.

**Linux** default is still per-user (`~/.local/lib/mosaicWave`, data `~/.local/share/mosaicWave`): `sh install.sh` then `mosaicWave start`. `scripts/start.sh` uses `~/.local/share/mosaicWave-dev`. Optional `sh install.sh --systemd`. `sh install.sh --prefix /opt/mosaicWave` needs write access.

Default listen **127.0.0.1:8090**. The port is **not fixed**: `MOSAICWAVE_PORT`, the port saved on the admin Server page (`web_port` in `config.json`), or the value the installer or launcher offers (the MSI **PORT** page in `HKLM\SOFTWARE\mosaicWave`, QPKG `Web_Port`, posix `web.port`); the helpers below also take an argument. The server writes the port it really uses to `web.port` in the app data folder on every start, so the helpers find it ([Bind address](#bind-address)). Bind address (all hosts, debug and packaged): [Bind address](#bind-address). Local debug `scripts\start.cmd` uses **8000**.

Show or free the listener (repo, or next to `mosaicWave.sh` after install):

```text
.\scripts\port-who.cmd
.\scripts\port-kill.cmd
.\scripts\port-who.cmd 8000
```

```sh
sh port-who.sh
sudo sh port-kill.sh
```

On macOS a LaunchDaemon will respawn uvicorn unless you `sudo` the kill script (or `mosaicWave.sh stop`). Do not set `MOSAICWAVE_DATA_DIR` if you want Settings to move the folder.

Create/migrate `library.db` without the debug venv (same tables as API startup; does not start uvicorn):

```text
wipe.cmd
wipe.cmd --db
wipe.cmd --storage
```

```sh
mosaicWave.sh wipe
mosaicWave.sh wipe --db
mosaicWave.sh wipe --storage
```

`wipe.cmd` is next to `mosaicWave-run.cmd` in the installed MSI folder. The posix tarball and QPKG also ship a standalone `wipe.sh` next to `mosaicWave.sh` — `./wipe.sh [--db] [--storage]` is the same as `./mosaicWave.sh wipe [--db] [--storage]`. No flags: wipes both (`library.db` **and** `libraries/`+`blobs/`), then an empty schema — stop the service first. One flag alone wipes just that: `--db` (DB only) or `--storage` (originals + thumbs only). There is no `--data-dir`; it always targets this install's own data folder. Debug equivalent: `scripts\wipe.cmd` / `scripts/wipe.sh` ([schema.md](schema.md)).

## Bind address

One rule for every instance (QPKG, Windows MSI, Linux, macOS, local debug). The launchers (`mosaicWave-run.cmd`, `mosaicWave.sh`, QPKG `mosaicWave.sh`, `scripts/start*`) all run `python -m mosaicwave.serve`; none of them picks an address itself. `serve` chooses, highest first:

1. **Explicit startup choice.** `MOSAICWAVE_HOST` in the environment, or `--host` on `serve`. No launcher passes one itself, the debug scripts included: The Next dev server follows the API's saved address (`--print-hosts`); `MOSAICWAVE_DEV_HOST` overrides only the web address, never the API. Set `MOSAICWAVE_HOST` yourself before starting to force the API's address.
2. **Saved setting.** `web_bind` in the bootstrap `config.json` (app data folder, so the debug profile has its own): `{"mode": "local" | "all" | "list", "addresses": [...]}`. Set on the admin Server page, **Network** (maintenance mode only; the server restarts after the admin confirms). `local` is `127.0.0.1` (`localhost`), `all` is `0.0.0.0`, `list` is the typed IPv4/IPv6 addresses.
3. **Platform default.** `127.0.0.1`; QNAP (`MOSAICWAVE_PLATFORM=qnap`) `0.0.0.0`. Kept in Python, never in the scripts.

**Debug profile.** With `MOSAICWAVE_PROFILE=dev` (the debug scripts set it), the first start saves `{"mode": "all"}` as the saved setting when `config.json` has no `web_bind` yet, so a phone on the LAN can reach the dev server. It is written like the admin Server page writes it, never overwrites an existing `web_bind`, and never happens for a packaged install. `wipe` does not touch `config.json`, so the choice survives a wipe.

`serve` logs the winner and its source (`bind 0.0.0.0 (saved setting)`). 

**The port follows the same rule**, highest first:

1. **Explicit startup port.** `MOSAICWAVE_PORT` in the environment, or `--port` on `serve`. The debug scripts pass `--port 8000` (their stop scripts and the web dev proxy assume it), so the port is fixed there. On QPKG the launcher passes `MOSAICWAVE_PORT` only for a run where the wanted port was busy and it picked the next free one.
2. **Saved port.** `web_port` in the bootstrap `config.json`, set on the admin Server page with the address (same maintenance-mode rules).
3. **Launcher seed** `MOSAICWAVE_PORT_DEFAULT`: the MSI registry `Port`, QPKG `Web_Port`, or posix `web.port`. Installers keep writing these, so they only decide the first start.
4. **Default** `8000`.

`python -m mosaicwave.serve --print-port` prints the port it would use (the QPKG and posix launchers ask this before checking whether the port is free). After it binds, `serve` writes the port to `{app data folder}/web.port`. QPKG then also writes `Web_Port`, which the QTS desktop link follows. A port that is busy at startup is a bind failure like an address: a saved or default one exits, since moving to another port silently would break every link to the server.

**When binding fails** (address not on this machine, adapter not up yet, port busy), `serve` retries for 30 seconds, then:

| Chosen by | Result |
| --- | --- |
| Saved setting or platform default | Falls back to `127.0.0.1`, writes `bind-failure.json` (app data folder: wanted addresses, error, time) and logs it; the admin Server page shows a banner. If only some addresses of a list fail, the working ones stay up and the failed ones are reported the same way |
| Explicit startup choice | Exits with an error naming the address and the cause. No fallback: it was asked for on purpose |
| Even `127.0.0.1` fails | Exits (port in use); the launcher reports it as before |

`bind-failure.json` is removed by the next start that binds everything it asked for. `--reload` (debug scripts) binds the same full list: `serve` hands its sockets to uvicorn's reloader.

**Changing it on the Server page.** `GET`/`PUT /api/v1/settings/network` (admin). `PUT` needs maintenance mode on (`409 maintenance_required`). The address part is refused while an explicit startup address is in force (`409 bind_startup_locked`) and the port part while an explicit startup port is (`409 port_startup_locked`); each is sent only if it changes. `127.0.0.1` is always bound and is not a choice: Local only is just it, All interfaces (`0.0.0.0`) includes it, and a list holds the *extra* addresses (the server adds `127.0.0.1`, drops a typed one, and a list with nothing else is `400 bind_invalid`). Only the extras are saved. Every address must be valid (`400 bind_invalid`) and bindable on this machine (`400 bind_not_local`). Because loopback stays up, the admin cannot lock themselves out and there is no lockout check. An explicit `MOSAICWAVE_HOST` / `--host` is used exactly as given. A port must be 1024 to 65535 (`400 port_invalid`) and free (`400 port_in_use`). After the admin confirms, the server saves and restarts (the existing restart mechanism); the page waits and shows the new URL.

## QPKG

Templates live in `src/qpkg/`. The start script sets `MOSAICWAVE_PLATFORM=qnap` (QNAP accounts only; no local password table), data dir `{volume}/.mosaicWave`, and serves the exported web from `$QPKG_ROOT/web`.

Python is **not bundled**. App Center **requires** the **Python 3** QPKG (or **QPython312**) **before** mosaicWave will install. That interpreter must be **3.10+** (official QNAP Python 3.12 is at `$Python3/opt/python3/bin/python3`).

**Upgrades and the venv.** An upgrade keeps the venv, so a dependency added to `requirements.txt` after the first install would never arrive. Every package therefore remembers the `requirements.txt` of its last good `pip install` (QPKG and posix: `venv/.requirements.cksum`; MSI: a copy, `venv\requirements.installed.txt`) and runs pip again at the next start when the file differs or the note is missing (an install from before this check runs pip once). On Windows the update runs through the venv's own Python (the service account may have no `py` on PATH), and a failed pip run (no internet) only prints a warning and starts the service with the packages already installed; the next start tries again. A QNAP that showed only `UTC` in the time zone picker had this problem (no `tzdata`). `tests/test_requirements_sync.py` keeps `requirements.txt` and `pyproject.toml` in step.

Install order: Python 3 → mosaicWave. **Install** (not Enable) creates the venv and `pip install`s wheels onto the **data volume** (`$QPKG_ROOT/tmp`, not QTS `/tmp`). If pip cannot reach PyPI, install **fails** with a message pointing at `mosaicWave.log`. Enable then only starts uvicorn (no `nohup`; waits until the configured port listens). Default port is **8090** (`QPKG_WEB_PORT` / `Web_Port` in `/etc/config/qpkg.conf`). If that port is taken, install/start picks the next free port and records it (QTS desktop iframe follows `Web_Port`). To set it yourself:

```sh
/share/CACHEDEV1_DATA/.qpkg/mosaicWave/mosaicWave.sh port 8100
/share/CACHEDEV1_DATA/.qpkg/mosaicWave/mosaicWave.sh restart
```

Then open `http://<nas>:<port>/`. Current value: `mosaicWave.sh port` or `/sbin/getcfg mosaicWave Web_Port -f /etc/config/qpkg.conf`. `mosaicWave.sh wipe` (or standalone `wipe.sh`) works the same way (`{volume}/.mosaicWave`, not `$QPKG_ROOT`). `pillow-heif` is optional in practice if the wheel fails; thumbs degrade. Video thumbs use `ffmpeg` on PATH, a QPKG copy, or the `imageio-ffmpeg` wheel (preferred over QTS `/usr/bin/ffmpeg`). Failed thumbs are not re-decoded on every request; ffmpeg runs one at a time with `-threads 1`. `QPKG_DESKTOP_APP=1` opens the UI in a **QTS desktop window** (not a new browser tab). After install, the icon is in the **Main menu**; drag it onto the QTS desktop to pin a shortcut. App Center shows install progress; QTS **Notification Center** (and the system log) report success or failure. Install can take a few minutes while pip runs (`QPKG_TIMEOUT` covers a slow Enable if deps were skipped).

### Publish staging (`publish-qpkg`)

From the repo root **on Windows**:

```text
.\scripts\publish.cmd qpkg
```

Same as `publish-qpkg.cmd` / `publish-qpkg.ps1`. On Linux: `sh scripts/publish-qpkg.sh`. This runs `next build`, copies `src/web/out` and `mosaicwave/` into `dist/qpkg/mosaicWave/` (gitignored), and writes LF line endings for the shell scripts.

That folder is a **QDK tree**, not an installable `.qpkg`. Next step is `pack-qpkg` (`qbuild`).

`qpkg.cfg` and the start script must be **LF** (no CR). If `QPKG_NAME`/`QPKG_VER` include a carriage return, `qbuild` names the file `mosaicWave<CR>_0.1.1<CR>_x86_64.qpkg`. Windows shows that CR as a box (U+F00D). QDK also looks for `icons/mosaicWave.png` using that same name, so **App Center gets no icon**. `publish-qpkg` / `pack-qpkg` strip CR; `.gitattributes` keeps `src/qpkg` on LF.

App Center icons are `src/qpkg/icons/mosaicWave.png` (64×64), `mosaicWave_80.png` (80×80), and `mosaicWave_gray.png` (disabled) — the blue mosaic wave mark. Source: `src/brand/mosaicWave-icon.png`; regenerate with `python scripts/export-icons.py`. QDK copies them into the package as `.qpkg_icon*.gif`. Web favicon / Apple touch / Windows `mosaicWave.ico` (Add/Remove Programs) / macOS `src/posix/mosaicWave.icns` (Finder `.app`) come from the same export.

### Install QDK (once, WSL)

`qbuild` is Linux-only. `pack-qpkg.cmd` runs it through **WSL**. Install the QDK **Debian package** inside WSL — not the `.qpkg` (that one is for App Center on the NAS).

Releases: [github.com/qnap-dev/QDK/releases](https://github.com/qnap-dev/QDK/releases). Current documented version is **v2.5.3**; if a newer tag exists, use that tag and matching filenames.

1. On Windows, from the repo root, download the `.deb` into `tools\` (gitignored):

```text
.\scripts\get-qdk.cmd
```

Default is **amd64** (`qdk_2.5.3_amd64.deb`), matching a typical Windows PC and Ubuntu WSL. Pass `arm64` or `armhf` if `uname -m` in WSL is `aarch64` or `armv7l`. `/force` re-downloads.

2. Install that file **inside WSL** (not in `cmd`). Official pattern from the [QDK README](https://github.com/qnap-dev/QDK) — `apt-get install` a **local** `.deb`:

```sh
sudo apt-get update
sudo apt-get install -y /mnt/d/mosaicWave/tools/qdk_2.5.3_amd64.deb
qbuild --help
```

`get-qdk.cmd` prints the `wslpath` for this repo if WSL is available. Do not run `apt-get` in Windows `cmd`/`pwsh`.

### Pack (`.qpkg`) — `pack-qpkg` runs `qbuild`

After staging exists and QDK is installed in WSL, from the repo root **on Windows**:

```text
.\scripts\pack.cmd qpkg
.\scripts\pack.cmd qpkg x86_64
.\scripts\pack.cmd qpkg arm_64
```

Same as `pack-qpkg.cmd`. No extra arch packs **every shipped arch** (`x86_64` and `arm_64`). Pass a QDK arch to pack only that platform (`x86_64`, `arm_64`; aliases `x64` / `arm64` also work). On Linux/NAS: `sh scripts/pack-qpkg.sh` or `sh scripts/pack-qpkg.sh x86_64`.

The `.qpkg` files land under `build/` in that folder (`dist/qpkg/mosaicWave/build/`). Default pack writes `mosaicWave_0.1.1_x86_64.qpkg` and `mosaicWave_0.1.1_arm_64.qpkg`.

### Pack on the NAS (optional)

Install **QDK** from App Center (the `QDK_*.qpkg` asset on the same releases page). Copy `dist\qpkg\mosaicWave` to a share (or run `publish-qpkg.sh` on the NAS), SSH in, `cd` to the repo, run `sh scripts/pack-qpkg.sh`.

### Sideload (Install Manually)

App Center → **Install Manually** → choose the `.qpkg` on **this computer** (the PC whose browser is open to App Center), not a file already on the NAS. After `pack-qpkg` pick the file that matches the NAS CPU: `mosaicWave_0.1.1_x86_64.qpkg` or `mosaicWave_0.1.1_arm_64.qpkg` under `dist/qpkg/mosaicWave/build/`. No extra character before the underscores.

If an earlier install used a broken filename, **Remove** that package first, then Install Manually again. The library is **not** in the QPKG folder: it lives at `{volume}/.mosaicWave` (example `/share/CACHEDEV1_DATA/.mosaicWave`). Remove/reinstall keeps that folder. To wipe photos, delete `.mosaicWave` yourself (File Station: show hidden). Watch App Center finish (progress) and the QTS notification for success or failure. **Enable**, then open mosaicWave from the **Main menu** (or drag that icon to the desktop). Sign in with a QNAP account (or a QTS session cookie). Import Takeout from a folder on the NAS. Confirm **stop / start / reboot** still serves the gallery.

### Which `.qpkg` / which NAS

App Center **Install Manually** must get a file whose **CPU** and **QTS version** both match. Otherwise the log is: `Failed to install mosaicWave … Installation package is incompatible. Use the correct package.`

| NAS CPU (example) | QDK arch | File |
| --- | --- | --- |
| Intel/AMD 64-bit | `x86_64` | `mosaicWave_0.1.1_x86_64.qpkg` |
| ARM 64-bit (A53/A55/A57, “arm_64”) | `arm_64` | `mosaicWave_0.1.1_arm_64.qpkg` |
| ARM 32-bit Alpine (TS-x31 / TS-x31P2, “arm-x31” / “arm-x41”) | `arm-x31` or `arm-x41` | not in the default pack; `.\scripts\pack-qpkg.cmd arm-x31` |

`qpkg.cfg` sets **`QTS_MINI_VERSION=5.0.0`**. QTS **4.3.x cannot install** this package, even with the right CPU name.

**TS-431** (ARMv7 rev1, firmware **4.3.6.2805**): last QTS for that model is 4.3.6. It cannot run QTS 5. Arch is **arm-x31**, not `arm_64`. **Not a supported mosaicWave host** (needs QTS 5.0+ and Python 3.10+). Use a QTS 5 NAS, or run standalone on a PC.

Do not assume “ARM NAS” → `arm_64`. 32-bit ARM (`uname -m` → `armv7l`) is a different package.

### Without an ARM NAS

There is **no official QTS ARM VM**. You cannot App Center–install, exercise `authLogin.cgi`, or prove BusyBox start on this PC.

What you **can** do on an x86 Windows/WSL box (Docker Desktop with QEMU, or `binfmt`):

```text
docker run --rm --platform linux/arm64 -v /mnt/d/mosaicWave/src/server:/src -w /src python:3.12-bookworm bash -lc "pip install -e '.[dev]' && pytest -q"
```

That checks **aarch64 wheels** (Pillow, pillow-heif, imageio-ffmpeg, FastAPI). It is not a QPKG or QTS 5 test. `qbuild --build-arch arm_64` on WSL only stamps the package CPU; it still does not run QTS.

A cheap ARM64 Linux VM (cloud Ampere/Graviton, or a Pi) can run the **standalone** app the same way. Sideload on a **QTS 5 ARM64 NAS** remains the real host check.

`pack-qpkg` already emits both CPU packages. Sideload the matching file; do not assume one Python wheel fits both (HEIF / ffmpeg thumbs can fail on ARM even when the QPKG installs). ARM64 QTS 5 start/stop/gallery is still a host check (roadmap milestone 10, **frozen** until ARM hardware is available). 32-bit ARM + QTS 4.3 is out of scope.

### Logs and QuLog

Uvicorn stdout/stderr (startup, HTTP, tracebacks) is **not** in QuLog. It is a file next to the QPKG:

```text
$(/sbin/getcfg mosaicWave Install_Path -f /etc/config/qpkg.conf)/mosaicWave.log
```

Typical path: `/share/CACHEDEV1_DATA/.qpkg/mosaicWave/mosaicWave.log` (`CACHEDEV1_DATA` follows the volume you installed on). SSH or File Station (enable hidden `.qpkg` if needed).

**QuLog Center** (Control Panel → QuLog Center → **Event Log**) already sees mosaicWave **lifecycle** lines written with `/sbin/log_tool`: install, missing Python, start/stop, start failure. Those are QTS system events, not the HTTP log.

Do **not** pipe `mosaicWave.log` into QuLog. Access logs would flood Event Log and are not a documented QuLog app API. Keep the file for debug; keep `log_tool` for events operators should see. A later option is `logger -t mosaicWave` (syslog) if you want the same events under Syslog in QuLog — still not the uvicorn file.

### QTS login

`POST /api/v1/auth/login` with a QTS `NAS_SID` cookie (empty body) or with NAS username/password. The web UI tries the cookie first when `platform=qnap`.

The server talks to QTS `authLogin.cgi` on **localhost** using the System web port and HTTPS (Force SSL / stunnel), then GET and POST, then falls back to running `authLogin.cgi` from `/home/httpd/cgi-bin` or `/usr/local/apache/cgi-bin` if Apache is not bound on 127.0.0.1. Override the CGI URL with env `MOSAICWAVE_QNAP_CGI` if needed. Passwords are sent base64-encoded the way QTS expects. QTS holds back every failed sign-in for a few seconds, so the password check waits up to 12 s (port probes stay short). A reply of "not passed" is final: the server returns `401 invalid_credentials` at once and does not retry other hosts, a plain-text password or the direct CGI. The CGI address that answered is remembered for the next sign-in. `503 qnap_auth_unavailable` ("Can't reach the NAS sign-in service") is only for no answer or an unreadable one.

### HTTPS (document only)

mosaicWave binds **HTTP** (QPKG default `0.0.0.0:8090`, Windows MSI `127.0.0.1:8090`, local debug `127.0.0.1:8000`). It does not terminate TLS.

- **QTS:** Use the NAS certificate via Force SSL / stunnel on the QTS web port, or a reverse proxy QPKG (e.g. nginx, Caddy) that forwards to mosaicWave’s `Web_Port`.
- **Standalone:** Put Caddy or nginx in front if the API is on the LAN. A step-by-step nginx setup for Ubuntu: [nginx-ubuntu.md](nginx-ubuntu.md). `MOSAICWAVE_HOST=0.0.0.0` (or **All interfaces** on the admin Server page) only after that (or firewall) is in place.


# Web UI

Layout and navigation of the Next.js web client (milestone 4). Stack and hosting: [architecture.md § Web client](architecture.md#web-client). Strings and locales: [i18n.md](i18n.md).

## Layout

After sign-in the page is one shell (`app/AppShell.tsx`):

- **Top bar** — menu button (phones only), the mosaicWave logo (links to Photos), a health warning shown only when `GET /api/v1/health` fails, the **Upload** button, and the account menu.
- **Account menu** — the avatar opens it: display name, role, a **Language** quick switch (same logic as Settings, `LocaleSelect.tsx`), a **Settings** link, and **Sign out**. Escape or a press outside closes it.
- **Sidebar** — two groups with a separator between them. Upper, for everyone: Photos, Albums, Import, Activity, Settings. Lower, admin only: Server, Members, Backup, Maintenance (members have no lower group, so no separator). Settings is personal and the same for everyone; options for the whole server are on the admin Server page. While maintenance mode is on an admin sees only Server, Backup, Maintenance and Activity under a banner; everyone else gets a full-page alert ([maintenance.md](maintenance.md)). The current view has `aria-current="page"`.
- **Status bar** — the first thing in the main area on every view while a background job runs (Takeout import, thumbnails, site backup): job name, `processed / total`, the current file and a progress bar, with a link to Activity and a **Cancel job** button (one confirmation that says what stays; also on running rows in Activity and on the Maintenance page). When the job ends it shows the result (successes clear after a few seconds, failures stay until dismissed). `StatusBar.tsx`.
- **Main area** — one view at a time.

On narrow screens (`max-width: 48rem`) the sidebar becomes a slide-over panel over a dimmed backdrop. The menu button opens it; Escape, a backdrop tap, or choosing a view closes it. Motion is off under `prefers-reduced-motion`.

The sign-in screen and the first-admin setup screen do not use the shell.

Every visible password field (sign-in, first-admin setup, the NAS share password, a new member's password) is a `PasswordInput` (`app/PasswordInput.tsx`): an eye button at the end of the field shows or hides what was typed. It is hidden again whenever the field is shown anew.

## Views and URLs

Each view has a hash URL, so links, reload and Back / Forward work without a server fallback (FastAPI serves the static export with `StaticFiles(html=True)`).

| URL | View | File |
| --- | --- | --- |
| `#/photos` | Timeline of every photo and video, grouped by day or month, Load more | `TimelineView.tsx` (inside `page.tsx`) |
| `#/albums` | Album tiles and the create-album form | `AlbumsView.tsx` |
| `#/albums/{id}` | One album: back to all albums, **Export album** (layout and zip size, then a job), Delete album, the album timeline | `AlbumsView.tsx` + `TimelineView.tsx` |
| `#/import` | Google Takeout: folder path or browser folder, Check folder, Start import | `ImportView.tsx` |
| `#/activity` | Job list (import, push, thumbs, site backup); read-only. A finished site restore has only unpacked and checked the archive, so its row says "staged and checked, not applied yet" while it waits on the Backup page (Restart and apply or Discard). Discard ends that job as `cancelled` with "Discarded: nothing was applied". Apply replaces the database, so the row is gone afterwards; nothing records an apply ([event-log.md](event-log.md)) | `ActivityView.tsx` |
| `#/maintenance` | **Admin only.** The maintenance switch, the message shown to users and the current state ([maintenance.md](maintenance.md)) | `MaintenanceView.tsx` (alert page: `MaintenanceScreen.tsx`) |
| `#/backup` | **Admin only.** Back up now (optional thumbnails and zip size), progress, archive list with download, **Restore…** and delete, the restore source form (on the server with Browse, or upload from this device; shown only while maintenance mode is on, otherwise the section is just a notice with a link to Maintenance), the staged-restore box (Restart and apply / Discard), the last restore result, and the offline restore command ([backup.md](backup.md)) | `BackupView.tsx` |
| `#/members` | **Admin only.** A table of every account (username, display name, role; the signed-in admin is marked) and, on a standalone server, the **Add member** form (username, display name, password with the eye button). On a QNAP the accounts are the NAS's own, so the table is followed by a note and no form. Not available while maintenance mode is on (hidden from the sidebar; the Backup page shows instead). A member who opens the URL gets Settings. Delete, edit and password reset are not built | `MembersView.tsx` |
| `#/server` | **Admin only.** Options for the whole server: app data folder, current library folder, **Move library** (local folder, SMB or NAS, Save folder), the **Network** section (bind address: Local only, All interfaces, or These addresses with a typed IP list, and the port; shows the effective addresses, where they came from, and a banner if the last start could not bind), the **Server identity** section (server id, data epoch, this install's id, and **Make this a new server** with a confirmation, for a hand-copied database; shown only while maintenance mode is on, otherwise a notice with a link to Maintenance replaces the button, because it signs everyone out, and after it runs the page goes straight to the sign-in form with a note; [mobile.md](mobile.md#server-identity)). People who can sign in are on the Members page. Move library, Network and Make this a new server show their forms only while maintenance mode is on (like the Backup restore form); otherwise each shows a notice with a link to Maintenance, and Network still shows the effective addresses; Save asks for confirmation, then the server restarts and the page waits and shows the new URL. The address is read-only when an explicit startup choice (`MOSAICWAVE_HOST` / `--host`) is in force, and the port when `MOSAICWAVE_PORT` / `--port` is. Move library is available only while maintenance mode is on (the form is disabled, with a link to the Maintenance page, until then); it runs as a job, with progress in MB and Cancel in the status bar, and the page reports the result and waits for the API when it restarts. Shown during maintenance | `ServerView.tsx` |
| `#/settings` | **Personal, the same for everyone (admins included):** language, theme, **Photos per load**, time zone, **Generate thumbs**, **My library backup** (back up with an optional zip size, list with download / **Restore…** / delete, **Restore from a file**: on this device, or on the server for admins, with a confirmation first; `LibraryBackupPanel.tsx`, `RestoreSourceForm.tsx`), **Export my photos** (all photos as ordinary files, plain or Takeout layout, split by zip size, list of exports with per-file download and delete; `ExportPanel.tsx`) and a one-line library summary | `SettingsPanel.tsx` |

An empty or unknown hash shows Photos. Routing is `app/hashRoute.ts`: `useRoute()` reads `location.hash` with `useSyncExternalStore` on `hashchange`, and navigation sets `location.hash` (one history entry per view). The file is not called `route.ts` because that name is reserved by the Next App Router.

The photo viewer (`AssetViewer.tsx`) is a dialog over the current view, not a URL. Escape closes it. Its **Delete** button asks to confirm, then calls `DELETE /assets/{id}`: the file is deleted from the server for good (no trash), the photo leaves every album, and the list reloads. In select mode the bar has **Delete** for all picked photos (one confirm, then one call each; a photo already gone counts as done).

**Upload** opens a dialog (`UploadDialog.tsx`) from any view. It lists the caller's writable folder sources and shows a picker only when there is more than one.

## State that outlives a view

`page.tsx` owns what must survive switching views:

- Sign-in, health, and the locale effect.
- `useTakeoutImport` (`app/useTakeoutImport.ts`): the Takeout form state and the browser-folder push. Its `message` is only the Import form's own result; job progress never goes through it.
- `useActiveJob` (`app/useActiveJob.ts`, used by `useTakeoutImport`): follows the signed-in user's newest job through `GET /api/v1/jobs?limit=1` (every second while one runs, every few seconds otherwise) and feeds the status bar. It does not care what started the job, so a job started before a reload, a sign-out or in another tab is picked up again, and it stops polling while signed out. `busy` (buttons disabled everywhere) is true while the server runs any job. Limits: the server runs one job at a time for everyone, but the job list is per user, so a member's job blocks an admin's start (job-busy error) without showing in the admin's bar.
- Two revision counters. `libraryRev` goes up when assets change (import done, upload, removal); timelines and Activity reload. `albumsRev` goes up when albums change; the album list reloads.

Shared types and URL helpers (`thumbSrc`, `stillSrc`, `isVideo`) are in `app/types.ts`.

## Moved from the old single page

- **Section titles** on Settings, Server and Backup (`titled-sections`) are bright and semi-bold (`section-title`), a subsection title (`backup-heading`, the pending-restore box) is smaller, and each section after the first starts under a thin line (`divided`). Field labels inside a form stay dim.
- **Generate thumbs** is in Settings (a Thumbnails section for every user), not the gallery header or Activity.
- **Upload** is in the top bar, not the gallery header.
- **Settings** is a view; it has no Close button.
- Job and progress messages stay in the language they were created in (see milestone 8 in [roadmap.md](roadmap.md)).

## Theme (milestone 9, PR 1)

- **Dark** (default), **Light**, or **Follow this device** (`prefers-color-scheme`), chosen in Settings (`ThemeSelect.tsx`). It is a choice for the **browser**, kept in `localStorage` (`mosaicWave.theme`; dark is stored as no value), not on the account: a phone in the sun and a desktop at night want different themes. The server never sees it.
- `theme.ts` sets `data-theme="dark|light"` on `<html>`. A small script in `<head>` (`THEME_BOOT_SCRIPT`, `layout.tsx`) does the same before the first paint, so a light-theme user never sees a dark flash. While the choice is "Follow this device" the page follows the device when it flips.
- All colours come from CSS variables in `globals.css` (`:root` is dark, `:root[data-theme="light"]` overrides them). New CSS uses a variable, never a hex colour, except the photo viewer and video backdrop (`#000`, `#0a0a0c`) and the black overlays, which stay dark in both themes.

## Page size

- **Photos per load** in Settings (`PageSizeSelect.tsx`, `pageSize.ts`): 50, 100 or 200, default **100**, the same choices and default as the mobile app. It is how many photos one `GET /assets` request asks for (`limit`; the server allows 1 to 200). Like the theme it is a choice for the **browser**, kept in `localStorage` (`mosaicWave.pageSize`; the default is stored as no value), not on the account. The server never sees it.
- The gallery reads it each time it loads a page, so a new size applies the next time the Photos view opens (Settings is a separate view, so the list restarts when you come back). A value that is not one of the three falls back to the default.

## Select many (milestone 9, PR 4)

- **Select** (above the list, Photos and albums) turns on select mode: a click picks a photo (check mark, outlined) instead of opening it, and each day heading gets **Select day** / **Unselect day**. A bar sticks to the top with the count, **Select all shown** (only what is loaded; Load more first for more), **Clear selection**, and the actions. **Done** leaves select mode and drops the picks. Picks are dropped too when the album or the search changes, so a count never includes photos you cannot see.
- **Add to album:** the same album picker as the photo viewer; sends `POST /albums/{id}/assets` in chunks of 200 (the endpoint limit). Photos already in the album stay as they are. If a chunk fails, the earlier chunks stay added and the error is shown.
- **Create album and add:** type a name in the bar and press the button (or Enter): `POST /albums` creates the album, then the picks are added to it as above, and the picker switches to it. If the add fails the empty album still exists and the error is shown.
- **Remove from album:** inside an album only; one `DELETE /albums/{id}/assets/{asset_id}` per photo, stopping at the first error. The list reloads.
- **Export:** "download" for many photos is an export job, not a browser download (a zip of 5,000 originals cannot be streamed from one click): the same layout and split-size choices as Settings, then `POST /me/exports` with `asset_ids`. Progress is in the status bar and the finished files are under Settings, Export my photos. A single photo is still downloaded from the viewer.
- No new API: it uses the album and export endpoints that already took lists of ids. Shift-click ranges and select-by-drag are not built.

## Search (milestone 9, PR 3)

- A search row sits above the Photos list and above an album's list: a text box (file or folder name, any case, plain text: `%` and `_` are not wildcards), a **From** and a **To** date, **Search** and **Clear**. Nothing runs until Search is pressed (or Enter); Clear and changing album reset it.
- The text goes to `GET /api/v1/assets?q=`: a photo matches when its path (folders and file name, e.g. `Trip to Kyoto/IMG_0001.jpg`) contains it. `album_id` still narrows to the album. `q` is trimmed and at most 200 characters.
- The dates are calendar days in the user's **display zone** (the same zone the day headings use, so a search for 1 March finds what the page shows under 1 March). The web turns them into instants (`dateRangeInstants` in `format.ts`: start of **From**, start of the day after **To**) and sends `taken_from` (inclusive) and `taken_to` (exclusive). Either may be left empty. Photos with no date never match a date range; a name search alone still finds them.
- Unlike `before`, which only starts the list and is ignored once a cursor is sent, the search filters apply to every page. While a search is active the timeline scrubber is hidden, and an empty result says "No photos match this search."

- **Album list.** With two or more albums, the Albums page has a search box that filters the tiles by album name as you type (any case, plain text, in the browser; the list is already loaded, so no API call). An empty match says "No album has that name." Searching the photos inside one album is the search row above.

## Signed-in devices (milestone 14)

Settings has a **Signed-in devices** section: each browser and app signed in to your account (name, kind, last used, when it signs out; this one is marked), with **Sign out** and **Sign out everywhere else**. Signing out the one you are using reloads to the sign-in page. An admin also sees **How long a sign-in lasts** (browser days, app days, 1 to 365; `GET/PUT /settings/sessions`): it applies to new sign-ins and to each app's next refresh, and sessions already signed in keep their date.

## Timeline scrubber (milestone 9, PR 2)

- A rail down the right edge of the Photos view and of an album stands for the whole timeline, newest at the top, with the years labelled and a dot where the page is now. Press or drag on it to see a month and let go to jump there; Arrow, Page and Home/End keys do the same. It is shown only when there are at least two months (or one month and undated photos) to jump between.
- The list is paged, so a jump does not scroll to a month that is not loaded: it **starts the list at that month** (`GET /api/v1/assets?before=<instant>`, the instant the next month begins in the user's display zone, so the first photo is the newest of the chosen month) and scrolls to the top. The list then grows both ways. Scrolling down loads older photos by cursor as usual. When the page is within about one screen of the top and newer months lie above, the next newer month is loaded in full (`taken_from` and `taken_to` for that month in the display zone, 200 per request, all its pages, so it joins without a gap) and put above; the page is moved down by the height added, so the photos on screen do not shift. This repeats until the newest month is reached, so scrolling up always works. "Unknown date" jumps to the photos with no date (`before=0001-01-01T00:00:00Z`); the month above them is the oldest dated one. A jump, a search or a reload of the list starts over from its own first page.
- The months come from `GET /api/v1/assets/months` (photos per month, newest first, and an `undated` count; the same visibility as the list, `album_id` narrows it). Months are grouped in the user's **display zone**: `time_zone` and `use_dst` query parameters, which default to the account's saved `user.time_zone` and `user.use_dst` (UTC when none), so the rail agrees with the day headings the page draws. The web sends them explicitly (`chosenTimeZone()` in `format.ts`), so a zone just picked in Settings counts before its save reaches the account, and asks again when the zone or the summer-time switch changes. Counts are not shown.
- Where the page is now comes from an `IntersectionObserver` on the day blocks (the first block near the top of the screen), not a scroll listener.
- Deleting photos (from the viewer or in select mode) or removing them from the open album takes them out of the loaded list in place: the anchor, the months already loaded above, the cursor and the scroll position stay, and only the scrubber counts are read again. Reloading from the scrubber's start would jump the page back to it. If nothing is left in the loaded list, it is loaded again.

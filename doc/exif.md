# Photo details, EXIF (milestone 17, planned, later)

**Status: planned. Nothing is built or decided.** This note fixes the scope and lists the open questions so the design can start from it.

Related: [schema.md](schema.md) (the `asset` row), [storage.md](storage.md), [web-ui.md](web-ui.md), [mobile.md](mobile.md), [takeout.md](takeout.md).

## Problem

The server reads EXIF only to find the capture time (`taken_at`, with the recorded UTC offset and GPS when present). A person looking at a photo cannot see anything else the file knows: which camera and lens took it, the exposure, the pixel size, where it was taken. They have to download the original and open it in another tool.

## What to show (first version)

| Group | Fields (shown only when the file has them) |
| --- | --- |
| File | name, folder, type, size in bytes, hash |
| Time | capture time in the display zone, and the zone offset recorded in the file |
| Camera | make and model, lens |
| Exposure | shutter speed, aperture, ISO, focal length, flash |
| Image | width and height in pixels, orientation |
| Place | latitude and longitude as plain text, to the library's owner (decided: shown in the first version) |
| Video | duration, frame size, frame rate, video and audio codec |

Nothing is edited: this is a read-only view. A missing field is left out, not shown as empty. A file with no metadata at all shows only the File group.

## Steps (one PR each, in this order)

1. **Server.** A read-only endpoint for one asset's details (`GET /api/v1/assets/{id}/details`, or the same fields on the asset; to decide), the OpenAPI schema, and tests with fictional sample files. Only the owner of the library can read it.
2. **Web.** An info panel in the photo and video viewer, opened from an info button. Strings in `en`, `zh-Hant` and `zh-Hans` (`.cursor/rules/i18n.mdc`).
3. **Mobile** (`mosaicWave-mobile`, a separate repo). An info sheet in the viewer that shows the same groups from the same endpoint; the app never reads the original itself. Notes: the mobile repo's `doc/architecture.md`.

## Open questions (not decided)

- **Read when asked, or stored at import?** Reading the original on demand needs no schema step and no backfill, but is slow for a large video or a file on a slow share. Storing the fields in the library database at import needs a schema step and a backfill for photos already imported, and grows the database.
- **Place: map link.** The place itself is shown (decided). Only the map link is open: it sends the position to a third party, so it should be off by default or opt-in, and the plain coordinates stay copyable. Share links (milestone 11, deferred) must not expose the place unless the owner turns it on.
- **Which formats and tools.** HEIC and RAW, and how video metadata is read (container atoms, or a tool such as `ffprobe`, which is a new dependency on a NAS).
- **Odd files.** Missing, damaged or very large metadata blocks, and fields that disagree with the file (a wrong orientation, a zero size). The reader must never fail the request for one bad tag.
- **Privacy of the rest.** Some files carry the owner's name, the device serial number or editing software. Decide which fields are left out.
- **Language.** Field names are translated; values (a camera model) are shown as the file has them.

# Event log (milestone 16, planned, later)

**Status: planned. Nothing is built or decided.** This note fixes the scope and lists the open questions so the design can start from it.

Related: [workflow.md](workflow.md) (the job audit that exists today), [maintenance.md](maintenance.md), [backup.md](backup.md), [mobile.md § Server identity](mobile.md#server-identity), [accounts-and-platforms.md](accounts-and-platforms.md).

## Problem

The Activity page lists background jobs only (import, push, thumbs, site backup) and is read-only. The actions that matter most to an admin leave no trace except the files they changed. An admin cannot answer "who restored the server last Tuesday?", "when did the server id change?", "when was maintenance mode on, and who switched it?" or "who signed in, and who failed to?". `job` and `job_event` are per job, not per event, and a restore replaces the database that would hold them.

A site restore also shows why jobs are not enough: its job ends `done` once the archive is unpacked and checked, while applying it (the restart) and discarding it are separate steps. Today Discard marks the staging job `cancelled`, and Apply leaves no record at all because the swap replaces the database that held the job.

## Events to cover

| Group | Events |
| --- | --- |
| Server (admin) | site backup, site restore (with the id choice: replaces the original or runs next to it), **Make this a new server**, Move library, bind address change, maintenance on and off, wipe, schema upgrade, restart |
| Accounts | sign-in, failed sign-in, sign-out, session revoked (one or all), member added or removed, role change, password change. These depend on the account design in milestone 15, so they wait for it |
| Library (the user's own) | per-user backup and restore, export, Takeout import, deleting photos, emptying the trash |
| Devices | app sign-in and sign-out, uploads |

Each event needs at least: time (UTC), kind, who did it (account, or "system"), the target, and the result (done, failed, cancelled) with a short reason.

## Open questions (not decided)

1. **Where it lives.** The site database, or a separate append-only file. A restore replaces the site database, and the restore event must survive the restore, so the log probably cannot live only there.
2. **Who sees what.** Admins see server events. Each user sees their own library events. An admin has no bypass into a user's library ([architecture.md](architecture.md)), so library events cannot be shown to the admin by default.
3. **Personal data.** Keep only what is needed: no IP addresses or device names unless the admin turns them on, and nothing from the privacy list in `no-personal-info.mdc` in any example.
4. **Retention and size.** How long, what limit, and who may clear it.
5. **Tamper resistance.** Whether an admin may edit or delete entries, and whether the log is checkable (chained hashes) or only append-only by convention.
6. **Clients.** Probably not synced to apps, like jobs ([schema.md](schema.md)).
7. **Relation to jobs.** Whether it replaces `job_event` or sits beside it, and how it shows in the UI (for example Activity gets two tabs, Jobs and Events).
8. **After a restore or an id reset.** Whether the log is kept, continued or started again, and how an event that happened before a restore is shown next to the restored data.
9. **API and export.** A read endpoint with paging and filters, and whether an admin can export it.

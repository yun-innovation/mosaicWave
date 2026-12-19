# Accounts across platforms (milestone 15, planned)

**Status: understood, not fixed.** This page records what is wrong with how accounts relate to the platform, found while reviewing the Members page (2026-12-20). No code changes are decided; the milestone in [roadmap.md](roadmap.md) is for a later upgrade. Related: [architecture.md § Auth](architecture.md), [backup.md](backup.md), [mobile.md § Server identity](mobile.md#server-identity).

## How accounts work today

- A `user` row is identified by `provider` plus `provider_subject` (the username), not by username alone. Providers: `local` (standalone: Windows, Linux, macOS) and `qnap` (QPKG on QTS). `auth/providers.py`.
- **Which provider checks a password is decided by the server's platform setting, not by the account.** Standalone login looks only for `local` accounts and checks `local_credential`. QNAP login asks QTS, then finds or creates a `qnap` account.
- A QNAP account has **no password stored** in mosaicWave; a local account has a hash in `local_credential`.
- A user's library is `accounts/{user_id}/library.db`, tied to the `user.id`.
- The first account created is an admin only when the user table is empty (`get_or_create_user`). First-run setup (`needs_setup`) is offered only on standalone with an empty user table (`user_count == 0`).
- The provider prefix exists so a local `alice` and a QNAP `alice` are two accounts: otherwise, after a cross-platform restore, a different person's QNAP login `alice` would inherit the restored local `alice`'s private library. It is a defensive choice and the only real use of the field. Nothing in the web UI shows it; the Members table once had a "Sign-in" column for it and dropped it.

## The problems

1. **A restore does not check the platform.** `backup.py`, `restore.py` and the schema code never mention it, and an archive does not record where it was made. An archive from the other platform restores without a warning.
2. **QNAP archive onto a standalone server locks everyone out.** The restored accounts are `qnap` and have no `local_credential`, so standalone login finds nobody. Setup is not offered because the user table is not empty. No sign-in screen and no setup screen; the way out is the offline restore or a wipe.
3. **Standalone archive onto a QNAP leaves no admin.** QNAP login makes (or finds) a `qnap` account; the first is an admin only on an empty table, and the restored table is not empty, so every QNAP user becomes a member. Nobody can open the admin pages or turn off maintenance mode if it was on. The restored local accounts and their libraries stay in the data folder, unreachable.
4. **The username is the identity.** On a QNAP, renaming a NAS user creates a new account with an empty library on the next sign-in; the old account stays. Two NAS machines with different user lists have the same effect.
5. **Username rules differ.** Local names are normalised; QNAP names are used as typed.
6. **Moving between platforms is a normal thing to want** (for example leaving a QNAP for a Windows or Linux host) and must not cost anyone their library. Today it does, because there is no migration path.

## Directions considered (none chosen)

- **Restore guard (small).** Record the platform in every archive (and in the database). A restore from the other platform asks the admin to confirm, or is refused, in the online and the offline restore. Prevents problems 2 and 3 from happening silently.
- **Conversion on restore.** QNAP to standalone: convert `qnap` accounts to `local` with the same `user_id` so every library stays attached, then the admin sets passwords (needs a **Set password** action on the Members page, which does not exist) or the server prints one-time passwords once. Standalone to QNAP: mark each local account to be claimed by the NAS user of the same name on that person's first sign-in, approved by the admin at restore time so a stranger cannot take an account later.
- **Admin recovery.** If no admin can sign in after a restore: a command on the server machine that sets an admin's password (or makes a named QNAP user an admin), or the setup screen offered again until an admin has a password.
- **Stable ids (larger).** Use a stable QNAP identifier instead of the username so a rename keeps the account; needs a QNAP API check and a schema step.
- **Rename and merge.** Let an admin map a renamed or new QNAP user onto an existing account; also the cross-platform path.
- **Keep or drop `provider`.** Keep it in the schema (the takeover protection above); dropping it would need a schema step and a data rewrite and removes the only protection. The decision belongs to this milestone.

## Open questions

- Both directions or only QNAP to standalone?
- Converted users: admin sets each password, or one-time passwords shown once?
- Recovery with no admin: a command on the server, or the setup screen again?
- Does the archive format get a version or platform field, and how is an older archive without one treated (assume the restoring server's platform, with a warning)?

## Out of scope

Third-party sign-in (Google, Apple and similar) is not part of this; "provider" here only means which system checks the password.

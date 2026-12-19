# Accounts across platforms (milestone 15, planned)

**Status: the problem is understood; the new design is not chosen.** Found on 2026-12-20 while reviewing the Members page. This page is the input for a redesign: what the current design is, what is good and bad about it, and what the new one must do. Related: [architecture.md § Auth](architecture.md), [backup.md](backup.md), [mobile.md § Server identity](mobile.md#server-identity), [roadmap.md](roadmap.md).

## The critical point

**The `provider` column is part of who the account is.** An account is `(provider, provider_subject)`, for example `(qnap, alice)` or `(local, alice)`, and the user's library hangs off that account's `user.id` (`accounts/{user_id}/library.db`). So **how a person proves who they are (the login method) and who they are (the account that owns the photos) are one thing.** Change the login method (move from QNAP to Windows, or the other way) and the person becomes a different account, or no account at all. The photos do not move with them, because the photos belong to the account, and the account is defined by the method.

That one decision is the source of every problem below. The `provider` column is not itself wrong; it is where a design shortcut shows.

## How it works today

- `user`: `id`, `provider` (`local` or `qnap`), `provider_subject` (the username), `role`, `display_name`, locale and time zone. `local_credential`: `user_id`, `password_hash` (local accounts only). `auth/providers.py`.
- **The server's platform setting, not the account, decides who checks a password.** Standalone login looks only at `local` accounts and `local_credential`. QNAP login asks QTS and then finds or creates the `qnap` account for the answer.
- A QNAP account stores **no password** in mosaicWave ([architecture.md](architecture.md): "no mosaicWave password table on this profile").
- The first account created is an admin only if the user table is empty. First-run setup is offered only on standalone with an empty user table.
- A restore replaces the site database, user table included. Every restore ends every sign-in ([backup.md](backup.md)).

## Pro and con of the current design

| | Pro | Con |
| --- | --- | --- |
| Simplicity | One table, one unique key `(provider, subject)`, no join. The code is short and easy to read. | The key mixes identity and login method, so neither can change without the other. |
| QNAP | No mosaicWave passwords on a NAS, as the architecture requires; a person uses their NAS password; a NAS user who is deleted or disabled can no longer sign in; first sign-in creates the account with no admin work. | The account is only the username text. A renamed NAS user is a new account with an empty library; two NAS machines with different user lists look like different people. |
| Separation | A local `alice` and a QNAP `alice` cannot be the same account, so a stranger's QNAP login cannot inherit a restored local library. | The protection exists only because a restore has no platform check; it turns the risk into a lockout, which is safer but does not help anyone. |
| Single platform | Works well for an install that never changes platform, which is every install until someone moves. | There is no path for the day someone does: no migration, no warning, no admin recovery. |
| Restore | A restore is an exact swap of the site database; nothing to merge. | The restore brings accounts the new platform cannot authenticate, and says nothing about it. |
| Verification | The platform's own check (QTS, or the local hash) is the only proof, so there is nothing extra to get wrong. | There is no way to say "this new login is the same person as that old account", so identity cannot be carried over, claimed or recovered. |
| Admin | The first-account rule gives a new install an admin automatically. | After a restore the table is not empty, so that rule silently fails: no setup screen on standalone, no admin on QNAP. |

## What goes wrong, in order of how bad it is

1. **QNAP archive onto a standalone server: nobody can sign in.** The restored accounts are `qnap` with no stored password; standalone login only sees `local`; setup is not offered because the table is not empty. The way out is the offline restore or a wipe.
2. **Standalone archive onto a QNAP: nobody is an admin.** QNAP login creates a `qnap` account, an admin only on an empty table, so every NAS user becomes a member. Nobody can open the admin pages or turn off maintenance mode. The restored local accounts and their libraries stay in the data folder, unreachable.
3. **A restore does not know the platform.** The archive does not record where it was made and `backup.py`, `restore.py` and the schema steps never check. The admin gets no warning before the damage.
4. **A renamed or different QNAP user gets a new empty library.** The username is the identity, and it is not stable.
5. **No way to prove "same person".** Nothing links an old account to a new login, so migration, claiming an account and recovery cannot be built on this model without a new concept.
6. **Local and QNAP usernames follow different rules** (local names are normalised, QNAP names are used as typed), so a mapping by name alone is not reliable.
7. **A cosmetic one:** the field shows in no UI, so nobody learns it exists until it bites. The Members table had a "Sign-in" column for it and dropped it.

## What the new design must do

1. **Separate the person from the login method.** A stable account (user id, name, role, owns the library) and one or more *login methods* attached to it. Photos belong to the account, never to a method.
2. **Survive a restore on any platform.** Every account arrives intact with its library. Methods the new platform cannot use are kept but marked unusable; the admin is told which accounts cannot sign in yet.
3. **Always leave a way in.** After any restore at least one admin can sign in, or there is a documented recovery on the server machine. No state where nobody can reach the admin pages.
4. **Make identity changes an explicit, verified step.** Linking a new login to an existing account (a QNAP user to a restored local account, or the reverse, or a renamed user) needs an admin decision or proof, and is never a side effect of signing in with a matching name.
5. **Keep the takeover protection.** A stranger must not get a library by choosing the same username. Whatever replaces the provider prefix must be at least as strict.
6. **Record the platform.** Every archive and database knows where it was made, so a restore can warn, convert or refuse before anything is replaced.
7. **No passwords stored for a QNAP account** unless the owner chooses to convert it; the rule in [architecture.md](architecture.md) stays for a QNAP install.
8. **Same on both clients.** Web and the mobile apps use the one `/api/v1` sign-in; an account change must not need an app change beyond a clear message (the app already handles a restored or replaced server, [mobile.md](mobile.md#server-identity)).
9. **Upgrade without loss.** An existing install's accounts migrate in a numbered schema step ([schema.md](schema.md#schema-versions)) with no change for a user who never moves platform.
10. **Room for third-party sign-in.** The model must accept a login method of another kind (an OIDC issuer and an external id) without a second change to accounts; see [Third-party sign-in](#third-party-sign-in-designed-for-built-later). It is designed for now and built later.
11. **Room for multi-factor sign-in.** An account can hold zero or more factors, and sign-in can ask for a further step before a session is issued, for browsers and apps alike; see [Multi-factor sign-in](#multi-factor-sign-in-designed-for-built-later). Designed for now, built later.
12. **Checked against the whole feature list.** The model is not accepted until it has been walked through [Account features checked against the design](#account-features-checked-against-the-design) and every row has a place to go.

## Design directions (none chosen)

- **A. Account plus login methods.** Keep `user` as the account; move `provider`, `provider_subject` and the credential into a `login_method` table (`user_id`, `kind`, `subject`, optional hash, `usable_here`). A user can have a `local` and a `qnap` method at once. Restore keeps accounts and methods; a method of the wrong kind for the platform is unusable until the admin acts. Cleanest answer to points 1 to 4; needs a schema step and a changed login path.
- **B. Conversion at restore.** Keep today's table, and on a cross-platform restore ask the admin to convert accounts: QNAP to local (same `user_id`, new passwords set by the admin or shown once) or local to QNAP (each account claimed by the NAS user of the same name on that person's first sign-in, approved at restore time). Smaller than A but leaves the identity model as it is and has to be repeated each time.
- **C. Stable external id.** Identify a QNAP user by an id QTS keeps (instead of the name) so a rename keeps the account. Needs a check that QTS exposes one reliably (unconfirmed). Fixes problem 4 only; works with A or B.
- **D. Restore guard and recovery only (minimum).** Record the platform in every archive; warn or refuse on a cross-platform restore; add an admin recovery command. Prevents the lockout but does not enable the move.
- **Keep or drop `provider`:** A makes the question moot (the kind moves into `login_method`). Under B, D or C it stays as it is.

Likely shape: D first (cheap, safe), then A with the verified linking flow from point 4. This is a recommendation, not a decision.

## Identity verification, to settle in the design

- How is a new login proven to belong to an existing account: an admin links it, the person confirms with the old method while it still works, a one-time code on the server machine, or something else?
- Is a claim by matching name ever allowed, and only when the admin approved it during the restore?
- What does an admin do when no admin can sign in (a command on the server machine, a recovery code, or the setup screen again)?
- What does the app show, and does it need a new `code` in `/auth/status` or the login error?

## Open questions

- Both directions of a move, or QNAP to standalone first?
- Converted users: admin sets each password, or one-time passwords shown once?
- How does an archive without a platform field (every archive made so far) get treated: assume the restoring server's platform with a warning?
- Does a QNAP install allow a local method at all (for example a break-glass admin), given the "no passwords on a NAS" rule?
- Can one person have more than one login method at the same time, and which one wins on a conflict?

## Account features checked against the design

The redesign is done once, so the whole account feature list is on the table before the model is accepted. Every row is **in the scope of the design** and **built later**, one at a time. The column on the right is what the model must hold so the feature can be added without another redesign.

| Group | Feature | Today | The model must allow |
| --- | --- | --- | --- |
| Lifecycle | Disable or suspend an account and re-enable it; delete with a choice for the library (export first, keep, or erase); transfer a library to another account | A soft-delete flag (`deleted_at`); no UI, no rules for the library | A status on the account (active, disabled, deleted); a library that can be re-pointed to another account |
| Passwords | Change own password; admin reset; force a change at first sign-in; rules beyond "8+" | Admin can only add a member | A password-state field on the local method (`must_change`, changed-at); a policy setting |
| Recovery | "Forgot password" on a self-hosted server with no mail; admin recovery when no admin can sign in | None | A recovery path that does not rely on mail; recovery codes shared with MFA |
| Onboarding | An invite link or code instead of the admin typing a password; whether self-registration exists | Admin types the password | An `invite` concept (account created in a pending state, claimed by the first login method) |
| Contact | An optional verified email, for recovery or alerts, never an identity key | Not stored | An optional contact field with a verified flag, separate from login methods |
| Roles and limits | Roles beyond admin and member (for example read-only, guest); a storage quota per person | Two roles; no quota | A role that is data, not two hard-coded names; a per-account limits record |
| Sessions | An admin view of who is signed in; "sign out everywhere"; a notice for a new device | Users see only their own devices (`/me/sessions`) | Sessions that carry the login method and factor used |
| Abuse | Rate limit and lockout for failed local sign-ins; an audit log of sign-ins and admin actions on accounts | QNAP has its own delay; local has none; no account audit log | A place to record attempts per account and per address; an event log |
| Programmatic access | Personal access tokens or app passwords for scripts and tools | None | A credential kind that is not a person's login, revocable, scoped |
| Sharing | Who may see what across accounts: share links (milestone 11, deferred), later family or groups; how a guest with no account is identified | Not in the model | A guest or link identity that is not a full account; a grant between accounts that does not give an admin access |
| Privacy | "Delete my account and data" for the person | Per-user export exists; no account deletion | Deletion rules for the library and the account row (see Lifecycle) |
| Admin rules | The "no admin bypass" rule: an admin manages accounts but cannot read another person's library; no impersonation | Rule is in [architecture.md](architecture.md) | Unchanged; every account action stays inside it |
| Platform moves | Restore guard, conversion, verified linking, recovery | Written above | Account separate from login methods |
| Sign-in methods | Third-party sign-in; multi-factor | Written below | Login methods table; factors table; multi-step sign-in |

**Not server-side:** an app lock with Face ID or a fingerprint is a client feature and belongs in the mobile repo.

Open: self-registration (ever, or invite only); what a guest is (an account with a role, or a separate identity); whether a quota is in this model or comes with sharing; where the audit log of account actions is stored (site database or a log file).

## Multi-factor sign-in: designed for, built later

A second proof after the first method passes (an authenticator code, recovery codes, a passkey) is **in the scope of the design** and **not in the scope of the build**. It is not another login method: it is an extra step on top of one.

What it asks of the model:

- **Factors belong to the account.** An account holds zero or more factors (a TOTP secret, a set of recovery codes, later passkeys), stored apart from the login methods, so it works the same whichever method the person used first.
- **Sign-in can take more than one step.** Today `POST /auth/login` issues a session in one call and both the web and the apps assume it. The contract needs room for "the first proof passed, a second is needed" before any session exists, for browsers and apps alike. Adding that later without room for it would change the sign-in contract for every client again.
- **Lockout needs a plan.** Recovery codes, and what an admin does for someone who lost a factor, must be part of the design, and never a way round the factor.
- **Guessing is limited.** Code attempts are rate limited per account.

What would make it too big for this milestone: the second step in `/auth/login`, a verify endpoint, enrollment with a QR code, recovery codes, the web and app screens, rate limiting, strings in three languages, tests and the OpenAPI and Postman changes. That is a milestone of its own.

Project-specific points:

- **QNAP has its own two-step verification.** How the QTS password check (`verify_qnap_password`) behaves for a NAS user who has it on is **not confirmed**; it may fail unless the check handles a code. It needs a test on a real NAS.
- **Third-party issuers do their own MFA.** A Google or Apple result already includes their check, so mosaicWave's own factor mainly matters for local accounts on a standalone server.

Open: which factor first (TOTP, recovery codes or passkeys); whether admins must use one; how the QNAP verification interacts with the password check.

## Third-party sign-in: designed for, built later

Sign in with an outside identity service (Google, Apple, Microsoft or a company OIDC issuer) is **in the scope of the design** and **not in the scope of the build**. The new account model must leave room for it, so adding it later is one more login method kind and not another redesign of accounts.

What it asks of the model:

- **Many methods per account.** A person may hold a password and a Google login on one account. A method row carries its `kind`, the issuer, and the external id (the OIDC `sub`, never the email, which can change and is not always verified).
- **Linking is the dangerous step.** Linking by email address is a known takeover path (whoever controls the address, or an issuer that does not verify it, takes the account). Linking must be explicit: the person proves an existing method first, or an admin approves. This is the same verification step as in "Identity verification" above.
- **The admin turns issuers on.** Client id and secret per issuer live in site settings, never in git, docs or an archive; all off by default. A host with no internet or no trusted HTTPS address simply does not offer them (the issuer redirects back to the server, so it needs a reachable HTTPS address; it fits a hosted server better than a LAN-only NAS).
- **Apps use the system browser.** The app opens the system browser for the issuer, receives the result, and exchanges it for the usual bearer session. The server still does not learn the client type and `/api/v1` keeps one sign-in model; the change to the contract is additive.
- **Platform moves get easier.** An OIDC login behaves the same on QNAP, Windows and Linux, so it survives a cross-platform restore once the host address and the issuer's redirect setting are updated.
- **Naming.** In the code "provider" means which system checks the password. In the new design use *login method kind* for that, and keep "provider" for an OIDC issuer.

Open: which issuers; whether linking by a verified email is ever allowed (default no); whether a QNAP install offers it at all.

"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiFetch, AppUser, Me, readDetail } from "./api";
import { PasswordInput } from "./PasswordInput";

type Props = {
  me: Me;
  platform: string;
};

/**
 * Admin only: the people who can sign in. A table of every account and, on a standalone server, the form
 * that adds a member. On a QNAP the accounts are the NAS's own, so only the note is shown.
 */
export function MembersView({ me, platform }: Props) {
  const { t } = useTranslation(["members", "common"]);
  const [users, setUsers] = useState<AppUser[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [newUser, setNewUser] = useState({ username: "", password: "", display_name: "" });
  const [memberFieldsLocked, setMemberFieldsLocked] = useState(true);

  const load = useCallback(async () => {
    try {
      const res = await apiFetch("/api/v1/users");
      if (!res.ok) {
        setError(await readDetail(res));
        setUsers((prev) => prev ?? []);
        return;
      }
      setError(null);
      setUsers((await res.json()) as AppUser[]);
    } catch (err: unknown) {
      setUsers((prev) => prev ?? []);
      setError(err instanceof Error ? err.message : t("members:loadFailed"));
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  async function createUser(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await apiFetch("/api/v1/users", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...newUser, role: "member" }),
      });
      if (!res.ok) {
        setError(await readDetail(res));
        return;
      }
      setNewUser({ username: "", password: "", display_name: "" });
      await load();
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card settings titled-sections">
      <div className="gallery-head">
        <h2>{t("members:title")}</h2>
      </div>
      <p className="detail">{t("members:help")}</p>
      {error && <p className="status fail">{error}</p>}
      {users === null && !error && <p className="detail">{t("common:loading")}</p>}
      {users && users.length > 0 && (
        <table className="members-table" aria-label={t("members:table.label")}>
          <thead>
            <tr>
              <th scope="col">{t("members:table.username")}</th>
              <th scope="col">{t("members:table.displayName")}</th>
              <th scope="col">{t("members:table.role")}</th>
              <th scope="col">{t("members:table.source")}</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>
                  {u.username}
                  {u.id === me.id && <span className="detail"> {t("members:table.you")}</span>}
                </td>
                <td>{u.display_name}</td>
                <td>{t(`members:role.${u.role}`, { defaultValue: u.role })}</td>
                <td>{t(`members:provider.${u.provider}`, { defaultValue: u.provider })}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {platform === "qnap" ? (
        <p className="detail">{t("members:qnap")}</p>
      ) : (
        <>
          <form aria-hidden="true" autoComplete="on" className="autofill-decoy">
            <input type="text" name="username" autoComplete="username" tabIndex={-1} />
            <input type="password" name="password" autoComplete="current-password" tabIndex={-1} />
          </form>
          <form className="import" autoComplete="off" onSubmit={createUser}>
            <label htmlFor="add_username" className="section-title divided">
              {t("members:add.title")}
            </label>
            <input
              id="add_username"
              name="add_username"
              placeholder={t("members:add.username")}
              value={newUser.username}
              onChange={(e) => setNewUser({ ...newUser, username: e.target.value })}
              autoComplete="off"
              data-1p-ignore
              data-lpignore="true"
              readOnly={memberFieldsLocked}
              onFocus={() => setMemberFieldsLocked(false)}
              required
            />
            <input
              id="add_display_name"
              name="add_display_name"
              placeholder={t("members:add.displayName")}
              value={newUser.display_name}
              onChange={(e) => setNewUser({ ...newUser, display_name: e.target.value })}
              autoComplete="off"
              data-1p-ignore
              data-lpignore="true"
              readOnly={memberFieldsLocked}
              onFocus={() => setMemberFieldsLocked(false)}
            />
            <PasswordInput
              id="add_password"
              name="add_password"
              placeholder={t("members:add.password")}
              value={newUser.password}
              onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
              autoComplete="new-password"
              data-1p-ignore
              data-lpignore="true"
              readOnly={memberFieldsLocked}
              onFocus={() => setMemberFieldsLocked(false)}
              required
              minLength={8}
            />
            <div className="button-row">
              <button type="submit" disabled={busy}>
                {t("members:add.create")}
              </button>
            </div>
          </form>
        </>
      )}
    </section>
  );
}

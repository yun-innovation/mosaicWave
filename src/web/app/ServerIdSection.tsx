"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiFetch, HostSettings, readDetail } from "./api";
import { routeHash } from "./hashRoute";
import type { MaintenanceStatus } from "./types";

/**
 * Admin Server page, Server identity: the id apps use to recognise this library, and the action that
 * gives a hand-copied database a new one. Design: doc/mobile.md § Server identity.
 */
export function ServerIdSection({ maintenance }: { maintenance: MaintenanceStatus }) {
  const { t } = useTranslation(["settings", "common"]);
  // Making this a new server ends every sign-in, so it only runs under maintenance mode (like Move library).
  const maintenanceOn = maintenance.state === "on";
  const [ids, setIds] = useState<Pick<HostSettings, "server_id" | "data_epoch" | "instance_id"> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await apiFetch("/api/v1/settings");
      if (!res.ok) {
        setError(await readDetail(res));
        return;
      }
      setIds((await res.json()) as HostSettings);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("settings:loadFailed"));
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  async function reset() {
    if (!window.confirm(t("settings:serverId.confirm"))) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch("/api/v1/site/id/reset", { method: "POST" });
      if (!res.ok) {
        setError(await readDetail(res));
        return;
      }
      // Every sign-in ended, this one too, so the page cannot ask the server again: show what it answered.
      const body = (await res.json()) as { server_id: string; data_epoch: number };
      setIds((old) => (old ? { ...old, server_id: body.server_id, data_epoch: body.data_epoch } : old));
      setNotice(t("settings:serverId.done"));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("settings:serverId.failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="import">
      <h3 className="section-title divided">{t("settings:serverId.title")}</h3>
      <p className="detail">{t("settings:serverId.help")}</p>
      {error && <p className="status fail">{error}</p>}
      {notice && !error && <p className="detail">{notice}</p>}
      {ids && (
        <>
          <p className="detail">{t("settings:serverId.serverId", { id: ids.server_id })}</p>
          <p className="detail">{t("settings:serverId.epoch", { epoch: ids.data_epoch })}</p>
          <p className="detail">{t("settings:serverId.instance", { id: ids.instance_id })}</p>
          {!maintenanceOn && (
            <p className="detail">
              {maintenance.state === "draining"
                ? t("settings:serverId.needsMaintenanceDraining")
                : t("settings:serverId.needsMaintenance")}{" "}
              <a href={routeHash({ view: "maintenance", albumId: null })}>{t("settings:move.openMaintenance")}</a>
            </p>
          )}
          {maintenanceOn && (
            <>
              <p className="detail">{t("settings:serverId.resetHelp")}</p>
              <div className="button-row">
                <button type="button" disabled={busy} onClick={() => void reset()}>
                  {busy ? t("common:working") : t("settings:serverId.reset")}
                </button>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

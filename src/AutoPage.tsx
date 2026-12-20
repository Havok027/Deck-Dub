import { Focusable, Navigation, Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { autoStart, autoStatus, autoStop, getRegions, translateRegionNow } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { AutoStatus, OnceResult, Region } from "./types";
import { GButton } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;

export default function AutoPage() {
  const app = (Router as any)?.MainRunningApp;
  const key: string = app?.appid ? String(app.appid) : "default";
  const gameName: string = app?.display_name ?? "";

  const [st, setSt] = useState<AutoStatus | null>(null);
  const [regions, setRegions] = useState<Region[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [manual, setManual] = useState<Record<string, OnceResult>>({});

  const refresh = () => autoStatus().then(setSt).catch(() => undefined);

  useEffect(() => {
    void refresh();
    getRegions(key).then((p) => setRegions(p.regions)).catch(() => undefined);
    const id = setInterval(() => void refresh(), 1500);
    return () => clearInterval(id);
  }, []);

  const running = !!st?.running;

  const toggle = async () => {
    setBusy(true);
    setMsg("");
    try {
      if (running) {
        await autoStop();
      } else {
        const r = await autoStart(key, gameName);
        if (!r.ok) setMsg(te(r.error));
      }
      await refresh();
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const now = async (rid: string) => {
    setBusy(true);
    setMsg("");
    try {
      const r = await translateRegionNow(key, rid);
      setManual((m) => ({ ...m, [rid]: r }));
      if (!r.ok) setMsg(te(r.error));
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const tot = st?.totals ?? {};
  const avoided = (tot.idle_cycles ?? 0) + (tot.no_text ?? 0) + (tot.same ?? 0) + (tot.cached ?? 0);
  const stateLabel = (s: string) => (s ? t(`auto_st_${s}`) : t("auto_waiting"));

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("auto_title")}</b>
        <span className="px-hint" style={{ padding: 0 }}>{gameName ? t("rg_game", { name: gameName }) : t("rg_default")}</span>
      </div>
      <div className="px-scroll">
        <Focusable className="px-btnrow" {...ROW}>
          <GButton on={!running} disabled={busy} onClick={() => void toggle()}>{running ? t("auto_off") : t("auto_on")}</GButton>
          <GButton disabled={busy} onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
        </Focusable>
        <div className="px-label">
          {running ? t("auto_running") : t("auto_stopped")}
          {st?.paused === "battery" ? ` · ${t("auto_paused_battery")}` : ""}
          {st?.battery ? ` · ${t("auto_battery", { pct: st.battery.pct })}` : ""}
        </div>
        {msg && <div>{msg}</div>}
        <div>{t("auto_stats", { ocr: tot.ocr ?? 0, tr: tot.translated ?? 0, cache: tot.cached ?? 0 })}</div>
        <div className="px-hint" style={{ padding: 0 }}>{t("auto_saved", { n: avoided })}</div>
        {regions.length === 0 && <div className="px-hint" style={{ padding: 0 }}>{t("auto_none")}</div>}
        {regions.map((r, i) => {
          const rs = st?.regions.find((x) => x.id === r.id);
          const mr = manual[r.id];
          const orig = mr?.found ? mr.text : rs?.last_text;
          const tr = mr?.found ? mr.translation : rs?.last_translation;
          return (
            <div key={r.id} style={{ marginTop: 10 }}>
              <div className="px-label" style={{ marginBottom: 2 }}>
                {t("rg_region", { n: i + 1 })} · {r.mode === "auto" ? t("rg_auto") : t("rg_manual")}
                {running && r.mode === "auto" && rs ? ` · ${stateLabel(rs.state)} · ${t("auto_next", { s: Math.round(rs.next_in) })}` : ""}
              </div>
              {orig ? <div><b>{t("auto_orig")}:</b> {orig}</div> : null}
              {tr ? <div><b>{t("auto_tr")}:</b> {tr}{mr?.found && mr.cached ? ` (${t("auto_cached")})` : ""}</div> : null}
              {mr && mr.ok && !mr.found && <div>{t("auto_found_none")}</div>}
              {rs?.last_error ? <div>{te(rs.last_error)}</div> : null}
              <Focusable className="px-btnrow" {...ROW}>
                <GButton disabled={busy} onClick={() => void now(r.id)}>{t("auto_now")}</GButton>
              </Focusable>
            </div>
          );
        })}
        <div className="px-hint" style={{ padding: 0, marginTop: 10 }}>{t("auto_hint")}</div>
      </div>
      <Signature />
    </Focusable>
  );
}

import { Navigation, Router, SliderField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { FaKey } from "react-icons/fa";
import { autoStart, autoStatus, autoStop, getSettings, ping, saveSettings } from "./api";
import { lang, t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { Settings } from "./types";
import { ROUTE, ROUTE_GUIDE, ROUTE_REGIONS } from "./types";
import { GButton, useQamPause } from "./ui";

/**
 * Painel único do QAM (0.8.6, desenho da foto de referência do Mauro):
 * ligar/desligar, modo Manual/Automático com tempo de captura, ajuste das
 * legendas e chave de API — tudo numa página, sem itens técnicos no fluxo
 * principal (diagnóstico/OCR/atalho continuam nas sub-rotas existentes).
 * Com o painel aberto as boxes ficam ocultas (useQamPause).
 */
export default function QamPanel() {
  useQamPause();
  const [cfg, setCfg] = useState<Settings | null>(null);
  const [on, setOn] = useState(false);
  const [version, setVersion] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const pending = useRef<Record<string, unknown>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    getSettings().then(setCfg).catch(() => undefined);
    ping().then((p) => setVersion(p.version || "")).catch(() => undefined);
    const poll = () => autoStatus().then((s) => setOn(!!s.running)).catch(() => undefined);
    void poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, []);

  /** Ajuste local imediato; grava no backend com um respiro (slider não vira enxurrada). */
  const patch = (p: Partial<Settings>) => {
    setCfg((c) => (c ? { ...c, ...p } : c));
    pending.current = { ...pending.current, ...p };
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      const body = pending.current;
      pending.current = {};
      saveSettings(body).catch(() => undefined);
    }, 250);
  };

  const toggle = async () => {
    setBusy(true);
    setMsg("");
    try {
      if (on) {
        await autoStop();
        setOn(false);
      } else {
        const app = (Router as any)?.MainRunningApp;
        const r = await autoStart(app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
        if (r.ok) setOn(true);
        else setMsg(te(r.error));
      }
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const fmt = (n: number) => (lang() === "en" ? String(n) : String(n).replace(".", ","));
  const off = !cfg;

  return (
    <div className="px-glass-scope px-qam">
      <style>{CSS_ALL}</style>

      <div className="px-qam-head">
        <div>
          <div className="px-qam-name">{t("app")}</div>
          <div className="px-qam-ver">{version ? `v${version} · ` : ""}{t("sign")}</div>
        </div>
        <div className="px-qam-badge">
          {t("qam_shortcut")}: <b>LB</b> + <b>R3</b>
        </div>
      </div>

      <GButton className="px-qam-power" disabled={busy} onClick={() => void toggle()}>
        <span className={`px-pill ${on ? "px-pill-on" : "px-pill-off"}`}>{on ? t("qam_on") : t("qam_off")}</span>
        <span>
          <span className="px-qam-power-main">{t("qam_active")}</span>
          <br />
          <span className="px-qam-power-sub">{on ? t("qam_press_off") : t("qam_press_on")}</span>
        </span>
      </GButton>
      {msg && <div className="px-qam-msg">{msg}</div>}

      <div className="px-qam-sec">{t("mode_sec")}</div>
      <div className="px-qam-seg">
        <GButton on={cfg?.mode === "manual"} disabled={off} onClick={() => patch({ mode: "manual" })}>
          <span className="px-qam-seg-main">{t("mode_manual")}</span>
          <span className="px-qam-seg-sub">{t("mode_manual_sub")}</span>
        </GButton>
        <GButton on={cfg?.mode === "auto"} disabled={off} onClick={() => patch({ mode: "auto" })}>
          <span className="px-qam-seg-main">{t("mode_auto")}</span>
          <span className="px-qam-seg-sub">{t("mode_auto_sub")}</span>
        </GButton>
      </div>

      {cfg?.mode === "auto" && (
        <div className="px-qam-card">
          <div className="px-qam-card-title">{t("mode_auto_card")}</div>
          <SliderField
            label={t("capture_time", { s: fmt(cfg.capture_time) })}
            value={cfg.capture_time}
            min={0.5}
            max={5}
            step={0.5}
            showValue={false}
            onChange={(v: number) => patch({ capture_time: v })}
          />
          <div className="px-qam-labels">
            <span>{t("capture_less")}</span>
            <span>{t("capture_mid")}</span>
            <span>{t("capture_more")}</span>
          </div>
          <div className="px-qam-labels" style={{ opacity: 0.9 }}>
            <span>{t("capture_balanced", { s: fmt(cfg.capture_time) })}</span>
          </div>
        </div>
      )}
      {cfg?.mode === "manual" && (
        <GButton onClick={() => Navigation.Navigate(ROUTE_REGIONS)}>
          {`${t("adjust_areas")} · ${t("adjust_areas_sub")}`}
        </GButton>
      )}

      <div className="px-qam-sec">{t("box_sec")}</div>
      <SliderField
        label={t("box_opacity", { n: cfg?.box_opacity ?? 85 })}
        value={cfg?.box_opacity ?? 85}
        min={0}
        max={100}
        step={5}
        showValue={false}
        disabled={off}
        onChange={(v: number) => patch({ box_opacity: v })}
      />
      <div className="px-qam-labels"><span>{t("box_opacity_hint")}</span></div>
      <SliderField
        label={t("box_size", { n: cfg?.box_text_size ?? 16 })}
        value={cfg?.box_text_size ?? 16}
        min={12}
        max={28}
        step={1}
        showValue={false}
        disabled={off}
        onChange={(v: number) => patch({ box_text_size: v })}
      />
      <div className="px-qam-labels">
        <span>{t("box_small")}</span>
        <span>{t("box_medium")}</span>
        <span>{t("box_large")}</span>
      </div>
      <div className="px-qam-color">
        <span>{t("box_color")}</span>
        <GButton on={cfg?.box_text_color === "white"} disabled={off} onClick={() => patch({ box_text_color: "white" })}>
          <span className="px-dot" style={{ background: "#ffffff" }} /> {t("color_white")}
        </GButton>
        <GButton on={cfg?.box_text_color === "yellow"} disabled={off} onClick={() => patch({ box_text_color: "yellow" })}>
          <span className="px-dot" style={{ background: "#ffd94d" }} /> {t("color_yellow")}
        </GButton>
      </div>
      <SliderField
        label={t("box_margin", { n: cfg?.box_margin ?? 12 })}
        value={cfg?.box_margin ?? 12}
        min={0}
        max={24}
        step={1}
        showValue={false}
        disabled={off}
        onChange={(v: number) => patch({ box_margin: v })}
      />

      <div className="px-qam-sec">{t("cfg_sec")}</div>
      <GButton icon={<FaKey />} onClick={() => Navigation.Navigate(ROUTE)}>
        {`${t("api_open")} · ${t("api_sub")}`}
      </GButton>
      {msg && cfg?.mode === "manual" && (
        <GButton onClick={() => Navigation.Navigate(ROUTE_GUIDE)}>{t("guide_open")}</GButton>
      )}
      <div className="px-hint" style={{ padding: "10px 2px 0" }}>{t("qam_hint_boxes")}</div>
      <Signature className="px-sign" />
    </div>
  );
}

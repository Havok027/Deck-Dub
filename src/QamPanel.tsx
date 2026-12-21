import { ButtonItem, DropdownItem, Field, Navigation, PanelSection, PanelSectionRow, Router, SliderField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { FaKey } from "react-icons/fa";
import { autoStart, autoStatus, autoStop, getSettings, getShortcut, ocrInstallFamily, ocrStatus, ping, saveSettings } from "./api";
import { lang, t, te } from "./i18n";
import { CSS_ALL } from "./styles";
import { applyShortcutState, comboText } from "./shortcut";
import type { AutoStatus, OcrStatus, Settings, ShortcutState } from "./types";
import { ROUTE, ROUTE_GUIDE, ROUTE_SHORTCUT } from "./types";
import { resetGuideToPhoto } from "./GuidePage";
import { GButton, useQamPause } from "./ui";

/**
 * Painel único do QAM (desenho aprovado na 0.8.6): ligar/desligar, modo
 * Manual/Automático com tempo de captura, idioma do jogo com download do
 * modelo, ajuste das legendas e chave de API — tudo numa página.
 *
 * 0.8.8: reconstruído com os componentes nativos do Decky
 * (PanelSection/PanelSectionRow/ButtonItem/SliderField/DropdownItem/Field),
 * que já nascem na largura do QAM. O painel antigo lutava com CSS global
 * contra o Field do Steam e vazava/cortava na direita (foto do teste da
 * 0.8.7: dropdown, sliders, "Grande" e cores quebrando de linha).
 * Com o painel aberto as boxes ficam ocultas (useQamPause).
 */
export default function QamPanel() {
  useQamPause();
  const [cfg, setCfg] = useState<Settings | null>(null);
  const [on, setOn] = useState(false);
  // Estado intermediário (0.8.9.1): LIGANDO…/DESLIGANDO… com o botão travado
  // até o backend confirmar; sem isso parecia que o toque não pegava e o
  // apertava várias vezes.
  const [transition, setTransition] = useState<"" | "starting" | "stopping">("");
  const [version, setVersion] = useState("");
  const [dlBusy, setDlBusy] = useState(false);
  const [ocr, setOcr] = useState<OcrStatus | null>(null);
  const [status, setStatus] = useState<AutoStatus | null>(null);
  const [shortcut, setShortcut] = useState<ShortcutState | null>(null);
  const [msg, setMsg] = useState("");
  const pending = useRef<Record<string, unknown>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const toggleAt = useRef(0);
  const toggleWant = useRef<boolean | null>(null);

  useEffect(() => {
    getSettings().then(setCfg).catch(() => undefined);
    ocrStatus().then(setOcr).catch(() => undefined);
    ping().then((p) => setVersion(p.version || "")).catch(() => undefined);
    getShortcut().then((next) => { setShortcut(next); applyShortcutState(next); }).catch(() => undefined);
    const poll = () => autoStatus().then((s) => {
      setStatus(s);
      const running = !!s.running;
      if (toggleWant.current !== null) {
        if (running === toggleWant.current && !s.transition) {
          // Backend confirmou: sai do intermediário para o valor final.
          toggleWant.current = null;
          setTransition("");
          setOn(running);
        } else if (Date.now() - toggleAt.current > 15000) {
          // Timeout: volta ao estado real e avisa, sem travar o botão.
          toggleWant.current = null;
          setTransition("");
          setOn(running);
          setMsg(te("unknown"));
        }
        return; // durante a transição o poll não desfaz o LIGANDO…/DESLIGANDO…
      }
      if (s.transition) setTransition(s.transition);
      else { setTransition(""); setOn(running); }
    }).catch(() => undefined);
    void poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, []);

  // Durante Ligando…/Desligando… confirma rápido (poll de 3 s faria o
  // intermediário durar mais que a transição de verdade).
  useEffect(() => {
    if (!transition) return;
    const id = setInterval(() => {
      autoStatus().then((s) => {
        setStatus(s);
        const running = !!s.running;
        if (toggleWant.current !== null && running === toggleWant.current && !s.transition) {
          toggleWant.current = null;
          setTransition("");
          setOn(running);
        } else if (toggleWant.current !== null && Date.now() - toggleAt.current > 15000) {
          toggleWant.current = null;
          setTransition("");
          setOn(running);
          setMsg(te("unknown"));
        }
      }).catch(() => undefined);
    }, 700);
    return () => clearInterval(id);
  }, [transition]);

  const downloading = ocr?.download.running ?? false;
  useEffect(() => {
    if (!downloading) return;
    const id = setInterval(() => {
      ocrStatus().then(setOcr).catch(() => undefined);
    }, 2000);
    return () => clearInterval(id);
  }, [downloading]);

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
    if (transition) return; // travado durante Ligando…/Desligando…
    const want = !on;
    setTransition(want ? "starting" : "stopping"); // intermediário imediato
    setMsg("");
    toggleAt.current = Date.now();
    toggleWant.current = want;
    try {
      if (!want) {
        const r = await autoStop();
        if (!r.ok) throw new Error(r.transition ?? "stop");
      } else {
        const app = (Router as any)?.MainRunningApp;
        const r = await autoStart(app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
        if (!r.ok) {
          toggleWant.current = null;
          setTransition("");
          setOn(false);
          setMsg(te(r.error));
        }
      }
      // Sucesso aqui ainda não é o valor final: quem confirma é o poll do
      // autoStatus (running == desejado, sem transição no backend).
    } catch {
      toggleWant.current = null;
      setTransition("");
      setOn(!want);
      setMsg(te("unknown"));
    }
  };

  const fam = ocr?.families.find((f) => f.id === (cfg?.ocr_language ?? "english"));
  const langOptions = (ocr?.families ?? []).length
    ? (ocr?.families ?? []).map((f) => ({ data: f.id, label: f.installed ? f.label : `${f.label} · ${f.size_mb} MB` }))
    : [{ data: "english", label: "English" }];

  const onDownloadLang = async () => {
    if (!cfg) return;
    setDlBusy(true);
    try {
      await ocrInstallFamily(cfg.ocr_language);
      setOcr(await ocrStatus());
    } catch {
      setMsg(t("lang_download_err"));
    } finally {
      setDlBusy(false);
    }
  };

  const fmt = (n: number) => (lang() === "en" ? String(n) : String(n).replace(".", ","));
  const off = !cfg;

  return (
    <div className="px-qam">
      <style>{CSS_ALL}</style>

      <PanelSection>
        <PanelSectionRow>
          <div className="px-qam-head">
            <div>
              <div className="px-qam-name">{t("app")}</div>
              <div className="px-qam-ver">{version ? `v${version} · ` : ""}{t("sign")}</div>
            </div>
            <GButton
              className="px-qam-badge-btn"
              label={t("sc_title")}
              onClick={() => Navigation.Navigate(ROUTE_SHORTCUT)}
            >
              {shortcut?.buttons.length === 2
                ? `${t("qam_shortcut")}: ${comboText(shortcut.buttons)}${shortcut.supported ? "" : " ⚠"}`
                : t("qam_shortcut_record")}
            </GButton>
          </div>
        </PanelSectionRow>
        {shortcut?.buttons.length === 2 && !shortcut.supported && (
          <PanelSectionRow>
            <div className="px-qam-msg">{t("sc_coverage_warn")}</div>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <ButtonItem
            layout="below"
            bottomSeparator="none"
            label={t("qam_active")}
            description={transition ? t("qam_wait") : on ? t("qam_press_off") : t("qam_press_on")}
            disabled={!!transition}
            onClick={() => void toggle()}
          >
            <span className={`px-pill ${transition ? "px-pill-wait" : on ? "px-pill-on" : "px-pill-off"}`}>
              {transition === "starting" ? t("qam_starting")
                : transition === "stopping" ? t("qam_stopping")
                : on ? t("qam_on") : t("qam_off")}
            </span>
          </ButtonItem>
        </PanelSectionRow>
        {msg && (
          <PanelSectionRow>
            <div className="px-qam-msg">{msg}</div>
          </PanelSectionRow>
        )}
        {(on || transition) && status && (
          // Linha discreta de diagnóstico (0.8.9): fase, leituras, boxes e
          // erro — dá para fotografar o painel em vez de caçar log.
          <PanelSectionRow>
            <div className="px-qam-msg">
              {t("qam_status", {
                phase: t(`ovl_phase_${status.overlay?.phase ?? "off"}`),
                reads: status.totals?.ocr ?? 0,
                boxes: status.overlay?.boxes ?? 0,
              })}
              {(status.overlay?.helper_error || status.error)
                ? ` · ${status.overlay?.helper_error || status.error}` : ""}
            </div>
          </PanelSectionRow>
        )}
      </PanelSection>

      <PanelSection title={t("mode_sec")}>
        <PanelSectionRow>
          <Field label={t("mode_sec")} childrenLayout="below" bottomSeparator="none">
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
          </Field>
        </PanelSectionRow>
        {cfg?.mode === "auto" && (
          <PanelSectionRow>
            <SliderField
              label={t("capture_time", { s: fmt(cfg.capture_time) })}
              description={`${t("capture_less")} · ${t("capture_mid")} · ${t("capture_more")} — ${t("capture_balanced", { s: fmt(cfg.capture_time) })}`}
              value={cfg.capture_time}
              min={0.5}
              max={5}
              step={0.5}
              showValue={false}
              onChange={(v: number) => patch({ capture_time: v })}
            />
          </PanelSectionRow>
        )}
        {cfg?.mode === "manual" && (
          // Manual começa pelo print da tela (guia), só depois ajustar as regiões
          // sobre ele — cair direto no editor sem print era o bug da 0.8.6.
          <PanelSectionRow>
            <ButtonItem
              layout="below"
              label={t("adjust_areas")}
              description={t("adjust_areas_sub")}
              onClick={() => { resetGuideToPhoto(); Navigation.Navigate(ROUTE_GUIDE); }}
            >
              {t("adjust_areas")}
            </ButtonItem>
          </PanelSectionRow>
        )}
      </PanelSection>

      <PanelSection title={t("lang_sec")}>
        <PanelSectionRow>
          <DropdownItem
            label={t("lang_game")}
            description={fam?.installed ? `${t("lang_ready")} ${t("lang_hint")}` : t("lang_hint")}
            rgOptions={langOptions}
            selectedOption={cfg?.ocr_language ?? "english"}
            disabled={off}
            onChange={(o: { data: string }) => patch({ ocr_language: o.data })}
          />
        </PanelSectionRow>
        {fam && !fam.installed && (
          <PanelSectionRow>
            <ButtonItem
              layout="below"
              disabled={dlBusy || downloading}
              onClick={() => void onDownloadLang()}
            >
              {downloading ? t("lang_downloading") : t("lang_download", { mb: fam.size_mb })}
            </ButtonItem>
          </PanelSectionRow>
        )}
        {ocr?.download.error && !downloading && (
          <PanelSectionRow>
            <div className="px-qam-msg">{t("lang_download_err")}</div>
          </PanelSectionRow>
        )}
      </PanelSection>

      <PanelSection title={t("box_sec")}>
        <PanelSectionRow>
          <SliderField
            label={t("box_opacity", { n: cfg?.box_opacity ?? 85 })}
            description={t("box_opacity_hint")}
            value={cfg?.box_opacity ?? 85}
            min={0}
            max={100}
            step={5}
            showValue={false}
            disabled={off}
            onChange={(v: number) => patch({ box_opacity: v })}
          />
        </PanelSectionRow>
        <PanelSectionRow>
          <SliderField
            label={t("box_size", { n: cfg?.box_text_size ?? 16 })}
            description={`${t("box_small")} · ${t("box_medium")} · ${t("box_large")}`}
            value={cfg?.box_text_size ?? 16}
            min={12}
            max={28}
            step={1}
            showValue={false}
            disabled={off}
            onChange={(v: number) => patch({ box_text_size: v })}
          />
        </PanelSectionRow>
        <PanelSectionRow>
          <Field label={t("box_color")} childrenLayout="below" bottomSeparator="none">
            <div className="px-qam-seg">
              <GButton on={cfg?.box_text_color === "white"} disabled={off} onClick={() => patch({ box_text_color: "white" })}>
                <span className="px-dot" style={{ background: "#ffffff" }} /> {t("color_white")}
              </GButton>
              <GButton on={cfg?.box_text_color === "yellow"} disabled={off} onClick={() => patch({ box_text_color: "yellow" })}>
                <span className="px-dot" style={{ background: "#ffd94d" }} /> {t("color_yellow")}
              </GButton>
            </div>
          </Field>
        </PanelSectionRow>
        <PanelSectionRow>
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
        </PanelSectionRow>
      </PanelSection>

      <PanelSection title={t("cfg_sec")}>
        <PanelSectionRow>
          <ButtonItem
            layout="below"
            bottomSeparator="none"
            label={t("api_open")}
            description={t("api_sub")}
            icon={<FaKey />}
            onClick={() => Navigation.Navigate(ROUTE)}
          >
            {t("api_open")}
          </ButtonItem>
        </PanelSectionRow>
        <PanelSectionRow>
          <div className="px-qam-msg">{t("qam_hint_boxes")}</div>
        </PanelSectionRow>
      </PanelSection>
    </div>
  );
}

import { addEventListener, removeEventListener } from "@decky/api";
import { Focusable, Navigation, Router } from "@decky/ui";
import { useEffect, useState } from "react";
import { captureNow, diagnoseCapture, getLastCapture, getRegions, getSettings, ocrDetectRegions, ocrInstall, ocrRead, ocrStatus, saveRegions, translateText } from "./api";
import { fromFinds } from "./areas";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { CaptureInfo, OcrStatus, Region } from "./types";
import { ROUTE_AUTO, ROUTE_REGIONS } from "./types";
import { GButton, useConfiguringPause } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;
const STEP_KEYS = ["g_s1", "g_s2", "g_s3", "g_s5"]; // 0.8.3: sem passo de modo (só automático)
// Guarda o passo ao ir para o ajuste de posição e voltar.
let lastStep = 0;

/** Entrada pelo Manual do painel (0.8.7): o fluxo começa pelo print da tela,
 * não pelo passo onde o guia parou da última vez. */
export function resetGuideToPhoto() {
  lastStep = 1;
}

interface Check {
  id: string;
  ok: boolean;
  text: string;
}

let seq = 0;
const newRegion = (lang: string, over: Partial<Region> = {}): Region => ({
  id: `r${Date.now().toString(36)}`, name: "", x: 0.1, y: 0.78, w: 0.8, h: 0.16,
  lang, mode: "auto", interval: 2, enabled: true, ...over,
});

export default function GuidePage() {
  useConfiguringPause(); // boxes pausadas/limpas enquanto configura
  const app = (Router as any)?.MainRunningApp;
  const key: string = app?.appid ? String(app.appid) : "default";
  const gameName: string = app?.display_name ?? "";

  const [step, setStepState] = useState(lastStep);
  const [ocr, setOcr] = useState<OcrStatus | null>(null);
  const [capOk, setCapOk] = useState<boolean | null>(null);
  const [cap, setCap] = useState<CaptureInfo>({ has: false });
  const [regions, setRegions] = useState<Region[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [checks, setChecks] = useState<Check[] | null>(null);
  const [ocrLang, setOcrLang] = useState("english");

  const setStep = (n: number) => {
    lastStep = n;
    setStepState(n);
    setMsg("");
  };

  const refreshOcr = () => ocrStatus().then(setOcr).catch(() => undefined);
  const refreshCap = () => getLastCapture().then(setCap).catch(() => undefined);

  useEffect(() => {
    let alive = true;
    void refreshOcr();
    void refreshCap();
    diagnoseCapture()
      .then((c) => { if (alive) setCapOk(c.length > 0 && c.every((x) => x.ok)); })
      .catch(() => { if (alive) setCapOk(false); });
    getSettings().then((c) => setOcrLang(c.ocr_language || "english")).catch(() => undefined);
    getRegions(key)
      .then((p) => { if (alive) setRegions(p.regions); })
      .catch(() => undefined);
    // O backend avisa quando a foto fica pronta.
    const onDone = (ok: boolean, _ms: number, error: string, detail?: string) => {
      void refreshCap();
      // Falha do print aparece no guia com o detalhe, não só no toast (0.8.8).
      setMsg(ok ? "" : `${t("cap_fail", { error: te(error || "gst_failed") })}${detail ? ` ${t("cap_detail", { detail })}` : ""}`);
    };
    addEventListener("capture_done", onDone);
    return () => {
      alive = false;
      removeEventListener("capture_done", onDone);
    };
  }, []);

  const installing = ocr?.state === "installing";
  useEffect(() => {
    if (!installing) return;
    const id = setInterval(() => void refreshOcr(), 2000);
    return () => clearInterval(id);
  }, [installing]);

  const run = async (job: () => Promise<void>) => {
    setBusy(true);
    setMsg("");
    try {
      await job();
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const ready = ocr?.state === "ready";
  const photoOk = !!cap.ok && !!cap.preview;

  const onInstall = () => run(async () => {
    await ocrInstall();
    await refreshOcr();
  });

  const onShoot = async () => {
    setMsg("");
    try {
      const r = await captureNow(5);
      setMsg(r.started ? t("cap_started", { s: 5 })
        : r.retry_in ? t("cap_busy_retry", { s: r.retry_in }) : t("cap_busy"));
    } catch {
      setMsg(te("unknown"));
    }
  };

  const persist = async (rs: Region[]) => {
    const p = await saveRegions(key, gameName, rs);
    setRegions(p.regions);
    setMsg(p.warnings.length ? p.warnings.map((w) => t(`warn_${w}`)).join(" ") : t("g_area_saved"));
  };

  const onDefaultArea = () => run(async () => {
    if (regions.length >= 12) {
      setMsg(t("rg_max"));
      return;
    }
    await persist([...regions, newRegion(ocrLang, { id: `r${Date.now().toString(36)}${seq++}` })]);
  });

  // Acha todos os lugares com texto e marca como áreas (as que já existem ficam). O usuário ajusta depois.
  const onFind = () => run(async () => {
    const res = await ocrDetectRegions();
    if (!res.ok) {
      setMsg(te(res.error));
      return;
    }
    const rects = res.rects ?? [];
    if (rects.length === 0) {
      setMsg(t("rg_found_none"));
      return;
    }
    const list = fromFinds(regions, rects, 12);
    await persist(list);
    setMsg(t(regions.length > 0 ? "rg_found_replaced" : "rg_found", { n: list.length }));
  });

  const onTestAll = () => run(async () => {
    const out: Check[] = [];
    setChecks(null);
    const fresh = await getLastCapture();
    setCap(fresh);
    out.push({ id: "photo", ok: !!fresh.ok, text: fresh.ok ? `${fresh.w}x${fresh.h}` : te(fresh.error ?? "no_capture") });
    const r = regions.find((x) => x.enabled) ?? regions[0];
    if (fresh.ok && r) {
      const res = await ocrRead(r.lang, [r.x, r.y, r.w, r.h]);
      const lines = (res.lines ?? []).map((l) => l.text.trim()).filter(Boolean);
      if (!res.ok) {
        out.push({ id: "read", ok: false, text: te(res.error) });
      } else if (lines.length === 0) {
        out.push({ id: "read", ok: false, text: t("g_t_nolines") });
      } else {
        // Cada linha/box separada, como no automático: nada de juntar os textos.
        out.push({ id: "read", ok: true, text: lines.join(" | ") });
        const trs = await Promise.all(lines.slice(0, 7).map((ln) => translateText(ln)));
        const ok = trs.every((tr) => tr.ok);
        out.push({ id: "tr", ok, text: ok ? trs.map((tr) => tr.text ?? "").join(" | ") : te(trs.find((tr) => !tr.ok)?.error) });
      }
    }
    setChecks(out);
  });

  const labelOf = (id: string) => (id === "photo" ? t("g_t_photo") : id === "read" ? t("g_t_read") : t("g_t_tr"));
  const allOk = !!checks && checks.length === 3 && checks.every((c) => c.ok);

  const canNext =
    step === 0 ? ready && capOk === true
      : step === 1 ? photoOk
        : step === 2 ? regions.length > 0
          : false;

  const first = regions[0];
  const boxes = step >= 2 ? regions : [];

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("guide_title")}</b>
        <span className="px-hint" style={{ padding: 0 }}>{gameName ? t("rg_game", { name: gameName }) : t("rg_default")}</span>
      </div>
      <div className="px-edit">
        <div className="px-edit-l">
          {cap.preview ? (
            <div className="px-shot">
              <img src={cap.preview} alt="" />
              {boxes.map((r, i) => (
                <div
                  key={r.id}
                  style={{
                    position: "absolute", left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%`,
                    boxSizing: "border-box", fontSize: 13, fontWeight: 700, lineHeight: 1, padding: 2,
                    border: "2px solid #ffffff", background: "rgba(124,92,255,.3)",
                  }}
                >
                  {i + 1}
                </div>
              ))}
            </div>
          ) : (
            <div className="px-hint" style={{ padding: 0 }}>{t("g_no_photo")}</div>
          )}
        </div>
        <div className="px-edit-r">
          <div className="px-label" style={{ marginBottom: 0 }}>{t("g_step", { n: step + 1, name: t(STEP_KEYS[step]) })}</div>

          {step === 0 && (
            <>
              <div className="px-hint" style={{ padding: 0 }}>{t("g_s1_hint")}</div>
              <div>{ready ? "✓" : "✗"} {ready ? t("g_reader_ok") : installing ? t("ocr_st_installing", { step: t(`step_${ocr?.step || "python"}`) }) : t("g_reader_no")}</div>
              <div>{capOk === null ? "…" : capOk ? "✓" : "✗"} {capOk === false ? t("g_cap_no") : t("g_cap_ok")}</div>
              {ocr?.state === "error" && <div>{t("ocr_st_error", { error: te(ocr.error) })}</div>}
              {!ready && (
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton on disabled={busy || installing} onClick={() => void onInstall()}>{t("ocr_install")}</GButton>
                </Focusable>
              )}
              {!ready && <div className="px-hint" style={{ padding: 0 }}>{t("ocr_hint")}</div>}
            </>
          )}

          {step === 1 && (
            <>
              <div className="px-hint" style={{ padding: 0 }}>{t("g_s2_hint")}</div>
              <div>{photoOk ? `✓ ${t("g_photo_ok")}` : t("g_no_photo")}</div>
              {!photoOk && cap.error && (
                <div>{t("cap_fail", { error: te(cap.error) })}{cap.detail ? ` ${t("cap_detail", { detail: cap.detail })}` : ""}</div>
              )}
              {!ready && (
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton disabled={busy || installing} onClick={() => void onInstall()}>
                    {installing ? t("ocr_st_installing", { step: t(`step_${ocr?.step || "python"}`) }) : t("ocr_install")}
                  </GButton>
                </Focusable>
              )}
              <Focusable className="px-btnrow" {...ROW}>
                <GButton on onClick={() => void onShoot()}>{cap.error ? t("cap_retry") : t("g_shoot")}</GButton>
                <GButton onClick={() => void refreshCap()}>{t("g_refresh")}</GButton>
              </Focusable>
            </>
          )}

          {step === 2 && (
            <>
              <div className="px-hint" style={{ padding: 0 }}>{t("g_s3_hint")}</div>
              <div>{regions.length > 0 ? `✓ ${t("g_area_saved")}` : t("g_area_none")}</div>
              <Focusable className="px-btnrow" {...ROW}>
                <GButton on disabled={busy || !ready || !photoOk} onClick={() => void onFind()}>{t("g_suggest")}</GButton>
                <GButton disabled={busy} onClick={() => void onDefaultArea()}>{t("g_default_area")}</GButton>
              </Focusable>
              {regions.length > 0 && (
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton disabled={busy} onClick={() => Navigation.Navigate(ROUTE_REGIONS)}>{t("g_adjust")}</GButton>
                </Focusable>
              )}
            </>
          )}

          {step === 3 && (
            <>
              <div className="px-hint" style={{ padding: 0 }}>{t("g_s5_hint")}</div>
              <Focusable className="px-btnrow" {...ROW}>
                <GButton on disabled={busy || !first} onClick={() => void onTestAll()}>{busy ? t("g_running") : t("g_run")}</GButton>
              </Focusable>
              {checks && checks.map((c) => (
                <div key={c.id}>{c.ok ? "✓" : "✗"} <b>{labelOf(c.id)}:</b> {c.text}</div>
              ))}
              {checks && <div>{allOk ? t("g_t_ok") : t("g_t_fail")}</div>}
              {allOk && (
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton disabled={busy} onClick={() => Navigation.Navigate(ROUTE_AUTO)}>{t("g_open_auto")}</GButton>
                </Focusable>
              )}
            </>
          )}

          {msg && <div>{msg}</div>}

          <Focusable className="px-btnrow" {...ROW}>
            <GButton onClick={() => (step === 0 ? Navigation.NavigateBack() : setStep(step - 1))}>
              {step === 0 ? t("back") : t("g_prev")}
            </GButton>
            {step < 3 ? (
              <GButton on={canNext} disabled={busy || !canNext} onClick={() => setStep(step + 1)}>{t("g_next")}</GButton>
            ) : (
              <GButton on={allOk} onClick={() => Navigation.NavigateBack()}>{t("g_done")}</GButton>
            )}
          </Focusable>
        </div>
      </div>
      <Signature />
    </Focusable>
  );
}

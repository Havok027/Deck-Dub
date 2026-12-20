import { DropdownItem, Focusable, Navigation } from "@decky/ui";
import { useEffect, useState } from "react";
import { captureNow, diagnoseCapture, getLastCapture, ocrInstall, ocrRead, ocrRemove, ocrStatus } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { CaptureInfo, CheckItem, OcrResult, OcrStatus } from "./types";
import { GButton, useQamPause } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;

const LABELS: Record<string, string> = {
  gst: "gst-launch-1.0", pipewiresrc: "pipewiresrc", videoconvert: "videoconvert", pngenc: "pngenc (PNG)",
  jpegenc: "jpegenc (JPEG)", videoscale: "videoscale", videocrop: "videocrop", decodebin: "decodebin", socket: "PipeWire (socket)",
  pwdump: "pw-dump", node: "Gamescope (fluxo)", gamescope: "Gamescope (processo)",
};

export default function CapturePage() {
  useQamPause(); // boxes ocultas com a UI do plugin aberta (0.8.6)
  const [checks, setChecks] = useState<CheckItem[]>([]);
  const [info, setInfo] = useState<CaptureInfo>({ has: false });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [ocr, setOcr] = useState<OcrStatus>({ state: "none", step: "", error: "", log: [], python: "", families: [], download: { family: "", running: false, error: "" } });
  const [reading, setReading] = useState(false);
  const [ocrLang, setOcrLang] = useState("english");
  const [ocrRes, setOcrRes] = useState<OcrResult | null>(null);

  const pollOcr = async () => {
    try {
      setOcr(await ocrStatus());
    } catch {
      /* mantém o último estado */
    }
  };

  useEffect(() => {
    void pollOcr();
  }, []);

  // Enquanto instala, atualiza o status e o log a cada 2 s.
  useEffect(() => {
    if (ocr.state !== "installing") return;
    const id = setInterval(() => void pollOcr(), 2000);
    return () => clearInterval(id);
  }, [ocr.state]);

  const onInstall = async () => {
    setOcrRes(null);
    try {
      await ocrInstall();
    } catch {
      setMsg(te("unknown"));
    }
    await pollOcr();
  };

  const onRemove = async () => {
    setOcrRes(null);
    try {
      await ocrRemove();
    } catch {
      setMsg(te("unknown"));
    }
    await pollOcr();
  };

  const onRead = async () => {
    setReading(true);
    setOcrRes(null);
    try {
      setOcrRes(await ocrRead(ocrLang, null));
    } catch {
      setMsg(te("unknown"));
    } finally {
      setReading(false);
    }
  };

  const ocrStateText =
    ocr.state === "installing"
      ? t("ocr_st_installing", { step: t(`step_${ocr.step || "python"}`) })
      : ocr.state === "ready"
        ? t("ocr_st_ready")
        : ocr.state === "error"
          ? t("ocr_st_error", { error: te(ocr.error) })
          : t("ocr_st_none");

  const refresh = async () => {
    setBusy(true);
    try {
      const [c, i] = await Promise.all([diagnoseCapture(), getLastCapture()]);
      setChecks(c);
      setInfo(i);
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const start = async (s: number) => {
    setMsg("");
    try {
      const r = await captureNow(s);
      setMsg(r.started ? t("cap_started", { s }) : t("cap_busy"));
    } catch {
      setMsg(te("unknown"));
    }
  };

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("cap_title")}</b>
      </div>
      <Focusable className="px-btnrow" {...ROW}>
        <GButton on onClick={() => start(5)}>{t("cap_5")}</GButton>
        <GButton onClick={() => start(10)}>{t("cap_10")}</GButton>
        <GButton disabled={busy} onClick={() => void refresh()}>{t("cap_refresh")}</GButton>
        <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
      </Focusable>
      <div className="px-scroll">
        {msg && <div className="px-hint">{msg}</div>}
        <div className="px-panel px-col">
          <div className="px-label">{t("cap_last")}</div>
          {!info.has && <div className="px-hint" style={{ padding: 0 }}>{t("cap_none")}</div>}
          {info.has && info.ok && (
            <>
              <div>{t("cap_ok", { w: info.w ?? 0, h: info.h ?? 0, ms: info.ms ?? 0, method: info.method ?? "" })}</div>
              {info.preview ? (
                <img src={info.preview} alt="" style={{ maxWidth: "100%", maxHeight: 240, borderRadius: 8 }} />
              ) : null}
            </>
          )}
          {info.has && !info.ok && (
            <>
              <div>{t("cap_fail", { error: te(info.error) })}</div>
              {info.detail ? <div style={{ opacity: 0.7 }}>{info.detail}</div> : null}
            </>
          )}
        </div>
        <div className="px-panel px-col" style={{ marginTop: 10 }}>
          <div className="px-label">{t("ocr_title")}</div>
          <div>{ocrStateText}</div>
          {ocr.state !== "ready" && <div className="px-hint" style={{ padding: 0 }}>{t("ocr_hint")}</div>}
          {ocr.state === "ready" && ocr.families.filter((f) => f.installed).length > 1 && (
            <DropdownItem
              label={t("ocr_lang")}
              rgOptions={ocr.families.filter((f) => f.installed).map((f) => ({ data: f.id, label: f.label }))}
              selectedOption={ocrLang}
              onChange={(o: { data: string }) => setOcrLang(o.data)}
            />
          )}
          <Focusable className="px-btnrow" {...ROW}>
            {ocr.state !== "ready" && (
              <GButton disabled={ocr.state === "installing"} onClick={() => void onInstall()}>{t("ocr_install")}</GButton>
            )}
            {ocr.state === "ready" && (
              <GButton on disabled={reading || !info.ok} onClick={() => void onRead()}>
                {reading ? t("ocr_reading") : t("ocr_read")}
              </GButton>
            )}
            {ocr.state !== "installing" && ocr.state !== "none" && (
              <GButton onClick={() => void onRemove()}>{t("ocr_remove")}</GButton>
            )}
          </Focusable>
          {ocr.state !== "ready" && ocr.log.length > 0 && (
            <div style={{ fontFamily: "monospace", fontSize: 11, opacity: 0.75, wordBreak: "break-all" }}>
              {ocr.log.map((l, i) => (
                <div key={i}>{l}</div>
              ))}
            </div>
          )}
          {ocrRes && ocrRes.ok && (
            <>
              <div>{t("ocr_lines", { n: ocrRes.lines?.length ?? 0, ms: ocrRes.ms ?? 0 })}</div>
              {(ocrRes.lines ?? []).slice(0, 25).map((l, i) => (
                <div key={i}>
                  {l.text} <span style={{ opacity: 0.5 }}>{Math.round(l.score * 100)}%</span>
                </div>
              ))}
              {(ocrRes.lines ?? []).length === 0 && <div>{t("ocr_nolines")}</div>}
            </>
          )}
          {ocrRes && !ocrRes.ok && (
            <>
              <div>{t("cap_fail", { error: te(ocrRes.error) })}</div>
              {ocrRes.detail ? <div style={{ opacity: 0.7 }}>{ocrRes.detail}</div> : null}
            </>
          )}
        </div>
        <div className="px-panel px-col" style={{ marginTop: 10 }}>
          <div className="px-label">{t("cap_diag")}</div>
          {checks.map((c) => (
            <div key={c.id} style={{ opacity: c.ok ? 1 : 0.85 }}>
              {c.ok ? "✓" : "✗"} {LABELS[c.id] ?? c.id}
              {c.detail ? <span style={{ opacity: 0.6 }}> {c.detail}</span> : null}
            </div>
          ))}
        </div>
      </div>
      <Signature />
    </Focusable>
  );
}

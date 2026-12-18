import { Focusable, Navigation } from "@decky/ui";
import { useEffect, useState } from "react";
import { captureNow, diagnoseCapture, getLastCapture } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { CaptureInfo, CheckItem } from "./types";
import { GButton } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;

const LABELS: Record<string, string> = {
  gst: "gst-launch-1.0", pipewiresrc: "pipewiresrc", videoconvert: "videoconvert", pngenc: "pngenc (PNG)",
  jpegenc: "jpegenc (JPEG)", videoscale: "videoscale", decodebin: "decodebin", socket: "PipeWire (socket)",
  pwdump: "pw-dump", node: "Gamescope (fluxo)", gamescope: "Gamescope (processo)",
};

export default function CapturePage() {
  const [checks, setChecks] = useState<CheckItem[]>([]);
  const [info, setInfo] = useState<CaptureInfo>({ has: false });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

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

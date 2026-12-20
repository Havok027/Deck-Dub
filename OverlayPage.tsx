import { addEventListener, removeEventListener } from "@decky/api";
import { Focusable, Navigation } from "@decky/ui";
import { useEffect, useState } from "react";
import { getScreenResult } from "./api";
import { t, te } from "./i18n";
import { CSS_ALL } from "./styles";
import type { ScreenResult } from "./types";
import { GButton } from "./ui";

/** Maior tamanho de letra (px) em que o texto cabe na caixa (estimativa: letra ~0,55 da altura). */
export const fit = (text: string, w: number, h: number): number => {
  for (let s = Math.min(34, Math.floor(h * 0.9)); s >= 9; s--) {
    const perLine = Math.max(1, Math.floor(w / (s * 0.58)));
    if (Math.ceil(text.length / perLine) * s * 1.2 <= h) return s;
  }
  return 9;
};

export default function OverlayPage() {
  const [res, setRes] = useState<ScreenResult | null>(null);
  const [show, setShow] = useState(true);

  useEffect(() => {
    const load = () => getScreenResult().then(setRes).catch(() => setRes({ ok: false, error: "unknown" }));
    void load();
    addEventListener("screen_done", load);
    return () => removeEventListener("screen_done", load);
  }, []);

  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 800;
  const w = res?.w || 16;
  const h = res?.h || 10;
  const scale = Math.min(vw / w, vh / h);
  const bw = Math.round(w * scale);
  const bh = Math.round(h * scale);
  const items = res?.items ?? [];

  return (
    <Focusable className="px-ovl" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      {res?.ok && res.frame ? (
        <div style={{ position: "absolute", left: Math.round((vw - bw) / 2), top: Math.round((vh - bh) / 2), width: bw, height: bh }}>
          <img src={res.frame} alt="" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
          {show && items.map((it) => {
            const [x, y, rw, rh] = it.rect;
            const pw = rw * bw;
            const ph = rh * bh;
            return (
              <div
                key={it.id}
                style={{
                  position: "absolute", left: `${x * 100}%`, top: `${y * 100}%`, width: `${rw * 100}%`, height: `${rh * 100}%`,
                  boxSizing: "border-box", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center",
                  textAlign: "center", padding: "1px 3px", background: "rgba(14,16,30,.92)", color: "#fff", fontWeight: 700,
                  border: "1px solid rgba(180,140,255,.7)", borderRadius: 3, lineHeight: 1.2, pointerEvents: "none",
                  fontSize: fit(it.text, pw - 6, ph - 2),
                }}
              >
                {it.text}
              </div>
            );
          })}
        </div>
      ) : res?.ok ? (
        <div style={{ position: "absolute", inset: 0, overflowY: "auto", padding: "28px 24px 70px", color: "#fff" }}>
          <div style={{ fontSize: 16, marginBottom: 12, textAlign: "center" }}>{t("ovl_nopic")}</div>
          {items.map((it) => (
            <div key={it.id} style={{ margin: "0 auto 10px", maxWidth: 900, fontSize: 20, lineHeight: 1.3 }}>
              <div style={{ opacity: 0.55, fontSize: 13 }}>{it.original}</div>
              <div style={{ fontWeight: 700 }}>{it.text}</div>
            </div>
          ))}
        </div>
      ) : (
        <div className="px-ovl-msg">
          {res === null ? "…" : res.error === "no_screen" ? t("ovl_none") : te(res.error)}
        </div>
      )}
      {res?.ok && items.length === 0 && <div className="px-ovl-msg" style={{ top: "auto", bottom: 70 }}>{t("scr_empty")}</div>}
      <Focusable className="px-ovl-bar" {...({ "flow-children": "horizontal" } as any)}>
        <GButton on autoFocus onClick={() => setShow((v) => !v)}>{show ? t("ovl_hide") : t("ovl_show")}</GButton>
        <GButton onClick={() => Navigation.NavigateBack()}>{t("ovl_close")}</GButton>
      </Focusable>
    </Focusable>
  );
}

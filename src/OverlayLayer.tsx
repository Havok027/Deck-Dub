import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useState } from "react";
import { getOverlay } from "./api";
import { fit } from "./OverlayPage";
import type { OverlayView } from "./types";

/** Overlay Fase A: desenha a tradução sobre as áreas do regions.json. Só aparece com a tradução automática
 *  ligada e quando o helper (Fase B) não está ativo. Sem polling: atualiza pelo evento overlay_state. */
export default function OverlayLayer() {
  const [v, setV] = useState<OverlayView | null>(null);
  useEffect(() => {
    const on = (...args: any[]) => {
      try {
        setV(JSON.parse(String(args[0])) as OverlayView);
      } catch {
        /* ignora */
      }
    };
    addEventListener("overlay_state", on);
    getOverlay().then(setV).catch(() => undefined);
    return () => removeEventListener("overlay_state", on);
  }, []);
  if (!v || v.phase !== "A" || v.configuring || v.items.length === 0) return null;
  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 800;
  return (
    <div style={{ position: "fixed", inset: 0, pointerEvents: "none", zIndex: 7002 }}>
      {v.items.map((it) => {
        const [x, y, w, h] = it.rect;
        return (
          <div
            key={it.id}
            style={{
              position: "absolute", left: `${x * 100}%`, top: `${y * 100}%`, width: `${w * 100}%`, height: `${h * 100}%`,
              boxSizing: "border-box", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center",
              textAlign: "center", padding: "1px 3px", background: "rgba(14,16,30,.9)", color: "#fff", fontWeight: 700,
              borderRadius: 3, lineHeight: 1.2, fontSize: fit(it.text, w * vw - 6, h * vh - 2),
            }}
          >
            {it.text}
          </div>
        );
      })}
    </div>
  );
}

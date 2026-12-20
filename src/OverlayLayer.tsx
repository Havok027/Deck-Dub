import { addEventListener, removeEventListener } from "@decky/api";
import * as deckyUi from "@decky/ui";
import { useEffect, useState } from "react";
import { getOverlay, setOverlayComposition } from "./api";
import type { BoxStyle, OverlayView } from "./types";
import { DEFAULT_BOX_STYLE } from "./types";

/**
 * Boxes traduzidas por cima do jogo.
 *
 * Desenhar na camada global não basta: sem pedir composição ao Steam, essa camada
 * só é composta na tela quando a UI do Steam está visível (QAM/menu aberto) — foi
 * o sintoma até a 0.8.4. O que faz as boxes aparecerem com o QAM fechado é manter
 * um pedido de composição mínima no nível Notification enquanto há boxes: o
 * Gamescope compõe a camada do Steam acima do jogo e o input continua no jogo.
 * Mecanismo confirmado nas referências (Decky Translator e Gamu Translator usam o
 * mesmo hook interno do Steam); implementação própria aqui.
 *
 * Se o hook não for encontrado (atualização do Steam pode renomeá-lo), avisamos o
 * backend, que tenta o helper X11 como reserva e expõe o motivo na tela do
 * automático.
 */
const COMPOSITION_NOTIFICATION = 1;

type CompositionHook = (level: number) => void;

function isCompositionHook(fn: unknown): fn is CompositionHook {
  if (typeof fn !== "function") return false;
  const src = Function.prototype.toString.call(fn);
  return (
    src.includes("AddMinimumCompositionStateRequest") &&
    src.includes("ChangeMinimumCompositionStateRequest") &&
    src.includes("RemoveMinimumCompositionStateRequest") &&
    !src.includes("m_mapCompositionStateRequests")
  );
}

function findCompositionHook(): CompositionHook | null {
  const ui = deckyUi as Record<string, unknown>;
  try {
    const findExport = ui.findModuleExport as
      | ((pred: (e: unknown) => boolean) => unknown)
      | undefined;
    if (typeof findExport === "function") {
      const found = findExport((e) => isCompositionHook(e));
      if (isCompositionHook(found)) return found;
    }
    const findChild = ui.findModuleChild as
      | ((pred: (m: unknown) => unknown) => unknown)
      | undefined;
    if (typeof findChild === "function") {
      const found = findChild((m) => {
        if (!m || typeof m !== "object") return undefined;
        for (const prop of Object.keys(m as Record<string, unknown>)) {
          const fn = (m as Record<string, unknown>)[prop];
          if (isCompositionHook(fn)) return fn;
        }
        return undefined;
      });
      if (isCompositionHook(found)) return found;
    }
  } catch {
    /* sem hook: o backend tenta o helper X11 e avisa na tela do automático */
  }
  return null;
}

const useComposition = findCompositionHook();

/** Não desenha nada: só segura o pedido de composição enquanto montado. */
function CompositionRequest() {
  // useComposition é constante do módulo (hook do Steam ou null); a chamada é
  // estável entre renders deste componente.
  if (useComposition) useComposition(COMPOSITION_NOTIFICATION);
  return null;
}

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
    // Diz ao backend se o caminho principal (composição) existe neste Steam.
    setOverlayComposition(useComposition !== null).catch(() => undefined);
    getOverlay().then(setV).catch(() => undefined);
    return () => removeEventListener("overlay_state", on);
  }, []);
  // Oculto com a UI do plugin aberta (QAM/páginas): nada sobre as configurações.
  if (!v || v.phase === "off" || v.phase === "B" || v.configuring || v.qam_open || v.items.length === 0) return null;
  const st: BoxStyle = { ...DEFAULT_BOX_STYLE, ...(v.style ?? {}) };
  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 800;
  const scale = vw / 1280; // px do painel são na escala lógica de 1280
  const font = Math.max(10, st.text_size * scale);
  const margin = st.margin * scale;
  const color = st.text_color === "white" ? "#ffffff" : "#ffd94d";
  return (
    <>
      {useComposition ? <CompositionRequest /> : null}
      <div style={{ position: "fixed", inset: 0, pointerEvents: "none", zIndex: 7002 }}>
        {v.items.map((it) => {
          const [x, y, w, h] = it.rect;
          // Box adaptativa: cobre a escrita original, cresce para a tradução
          // caber com a margem configurada e nunca sai da tela (clamp).
          const estTextW = it.text.length * font * 0.58;
          const bw = Math.min(vw - 16, Math.max(w * vw + 2 * margin, estTextW + 2 * margin));
          const lines = Math.max(1, Math.ceil(estTextW / Math.max(24, bw - 2 * margin)));
          const bh = Math.min(vh - 16, Math.max(h * vh + margin, lines * font * 1.25 + margin));
          const cx = (x + w / 2) * vw;
          const cy = (y + h / 2) * vh;
          const left = Math.max(8, Math.min(cx - bw / 2, vw - bw - 8));
          const top = Math.max(8, Math.min(cy - bh / 2, vh - bh - 8));
          return (
            <div
              key={it.id}
              style={{
                position: "absolute", left, top, width: bw, minHeight: bh,
                boxSizing: "border-box", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center",
                textAlign: "center", padding: `${margin / 2}px ${margin}px`,
                background: `rgba(0,0,0,${st.opacity / 100})`, color, fontWeight: 700,
                borderRadius: 6, lineHeight: 1.25, fontSize: font, wordBreak: "break-word",
              }}
            >
              {it.text}
            </div>
          );
        })}
      </div>
    </>
  );
}

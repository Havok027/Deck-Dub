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
  const panelFont = Math.max(10 * scale, st.text_size * scale);
  const minFont = Math.min(panelFont, 10 * scale);
  const margin = st.margin * scale;
  const color = st.text_color === "white" ? "#ffffff" : "#ffd94d";
  return (
    <>
      {useComposition ? <CompositionRequest /> : null}
      <div style={{ position: "fixed", inset: 0, pointerEvents: "none", zIndex: 7002 }}>
        {v.items.map((it) => {
          const [x, y, w, h] = it.rect;
          const layout = it.layout ?? {};
          // Limitador (0.8.9.2, mesma regra do helper): a largura máxima é a
          // da escrita original com folga — 1,15x parágrafo/texto longo,
          // 1,45x rótulo curto, teto de 92% da tela — e o texto quebra
          // dentro dela, em vez de virar uma linha atravessando a tela.
          const PARA_WIDTH_FACTOR = 1.15;
          const LABEL_WIDTH_FACTOR = 1.45;
          const origW = w * vw;
          const origH = h * vh;
          const longText = it.text.length > 64 || (layout.lines ?? 0) > 1 ||
            origH >= panelFont * 1.25 * 1.8;
          const maxTextW = Math.max(24, Math.min(vw * 0.92 - 2 * margin,
            origW * (longText ? PARA_WIDTH_FACTOR : LABEL_WIDTH_FACTOR)));
          // 0.8.10: painel é teto; a fonte acompanha o tamanho original da
          // letra (com mínimo legível) e diminui antes de a box crescer
          // sobre outro bloco. Mesma fórmula do helper X11.
          const GLYPH_TO_FONT = 1.32;
          let font = layout.glyph_h
            ? Math.max(minFont, Math.min(panelFont, layout.glyph_h * vh * GLYPH_TO_FONT))
            : panelFont;
          const pitchFor = (px: number) => {
            const original = (layout.lines ?? 0) > 1 && layout.line_h
              ? (layout.line_h + (layout.line_gap ?? 0)) * vh
              : px * 1.25;
            return Math.max(px * 1.12, Math.min(px * 1.40, original));
          };
          const measure = (px: number) => {
            const estTextW = it.text.length * px * 0.58;
            const bw = Math.min(vw * 0.92, Math.max(
              Math.min(origW + 2 * margin, maxTextW + 2 * margin),
              Math.min(estTextW, maxTextW) + 2 * margin));
            const lines = Math.max(1, Math.ceil(estTextW / Math.max(24, bw - 2 * margin)));
            return { bw, lines, pitch: pitchFor(px) };
          };
          let fitted = measure(font);
          for (let i = 0; i < 10 && font > minFont &&
               fitted.lines * fitted.pitch + margin > origH + margin; i += 1) {
            font = Math.max(minFont, font * 0.92);
            fitted = measure(font);
          }
          const { bw, lines, pitch } = fitted;
          const multiline = lines > 1;
          const bh = Math.min(vh - 16, Math.max(origH + margin, lines * pitch + margin));
          // Multilinha ancora no canto superior esquerdo e cresce para baixo;
          // uma linha continua centrada no rect original. Clamp na tela.
          const rawLeft = multiline ? x * vw - margin : (x + w / 2) * vw - bw / 2;
          const rawTop = multiline ? y * vh - margin / 2 : (y + h / 2) * vh - bh / 2;
          const left = Math.max(8, Math.min(rawLeft, vw - bw - 8));
          const top = Math.max(8, Math.min(rawTop, vh - bh - 8));
          return (
            <div
              key={it.id}
              style={{
                position: "absolute", left, top, width: bw, minHeight: bh,
                boxSizing: "border-box", overflow: "hidden", display: "flex",
                alignItems: multiline ? "flex-start" : "center",
                justifyContent: multiline ? "flex-start" : "center",
                textAlign: multiline ? "left" : "center",
                padding: `${margin / 2}px ${margin}px`,
                background: `rgba(0,0,0,${st.opacity / 100})`, color, fontWeight: 700,
                borderRadius: 6, lineHeight: pitch / font, fontSize: font, wordBreak: "break-word",
                overflowWrap: "break-word", whiteSpace: "normal",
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

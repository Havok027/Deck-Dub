import type { CSSProperties } from "react";

export const ACCENT = "#7c5cff";

/** Botão padrão: vidro discreto e neutro. */
export const BTN: CSSProperties = {
  width: "auto", minWidth: 0, padding: "8px 16px", borderRadius: 16, fontWeight: 600, fontSize: 14,
  border: "1px solid rgba(255,255,255,.18)",
  background: "linear-gradient(135deg, rgba(255,255,255,.10), rgba(255,255,255,.03))",
  boxShadow: "0 2px 6px rgba(0,0,0,.35)",
  color: "#fff",
};

/** Botão selecionado/ativo: vidro mais claro, sem brilho. */
export const BTN_ON: CSSProperties = {
  ...BTN,
  border: "1px solid rgba(255,255,255,.5)",
  background: "linear-gradient(135deg, rgba(255,255,255,.26), rgba(255,255,255,.10))",
  boxShadow: "0 2px 8px rgba(0,0,0,.4)",
};

/** Botão tingido por cor de estado; `on` deixa mais forte. */
export const tintBtn = (color: string, on: boolean, fg = "#fff"): CSSProperties => ({
  ...BTN,
  flex: "1 1 0", padding: "8px 6px", fontSize: 13, fontWeight: 700,
  border: `1px solid ${on ? color : `${color}99`}`,
  background: on ? `linear-gradient(135deg, ${color}dd, ${color}88)` : `linear-gradient(135deg, ${color}2e, ${color}10)`,
  boxShadow: on ? `0 0 8px ${color}55, 0 2px 6px rgba(0,0,0,.35)` : "0 2px 6px rgba(0,0,0,.3)",
  color: on ? fg : "#fff",
});

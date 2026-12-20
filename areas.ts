import type { Region } from "./types";

/** Fração da menor caixa que está coberta pela outra (0 a 1). */
export const overlapRatio = (a: number[], b: number[]): number => {
  const w = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]);
  const h = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]);
  if (w <= 0 || h <= 0) return 0;
  return (w * h) / Math.min(a[2] * a[3], b[2] * b[3]);
};

/** Dos textos achados, escolhe os que ainda não estão marcados e cabem no limite de áreas. */
export const newFinds = (existing: Region[], rects: number[][], max: number): number[][] => {
  const out: number[][] = [];
  for (const q of rects) {
    if (existing.length + out.length >= max) break;
    const known = existing.some((r) => overlapRatio([r.x, r.y, r.w, r.h], q) > 0.6);
    if (!known && !out.some((o) => overlapRatio(o, q) > 0.6)) out.push(q);
  }
  return out;
};

/** Caixa que cobre todas as áreas dadas (frações da tela). */
export const unionBox = (list: Array<{ x: number; y: number; w: number; h: number }>) => {
  const r3 = (v: number) => Math.round(v * 1000) / 1000;
  const x0 = Math.min(...list.map((r) => r.x));
  const y0 = Math.min(...list.map((r) => r.y));
  const x1 = Math.max(...list.map((r) => r.x + r.w));
  const y1 = Math.max(...list.map((r) => r.y + r.h));
  return { x: r3(x0), y: r3(y0), w: r3(x1 - x0), h: r3(y1 - y0) };
};

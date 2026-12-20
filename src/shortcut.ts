/** Atalho de botão: escuta o estado do controle pelo Steam e avisa quando a combinação gravada é segurada.
 *  Usa uma API interna do Steam (não documentada): tudo é opcional e protegido por try/catch. */
export interface Mask {
  lo: bigint;
  hi: bigint;
}

const ZERO: Mask = { lo: 0n, hi: 0n };
let combo: Mask = ZERO;
let trigger: (() => void) | null = null;
let unreg: (() => void) | null = null;
let held = false;
let lastFire = 0;
const watchers = new Set<(m: Mask, fired: boolean) => void>();

const big = (v: unknown): bigint => {
  try {
    if (typeof v === "bigint") return v;
    if (typeof v === "string") return BigInt(v);
    return BigInt(Math.trunc(Number(v ?? 0)) || 0);
  } catch {
    return 0n;
  }
};

const steamInput = (): any => (window as any).SteamClient?.Input;

export const supported = (): boolean => typeof steamInput()?.RegisterForControllerStateChanges === "function";
export const hasCombo = (): boolean => combo.lo !== 0n || combo.hi !== 0n;
export const bitCount = (m: Mask): number => {
  let n = 0;
  for (let v = m.lo; v > 0n; v >>= 1n) if (v & 1n) n++;
  for (let v = m.hi; v > 0n; v >>= 1n) if (v & 1n) n++;
  return n;
};
export const maskText = (m: Mask): string => `${m.hi.toString(16)}:${m.lo.toString(16)}`;
export const setCombo = (lo: string, hi: string): void => {
  combo = { lo: big(lo), hi: big(hi) };
  held = false;
};
export const getCombo = (): Mask => combo;

export const watch = (cb: (m: Mask, fired: boolean) => void): (() => void) => {
  watchers.add(cb);
  return () => watchers.delete(cb);
};

/** Único ponto de disparo (Steam e /dev/input): debounce de 3 s, nunca derruba o plugin. */
export const fire = (): boolean => {
  const now = Date.now();
  if (now - lastFire <= 3000) return false;
  lastFire = now;
  try {
    trigger?.();
  } catch {
    /* o atalho nunca derruba o plugin */
  }
  return true;
};

const handle = (changes: any): void => {
  const list: any[] = Array.isArray(changes) ? changes : [changes];
  for (const c of list) {
    if (!c) continue;
    const m: Mask = { lo: big(c.ulButtons ?? c.buttons), hi: big(c.ulUpperButtons ?? c.ulButtonsUpper) };
    const match = hasCombo() && (m.lo & combo.lo) === combo.lo && (m.hi & combo.hi) === combo.hi;
    let fired = false;
    if (match && !held) {
      held = true;
      fired = fire();
    } else if (!match) {
      held = false;
    }
    watchers.forEach((w) => w(m, fired));
  }
};

/** Liga a escuta (uma vez). Devolve false se o aparelho não oferece a API. */
export const startInput = (onTrigger: () => void): boolean => {
  trigger = onTrigger;
  if (unreg) return true;
  if (!supported()) return false;
  try {
    const r = steamInput().RegisterForControllerStateChanges(handle);
    unreg = typeof r === "function" ? r : () => r?.unregister?.();
    return true;
  } catch {
    return false;
  }
};

export const stopInput = (): void => {
  try {
    unreg?.();
  } catch {
    /* ignora */
  }
  unreg = null;
  trigger = null;
  watchers.clear();
};

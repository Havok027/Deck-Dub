/**
 * Atalho de botões (0.9.0), no modelo validado pela referência Crosshair:
 * a interface grava exatamente 2 IDs de botão do Steam com o menu aberto e
 * também escuta o controle; em jogo, o backend lê evdev/hidraw e traduz para
 * os mesmos IDs. Os dois caminhos chamam o backend, que deduplica a mesma
 * apertada para não ligar e desligar de uma vez.
 *
 * Nomes/tabelas de botões seguem o Steamcord (Necrosiak, BSD-3-Clause,
 * https://github.com/Necrosiak/Steamcord), citado na referência.
 */
import type { ShortcutState } from "./types";

export type CaptureResult =
  | { ok: true; buttons: [number, number] }
  | { ok: false; reason: "count" | "timeout" | "cancel" | "unsupported" };

const BUTTON_NAMES: Record<number, string> = {
  0: "A",
  1: "B",
  2: "X",
  3: "Y",
  4: "D-Cima",
  5: "D-Direita",
  6: "D-Baixo",
  7: "D-Esquerda",
  20: "D-Cima",
  21: "D-Baixo",
  22: "D-Esquerda",
  23: "D-Direita",
  8: "Menu",
  9: "View",
  28: "LT",
  29: "RT",
  30: "LB",
  31: "RB",
  32: "L5",
  33: "R5",
  34: "Guia",
  35: "Select",
  36: "Start",
  37: "L-Pad",
  39: "R-Pad",
  44: "L4",
  45: "R4",
};

/** IDs que o backend sabe ler em jogo (espelho de inputdev.SUPPORTED_BUTTONS). */
export const SUPPORTED_BUTTONS = new Set([
  0, 1, 2, 3, 8, 9, 20, 21, 22, 23, 28, 29, 30, 31, 32, 33, 34, 35, 36, 44, 45,
]);

export function buttonName(id: number): string {
  return BUTTON_NAMES[id] ?? `BTN${id}`;
}

export function cleanButtons(raw: unknown): number[] {
  if (!Array.isArray(raw) || raw.length !== 2) return [];
  const buttons = raw.map((value) => Number(value));
  if (buttons.some((value) => !Number.isInteger(value) || value < 0 || value > 255)) return [];
  return buttons[0] === buttons[1] ? [] : [...buttons].sort((a, b) => a - b);
}

export function comboText(buttons: number[]): string {
  const clean = cleanButtons(buttons);
  return clean.length === 2 ? `${buttonName(clean[0])} + ${buttonName(clean[1])}` : "";
}

export function shortcutSupported(buttons: number[]): boolean {
  const clean = cleanButtons(buttons);
  return clean.length === 2 && clean.every((button) => SUPPORTED_BUTTONS.has(button));
}

interface CaptureSession {
  acc: Set<number>;
  preHeld: Set<number>;
  startedAt: number;
  finish: (result: CaptureResult) => void;
}

// O "A" que toca em Gravar chega depois que a gravação começa; sem esta
// folga ele entraria sozinho na combinação.
const CAPTURE_GRACE_MS = 250;
const held = new Set<number>();
let cfg = { enabled: false, buttons: [] as number[] };
let comboActive = false;
let capture: CaptureSession | null = null;
let inputReg: any = null;
let trigger: (() => void) | null = null;
let resumeTimer: number | undefined;

const steamInput = (): any => (window as any).SteamClient?.Input;

export function supported(): boolean {
  const input = steamInput();
  return typeof input?.RegisterForControllerInputMessages === "function"
    || typeof input?.RegisterForControllerStateChanges === "function";
}

export function applyShortcutState(state: Pick<ShortcutState, "enabled" | "buttons">): void {
  cfg = { enabled: !!state.enabled, buttons: cleanButtons(state.buttons) };
  evaluate();
}

export function getShortcutButtons(): number[] {
  return [...cfg.buttons];
}

function evaluate(): void {
  const active = cfg.enabled && cfg.buttons.length === 2 && cfg.buttons.every((b) => held.has(b));
  if (active && !comboActive) {
    comboActive = true;
    try {
      trigger?.();
    } catch {
      /* o atalho nunca derruba o plugin */
    }
  } else if (!active) {
    comboActive = false;
  }
}

function normalizePressed(value: unknown): boolean | null {
  if (typeof value === "boolean") return value;
  if (value === 1 || value === "1" || value === "pressed" || value === "down") return true;
  if (value === 0 || value === "0" || value === "released" || value === "up") return false;
  return null;
}

function onButton(button: number, down: boolean): void {
  if (!Number.isInteger(button) || button < 0 || button > 255) return;
  if (down) held.add(button);
  else held.delete(button);

  const session = capture;
  if (session) {
    if (down) {
      if (Date.now() - session.startedAt < CAPTURE_GRACE_MS || session.preHeld.has(button)) {
        session.preHeld.add(button);
      } else {
        session.acc.add(button);
      }
    } else {
      session.preHeld.delete(button);
      // A combinação só vale quando tudo foi solto: exatamente 2 botões.
      if (session.acc.size > 0 && held.size === 0) {
        const buttons = Array.from(session.acc).sort((a, b) => a - b);
        if (buttons.length === 2) {
          session.finish({ ok: true, buttons: [buttons[0], buttons[1]] });
        } else if (buttons.length > 2) {
          session.finish({ ok: false, reason: "count" });
        } else {
          session.acc.clear(); // só 1: continua esperando até o timeout
        }
      }
    }
    return; // gravando nunca dispara o atalho
  }
  evaluate();
}

export function captureButtons(timeoutMs = 12000): { promise: Promise<CaptureResult>; cancel: () => void } {
  if (!supported()) {
    return { promise: Promise.resolve({ ok: false, reason: "unsupported" }), cancel: () => undefined };
  }
  const ref: { session: CaptureSession | null } = { session: null };
  let timer: number | undefined;
  let settled = false;
  const promise = new Promise<CaptureResult>((resolve) => {
    const finish = (result: CaptureResult) => {
      if (settled) return;
      settled = true;
      if (timer !== undefined) window.clearTimeout(timer);
      if (capture === ref.session) capture = null;
      comboActive = false;
      resolve(result);
    };
    ref.session = { acc: new Set(), preHeld: new Set(held), startedAt: Date.now(), finish };
    capture = ref.session;
    comboActive = false;
    if (!inputReg) registerControllerListener();
    timer = window.setTimeout(() => finish({ ok: false, reason: "timeout" }), timeoutMs);
  });
  return { promise, cancel: () => ref.session?.finish({ ok: false, reason: "cancel" }) };
}

function unregisterController(): void {
  if (!inputReg) return;
  try {
    if (typeof inputReg === "function") inputReg();
    else if (typeof inputReg.unregister === "function") inputReg.unregister();
  } catch {
    /* ignora */
  }
  inputReg = null;
}

/**
 * A API mudou entre builds do Steam: mensagens antigas chegam como lista de
 * objetos, builds novos como (controle, botão, apertado). O estado completo
 * é o último recurso.
 */
function registerControllerListener(): void {
  unregisterController();
  const input = steamInput();
  try {
    if (typeof input?.RegisterForControllerInputMessages === "function") {
      inputReg = input.RegisterForControllerInputMessages((...args: any[]) => {
        try {
          const first = args[0];
          if (Array.isArray(first)) {
            for (const event of first) {
              const button = event?.nA ?? event?.button ?? event?.unButton ?? event?.buttonId;
              const pressed = normalizePressed(event?.bS ?? event?.pressed ?? event?.isPressed ?? event?.down);
              if (typeof button === "number" && pressed !== null) onButton(button, pressed);
            }
          } else if (typeof args[1] === "number") {
            const pressed = normalizePressed(args[2]);
            if (pressed !== null) onButton(args[1], pressed);
          } else if (first && typeof first === "object") {
            const button = first.nA ?? first.button ?? first.unButton ?? first.buttonId;
            const pressed = normalizePressed(first.bS ?? first.pressed ?? first.isPressed ?? first.down);
            if (typeof button === "number" && pressed !== null) onButton(button, pressed);
          }
        } catch {
          /* evento estranho não derruba o plugin */
        }
      });
    } else if (typeof input?.RegisterForControllerStateChanges === "function") {
      inputReg = input.RegisterForControllerStateChanges((changes: any[]) => {
        try {
          const next = new Set<number>();
          for (const change of changes ?? []) {
            const low = Number(change?.ulButtons ?? change?.buttons ?? 0) >>> 0;
            const high = Number(change?.ulUpperButtons ?? change?.ulButtonsUpper ?? 0) >>> 0;
            for (let bit = 0; bit < 32; bit++) {
              if (low & (1 << bit)) next.add(bit);
              if (high & (1 << bit)) next.add(bit + 32);
            }
          }
          for (const id of Array.from(held)) if (!next.has(id)) onButton(id, false);
          for (const id of Array.from(next)) if (!held.has(id)) onButton(id, true);
        } catch {
          /* idem */
        }
      });
    }
  } catch {
    inputReg = null;
  }
}

// Depois de suspender, o fluxo de mensagens pode parar. Um salto grande do
// relógio num intervalo curto indica retomada: limpa botões presos e religa.
const RESUME_TICK_MS = 10000;
const RESUME_GAP_MS = 30000;

function watchForResume(): void {
  if (resumeTimer !== undefined) return;
  let lastTick = Date.now();
  resumeTimer = window.setInterval(() => {
    const now = Date.now();
    const gap = now - lastTick;
    lastTick = now;
    if (gap < RESUME_GAP_MS) return;
    held.clear();
    comboActive = false;
    registerControllerListener();
  }, RESUME_TICK_MS);
}

export function startInput(onTrigger: () => void): boolean {
  trigger = onTrigger;
  if (!inputReg) registerControllerListener();
  watchForResume();
  return supported();
}

export function stopInput(): void {
  unregisterController();
  if (resumeTimer !== undefined) {
    window.clearInterval(resumeTimer);
    resumeTimer = undefined;
  }
  held.clear();
  comboActive = false;
  capture = null;
  trigger = null;
}

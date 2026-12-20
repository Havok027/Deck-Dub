import { toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { screenTranslate } from "./api";
import { t, te } from "./i18n";

const say = (body: string, onClick?: () => void) => (toaster as any).toast({ title: t("app"), body, onClick });

/** Pede a tradução da tela do jogo aberto. `delay` é o tempo para fechar o menu antes da foto. */
export async function startScreen(delay: number): Promise<string> {
  const app = (Router as any)?.MainRunningApp;
  const key: string = app?.appid ? String(app.appid) : "default";
  try {
    const r = await screenTranslate(key, app?.display_name ?? "", delay);
    if (r.started) return "";
    return r.error ?? "unknown";
  } catch {
    return "unknown";
  }
}

export const toastStarted = () => say(t("scr_working"));
export const toastError = (code: string) => say(te(code));
export const toastReady = (n: number, open: () => void) => say(n > 0 ? t("scr_ready", { n }) : t("scr_empty"), n > 0 ? open : undefined);

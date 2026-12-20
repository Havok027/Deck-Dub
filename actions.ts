import { toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { autoStart, autoStatus, autoStop } from "./api";
import { t, te } from "./i18n";
import { startScreen, toastError, toastStarted } from "./screen";

let action: "screen" | "auto" = "screen";
export const setAction = (a: string): void => {
  action = a === "auto" ? "auto" : "screen";
};
export const getAction = (): "screen" | "auto" => action;

const say = (body: string) => (toaster as any).toast({ title: t("app"), body });

/** Ação do atalho: traduzir a tela agora (manual) ou ligar/desligar a tradução automática. */
export async function runAction(): Promise<void> {
  try {
    if (action === "auto") {
      const app = (Router as any)?.MainRunningApp;
      const st = await autoStatus();
      if (st.running) {
        await autoStop();
        say(t("sc_turned_off"));
      } else {
        const r = await autoStart(app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
        say(r.ok ? t("sc_turned_on") : te(r.error));
      }
      return;
    }
    toastStarted();
    const e = await startScreen(0);
    if (e) toastError(e);
  } catch {
    toastError("unknown");
  }
}

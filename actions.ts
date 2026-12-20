import { toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { autoStart, autoStatus, autoStop } from "./api";
import { t, te } from "./i18n";

const say = (body: string) => (toaster as any).toast({ title: t("app"), body });

/** Compatibilidade: desde a 0.8.3 o atalho só liga/desliga a tradução automática. */
export const setAction = (_a: string): void => undefined;
export const getAction = (): "auto" => "auto";

/** Ação do atalho: ligar/desligar a tradução automática por regiões/boxes. */
export async function runAction(): Promise<void> {
  try {
    const app = (Router as any)?.MainRunningApp;
    const st = await autoStatus();
    if (st.running) {
      await autoStop();
      say(t("sc_turned_off"));
    } else {
      const r = await autoStart(app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
      say(r.ok ? t("sc_turned_on") : te(r.error));
    }
  } catch {
    say(te("unknown"));
  }
}

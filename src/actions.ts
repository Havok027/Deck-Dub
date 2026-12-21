import { toaster } from "@decky/api";
import { Router } from "@decky/ui";
import { shortcutToggle } from "./api";
import { t, te } from "./i18n";

const say = (body: string) => (toaster as any).toast({ title: t("app"), body });

/**
 * Ação do atalho pela interface. O backend decide ligar/desligar e deduplica
 * contra a leitura em jogo, para a mesma apertada não alternar duas vezes.
 */
export async function runAction(): Promise<void> {
  try {
    const app = (Router as any)?.MainRunningApp;
    const r = await shortcutToggle(
      "ui",
      app?.appid ? String(app.appid) : "default",
      app?.display_name ?? "",
    );
    if (r.ignored || r.deduped) return;
    say(r.ok ? t(r.action === "off" ? "sc_turned_off" : "sc_turned_on") : te(r.error));
  } catch {
    say(te("unknown"));
  }
}

import { Router } from "@decky/ui";

/**
 * Desativar ao sair do jogo (0.8.9, pedido do Mauro).
 *
 * Dois sinais, o que existir neste SteamOS:
 * 1. SteamClient.GameSessions.RegisterForAppLifetimeNotifications — evento
 *    de fim de vida do app (bRunning=false). Só vale para o app que já foi
 *    visto como jogo principal (MainRunningApp): fechar ferramenta/outro
 *    app com o jogo aberto não desativa nada.
 * 2. Reserva sem polling agressivo: conferir o MainRunningApp a cada 4 s;
 *    se o jogo principal some ou troca, o anterior saiu.
 *
 * Fechar o QAM, suspender o aparelho ou trocar de aba não mudam o jogo
 * principal, então não desativam. O backend (game_exited) ainda confere se
 * o app que saiu é o do tradutor ligado antes de desligar.
 */
export function startGameExitWatch(onExit: (appid: string) => void): () => void {
  let lastMain: string | null = null;
  const seenMain = new Set<string>();
  let lastExit = "";
  let lastExitAt = 0;

  const fire = (appid: string) => {
    const now = Date.now();
    if (appid === lastExit && now - lastExitAt < 10000) return; // os 2 sinais duplicam
    lastExit = appid;
    lastExitAt = now;
    try {
      onExit(appid);
    } catch {
      /* backend fora do ar: o próximo ligar/desligar manual resolve */
    }
  };

  const mainApp = (): string | null => {
    try {
      const app = (Router as any)?.MainRunningApp;
      return app?.appid ? String(app.appid) : null;
    } catch {
      return null;
    }
  };

  const check = () => {
    const cur = mainApp();
    if (cur) seenMain.add(cur);
    if (lastMain && cur !== lastMain) fire(lastMain); // saiu ou trocou de jogo
    lastMain = cur;
  };
  check(); // leitura inicial: jogo já aberto entra como principal sem disparar
  const id = setInterval(check, 4000);

  let unregister: (() => void) | null = null;
  try {
    const sessions = (window as any)?.SteamClient?.GameSessions;
    if (sessions && typeof sessions.RegisterForAppLifetimeNotifications === "function") {
      const handle = sessions.RegisterForAppLifetimeNotifications((e: any) => {
        try {
          const appid = e?.unAppID != null ? String(e.unAppID) : "";
          if (appid && e.bRunning === false && seenMain.has(appid)) fire(appid);
        } catch {
          /* evento inesperado: ignora, a reserva por MainRunningApp cobre */
        }
      });
      if (handle && typeof handle.unregister === "function") unregister = () => handle.unregister();
      else if (typeof handle === "function") unregister = handle;
    }
  } catch {
    /* sem GameSessions neste Steam: fica só a reserva por MainRunningApp */
  }

  return () => {
    clearInterval(id);
    try {
      unregister?.();
    } catch {
      /* já desregistrado */
    }
  };
}

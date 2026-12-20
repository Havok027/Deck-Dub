import { addEventListener, definePlugin, removeEventListener, routerHook, toaster } from "@decky/api";
import { Navigation, staticClasses } from "@decky/ui";
import { FaLanguage } from "react-icons/fa";
import CapturePage from "./CapturePage";
import AutoPage from "./AutoPage";
import GuidePage from "./GuidePage";
import MainPage from "./MainPage";
import OverlayPage from "./OverlayPage";
import RegionsPage from "./RegionsPage";
import ShortcutPage from "./ShortcutPage";
import QamPanel from "./QamPanel";
import { getShortcut } from "./api";
import { t } from "./i18n";
import { startScreen, toastError, toastReady, toastStarted } from "./screen";
import { setCombo, startInput, stopInput } from "./shortcut";
import { ROUTE, ROUTE_AUTO, ROUTE_CAPTURE, ROUTE_GUIDE, ROUTE_OVERLAY, ROUTE_REGIONS, ROUTE_SHORTCUT } from "./types";

export default definePlugin(() => {
  routerHook.addRoute(ROUTE, () => <MainPage />, { exact: true });
  routerHook.addRoute(ROUTE_CAPTURE, () => <CapturePage />, { exact: true });
  routerHook.addRoute(ROUTE_REGIONS, () => <RegionsPage />, { exact: true });
  routerHook.addRoute(ROUTE_GUIDE, () => <GuidePage />, { exact: true });
  routerHook.addRoute(ROUTE_AUTO, () => <AutoPage />, { exact: true });
  routerHook.addRoute(ROUTE_OVERLAY, () => <OverlayPage />, { exact: true });
  routerHook.addRoute(ROUTE_SHORTCUT, () => <ShortcutPage />, { exact: true });

  // Aviso por cima do jogo quando a captura termina (o backend emite "capture_done").
  const onCapture = (...args: any[]) => {
    const ok = Boolean(args[0]);
    (toaster as any).toast({ title: t("app"), body: ok ? t("toast_ok") : t("toast_fail") });
  };
  addEventListener("capture_done", onCapture);

  // Tradução da tela congelada: avisa por cima do jogo e tenta abrir a tela com a tradução.
  const openOverlay = () => Navigation.Navigate(ROUTE_OVERLAY);
  const onScreen = (...args: any[]) => {
    if (Boolean(args[0])) {
      toastReady(Number(args[1] ?? 0), openOverlay);
      if (Number(args[1] ?? 0) > 0) openOverlay();
    } else {
      toastError(String(args[2] || "unknown"));
    }
  };
  addEventListener("screen_done", onScreen);

  // Atalho de botão (opcional; só funciona se o Steam entregar os botões ao plugin).
  getShortcut().then((s) => setCombo(s.lo, s.hi)).catch(() => undefined);
  startInput(() => {
    toastStarted();
    void startScreen(0).then((e) => { if (e) toastError(e); });
  });

  return {
    name: "Deck-Dub",
    titleView: <div className={staticClasses.Title}>{t("app")}</div>,
    content: <QamPanel />,
    icon: <FaLanguage />,
    onDismount() {
      removeEventListener("capture_done", onCapture);
      removeEventListener("screen_done", onScreen);
      stopInput();
      routerHook.removeRoute(ROUTE_OVERLAY);
      routerHook.removeRoute(ROUTE_SHORTCUT);
      routerHook.removeRoute(ROUTE);
      routerHook.removeRoute(ROUTE_CAPTURE);
      routerHook.removeRoute(ROUTE_REGIONS);
      routerHook.removeRoute(ROUTE_GUIDE);
      routerHook.removeRoute(ROUTE_AUTO);
    },
  };
});

import { addEventListener, definePlugin, removeEventListener, routerHook, toaster } from "@decky/api";
import { staticClasses } from "@decky/ui";
import { FaLanguage } from "react-icons/fa";
import CapturePage from "./CapturePage";
import AutoPage from "./AutoPage";
import GuidePage from "./GuidePage";
import MainPage from "./MainPage";
import RegionsPage from "./RegionsPage";
import QamPanel from "./QamPanel";
import { t } from "./i18n";
import { ROUTE, ROUTE_AUTO, ROUTE_CAPTURE, ROUTE_GUIDE, ROUTE_REGIONS } from "./types";

export default definePlugin(() => {
  routerHook.addRoute(ROUTE, () => <MainPage />, { exact: true });
  routerHook.addRoute(ROUTE_CAPTURE, () => <CapturePage />, { exact: true });
  routerHook.addRoute(ROUTE_REGIONS, () => <RegionsPage />, { exact: true });
  routerHook.addRoute(ROUTE_GUIDE, () => <GuidePage />, { exact: true });
  routerHook.addRoute(ROUTE_AUTO, () => <AutoPage />, { exact: true });

  // Aviso por cima do jogo quando a captura termina (o backend emite "capture_done").
  const onCapture = (...args: any[]) => {
    const ok = Boolean(args[0]);
    (toaster as any).toast({ title: t("app"), body: ok ? t("toast_ok") : t("toast_fail") });
  };
  addEventListener("capture_done", onCapture);

  return {
    name: "Deck-Dub",
    titleView: <div className={staticClasses.Title}>{t("app")}</div>,
    content: <QamPanel />,
    icon: <FaLanguage />,
    onDismount() {
      removeEventListener("capture_done", onCapture);
      routerHook.removeRoute(ROUTE);
      routerHook.removeRoute(ROUTE_CAPTURE);
      routerHook.removeRoute(ROUTE_REGIONS);
      routerHook.removeRoute(ROUTE_GUIDE);
      routerHook.removeRoute(ROUTE_AUTO);
    },
  };
});

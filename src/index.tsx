import { definePlugin, routerHook } from "@decky/api";
import { staticClasses } from "@decky/ui";
import { FaLanguage } from "react-icons/fa";
import MainPage from "./MainPage";
import QamPanel from "./QamPanel";
import { t } from "./i18n";
import { ROUTE } from "./types";

export default definePlugin(() => {
  routerHook.addRoute(ROUTE, () => <MainPage />, { exact: true });
  return {
    name: "Deck-Dub",
    titleView: <div className={staticClasses.Title}>{t("app")}</div>,
    content: <QamPanel />,
    icon: <FaLanguage />,
    onDismount() {
      routerHook.removeRoute(ROUTE);
    },
  };
});

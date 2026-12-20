import { Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaCamera, FaCrop, FaLanguage, FaMagic, FaPlay } from "react-icons/fa";
import { autoStatus } from "./api";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE, ROUTE_AUTO, ROUTE_CAPTURE, ROUTE_GUIDE, ROUTE_REGIONS } from "./types";
import { GButton } from "./ui";

export default function QamPanel() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const poll = () => autoStatus().then((s) => setOn(!!s.running)).catch(() => undefined);
    void poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, []);
  return (
    <div className="px-glass-scope px-qam">
      <style>{CSS_ALL}</style>
      <PanelSection>
        <PanelSectionRow>
          <GButton on icon={<FaMagic />} onClick={() => Navigation.Navigate(ROUTE_GUIDE)}>
            {t("guide_open")}
          </GButton>
        </PanelSectionRow>
        <PanelSectionRow>
          <GButton icon={<FaPlay />} onClick={() => Navigation.Navigate(ROUTE_AUTO)}>
            {`${t("auto_open")}: ${on ? t("auto_running") : t("auto_stopped")}`}
          </GButton>
        </PanelSectionRow>
      </PanelSection>
      <PanelSection title={t("adv_menu")}>
        <PanelSectionRow>
          <GButton icon={<FaLanguage />} onClick={() => Navigation.Navigate(ROUTE)}>
            {t("set_open")}
          </GButton>
        </PanelSectionRow>
        <PanelSectionRow>
          <GButton icon={<FaCrop />} onClick={() => Navigation.Navigate(ROUTE_REGIONS)}>
            {t("rg_open")}
          </GButton>
        </PanelSectionRow>
        <PanelSectionRow>
          <GButton icon={<FaCamera />} onClick={() => Navigation.Navigate(ROUTE_CAPTURE)}>
            {t("cap_open")}
          </GButton>
        </PanelSectionRow>
      </PanelSection>
      <Signature className="px-sign" />
    </div>
  );
}

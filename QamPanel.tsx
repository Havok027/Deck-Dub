import { Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { FaCamera, FaCrop, FaLanguage, FaMagic } from "react-icons/fa";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE, ROUTE_CAPTURE, ROUTE_GUIDE, ROUTE_REGIONS } from "./types";
import { GButton } from "./ui";

export default function QamPanel() {
  return (
    <div className="px-glass-scope px-qam">
      <style>{CSS_ALL}</style>
      <PanelSection>
        <PanelSectionRow>
          <GButton on icon={<FaMagic />} onClick={() => Navigation.Navigate(ROUTE_GUIDE)}>
            {t("guide_open")}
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

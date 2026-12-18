import { Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { FaCamera, FaLanguage } from "react-icons/fa";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE, ROUTE_CAPTURE } from "./types";
import { GButton } from "./ui";

export default function QamPanel() {
  return (
    <div className="px-glass-scope px-qam">
      <style>{CSS_ALL}</style>
      <PanelSection>
        <PanelSectionRow>
          <GButton icon={<FaLanguage />} onClick={() => Navigation.Navigate(ROUTE)}>
            {t("open")}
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

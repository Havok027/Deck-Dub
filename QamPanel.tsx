import { Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaCamera, FaCrop, FaEye, FaKeyboard, FaLanguage, FaMagic, FaPlay } from "react-icons/fa";
import { autoStatus } from "./api";
import { t, te } from "./i18n";
import { startScreen } from "./screen";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { ROUTE, ROUTE_AUTO, ROUTE_CAPTURE, ROUTE_GUIDE, ROUTE_OVERLAY, ROUTE_REGIONS, ROUTE_SHORTCUT } from "./types";
import { GButton } from "./ui";

export default function QamPanel() {
  const [on, setOn] = useState(false);
  const [msg, setMsg] = useState("");
  const SHOT_DELAY = 4;
  const onShot = async () => {
    const e = await startScreen(SHOT_DELAY);
    setMsg(e ? te(e) : t("scr_close_menu", { s: SHOT_DELAY }));
  };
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
          <GButton on icon={<FaEye />} onClick={() => void onShot()}>{t("scr_btn")}</GButton>
        </PanelSectionRow>
        {msg && <PanelSectionRow><div>{msg}</div></PanelSectionRow>}
        <PanelSectionRow>
          <GButton icon={<FaEye />} onClick={() => Navigation.Navigate(ROUTE_OVERLAY)}>{t("scr_last")}</GButton>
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
          <GButton icon={<FaKeyboard />} onClick={() => Navigation.Navigate(ROUTE_SHORTCUT)}>{t("sc_open")}</GButton>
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

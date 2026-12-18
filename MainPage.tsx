import { Focusable, Navigation } from "@decky/ui";
import { t } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import { GButton } from "./ui";

export default function MainPage() {
  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("app")}</b>
      </div>
      <Focusable className="px-btnrow" {...({ "flow-children": "horizontal" } as any)}>
        <GButton on>{t("open")}</GButton>
        <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
      </Focusable>
      <div className="px-panel">
        <div className="px-label">Conteúdo</div>
      </div>
      <Signature />
    </Focusable>
  );
}

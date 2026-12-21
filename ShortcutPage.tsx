import { ButtonItem, Focusable, Navigation, PanelSection, PanelSectionRow, ToggleField } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { clearShortcut, getShortcut, setShortcut, setShortcutEnabled, setShortcutRecording } from "./api";
import { t } from "./i18n";
import { applyShortcutState, captureButtons, comboText, supported } from "./shortcut";
import type { CaptureResult } from "./shortcut";
import { CSS_ALL } from "./styles";
import type { ShortcutState } from "./types";
import { useQamPause } from "./ui";

const CAPTURE_SECONDS = 12;

export default function ShortcutPage() {
  useQamPause(); // boxes ocultas com a UI do plugin aberta
  const [state, setState] = useState<ShortcutState | null>(null);
  const [capturing, setCapturing] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(CAPTURE_SECONDS);
  const [msg, setMsg] = useState("");
  const captureRef = useRef<{ promise: Promise<CaptureResult>; cancel: () => void } | null>(null);

  const apply = (next: ShortcutState) => {
    setState(next);
    applyShortcutState(next);
  };

  useEffect(() => {
    getShortcut().then(apply).catch(() => setMsg(t("err_unknown")));
    return () => {
      captureRef.current?.cancel();
      void setShortcutRecording(false).catch(() => undefined);
    };
  }, []);

  useEffect(() => {
    if (!capturing) return undefined;
    const id = window.setInterval(() => setSecondsLeft((left) => Math.max(0, left - 1)), 1000);
    return () => window.clearInterval(id);
  }, [capturing]);

  const toggleCapture = async () => {
    if (captureRef.current) {
      captureRef.current.cancel();
      return;
    }
    setMsg("");
    setSecondsLeft(CAPTURE_SECONDS);
    setCapturing(true);
    await setShortcutRecording(true).catch(() => undefined);
    const handle = captureButtons(CAPTURE_SECONDS * 1000);
    captureRef.current = handle;
    const result = await handle.promise;
    captureRef.current = null;
    setCapturing(false);
    await setShortcutRecording(false).catch(() => undefined);
    if (result.ok) {
      try {
        const next = await setShortcut([...result.buttons]);
        apply(next);
        setMsg(next.supported ? t("sc_saved_combo", { combo: comboText(next.buttons) }) : t("sc_coverage_warn"));
      } catch {
        setMsg(t("err_unknown"));
      }
    } else if (result.reason === "count") {
      setMsg(t("sc_count"));
    } else if (result.reason === "timeout") {
      setMsg(t("sc_timeout"));
    } else if (result.reason === "unsupported") {
      setMsg(t("sc_unsupported"));
    }
  };

  const clear = async () => {
    try {
      apply(await clearShortcut());
      setMsg(t("sc_cleared"));
    } catch {
      setMsg(t("err_unknown"));
    }
  };

  const toggleEnabled = async (enabled: boolean) => {
    try {
      apply(await setShortcutEnabled(enabled));
    } catch {
      setMsg(t("err_unknown"));
    }
  };

  const buttons = state?.buttons ?? [];
  const combo = comboText(buttons);
  const hasCombo = buttons.length === 2;
  const coverage = !hasCombo
    ? t("sc_none")
    : !state?.supported
      ? t("sc_coverage_warn")
      : state.covered
        ? t("sc_coverage_ok")
        : t("sc_coverage_search");

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <PanelSection title={t("sc_title")}>
        <PanelSectionRow>
          <div className="px-hint" style={{ padding: 0 }}>{t("sc_hint")}</div>
        </PanelSectionRow>
        <PanelSectionRow>
          <div>
            {hasCombo ? t("sc_current_combo", { combo }) : t("sc_none")}
          </div>
        </PanelSectionRow>
        {hasCombo && (
          <PanelSectionRow>
            <ToggleField
              label={t("sc_enabled")}
              description={t("sc_enabled_sub")}
              checked={!!state?.enabled}
              disabled={capturing}
              onChange={(value: boolean) => void toggleEnabled(value)}
            />
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <div className="px-hint" style={{ padding: 0 }}>
            {capturing ? t("sc_waiting_count", { n: secondsLeft }) : coverage}
          </div>
        </PanelSectionRow>
        {msg && (
          <PanelSectionRow>
            <div>{msg}</div>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <ButtonItem
            layout="below"
            disabled={!supported() && !capturing}
            onClick={() => void toggleCapture()}
          >
            {capturing ? t("sc_cancel") : hasCombo ? t("sc_record_other") : t("sc_record")}
          </ButtonItem>
        </PanelSectionRow>
        {hasCombo && (
          <PanelSectionRow>
            <ButtonItem layout="below" disabled={capturing} onClick={() => void clear()}>
              {t("sc_clear")}
            </ButtonItem>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={() => Navigation.NavigateBack()}>
            {t("back")}
          </ButtonItem>
        </PanelSectionRow>
      </PanelSection>
    </Focusable>
  );
}

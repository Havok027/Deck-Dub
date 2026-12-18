import { Focusable, Navigation, TextField, ToggleField } from "@decky/ui";
import { useEffect, useState } from "react";
import { getSettings, saveSettings, testTranslation } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { Service, Settings, TestResult } from "./types";
import { GButton } from "./ui";

export default function MainPage() {
  const [cfg, setCfg] = useState<Settings | null>(null);
  const [service, setService] = useState<Service>("gemini");
  const [model, setModel] = useState("");
  const [fallback, setFallback] = useState(true);
  const [keyInput, setKeyInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [result, setResult] = useState<TestResult | null>(null);

  const apply = (s: Settings) => {
    setCfg(s);
    setService(s.service);
    setModel(s.gemini_model);
    setFallback(s.fallback_google);
  };

  useEffect(() => {
    let alive = true;
    getSettings()
      .then((s) => { if (alive) apply(s); })
      .catch(() => { if (alive) setMsg(te("unknown")); });
    return () => { alive = false; };
  }, []);

  /** Grava o que está na tela. Devolve false se a chave digitada foi recusada. */
  const persist = async (): Promise<boolean> => {
    const patch: Record<string, unknown> = { service, gemini_model: model, fallback_google: fallback };
    const typed = keyInput.trim();
    if (typed) patch.api_key = typed;
    const s = await saveSettings(patch);
    apply(s);
    if (typed) {
      if (s.key_last4 !== typed.slice(-4)) {
        setMsg(te("key_format"));
        return false;
      }
      setKeyInput("");
    }
    return true;
  };

  const run = async (job: () => Promise<void>) => {
    setBusy(true);
    setMsg("");
    setResult(null);
    try {
      await job();
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const onSave = () => run(async () => { if (await persist()) setMsg(t("saved")); });
  const onTest = () => run(async () => { if (await persist()) setResult(await testTranslation()); });
  const onRemoveKey = () => run(async () => {
    apply(await saveSettings({ api_key: "" }));
    setMsg(t("key_removed"));
  });

  const off = !cfg || busy;

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("app")}</b>
        <span className="px-hint" style={{ padding: 0 }}>{t("lang_label")}: {t("lang_value")}</span>
      </div>
      <Focusable className="px-btnrow" {...({ "flow-children": "horizontal" } as any)}>
        <GButton on disabled={off} onClick={onSave}>{t("save")}</GButton>
        <GButton disabled={off} onClick={onTest}>{busy ? t("testing") : t("test")}</GButton>
        <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
      </Focusable>
      <div className="px-scroll">
        <div className="px-panel px-col">
          <div className="px-label">{t("service")}</div>
          <Focusable className="px-btnrow" {...({ "flow-children": "horizontal" } as any)}>
            <GButton on={service === "gemini"} disabled={off} onClick={() => setService("gemini")}>{t("svc_gemini")}</GButton>
            <GButton on={service === "google_free"} disabled={off} onClick={() => setService("google_free")}>{t("svc_google")}</GButton>
          </Focusable>
          {service === "gemini" && (
            <>
              <TextField
                label={t("api_key")}
                description={cfg?.has_key ? t("key_saved", { hint: `…${cfg.key_last4}` }) : t("key_none")}
                placeholder={t("api_key_ph")}
                value={keyInput}
                {...({ bIsPassword: true } as any)}
                onChange={(e: { target: { value: string } }) => setKeyInput(e.target.value)}
              />
              {cfg?.has_key && (
                <Focusable className="px-btnrow" {...({ "flow-children": "horizontal" } as any)}>
                  <GButton disabled={off} onClick={onRemoveKey}>{t("remove_key")}</GButton>
                </Focusable>
              )}
              <TextField
                label={t("model")}
                value={model}
                onChange={(e: { target: { value: string } }) => setModel(e.target.value)}
              />
              <ToggleField
                label={t("fallback")}
                checked={fallback}
                onChange={(v: boolean) => setFallback(v)}
              />
            </>
          )}
        </div>
        {(msg || result) && (
          <div className="px-hint">
            {msg}
            {result && result.ok && (
              <>
                {t("test_ok", { ms: result.ms, service: result.service ?? "" })}
                <br />
                <b>{result.text}</b>
              </>
            )}
            {result && !result.ok && (
              <>
                {t("test_fail", { error: te(result.error) })}
                {result.detail ? <div style={{ opacity: 0.7 }}>{result.detail}</div> : null}
              </>
            )}
          </div>
        )}
      </div>
      <Signature />
    </Focusable>
  );
}

import { DropdownItem, Focusable, Navigation, TextField, ToggleField } from "@decky/ui";
import { useEffect, useState } from "react";
import { getModels, getSettings, saveSettings, testTranslation } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { Settings, TestResult } from "./types";
import { GButton, useQamPause } from "./ui";

const GEMINI_KEYS_URL = "https://aistudio.google.com/apikey";
const OPENROUTER_KEYS_URL = "https://openrouter.ai/keys";
const ROW = { "flow-children": "horizontal" } as any;

const openUrl = (url: string) => {
  const nav = Navigation as any;
  if (nav && typeof nav.NavigateToExternalWeb === "function") nav.NavigateToExternalWeb(url);
  else window.open(url, "_blank");
};

export default function MainPage() {
  useQamPause(); // boxes ocultas com a UI do plugin aberta (0.8.6)
  const [cfg, setCfg] = useState<Settings | null>(null);
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("auto");
  const [fallback, setFallback] = useState(true);
  const [keyInput, setKeyInput] = useState("");
  const [orInput, setOrInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [result, setResult] = useState<TestResult | null>(null);

  const apply = (s: Settings) => {
    setCfg(s);
    setModel(s.gemini_model);
    setFallback(s.fallback_google);
  };

  useEffect(() => {
    let alive = true;
    getSettings()
      .then((s) => { if (alive) apply(s); })
      .catch(() => { if (alive) setMsg(te("unknown")); });
    getModels()
      .then((m) => { if (alive) setModels(m); })
      .catch(() => undefined);
    return () => { alive = false; };
  }, []);

  /** Grava o que está na tela. Devolve false se uma chave digitada foi recusada. */
  const persist = async (): Promise<boolean> => {
    const patch: Record<string, unknown> = { gemini_model: model, fallback_google: fallback };
    const typed = keyInput.trim();
    const typedOr = orInput.trim();
    if (typed) patch.api_key = typed;
    if (typedOr) patch.openrouter_key = typedOr;
    const s = await saveSettings(patch);
    apply(s);
    if ((typed && s.key_last4 !== typed.slice(-4)) || (typedOr && s.or_key_last4 !== typedOr.slice(-4))) {
      setMsg(te("key_format"));
      return false;
    }
    setKeyInput("");
    setOrInput("");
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
  const onRemove = (field: "api_key" | "openrouter_key") => run(async () => {
    apply(await saveSettings({ [field]: "" }));
    setMsg(t("key_removed"));
  });

  /** Lê a chave copiada no navegador do Steam e já salva. */
  const onPaste = (field: "api_key" | "openrouter_key") => run(async () => {
    let txt = "";
    try {
      txt = (await navigator.clipboard.readText()).trim();
    } catch {
      setMsg(t("paste_fail"));
      return;
    }
    if (!/^[\x21-\x7e]{16,256}$/.test(txt)) {
      setMsg(t("paste_bad"));
      return;
    }
    apply(await saveSettings({ [field]: txt }));
    setMsg(t("pasted"));
  });

  const off = !cfg || busy;
  const modelOptions = [{ data: "auto", label: t("model_auto") }, ...models.map((m) => ({ data: m, label: m }))];
  if (model !== "auto" && !models.includes(model)) modelOptions.push({ data: model, label: model });

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("app")}</b>
        <span className="px-hint" style={{ padding: 0 }}>{t("lang_label")}: {t("lang_value")}</span>
      </div>
      <Focusable className="px-btnrow" {...ROW}>
        <GButton on disabled={off} onClick={onSave}>{t("save")}</GButton>
        <GButton disabled={off} onClick={onTest}>{busy ? t("testing") : t("test")}</GButton>
        <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
      </Focusable>
      <div className="px-scroll">
        <div className="px-panel px-col">
          <div className="px-label">{t("sec_gemini")}</div>
          <div className="px-hint" style={{ padding: 0 }}>{t("howto")}</div>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton disabled={busy} onClick={() => openUrl(GEMINI_KEYS_URL)}>{t("get_key")}</GButton>
            <GButton disabled={off} onClick={() => onPaste("api_key")}>{t("paste")}</GButton>
            {cfg?.has_key && <GButton disabled={off} onClick={() => onRemove("api_key")}>{t("remove_key")}</GButton>}
          </Focusable>
          <TextField
            label={t("api_key")}
            description={cfg?.has_key ? t("key_saved", { hint: cfg.key_last4 }) : t("key_none")}
            placeholder={t("api_key_ph")}
            value={keyInput}
            {...({ bIsPassword: true } as any)}
            onChange={(e: { target: { value: string } }) => setKeyInput(e.target.value)}
          />
          <DropdownItem
            label={t("model")}
            description={t("model_desc")}
            rgOptions={modelOptions}
            selectedOption={model}
            onChange={(o: { data: string }) => setModel(o.data)}
          />
        </div>
        <div className="px-panel px-col" style={{ marginTop: 10 }}>
          <div className="px-label">{t("sec_or")}</div>
          <div className="px-hint" style={{ padding: 0 }}>{t("howto_or")}</div>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton disabled={busy} onClick={() => openUrl(OPENROUTER_KEYS_URL)}>{t("get_key")}</GButton>
            <GButton disabled={off} onClick={() => onPaste("openrouter_key")}>{t("paste")}</GButton>
            {cfg?.has_or_key && <GButton disabled={off} onClick={() => onRemove("openrouter_key")}>{t("remove_key")}</GButton>}
          </Focusable>
          <TextField
            label={t("or_key")}
            description={cfg?.has_or_key ? t("key_saved", { hint: cfg.or_key_last4 }) : t("key_none")}
            placeholder={t("api_key_ph")}
            value={orInput}
            {...({ bIsPassword: true } as any)}
            onChange={(e: { target: { value: string } }) => setOrInput(e.target.value)}
          />
        </div>
        <div className="px-panel px-col" style={{ marginTop: 10 }}>
          <div className="px-label">{t("sec_google")}</div>
          <ToggleField label={t("fallback")} checked={fallback} onChange={(v: boolean) => setFallback(v)} />
        </div>
        {(msg || result) && (
          <div className="px-hint">
            {msg}
            {result && result.ok && (
              <>
                {t("test_ok", { ms: result.ms, service: `${result.service ?? ""} · ${result.model ?? ""}` })}
                <br />
                <b>{result.text}</b>
              </>
            )}
            {result && result.attempts && result.attempts.length > 0 && (!result.ok || result.attempts.length > 1) && (
              <div style={{ opacity: 0.7 }}>
                {result.attempts.map((a, i) => (
                  <div key={i}>{a.model}: {a.error ? te(a.error) : "OK"} ({a.ms} ms)</div>
                ))}
              </div>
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

import { DropdownItem, Focusable, Navigation, Router, SliderField, ToggleField } from "@decky/ui";
import { useEffect, useState } from "react";
import { getLastCapture, getRegions, ocrDetectLang, ocrDetectRegions, ocrInstallFamily, ocrRead, ocrStatus, saveRegions } from "./api";
import { newFinds, unionBox } from "./areas";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { CSS_ALL } from "./styles";
import type { CaptureInfo, LangScore, OcrLine, OcrStatus, Region, RegionProfile } from "./types";
import { GButton } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;
// Salto das setas: quanto cada toque move ou muda o tamanho, em % da tela.
const JUMPS: Array<[number, string]> = [[1, "rg_j1"], [2, "rg_j2"], [5, "rg_j3"]];
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
// Mesma conta do backend (regions.py): área (% da tela) x 2 / intervalo; manual e inativa não custam nada.
const costOf = (r: Region) => (r.mode === "auto" && r.enabled ? Math.round((r.w * r.h * 100 * 2) / r.interval) : 0);
let seq = 0;

export default function RegionsPage() {
  const app = (Router as any)?.MainRunningApp;
  const key: string = app?.appid ? String(app.appid) : "default";
  const gameName: string = app?.display_name ?? "";

  const [profile, setProfile] = useState<RegionProfile | null>(null);
  const [regions, setRegions] = useState<Region[]>([]);
  const [sel, setSel] = useState("");
  const [dirty, setDirty] = useState(false);
  const [cap, setCap] = useState<CaptureInfo>({ has: false });
  const [ocr, setOcr] = useState<OcrStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [lines, setLines] = useState<OcrLine[] | null>(null);
  const [scores, setScores] = useState<LangScore[] | null>(null);
  const [step, setStep] = useState(2);
  const [adv, setAdv] = useState(false);
  const [joining, setJoining] = useState(false);

  const apply = (p: RegionProfile) => {
    setProfile(p);
    setRegions(p.regions);
    setSel((cur) => (p.regions.some((r) => r.id === cur) ? cur : (p.regions[0]?.id ?? "")));
    setDirty(false);
  };

  useEffect(() => {
    let alive = true;
    Promise.all([getRegions(key), getLastCapture(), ocrStatus()])
      .then(([p, c, o]) => {
        if (!alive) return;
        apply(p);
        setCap(c);
        setOcr(o);
      })
      .catch(() => {
        if (alive) setMsg(te("unknown"));
      });
    return () => {
      alive = false;
    };
  }, []);

  // Enquanto baixa um modelo, atualiza o estado a cada 2 s.
  const downloading = ocr?.download.running ?? false;
  useEffect(() => {
    if (!downloading) return;
    const id = setInterval(() => {
      ocrStatus().then(setOcr).catch(() => undefined);
    }, 2000);
    return () => clearInterval(id);
  }, [downloading]);

  const cur = regions.find((r) => r.id === sel);
  const maxRegions = profile?.limits.max_regions ?? 6;
  const budget = profile?.limits.budget ?? 60;
  const total = regions.reduce((s, r) => s + costOf(r), 0);
  const ready = ocr?.state === "ready";
  const fam = ocr?.families.find((f) => f.id === cur?.lang);
  const needModel = !!cur && !!fam && !fam.installed;
  const labelOf = (f: string) => ocr?.families.find((x) => x.id === f)?.label ?? f;
  const langOptions = (ocr?.families ?? []).length
    ? (ocr?.families ?? []).map((f) => ({ data: f.id, label: f.installed ? f.label : `${f.label} · ${f.size_mb} MB` }))
    : [{ data: "english", label: "English" }];

  // Com "Unir áreas" ligado, tocar em outra área junta as duas numa caixa só (vale a configuração da área atual).
  const join = (otherId: string) => {
    const o = regions.find((r) => r.id === otherId);
    if (!cur || !o) return;
    const u = unionBox([cur, o]);
    setRegions((rs) => rs.filter((r) => r.id !== o.id).map((r) => (r.id === cur.id ? { ...r, ...u } : r)));
    setDirty(true);
    setJoining(false);
    setMsg(t("rg_joined"));
  };

  const joinAll = () => {
    if (regions.length < 2) return;
    const first = regions[0];
    const u = unionBox(regions);
    setRegions([{ ...first, ...u }]);
    setSel(first.id);
    setDirty(true);
    setJoining(false);
    setMsg(t("rg_joined"));
  };

  const pick = (id: string) => {
    if (joining && cur && id !== cur.id) {
      join(id);
      return;
    }
    setJoining(false);
    setSel(id);
    setLines(null);
    setScores(null);
    setMsg("");
  };

  const round3 = (v: number) => Math.round(v * 1000) / 1000;
  // Mover e redimensionar agem só na região selecionada.
  const move = (dx: number, dy: number) => {
    if (!cur) return;
    patch(cur.id, { x: round3(clamp(cur.x + dx, 0, 1 - cur.w)), y: round3(clamp(cur.y + dy, 0, 1 - cur.h)) });
  };
  const resize = (dw: number, dh: number) => {
    if (!cur) return;
    patch(cur.id, { w: round3(clamp(cur.w + dw, 0.02, 1 - cur.x)), h: round3(clamp(cur.h + dh, 0.02, 1 - cur.y)) });
  };
  const d = step / 100;

  const patch = (id: string, ch: Partial<Region>) => {
    setRegions((rs) => rs.map((r) => (r.id === id ? { ...r, ...ch } : r)));
    setDirty(true);
  };

  const newRegion = (over: Partial<Region>): Region => ({
    id: `r${Date.now().toString(36)}${seq++}`, name: "", x: 0.1, y: 0.78, w: 0.8, h: 0.16,
    lang: "english", mode: "manual", interval: 2, enabled: true, ...over,
  });

  const add = (over: Partial<Region> = {}) => {
    if (regions.length >= maxRegions) {
      setMsg(t("rg_max"));
      return;
    }
    const r = newRegion(over);
    setRegions((rs) => [...rs, r]);
    setSel(r.id);
    setDirty(true);
    setMsg("");
  };

  const del = () => {
    if (!cur) return;
    const rest = regions.filter((r) => r.id !== cur.id);
    setRegions(rest);
    setSel(rest[0]?.id ?? "");
    setDirty(true);
  };

  const run = async (job: () => Promise<void>) => {
    setBusy(true);
    setMsg("");
    try {
      await job();
    } catch {
      setMsg(te("unknown"));
    } finally {
      setBusy(false);
    }
  };

  const onSave = () => run(async () => {
    const p = await saveRegions(key, gameName, regions);
    apply(p);
    setMsg(p.warnings.length ? p.warnings.map((w) => t(`warn_${w}`)).join(" ") : t("rg_saved"));
  });

  // Acha todos os lugares com texto; os que já estão marcados ficam como estão.
  const onFind = () => run(async () => {
    setLines(null);
    setScores(null);
    const res = await ocrDetectRegions();
    if (!res.ok) {
      setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
      return;
    }
    const rects = res.rects ?? [];
    if (rects.length === 0) {
      setMsg(t("rg_found_none"));
      return;
    }
    if (regions.length >= maxRegions) {
      setMsg(t("rg_max"));
      return;
    }
    const fresh = newFinds(regions, rects, maxRegions);
    if (fresh.length === 0) {
      setMsg(t("rg_found_dup"));
      return;
    }
    const added = fresh.map((q) => newRegion({ x: q[0], y: q[1], w: q[2], h: q[3] }));
    setRegions((rs) => [...rs, ...added]);
    setSel(added[0].id);
    setDirty(true);
    setMsg(t("rg_found", { n: added.length }));
  });

  const onTest = () => run(async () => {
    if (!cur) return;
    setLines(null);
    setScores(null);
    const res = await ocrRead(cur.lang, [cur.x, cur.y, cur.w, cur.h]);
    if (!res.ok) {
      setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
      return;
    }
    setLines(res.lines ?? []);
    setMsg(t("rg_lines", { n: res.lines?.length ?? 0, ms: res.ms ?? 0 }));
  });

  const onDetectLang = () => run(async () => {
    if (!cur) return;
    setLines(null);
    setScores(null);
    const res = await ocrDetectLang([cur.x, cur.y, cur.w, cur.h]);
    if (!res.ok) {
      setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
      return;
    }
    setScores(res.scores ?? []);
    if (res.best) {
      patch(cur.id, { lang: res.best });
      setMsg(t("rg_lang_best", { lang: labelOf(res.best) }));
    } else {
      setMsg(t("rg_lang_none"));
    }
  });

  const onDownload = () => run(async () => {
    if (!cur) return;
    await ocrInstallFamily(cur.lang);
    setOcr(await ocrStatus());
  });

  const over = total > budget;
  const canOcr = !busy && ready && !!cap.ok;

  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row">
        <b className="px-title">{t("rg_title")}</b>
        <span className="px-hint" style={{ padding: 0 }}>{gameName ? t("rg_game", { name: gameName }) : t("rg_default")}</span>
      </div>
      <div className="px-edit">
        <div className="px-edit-l">
          {cap.preview ? (
            <div className="px-shot">
              <img src={cap.preview} alt="" />
              {regions.map((r, i) => (
                <div
                  key={r.id}
                  onClick={() => pick(r.id)}
                  style={{
                    position: "absolute", left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%`,
                    boxSizing: "border-box", fontSize: 13, fontWeight: 700, lineHeight: 1, padding: 2,
                    border: `2px solid ${r.id === sel ? "#ffffff" : "#7c5cff"}`,
                    background: r.id === sel ? "rgba(124,92,255,.35)" : "rgba(124,92,255,.14)",
                    opacity: r.enabled ? 1 : 0.4,
                  }}
                >
                  {i + 1}
                </div>
              ))}
            </div>
          ) : (
            <div className="px-hint" style={{ padding: 0 }}>{t("rg_need_capture")}</div>
          )}
        </div>
        <div className="px-edit-r">
          <Focusable className="px-btnrow" {...ROW}>
            {regions.map((r, i) => (
              <GButton key={r.id} on={r.id === sel} disabled={busy} onClick={() => pick(r.id)}>{i + 1}</GButton>
            ))}
            {regions.length < maxRegions && <GButton disabled={busy} onClick={() => add()}>+</GButton>}
          </Focusable>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={regions.length === 0} disabled={!canOcr} onClick={onFind}>{busy ? t("rg_finding") : t("rg_find")}</GButton>
          </Focusable>
          {regions.length >= 2 && (
            <Focusable className="px-btnrow" {...ROW}>
              <GButton on={joining} disabled={busy} onClick={() => setJoining((v) => !v)}>{joining ? t("rg_join_cancel") : t("rg_join")}</GButton>
              <GButton disabled={busy} onClick={joinAll}>{t("rg_join_all")}</GButton>
            </Focusable>
          )}
          {joining && cur && <div className="px-hint" style={{ padding: 0 }}>{t("rg_join_hint", { n: regions.indexOf(cur) + 1 })}</div>}
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={dirty} disabled={busy || !profile} onClick={onSave}>{t("rg_save")}</GButton>
            <GButton disabled={busy || !cur} onClick={del}>{t("rg_del")}</GButton>
            <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
          </Focusable>
          {regions.length === 0 && <div className="px-hint" style={{ padding: 0 }}>{t("rg_none")}</div>}
          {!ready && <div className="px-hint" style={{ padding: 0 }}>{t("rg_need_ocr")}</div>}
          {dirty && <div className="px-hint" style={{ padding: 0 }}>{t("rg_unsaved")}</div>}
          {msg && <div>{msg}</div>}
          {cur && (
            <>
              <div className="px-panel px-col">
                <div className="px-label" style={{ marginBottom: 0 }}>{t("rg_region", { n: regions.indexOf(cur) + 1 })} · {t("rg_grp_pos")}</div>
                <div className="px-hint" style={{ padding: 0 }}>{t("rg_move")}</div>
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton onClick={() => move(-d, 0)}>◀</GButton>
                  <GButton onClick={() => move(0, -d)}>▲</GButton>
                  <GButton onClick={() => move(0, d)}>▼</GButton>
                  <GButton onClick={() => move(d, 0)}>▶</GButton>
                </Focusable>
                <div className="px-hint" style={{ padding: 0 }}>{t("rg_size")}</div>
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton onClick={() => resize(-d, 0)}>↔ −</GButton>
                  <GButton onClick={() => resize(d, 0)}>↔ +</GButton>
                  <GButton onClick={() => resize(0, -d)}>↕ −</GButton>
                  <GButton onClick={() => resize(0, d)}>↕ +</GButton>
                </Focusable>
                <div className="px-hint" style={{ padding: 0 }}>{t("rg_jump")}</div>
                <Focusable className="px-btnrow" {...ROW}>
                  {JUMPS.map(([n, k]) => (
                    <GButton key={n} on={step === n} onClick={() => setStep(n)}>{t(k)}</GButton>
                  ))}
                </Focusable>
                <div className="px-hint" style={{ padding: 0 }}>{t("rg_jump_hint", { n: step })}</div>
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton on disabled={!canOcr || needModel} onClick={onTest}>{t("rg_test")}</GButton>
                </Focusable>
                {lines && lines.length === 0 && <div>{t("rg_nolines")}</div>}
                {lines && lines.slice(0, 6).map((l, i) => (
                  <div key={i}>{l.text} <span style={{ opacity: 0.5 }}>{Math.round(l.score * 100)}%</span></div>
                ))}
              </div>

              <div className="px-panel px-col">
                <div className="px-label" style={{ marginBottom: 0 }}>{t("rg_grp_when")}</div>
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton on={cur.mode !== "auto"} onClick={() => patch(cur.id, { mode: "manual" })}>{t("rg_manual")}</GButton>
                  <GButton on={cur.mode === "auto"} onClick={() => patch(cur.id, { mode: "auto" })}>{t("rg_auto")}</GButton>
                </Focusable>
                <div className="px-hint" style={{ padding: 0 }}>{cur.mode === "auto" ? t("rg_when_auto") : t("rg_when_manual")}</div>
                {cur.mode === "auto" && (
                  <>
                    <SliderField label={t("rg_interval")} value={cur.interval} min={1} max={10} step={1} showValue
                      onChange={(v: number) => patch(cur.id, { interval: v })} />
                    <div className="px-hint" style={{ padding: 0 }}>{t("rg_interval_hint")}</div>
                  </>
                )}
                <ToggleField label={t("rg_enabled")} checked={cur.enabled} onChange={(v: boolean) => patch(cur.id, { enabled: v })} />
                <div className="px-hint" style={{ padding: 0, color: over ? "#e5484d" : undefined }}>{t("rg_cost", { total, budget })}</div>
                <div style={{ height: 6, borderRadius: 3, background: "rgba(255,255,255,.12)" }}>
                  <div style={{ width: `${Math.min(100, (total / budget) * 100)}%`, height: "100%", borderRadius: 3, background: over ? "#e5484d" : "#7c5cff" }} />
                </div>
              </div>

              <div className="px-panel px-col">
                <div className="px-label" style={{ marginBottom: 0 }}>{t("rg_grp_lang")}</div>
                <DropdownItem label={t("rg_lang")} rgOptions={langOptions} selectedOption={cur.lang}
                  onChange={(o: { data: string }) => patch(cur.id, { lang: o.data })} />
                <div className="px-hint" style={{ padding: 0 }}>{t("rg_lang_hint")}</div>
                {needModel && (
                  <Focusable className="px-btnrow" {...ROW}>
                    <GButton disabled={busy || downloading || !ready} onClick={onDownload}>
                      {downloading ? t("rg_downloading") : t("rg_download", { mb: fam?.size_mb ?? 0 })}
                    </GButton>
                  </Focusable>
                )}
                <Focusable className="px-btnrow" {...ROW}>
                  <GButton disabled={!canOcr} onClick={onDetectLang}>{t("rg_detect_lang")}</GButton>
                </Focusable>
                {scores && scores.map((sc) => (
                  <div key={sc.family} style={{ opacity: 0.8 }}>{labelOf(sc.family)}: {Math.round(sc.score)} ({sc.lines})</div>
                ))}
              </div>
            </>
          )}
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={adv} onClick={() => setAdv((v) => !v)}>{adv ? t("rg_adv_hide") : t("rg_adv")}</GButton>
          </Focusable>
          {adv && (
            <div className="px-panel px-col">
              <Focusable className="px-btnrow" {...ROW}>
                <GButton disabled={busy || regions.length >= maxRegions} onClick={() => add({ x: 0, y: 0, w: 1, h: 1 })}>{t("rg_full")}</GButton>
              </Focusable>
              <div className="px-hint" style={{ padding: 0 }}>{t("rg_full_hint")}</div>
            </div>
          )}
        </div>
      </div>
      <Signature />
    </Focusable>
  );
}

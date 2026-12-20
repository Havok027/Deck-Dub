import { Focusable, Navigation } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { setAction } from "./actions";
import { evdevClear, evdevRecord, getInputCfg, getShortcut, setInputAction, setShortcut } from "./api";
import { t, te } from "./i18n";
import Signature from "./Signature";
import { bitCount, getCombo, hasCombo, maskText, setCombo, supported, watch } from "./shortcut";
import type { Mask } from "./shortcut";
import { CSS_ALL } from "./styles";
import { GButton } from "./ui";

const ROW = { "flow-children": "horizontal" } as any;

export default function ShortcutPage() {
  const [live, setLive] = useState("0:0");
  const [events, setEvents] = useState(0);
  const [fired, setFired] = useState(0);
  const [rec, setRec] = useState(false);
  const [msg, setMsg] = useState("");
  const [action, setAct] = useState<"screen" | "auto">("screen");
  const [alt, setAlt] = useState(0);
  const [altRec, setAltRec] = useState(false);
  const [bits, setBits] = useState(bitCount(getCombo()));
  const recRef = useRef({ on: false, pressed: false, lo: 0n, hi: 0n });
  const timer = useRef<any>(null);

  const stopRec = () => {
    recRef.current.on = false;
    clearTimeout(timer.current);
    setRec(false);
  };

  const save = async (lo: bigint, hi: bigint) => {
    try {
      const r = await setShortcut(lo.toString(), hi.toString());
      setCombo(r.lo, r.hi);
      const n = bitCount(getCombo());
      setBits(n);
      setMsg(n === 0 ? t("sc_cleared") : n > 4 ? t("sc_many", { n }) : t("sc_saved", { n }));
    } catch {
      setMsg(t("err_unknown"));
    }
  };

  useEffect(() => {
    getInputCfg().then((c) => { setAct(c.action); setAlt(c.codes.length); }).catch(() => undefined);
    getShortcut().then((s) => { setCombo(s.lo, s.hi); setBits(bitCount(getCombo())); }).catch(() => undefined);
    const off = watch((m: Mask, f: boolean) => {
      setLive(maskText(m));
      setEvents((n) => n + 1);
      if (f) setFired((n) => n + 1);
      const r = recRef.current;
      if (!r.on) return;
      if (m.lo !== 0n || m.hi !== 0n) {
        r.pressed = true;
        r.lo |= m.lo;
        r.hi |= m.hi;
      } else if (r.pressed) {
        const { lo, hi } = r;
        stopRec();
        void save(lo, hi);
      }
    });
    return () => {
      off();
      clearTimeout(timer.current);
      recRef.current.on = false;
    };
  }, []);

  const startRec = () => {
    recRef.current = { on: true, pressed: false, lo: 0n, hi: 0n };
    setRec(true);
    setMsg(t("sc_recording"));
    timer.current = setTimeout(() => {
      stopRec();
      setMsg(t("sc_timeout"));
    }, 10000);
  };

  const pick = async (a: "screen" | "auto") => {
    setAct(a);
    setAction(a);
    await setInputAction(a).catch(() => undefined);
  };

  const recAlt = async () => {
    setAltRec(true);
    setMsg(t("sc_alt_wait"));
    try {
      const r = await evdevRecord();
      if (r.ok) {
        setAlt(r.codes?.length ?? 0);
        setMsg(t("sc_alt_saved", { n: r.codes?.length ?? 0 }));
      } else {
        setMsg(te(r.error));
      }
    } catch {
      setMsg(t("err_unknown"));
    } finally {
      setAltRec(false);
    }
  };

  const clrAlt = async () => {
    await evdevClear().catch(() => undefined);
    setAlt(0);
    setMsg(t("sc_cleared"));
  };

  const ok = supported();
  return (
    <Focusable className="px-full px-glass-scope" onCancel={() => Navigation.NavigateBack()}>
      <style>{CSS_ALL}</style>
      <div className="px-row"><b className="px-title">{t("sc_title")}</b></div>
      <div className="px-scroll" style={{ height: "auto", flex: 1, padding: 0 }}>
        <div className="px-col">
          <div className="px-hint" style={{ padding: 0 }}>{t("sc_hint")}</div>
          <div>{ok ? "✓" : "✗"} {ok ? t("sc_api_ok") : t("sc_unsupported")}</div>
          <div>{hasCombo() ? t("sc_current", { n: bits }) : t("sc_none")}</div>
          {ok && <div className="px-hint" style={{ padding: 0 }}>{t("sc_live", { m: live, n: events })}</div>}
          {fired > 0 && <div>{t("sc_fired", { n: fired })}</div>}
          {msg && <div>{msg}</div>}
          <div className="px-label">{t("sc_action")}</div>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={action === "screen"} onClick={() => void pick("screen")}>{t("sc_act_screen")}</GButton>
            <GButton on={action === "auto"} onClick={() => void pick("auto")}>{t("sc_act_auto")}</GButton>
          </Focusable>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={!rec} disabled={!ok || rec} onClick={startRec}>{rec ? t("sc_waiting") : t("sc_record")}</GButton>
            <GButton disabled={!ok || !hasCombo()} onClick={() => void save(0n, 0n)}>{t("sc_clear")}</GButton>
            <GButton onClick={() => Navigation.NavigateBack()}>{t("back")}</GButton>
          </Focusable>
          <div className="px-hint" style={{ padding: 0 }}>{t("sc_alt_hint")}</div>
          <div>{alt > 0 ? t("sc_alt_have", { n: alt }) : t("sc_alt_none")}</div>
          <Focusable className="px-btnrow" {...ROW}>
            <GButton on={!altRec} disabled={altRec} onClick={() => void recAlt()}>{altRec ? t("sc_alt_wait") : t("sc_alt_record")}</GButton>
            <GButton disabled={altRec || alt === 0} onClick={() => void clrAlt()}>{t("sc_alt_clear")}</GButton>
          </Focusable>
        </div>
      </div>
      <Signature />
    </Focusable>
  );
}

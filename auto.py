"""Tradução automática das áreas de texto, pensada para gastar pouco.

Ciclo de cada área automática: foto só do recorte -> o leitor compara com a anterior e só lê quando a
área mudou e parou de mudar -> só se o OCR achar palavras o texto vai para a tradução (antes passa pelo
cache) -> o resultado é publicado. Parado na mesma cena, o intervalo cresce (1x, 2x, 4x). Há limite de
traduções por minuto e pausa com a bateria baixa."""
import difflib
import json
import os
import re
import threading
import time
from collections import OrderedDict, deque
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

WORD_RE = re.compile(r"[^\W\d_]{2,}")  # pelo menos uma palavra de 2 letras (qualquer alfabeto)
MIN_SCORE = 0.6
SAME_RATIO = 0.95
MAX_TR_PER_MIN = 10
RETRY_S = 15.0
REGION_REFRESH_S = 5.0


def norm_text(lines: List[Dict[str, Any]]) -> str:
    """Junta as linhas confiáveis na ordem de leitura (de cima para baixo, da esquerda para a direita)."""
    items: List[Tuple[int, float, str]] = []
    for ln in lines or []:
        txt = str(ln.get("text", "")).strip()
        if not txt or float(ln.get("score", 0)) < MIN_SCORE:
            continue
        rect = ln.get("rect") or [0, 0, 0, 0]
        items.append((int(float(rect[1]) * 50), float(rect[0]), txt))
    items.sort()
    return " ".join(t for _, _, t in items)


def has_words(text: str) -> bool:
    return bool(WORD_RE.search(text or ""))


def same_text(a: str, b: str) -> bool:
    a, b = a.casefold(), b.casefold()
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= SAME_RATIO


class TranslationCache:
    """Frases já traduzidas (as mais recentes ficam). Pode ser salvo em disco para valer entre sessões."""

    def __init__(self, path: str = "", limit: int = 300) -> None:
        self.path, self.limit = path, limit
        self._d: "OrderedDict[str, str]" = OrderedDict()
        self._new = 0
        self._lock = threading.Lock()

    @staticmethod
    def key(text: str) -> str:
        return " ".join(text.casefold().split())

    def __len__(self) -> int:
        return len(self._d)

    def get(self, text: str) -> Optional[str]:
        with self._lock:
            k = self.key(text)
            if k in self._d:
                self._d.move_to_end(k)
                return self._d[k]
        return None

    def put(self, text: str, translation: str) -> None:
        with self._lock:
            self._d[self.key(text)] = translation
            self._d.move_to_end(self.key(text))
            while len(self._d) > self.limit:
                self._d.popitem(last=False)
            self._new += 1
        if self._new >= 20:
            self.save()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            for k, v in (data if isinstance(data, list) else [])[-self.limit:]:
                self._d[str(k)] = str(v)
        except (OSError, ValueError, TypeError):
            pass

    def save(self) -> None:
        if not self.path:
            return
        with self._lock:
            data = list(self._d.items())
            self._new = 0
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass


def read_battery(root: str = "/sys/class/power_supply") -> Optional[Tuple[int, bool]]:
    """(porcentagem, carregando) da bateria do aparelho, ou None se não houver."""
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return None
    for n in names:
        base = os.path.join(root, n)
        try:
            with open(os.path.join(base, "type"), encoding="utf-8") as fh:
                if fh.read().strip() != "Battery":
                    continue
            with open(os.path.join(base, "capacity"), encoding="utf-8") as fh:
                pct = int(fh.read().strip())
            with open(os.path.join(base, "status"), encoding="utf-8") as fh:
                status = fh.read().strip()
            return pct, status in ("Charging", "Full")
        except (OSError, ValueError):
            continue
    return None


class Deps:
    """Tudo o que o executor usa do mundo de fora (trocado nos testes)."""

    def __init__(self, capture: Callable[[List[float]], Dict[str, Any]],
                 scan: Callable[[str, str, str, Any], Dict[str, Any]],
                 read: Callable[[str, str, Any], Dict[str, Any]],
                 translate: Callable[[str], Dict[str, Any]],
                 regions: Callable[[str], List[Dict[str, Any]]],
                 battery: Callable[[], Optional[Tuple[int, bool]]] = read_battery,
                 emit: Callable[[str, Dict[str, Any]], None] = lambda n, p: None) -> None:
        self.capture, self.scan, self.read, self.translate = capture, scan, read, translate
        self.regions, self.battery, self.emit = regions, battery, emit


def _new_state() -> Dict[str, Any]:
    return {"state": "", "idle": 0, "next_at": 0.0, "last_text": "", "last_translation": "", "last_error": "",
            "pending": "", "retry_at": 0.0, "ocr": 0, "translated": 0, "cached": 0, "no_text": 0, "same": 0,
            "errors": 0, "last_ms": 0}


def _new_totals() -> Dict[str, int]:
    return {"cycles": 0, "idle_cycles": 0, "ocr": 0, "translated": 0, "cached": 0, "no_text": 0, "same": 0,
            "rate_limited": 0, "errors": 0}


class AutoRunner:
    def __init__(self, deps: Deps, cache: TranslationCache, pause_pct: int = 15,
                 now: Callable[[], float] = time.monotonic, max_per_min: int = MAX_TR_PER_MIN) -> None:
        self.d, self.cache, self.pause_pct, self.now, self.max_per_min = deps, cache, pause_pct, now, max_per_min
        self.stop_ev = threading.Event()
        self.wait: Callable[[float], Any] = self.stop_ev.wait
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()
        self.key = "default"
        self.states: Dict[str, Dict[str, Any]] = {}
        self.tot = _new_totals()
        self.paused = ""
        self.error = ""
        self.started_at = 0.0
        self._calls: Deque[float] = deque()
        self._regs: List[Dict[str, Any]] = []
        self._regs_at = -1e9

    # ------------------------------------------------------------ controle
    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self, key: str) -> bool:
        with self._lock:
            if self.running:
                return False
            self.key, self.states, self.tot = key, {}, _new_totals()
            self.paused, self.error, self._regs_at = "", "", -1e9
            self.started_at = self.now()
            self.stop_ev.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
            return True

    def stop(self) -> None:
        self.stop_ev.set()
        t = self._thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(8)
        self.cache.save()

    def _st(self, rid: str) -> Dict[str, Any]:
        return self.states.setdefault(rid, _new_state())

    def _auto_regions(self) -> List[Dict[str, Any]]:
        if self.now() - self._regs_at >= REGION_REFRESH_S:
            self._regs = [r for r in self.d.regions(self.key) if r.get("mode") == "auto" and r.get("enabled")]
            self._regs_at = self.now()
        return self._regs

    # ------------------------------------------------------------ laço
    def _loop(self) -> None:
        while not self.stop_ev.is_set():
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001
                self.error = repr(e)[:200]
                self.tot["errors"] += 1
                self.wait(3)

    def tick(self) -> None:
        batt = self.d.battery()
        if batt and batt[0] <= self.pause_pct and not batt[1]:
            self.paused = "battery"
            self.wait(5)
            return
        self.paused = ""
        regs = self._auto_regions()
        now = self.now()
        due = [r for r in regs if self._st(r["id"])["next_at"] <= now]
        if not due:
            soonest = min((self._st(r["id"])["next_at"] for r in regs), default=now + 2) - now
            self.wait(max(0.2, min(soonest, 1.0)))
            return
        for r in due:
            if self.stop_ev.is_set():
                return
            self.cycle(r)

    def cycle(self, r: Dict[str, Any]) -> None:
        st, base = self._st(r["id"]), max(1, int(r.get("interval", 2)))
        self.tot["cycles"] += 1
        if st["pending"] and self.now() >= st["retry_at"]:
            self._translate(st, st["pending"], r)
        crop = [r["x"], r["y"], r["w"], r["h"]]
        cap = self.d.capture(crop)
        if not cap.get("ok"):
            st["errors"] += 1
            self.tot["errors"] += 1
            st["last_error"] = str(cap.get("error", "gst_failed"))
            st["next_at"] = self.now() + max(base, 5)
            return
        res = self.d.scan(cap["file"], f"{self.key}:{r['id']}", r.get("lang", "english"), cap.get("crop"))
        if not res.get("ok"):
            st["errors"] += 1
            self.tot["errors"] += 1
            st["last_error"] = str(res.get("error", "ocr_failed"))
            st["next_at"] = self.now() + max(base, 5)
            return
        state = res.get("state", "idle")
        st["state"], st["last_ms"] = state, int(res.get("ms", 0))
        if state == "changing":
            st["idle"] = 0
        elif state == "idle":
            st["idle"] += 1
            self.tot["idle_cycles"] += 1
        else:
            st["idle"] = 0
            self._lines(st, res.get("lines", []), r)
        mult = 1 if st["idle"] < 3 else (2 if st["idle"] < 6 else 4)
        st["next_at"] = self.now() + base * mult

    # ------------------------------------------------------------ texto -> tradução
    def _lines(self, st: Dict[str, Any], lines: List[Dict[str, Any]], r: Dict[str, Any]) -> Dict[str, Any]:
        text = norm_text(lines)
        st["ocr"] += 1
        self.tot["ocr"] += 1
        if not has_words(text):  # sem palavras: nada vai para a tradução
            st["no_text"] += 1
            self.tot["no_text"] += 1
            st["state"], st["last_text"], st["pending"] = "no_text", "", ""
            self.d.emit("auto_clear", {"region": r["id"]})
            return {"found": False}
        if st["last_text"] and same_text(text, st["last_text"]):
            st["same"] += 1
            self.tot["same"] += 1
            return {"found": True, "text": text, "translation": st["last_translation"], "same": True}
        st["pending"] = ""
        out = self._translate(st, text, r)
        return {"found": True, "text": text, **out}

    def _translate(self, st: Dict[str, Any], text: str, r: Dict[str, Any]) -> Dict[str, Any]:
        st["last_text"] = text
        cached = self.cache.get(text)
        if cached is not None:
            tr, from_cache = cached, True
        else:
            t = self.now()
            while self._calls and t - self._calls[0] > 60:
                self._calls.popleft()
            if len(self._calls) >= self.max_per_min:
                st["pending"], st["retry_at"], st["last_error"] = text, t + RETRY_S, "rate"
                self.tot["rate_limited"] += 1
                return {"ok": False, "error": "rate"}
            self._calls.append(t)
            res = self.d.translate(text)
            if not res.get("ok"):
                st["pending"], st["retry_at"] = text, t + RETRY_S
                st["last_error"] = str(res.get("error", "unknown"))
                st["errors"] += 1
                self.tot["errors"] += 1
                return {"ok": False, "error": st["last_error"]}
            tr, from_cache = str(res.get("text", "")), False
            self.cache.put(text, tr)
        key = "cached" if from_cache else "translated"
        st[key] += 1
        self.tot[key] += 1
        st["pending"], st["last_error"], st["last_translation"] = "", "", tr
        self.d.emit("auto_translation", {"region": r["id"], "text": text, "translation": tr, "cached": from_cache})
        return {"ok": True, "translation": tr, "cached": from_cache}

    def once(self, key: str, r: Dict[str, Any]) -> Dict[str, Any]:
        """Leitura manual de uma área: foto do recorte, leitura e (só se achar palavras) tradução."""
        t0 = self.now()
        self.key = key
        st = self._st(r["id"])
        cap = self.d.capture([r["x"], r["y"], r["w"], r["h"]])
        if not cap.get("ok"):
            return {"ok": False, "error": str(cap.get("error", "gst_failed")), "detail": cap.get("detail", "")}
        res = self.d.read(cap["file"], r.get("lang", "english"), cap.get("crop"))
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error", "ocr_failed"), "detail": res.get("detail", "")}
        st["last_text"] = ""  # leitura pedida de propósito: traduz mesmo que seja igual à anterior
        out = self._lines(st, res.get("lines", []), r)
        return {"ok": True, "ms": int((self.now() - t0) * 1000), **out}

    # ------------------------------------------------------------ estado
    def status(self) -> Dict[str, Any]:
        now = self.now()
        regs = []
        for rid, st in list(self.states.items()):
            regs.append({"id": rid, "state": st["state"], "idle": st["idle"],
                         "next_in": max(0.0, round(st["next_at"] - now, 1)) if self.running else 0.0,
                         "last_text": st["last_text"], "last_translation": st["last_translation"],
                         "last_error": st["last_error"], "pending": bool(st["pending"]), "ocr": st["ocr"],
                         "translated": st["translated"], "cached": st["cached"], "no_text": st["no_text"],
                         "last_ms": st["last_ms"]})
        batt = self.d.battery()
        return {"running": self.running, "paused": self.paused, "key": self.key, "error": self.error,
                "totals": dict(self.tot), "regions": regs, "cache": len(self.cache),
                "uptime": int(now - self.started_at) if self.running else 0,
                "battery": {"pct": batt[0], "charging": batt[1]} if batt else None}

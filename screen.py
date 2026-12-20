"""Tradução da tela congelada (0.8.0): uma foto, leitura das áreas marcadas, tradução e a lista de
caixas para o front desenhar a tradução por cima da imagem.

Menus (várias linhas curtas) são traduzidos linha a linha, cada uma no lugar do texto original.
Diálogos e legendas (frases) viram um bloco só por área."""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Tuple

from auto import MIN_SCORE, has_words, norm_text

MAX_AREAS = 6
MAX_ITEMS = 24
PUNCT_END = re.compile(r"[,.;:!?…]$")


class ScreenDeps:
    def __init__(self, capture: Callable[[], Dict[str, Any]], regions: Callable[[], List[Dict[str, Any]]],
                 read: Callable[[str, str, Any], Dict[str, Any]], translate: Callable[[str], Dict[str, Any]],
                 cache: Any, preview: Callable[[str], Any]) -> None:
        self.capture, self.regions, self.read = capture, regions, read
        self.translate, self.cache, self.preview = translate, cache, preview


def good_lines(lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for ln in lines or []:
        r = ln.get("rect") or []
        if len(r) == 4 and float(ln.get("score", 0)) >= MIN_SCORE and has_words(str(ln.get("text", ""))):
            out.append(ln)
    out.sort(key=lambda ln: (int(float(ln["rect"][1]) * 50), float(ln["rect"][0])))
    return out


def is_menu(lines: List[Dict[str, Any]]) -> bool:
    """Várias linhas curtas, sem pontuação de frase: botões de menu, não um diálogo."""
    if len(lines) < 2:
        return False
    for ln in lines:
        txt = str(ln.get("text", "")).strip()
        if len(txt.split()) > 3 or len(txt) > 26 or PUNCT_END.search(txt):
            return False
    return True


def _box(rects: List[List[float]], pad_x: float, pad_y: float) -> List[float]:
    x0 = max(0.0, min(r[0] for r in rects) - pad_x)
    y0 = max(0.0, min(r[1] for r in rects) - pad_y)
    x1 = min(1.0, max(r[2] for r in rects) + pad_x)
    y1 = min(1.0, max(r[3] for r in rects) + pad_y)
    return [round(x0, 4), round(y0, 4), round(x1 - x0, 4), round(y1 - y0, 4)]


def plan_items(lines: List[Dict[str, Any]], area_id: str) -> List[Dict[str, Any]]:
    """Decide o que traduzir de uma área: [{id, rect [x,y,w,h], original}]."""
    good = good_lines(lines)
    if not good:
        return []
    if is_menu(good):
        return [{"id": f"{area_id}.{i}", "rect": _box([[float(v) for v in ln["rect"]]], 0.004, 0.004),
                 "original": str(ln["text"]).strip()} for i, ln in enumerate(good)]
    text = norm_text(good)
    return [{"id": area_id, "rect": _box([[float(v) for v in ln["rect"]] for ln in good], 0.006, 0.006), "original": text}]


def translate_screen(d: ScreenDeps, now: Callable[[], float] = time.monotonic) -> Dict[str, Any]:
    t0 = now()
    regs = [r for r in d.regions() if r.get("enabled", True)][:MAX_AREAS]
    if not regs:
        return {"ok": False, "error": "no_regions"}
    cap = d.capture()
    if not cap.get("ok"):
        return {"ok": False, "error": str(cap.get("error", "gst_failed")), "detail": cap.get("detail", "")}
    frame = cap["file"]
    items: List[Dict[str, Any]] = []
    errors: List[str] = []
    skipped = 0
    for r in regs:
        res = d.read(frame, r.get("lang", "english"), [r["x"], r["y"], r["w"], r["h"]])
        if not res.get("ok"):
            errors.append(str(res.get("error", "ocr_failed")))
            continue
        planned = plan_items(res.get("lines", []), str(r["id"]))
        if not planned:
            skipped += 1
        items.extend(planned)
    items = items[:MAX_ITEMS]
    if not items and errors:
        return {"ok": False, "error": errors[0]}
    todo: Dict[str, str] = {}
    for it in items:
        cached = d.cache.get(it["original"])
        if cached is not None:
            it["text"], it["cached"] = cached, True
        else:
            todo[it["original"]] = ""
    failed = ""
    if todo:
        def one(txt: str) -> Tuple[str, Dict[str, Any]]:
            return txt, d.translate(txt)

        with ThreadPoolExecutor(max_workers=3) as pool:
            for txt, res in pool.map(one, list(todo)):
                if res.get("ok"):
                    todo[txt] = str(res.get("text", ""))
                    d.cache.put(txt, todo[txt])
                else:
                    failed = failed or str(res.get("error", "unknown"))
    out = []
    for it in items:
        if "text" not in it:
            tr = todo.get(it["original"], "")
            if not tr:
                continue
            it["text"], it["cached"] = tr, False
        out.append(it)
    if not out and failed:
        return {"ok": False, "error": failed}
    shown = d.preview(frame)
    return {"ok": True, "w": cap.get("w", 0), "h": cap.get("h", 0), "frame": shown, "frame_error": "" if shown else "preview",
            "capture": {"bytes": cap.get("bytes", 0), "method": cap.get("method", ""), "tries": cap.get("tries", 1),
                        "weak": bool(cap.get("weak"))},
            "items": out, "skipped": skipped, "errors": errors, "failed": failed, "ms": int((now() - t0) * 1000)}

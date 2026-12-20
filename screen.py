"""Tradução da tela congelada: uma foto, leitura das regiões, tradução e a lista de
caixas para o front desenhar a tradução por cima da imagem.

Desde a 0.8.3 vale a mesma regra do automático: cada box (rente à escrita) é traduzida
separadamente. Antes, tudo que não era menu curto virava um bloco só por área, o que
unia legendas distintas numa tradução incorreta."""
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Tuple

from auto import plan_boxes

MAX_AREAS = 12
MAX_ITEMS = 32


class ScreenDeps:
    def __init__(self, capture: Callable[[], Dict[str, Any]], regions: Callable[[], List[Dict[str, Any]]],
                 read: Callable[[str, str, Any], Dict[str, Any]], translate: Callable[[str], Dict[str, Any]],
                 cache: Any, preview: Callable[[str], Any]) -> None:
        self.capture, self.regions, self.read = capture, regions, read
        self.translate, self.cache, self.preview = translate, cache, preview


def plan_items(lines: List[Dict[str, Any]], area_id: str) -> List[Dict[str, Any]]:
    """Boxes de uma região: [{id, rect [x,y,w,h] rente ao texto, original}], uma tradução por box."""
    return plan_boxes(lines, area_id)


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

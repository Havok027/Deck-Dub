"""Tradução por cima do jogo (0.8.1). Fase A: o front desenha sobre as áreas (regions.json).
Fase B: helper X11/XWayland click-through (GAMESCOPE_EXTERNAL_OVERLAY=1), só com a tradução automática ligada.
Se a Fase B não subir, cai sozinho na Fase A."""
import json
import os
import select
import shutil
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

HELPER = "overlay_x11.py"
START_WAIT_S = 3.0
MAX_TEXT = 400


class OverlayState:
    """Áreas e textos traduzidos atuais. Só guarda texto (nenhuma imagem)."""

    def __init__(self) -> None:
        self.rects: Dict[str, List[float]] = {}
        self.texts: Dict[str, str] = {}
        self._lock = threading.Lock()

    def set_regions(self, regions: List[Dict[str, Any]]) -> None:
        with self._lock:
            self.rects = {r["id"]: [r["x"], r["y"], r["w"], r["h"]] for r in regions if r.get("enabled", True)}
            self.texts = {k: v for k, v in self.texts.items() if k in self.rects}

    def set_text(self, rid: str, text: str) -> bool:
        text = str(text or "")[:MAX_TEXT].strip()
        with self._lock:
            if self.texts.get(rid, "") == text:
                return False
            if text:
                self.texts[rid] = text
            else:
                self.texts.pop(rid, None)
            return True

    def clear(self, rid: Optional[str] = None) -> bool:
        with self._lock:
            if rid is None:
                had = bool(self.texts)
                self.texts = {}
                return had
            return self.texts.pop(rid, None) is not None

    def items(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [{"id": k, "rect": self.rects[k], "text": v} for k, v in self.texts.items() if k in self.rects]


class Helper:
    """Processo filho que desenha as caixas. Fala por linhas JSON no stdin; responde READY ou ERR <motivo>."""

    def __init__(self, script: str, python: str = "") -> None:
        self.script = script
        self.python = python or shutil.which("python3") or "/usr/bin/python3"
        self.proc: Optional[subprocess.Popen] = None  # type: ignore[type-arg]
        self.error = ""
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return bool(self.proc and self.proc.poll() is None)

    def start(self) -> bool:
        with self._lock:
            if self.running:
                return True
            self.error = ""
            try:
                self.proc = subprocess.Popen([self.python, self.script], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             stderr=subprocess.DEVNULL, text=True, bufsize=1)
                out = self.proc.stdout
                ready, _, _ = select.select([out], [], [], START_WAIT_S)
                line = out.readline().strip() if ready and out else ""
            except (OSError, ValueError) as e:
                self.error, self.proc = f"spawn: {e}", None
                return False
            if line != "READY":
                self.error = line[4:].strip() if line.startswith("ERR ") else "timeout"
                self._kill()
                return False
            return True

    def send(self, items: List[Dict[str, Any]]) -> bool:
        with self._lock:
            if not self.running or not self.proc or not self.proc.stdin:
                return False
            try:
                self.proc.stdin.write(json.dumps({"items": [{"rect": i["rect"], "text": i["text"]} for i in items]}, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
                return True
            except (OSError, ValueError):
                self.error = "pipe"
                self._kill()
                return False

    def _kill(self) -> None:
        p, self.proc = self.proc, None
        if p is None:
            return
        try:
            if p.stdin:
                p.stdin.close()
            p.terminate()
            p.wait(2)
        except Exception:  # noqa: BLE001
            try:
                p.kill()
            except Exception:  # noqa: BLE001
                pass

    def stop(self) -> None:
        with self._lock:
            self._kill()


class OverlayController:
    """Escolhe a fase e avisa o front (evento overlay_state) só quando algo muda."""

    def __init__(self, cfg_path: str, helper: Helper, emit: Callable[[str, Dict[str, Any]], None]) -> None:
        self.cfg_path, self.helper, self.emit = cfg_path, helper, emit
        self.state = OverlayState()
        self.phase = "off"  # off | A | B
        self.auto = False

    def config(self) -> Dict[str, bool]:
        try:
            with open(self.cfg_path, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        return {"enabled": d.get("enabled") is not False, "helper": d.get("helper") is not False}

    def set_config(self, enabled: bool, helper: bool) -> Dict[str, bool]:
        os.makedirs(os.path.dirname(self.cfg_path), exist_ok=True)
        tmp = self.cfg_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"enabled": bool(enabled), "helper": bool(helper)}, fh)
        os.replace(tmp, self.cfg_path)
        if self.auto and not enabled:
            self.helper.stop()
            self.phase = "off"
            self.push()
        return self.config()

    def on_auto_start(self, regions: List[Dict[str, Any]]) -> None:
        self.auto = True
        self.state.set_regions(regions)
        self.state.clear()
        cfg = self.config()
        if not cfg["enabled"]:
            self.phase = "off"
        elif cfg["helper"] and self.helper.start():
            self.phase = "B"
        else:
            self.phase = "A"
        self.push()

    def on_auto_stop(self) -> None:
        self.auto = False
        self.helper.stop()
        self.state.clear()
        self.phase = "off"
        self.push()

    def on_event(self, name: str, payload: Dict[str, Any]) -> None:
        if not self.auto or self.phase == "off":
            return
        rid = str(payload.get("region", ""))
        if name == "auto_translation":
            changed = self.state.set_text(rid, str(payload.get("translation", "")))
        elif name == "auto_clear":
            changed = self.state.clear(rid)
        else:
            return
        if changed:
            self.push()

    def push(self) -> None:
        items = self.state.items()
        if self.phase == "B" and not self.helper.send(items):
            self.phase = "A"  # o helper caiu: o front assume
        self.emit("overlay_state", self.view(items))

    def view(self, items: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        items = self.state.items() if items is None else items
        return {"phase": self.phase, "auto": self.auto, "items": items if self.phase == "A" else [],
                "helper_error": self.helper.error, **self.config()}

"""Tradução por cima do jogo.

Fase B (a que vale durante o jogo): helper X11/XWayland click-through marcado com
GAMESCOPE_EXTERNAL_OVERLAY=1; o Gamescope desenha por cima do jogo, sem QAM.
Fase A (plano B): o front desenha numa camada global da UI do Steam. Essa camada só é
composta na tela quando a UI do Steam está visível — ou seja, com o QAM/menu aberto.
Foi exatamente o sintoma da 0.8.2 ("a imagem só apareceu quando aperto o QAM"): o helper
não tinha subido e o plugin caiu na Fase A em silêncio.

Desde a 0.8.3: a Fase B é sempre tentada (a configuração antiga de desligar o helper é
ignorada), há novas tentativas com espera crescente enquanto o automático estiver ligado
e o estado expõe `visible_without_qam` para a UI avisar quando estiver só na Fase A.
Cada box traduzida é desenhada no seu próprio retângulo, rente à escrita."""
import glob
import json
import os
import select
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

HELPER = "overlay_x11.py"
START_WAIT_S = 3.0
MAX_TEXT = 400
RETRY_MIN_S = 5.0
RETRY_MAX_S = 60.0


class OverlayState:
    """Boxes traduzidas atuais, por região. Só guarda texto e rect (nenhuma imagem)."""

    def __init__(self) -> None:
        self.allowed: set = set()
        self.boxes: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def set_regions(self, regions: List[Dict[str, Any]]) -> None:
        with self._lock:
            self.allowed = {r["id"] for r in regions if r.get("enabled", True)}
            self.boxes = {k: v for k, v in self.boxes.items() if k in self.allowed}

    def set_items(self, rid: str, items: List[Dict[str, Any]]) -> bool:
        clean = []
        for it in items or []:
            rect = it.get("rect") or []
            text = str(it.get("text", ""))[:MAX_TEXT].strip()
            if len(rect) == 4 and text:
                clean.append({"id": str(it.get("id", rid)), "rect": [float(v) for v in rect], "text": text})
        with self._lock:
            if rid not in self.allowed:
                return False
            if self.boxes.get(rid, []) == clean:
                return False
            if clean:
                self.boxes[rid] = clean
            else:
                self.boxes.pop(rid, None)
            return True

    def set_text(self, rid: str, text: str, rect: Optional[List[float]] = None) -> bool:
        """Compatibilidade: uma box só para a região."""
        return self.set_items(rid, [{"id": rid, "rect": rect or [0, 0, 0, 0], "text": text}] if text else [])

    def clear(self, rid: Optional[str] = None) -> bool:
        with self._lock:
            if rid is None:
                had = bool(self.boxes)
                self.boxes = {}
                return had
            return self.boxes.pop(rid, None) is not None

    def items(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(it) for rid in sorted(self.boxes) if rid in self.allowed for it in self.boxes[rid]]


def helper_env(base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Ambiente para o helper X11. O backend do Decky pode subir sem DISPLAY e sem
    XDG_RUNTIME_DIR; sem isso o helper não acha o XWayland do Gamescope e a exibição
    cai na Fase A (só visível com o QAM aberto)."""
    env = dict(os.environ if base is None else base)
    if not env.get("XDG_RUNTIME_DIR"):
        for cand in [f"/run/user/{os.getuid()}"] + sorted(glob.glob("/run/user/*")):
            if os.path.isdir(cand):
                env["XDG_RUNTIME_DIR"] = cand
                break
    if not env.get("DISPLAY"):
        for sock in sorted(glob.glob("/tmp/.X11-unix/X*")):
            env["DISPLAY"] = ":" + os.path.basename(sock)[1:]
            break
    # O Decky empacota o Python e muda LD_LIBRARY_PATH; o helper usa libs do sistema.
    orig = env.pop("LD_LIBRARY_PATH_ORIG", None)
    env.pop("LD_LIBRARY_PATH", None)
    if orig:
        env["LD_LIBRARY_PATH"] = orig
    return env


class Helper:
    """Processo filho que desenha as boxes. Fala por linhas JSON no stdin; responde READY ou ERR <motivo>."""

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
                                             stderr=subprocess.DEVNULL, text=True, bufsize=1, env=helper_env())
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
    """Escolhe a fase e avisa o front (evento overlay_state) só quando algo muda.

    A Fase B é o caminho normal; a Fase A é só plano B temporário, com novas tentativas
    de subir o helper (espera crescente) enquanto o automático estiver ligado."""

    def __init__(self, cfg_path: str, helper: Helper, emit: Callable[[str, Dict[str, Any]], None],
                 now: Callable[[], float] = time.monotonic) -> None:
        self.cfg_path, self.helper, self.emit, self.now = cfg_path, helper, emit, now
        self.state = OverlayState()
        self.phase = "off"  # off | A | B
        self.auto = False
        self._retry_at = 0.0
        self._retry_wait = RETRY_MIN_S

    def config(self) -> Dict[str, bool]:
        try:
            with open(self.cfg_path, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        # "helper": a Fase A sozinha só aparece com o QAM aberto, então desligar o
        # helper deixou de ser opção na 0.8.3 (configuração antiga é ignorada).
        return {"enabled": d.get("enabled") is not False, "helper": True}

    def set_config(self, enabled: bool, helper: bool = True) -> Dict[str, bool]:
        os.makedirs(os.path.dirname(self.cfg_path), exist_ok=True)
        tmp = self.cfg_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"enabled": bool(enabled), "helper": True}, fh)
        os.replace(tmp, self.cfg_path)
        if self.auto:
            if not enabled:
                self.helper.stop()
                self.phase = "off"
            elif self.phase == "off":
                self._try_helper()
            self.push()
        return self.config()

    def _try_helper(self) -> bool:
        if self.helper.start():
            self.phase = "B"
            self._retry_wait = RETRY_MIN_S
            return True
        self.phase = "A"
        self._retry_at = self.now() + self._retry_wait
        self._retry_wait = min(RETRY_MAX_S, self._retry_wait * 2)
        return False

    def _maybe_retry_helper(self) -> None:
        if self.auto and self.phase == "A" and self.now() >= self._retry_at:
            self._try_helper()

    def on_auto_start(self, regions: List[Dict[str, Any]]) -> None:
        self.auto = True
        self.state.set_regions(regions)
        self.state.clear()
        self._retry_wait = RETRY_MIN_S
        if not self.config()["enabled"]:
            self.phase = "off"
        else:
            self._try_helper()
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
            items = payload.get("items")
            if isinstance(items, list):
                changed = self.state.set_items(rid, items)
            else:  # payload antigo: uma tradução para a região inteira
                changed = self.state.set_text(rid, str(payload.get("translation", "")),
                                              payload.get("rect") if isinstance(payload.get("rect"), list) else None)
        elif name == "auto_clear":
            changed = self.state.clear(rid)
        else:
            return
        before = self.phase
        self._maybe_retry_helper()
        if changed or self.phase != before:
            self.push()

    def push(self) -> None:
        self._maybe_retry_helper()
        items = self.state.items()
        if self.phase == "B" and not self.helper.send(items):
            # Helper caiu: tenta subir de novo já; se não der, Fase A temporária com retry.
            if not self._try_helper() or not self.helper.send(items):
                self.phase = "A"
                self._retry_at = self.now() + self._retry_wait
        self.emit("overlay_state", self.view(items))

    def view(self, items: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        items = self.state.items() if items is None else items
        return {"phase": self.phase, "auto": self.auto, "items": items if self.phase == "A" else [],
                "visible_without_qam": self.phase == "B",
                "helper_error": self.helper.error, **self.config()}

"""Tradução por cima do jogo.

Caminho principal (0.8.5): o front desenha as boxes na camada global da UI do Steam
E pede ao Steam uma composição mínima "Notification" (hook interno
useUIComposition) enquanto há boxes visíveis. É esse pedido que faz o Gamescope
compôr a camada do Steam por cima do jogo com o QAM fechado, sem roubar o input —
mecanismo confirmado no código das referências: Decky Translator
0.9.1 (src/Overlay.tsx) e Gamu Translator 0.6.0 (dist/index.js, comentário
"verified on SteamOS 3.9.8"). Sem o pedido, a camada só é composta com a UI do
Steam visível (QAM/menu aberto) — foi o sintoma de 0.8.2 a 0.8.4: boxes corretas
com o QAM ativo, nada ao fechar. O nosso OverlayLayer desenhava sem pedir
composição nenhuma.

Reserva: se o front não encontrar o hook do Steam (atualização pode renomeá-lo),
ele avisa o backend (set_composition(False)) e aí sim tentamos o helper X11
(Fase B, GAMESCOPE_EXTERNAL_OVERLAY). Se o helper também falhar, Fase A: front
desenha sem composição, visível só com o QAM aberto, com o motivo exposto.

Desde a 0.8.3: a Fase B é sempre tentada, há novas tentativas com espera crescente
enquanto o automático estiver ligado e o estado expõe `visible_without_qam` para a UI
avisar quando estiver só na Fase A. Cada box traduzida é desenhada no seu próprio
retângulo, rente à escrita.

0.8.4 — no teste real da 0.8.3 o helper deu só "(timeout)": o stderr era descartado e um
crash antes do READY virava "timeout", escondendo a causa. Agora o stderr e o código de
saída são capturados e o erro exposto é o motivo real (com a etapa em que travou, se for
timeout de verdade). A exibição por cima do jogo também deixou de ser opcional: a
configuração antiga desligada é migrada para ligada, sem botão na UI. E durante a
configuração das áreas/guia as boxes são pausadas/limpas, para não ficarem sobre a prévia."""
import glob
import json
import os
import select
import signal
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

HELPER = "overlay_x11.py"
START_WAIT_S = 5.0  # o helper sonda displays com prazo próprio (5 s); aqui sobra margem
MAX_TEXT = 400
RETRY_MIN_S = 5.0
RETRY_MAX_S = 60.0

# 0.8.6 — estilo das boxes ajustável no painel do QAM (padrões da foto de
# referência). Vale para as duas camadas: React (front) e helper X11 (Fase B).
DEFAULT_STYLE: Dict[str, Any] = {"opacity": 85, "text_size": 16, "text_color": "yellow", "margin": 12}


def clean_style(raw: Any) -> Dict[str, Any]:
    """Estilo válido a partir de qualquer entrada (settings ou payload)."""
    raw = raw if isinstance(raw, dict) else {}

    def num(key: str, lo: float, hi: float) -> int:
        try:
            return int(round(max(lo, min(hi, float(raw.get(key, DEFAULT_STYLE[key]))))))
        except (TypeError, ValueError):
            return int(DEFAULT_STYLE[key])

    return {"opacity": num("opacity", 0, 100), "text_size": num("text_size", 12, 28),
            "text_color": raw.get("text_color") if raw.get("text_color") in ("white", "yellow") else "yellow",
            "margin": num("margin", 0, 24)}


def style_from_settings(cfg: Dict[str, Any]) -> Dict[str, Any]:
    return clean_style({"opacity": cfg.get("box_opacity"), "text_size": cfg.get("box_text_size"),
                        "text_color": cfg.get("box_text_color"), "margin": cfg.get("box_margin")})


def clean_layout(raw: Any) -> Dict[str, Any]:
    """Medidas originais da box, saneadas para front/helper."""
    raw = raw if isinstance(raw, dict) else {}
    out: Dict[str, Any] = {}
    for key in ("glyph_h", "line_h", "line_gap", "char_w"):
        try:
            value = float(raw.get(key, 0))
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            out[key] = round(max(0.0001, min(1.0, value)), 5)
    try:
        lines = int(raw.get("lines", 0))
    except (TypeError, ValueError):
        lines = 0
    if lines > 0:
        out["lines"] = max(1, min(40, lines))
    return out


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
                item = {"id": str(it.get("id", rid)), "rect": [float(v) for v in rect], "text": text}
                layout = clean_layout(it.get("layout"))
                if layout:
                    item["layout"] = layout
                clean.append(item)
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
    env.pop("WAYLAND_DISPLAY", None)  # o helper é X11 puro; Wayland herdado só confunde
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


def choose_python() -> str:
    """Python do helper: o do sistema, não o empacotado do Decky (que pode não enxergar
    as libs X11 do sistema nem ter o mesmo ambiente)."""
    if os.path.isfile("/usr/bin/python3") and os.access("/usr/bin/python3", os.X_OK):
        return "/usr/bin/python3"
    return shutil.which("python3") or "/usr/bin/python3"


class Helper:
    """Processo filho que desenha as boxes. Fala por linhas JSON no stdin; durante a subida
    emite "STAGE <etapa>" e depois READY ou ERR <motivo> no stdout.

    O stderr é capturado (antes era DEVNULL): se o helper cair antes do READY, o erro
    exposto é o motivo real — código de saída + última linha do stderr — e não um
    "timeout" genérico. Timeout de verdade informa a etapa em que travou."""

    def __init__(self, script: str, python: str = "") -> None:
        self.script = script
        self.python = python or choose_python()
        self.proc: Optional[subprocess.Popen] = None  # type: ignore[type-arg]
        self.error = ""
        self.stage = ""
        self._stderr_tail: List[str] = []
        self._drain: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return bool(self.proc and self.proc.poll() is None)

    # Alias: o controlador consulta `alive`. Na 0.8.8 ele consultava `alive`
    # sem a propriedade existir no Helper real (só no fake dos testes) e o
    # AttributeError derrubava o ligar — nenhuma box aparecia (teste real).
    @property
    def alive(self) -> bool:
        return self.running

    def _drain_stderr(self, stream) -> None:  # type: ignore[no-untyped-def]
        try:
            for line in stream:
                line = line.strip()
                if line:
                    self._stderr_tail = (self._stderr_tail + [line])[-8:]
        except (OSError, ValueError):
            pass

    def _fail_reason(self, fallback: str) -> str:
        # Etapa em que morreu sempre visível (foto da tela do automático basta para
        # localizar), mais a linha do faulthandler se foi crash (exit -11).
        where = f" @{self.stage}" if self.stage and "@" not in fallback else ""
        loc = next((ln.strip() for ln in reversed(self._stderr_tail)
                    if "overlay_x11.py" in ln and "line" in ln), "")
        tail = self._stderr_tail[-1][:180] if self._stderr_tail else ""
        detail = loc[:180] or tail
        return f"{fallback}{where}: {detail}" if detail else f"{fallback}{where}"

    def start(self) -> bool:
        with self._lock:
            if self.running:
                return True
            self.error, self.stage, self._stderr_tail = "", "", []
            try:
                self.proc = subprocess.Popen([self.python, "-I", self.script], stdin=subprocess.PIPE,
                                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                             text=True, bufsize=1, env=helper_env(),
                                             start_new_session=True)
                # stdout é lido cru (os.read): misturar select com readline bufferizado
                # perde linhas que já estão no buffer do Python e o start dá timeout.
            except (OSError, ValueError) as e:
                self.error, self.proc = f"spawn: {e}", None
                return False
            self._drain = threading.Thread(target=self._drain_stderr, args=(self.proc.stderr,), daemon=True)
            self._drain.start()
            fd = self.proc.stdout.fileno() if self.proc.stdout else -1
            deadline = time.monotonic() + START_WAIT_S
            buf = b""
            lines: List[str] = []
            while True:
                if not lines:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        self.error = self._fail_reason(f"timeout@{self.stage or 'start'}")
                        self._kill()
                        return False
                    ready, _, _ = select.select([fd], [], [], min(left, 0.25))
                    if not ready:
                        if self.proc.poll() is not None:
                            break  # morreu sem dizer nada: o motivo vem do stderr/exit code
                        continue
                    try:
                        chunk = os.read(fd, 4096)
                    except OSError:
                        chunk = b""
                    if not chunk:
                        break  # stdout fechou: crash ou saída antes do READY
                    buf += chunk
                    while b"\n" in buf:
                        raw, buf = buf.split(b"\n", 1)
                        lines.append(raw.decode("utf-8", "replace").strip())
                    continue
                line = lines.pop(0)
                if not line:
                    continue
                if line == "READY":
                    self.stage = "ready"
                    return True
                if line.startswith("STAGE "):
                    self.stage = line[6:].strip()
                    continue
                if line.startswith("ERR "):
                    self.error = self._fail_reason(line[4:].strip() or "err")
                    self._kill()
                    return False
                self.stage = line[:60]  # linha inesperada: guarda como pista da etapa
            rc = self.proc.poll()
            if rc is None:
                try:
                    rc = self.proc.wait(1)
                except subprocess.TimeoutExpired:
                    rc = None
            if self._drain:
                self._drain.join(0.5)
            self.error = self._fail_reason(f"exit {rc}" if rc is not None else f"timeout@{self.stage or 'start'}")
            self._kill()
            return False

    def send(self, items: List[Dict[str, Any]], style: Optional[Dict[str, Any]] = None) -> bool:
        # Lock com prazo: durante a subida o start segura o lock por segundos e
        # um send síncrono (set_qam no loop do Decky) congelava a UI (0.8.9).
        if not self._lock.acquire(timeout=0.25):
            return False
        try:
            if not self.running or not self.proc or not self.proc.stdin:
                return False
            try:
                payload = {"items": [{"rect": i["rect"], "text": i["text"], "layout": i.get("layout", {})} for i in items],
                           "style": clean_style(style)}
                self.proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
                return True
            except (OSError, ValueError):
                self.error = self._fail_reason("pipe")
                self._kill()
                return False
        finally:
            self._lock.release()

    def _kill(self) -> None:
        p, self.proc = self.proc, None
        if p is None:
            return
        # Grupo inteiro (start_new_session): filho órfão do helper não fica
        # segurando XWayland/GPU depois do stop/unload (anti-congelamento).
        try:
            if p.stdin:
                p.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        for sig, wait_s in ((signal.SIGTERM, 1.0), (signal.SIGKILL, 1.0)):
            if p.poll() is not None:
                break
            try:
                os.killpg(p.pid, sig)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    p.send_signal(sig)
                except OSError:
                    pass
            try:
                p.wait(wait_s)
                break
            except subprocess.TimeoutExpired:
                continue

    def stop(self) -> None:
        with self._lock:
            self._kill()


class OverlayController:
    """Escolhe a fase e avisa o front (evento overlay_state) só quando algo muda.

    Fase "ui" é o caminho normal: front + composição Notification do Steam.
    O helper X11 (Fase B) só é tentado se o front disser que não achou o hook de
    composição; Fase A é o último recurso (só com QAM aberto), com retry do helper."""

    def __init__(self, cfg_path: str, helper: Helper, emit: Callable[[str, Dict[str, Any]], None],
                 now: Callable[[], float] = time.monotonic) -> None:
        self.cfg_path, self.helper, self.emit, self.now = cfg_path, helper, emit, now
        self.state = OverlayState()
        self.phase = "off"  # off | ui | A | B
        self.auto = False
        # O front informa se achou o hook de composição do Steam. None = ainda não
        # informou (front novo informa ao montar); nesse caso assumimos "ui" e, se
        # ele avisar que não achou, caímos para o helper sem perder as boxes.
        self.composition: Optional[bool] = None
        self._configuring = 0  # telas de configuração abertas (contador: guia -> editor)
        # 0.8.6: painel/páginas do plugin abertos (QAM). Sem alwaysRender, o Decky
        # monta o conteúdo ao abrir o QAM e desmonta ao fechar — o front avisa nos
        # dois momentos e as boxes somem enquanto a UI do plugin estiver na frente
        # (no teste da 0.8.5 elas vazavam sobre as configurações).
        self._qam = 0
        self.style: Dict[str, Any] = dict(DEFAULT_STYLE)
        self._retry_at = 0.0
        self._retry_wait = RETRY_MIN_S
        self._helper_starting = False
        self._want_helper = False
        self._helper_fails = 0

    def config(self) -> Dict[str, bool]:
        try:
            with open(self.cfg_path, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        # 0.8.4: exibir por cima do jogo é o coração da estratégia e não é mais opcional.
        # Configuração antiga desligada (enabled/helper false) é migrada para ligada —
        # no teste da 0.8.3 ela estava desligada e nada aparecia sem o QAM.
        return {"enabled": True, "helper": True}

    def set_config(self, enabled: bool = True, helper: bool = True) -> Dict[str, bool]:
        """Compatibilidade com o front antigo: os argumentos são ignorados, a exibição
        fica sempre ligada (ver config())."""
        os.makedirs(os.path.dirname(self.cfg_path), exist_ok=True)
        tmp = self.cfg_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"enabled": True, "helper": True}, fh)
        os.replace(tmp, self.cfg_path)
        if self.auto and self.phase == "off":
            self._start_display()
            self.push()
        return self.config()

    @property
    def configuring(self) -> bool:
        return self._configuring > 0

    @property
    def qam_open(self) -> bool:
        return self._qam > 0

    @property
    def hidden(self) -> bool:
        """Boxes ocultas: configurando áreas/guia ou com a UI do plugin aberta."""
        return self.configuring or self.qam_open

    def set_style(self, style: Dict[str, Any]) -> Dict[str, Any]:
        """Novo estilo das boxes (painel do QAM): redesenha já, sem retraduzir.

        O slider é mexido com o QAM aberto (boxes ocultas): mesmo assim empurra
        o estado — o front recebe o estilo novo e o helper é limpo já com ele —
        para ao fechar o QAM as boxes voltarem no estilo escolhido (0.8.7)."""
        self.style = clean_style(style)
        if self.auto:
            self.push()
        return self.style

    def set_qam(self, open_: bool) -> bool:
        """UI do plugin abriu/fechou (painel do QAM ou página do plugin).

        Contador, como o de configuração: navegar do painel para uma página não
        mostra as boxes no meio do caminho. Ao fechar de vez, push() redesenha as
        boxes guardadas; o main força uma leitura nova para o caso de a cena ter
        mudado com o QAM aberto."""
        before = self._qam
        if open_:
            self._qam += 1
            if before == 0 and self.phase == "B":
                self.helper.send([], self.style)  # limpa a janela do helper já
        else:
            self._qam = max(0, self._qam - 1)
        if (before == 0) != (self._qam == 0):
            self.push()
        return self.qam_open

    def set_configuring(self, active: bool) -> bool:
        """Pausa/limpa as boxes enquanto o usuário configura áreas/botões (editor/guia).

        Contador porque o guia navega para o editor: uma tela sai e a outra entra, e a
        exibição só retoma quando nenhuma tela de configuração estiver aberta. As boxes
        guardadas não são desenhadas durante a pausa; ao sair, push() retoma."""
        before = self._configuring
        if active:
            self._configuring += 1
            if before == 0 and self.phase == "B":
                self.helper.send([], self.style)  # limpa a janela do helper já
        else:
            self._configuring = max(0, self._configuring - 1)
        if (before == 0) != (self._configuring == 0):
            self.push()  # só nas transições entrar/sair da configuração
        return self.configuring

    def on_regions_saved(self, regions: List[Dict[str, Any]]) -> None:
        """Regiões mudaram no editor: boxes antigas não valem mais para a nova geometria."""
        self.state.set_regions(regions)
        self.state.clear()
        self.push()

    def _try_helper(self) -> bool:
        """Sobe o helper sem travar quem chamou (0.8.8).

        O start real espera o READY (segundos se o XWayland estiver ruim) e
        segurava o botão ligar/desligar. Agora roda em thread: espera só uma
        graça curta (helper rápido já entra na Fase B) e o resto conclui em
        segundo plano, empurrando as boxes quando ficar pronto."""
        if self.helper.running:
            self.phase = "B"  # já vivo: a fase acompanha (senão fica preso na A)
            self._want_helper = True
            return True
        if self._helper_starting:
            return False
        self._helper_starting = True
        self._want_helper = True
        done = threading.Event()

        def boot() -> None:
            try:
                ok = bool(self.helper.start())
            except Exception as e:  # noqa: BLE001
                ok = False
                self.helper.error = repr(e)[:120]
            self._helper_starting = False
            if ok and self._want_helper and self.auto:
                self._helper_fails = 0
                self.phase = "B"
                self._retry_wait = RETRY_MIN_S
                self.push()
            elif ok:
                try:
                    self.helper.stop()
                except Exception:  # noqa: BLE001
                    pass
            else:
                self._helper_fails += 1
                if self.auto and self.composition is False:
                    self.phase = "A"
                self._retry_at = self.now() + self._retry_wait
                self._retry_wait = min(RETRY_MAX_S, self._retry_wait * 2)
                self.push()
            done.set()

        threading.Thread(target=boot, daemon=True).start()
        done.wait(0.35)
        return self.phase == "B" and self.helper.running

    def _start_display(self) -> None:
        """Liga a exibição pelo melhor caminho disponível (ver docstring do módulo)."""
        if self.composition is False:
            if not self._try_helper():
                self.phase = "A"  # helper subindo/falhou: front cobre até a Fase B
        else:
            self._want_helper = False
            self._stop_helper_async()
            self.phase = "ui"

    def set_composition(self, available: bool) -> bool:
        """Front achou (ou não) o hook de composição do Steam.

        Sem hook, o front sozinho só aparece com o QAM aberto: tentamos o helper
        X11. Com hook, paramos o helper e o front assume — nada de boxes duplas."""
        self.composition = bool(available)
        # Vale mesmo com o QAM aberto (0.8.9): o front avisa ao montar, muitas
        # vezes com a UI na frente; ignorar aqui deixava a fase presa em "ui"
        # sem hook — boxes invisíveis ao fechar o QAM e sem retry (só a fase
        # A retentava o helper). push() já respeita o estado oculto.
        if self.auto:
            if self.composition and self.phase != "ui":
                self._want_helper = False
                self._stop_helper_async()
                self.phase = "ui"
                self.push()
            elif not self.composition and self.phase in ("ui", "off"):
                if not self._try_helper():
                    self.phase = "A"
                self.push()
        return self.composition

    def _maybe_retry_helper(self) -> None:
        # Auto-cura de fase (0.8.9): helper vivo manda na fase; "ui" sem hook
        # de composição nunca aparece sem QAM, então cai para o helper.
        if self.auto and self.composition is False and self.helper.running and self.phase != "B":
            self.phase = "B"
            return
        # Circuit-breaker: 6 falhas seguidas param o retry até religar o
        # tradutor — helper em loop de restart não pode saturar o aparelho.
        if self._helper_fails >= 6:
            return
        if self.auto and not self.hidden and self.now() >= self._retry_at:
            if self.phase == "A":
                self._try_helper()
            elif self.phase == "ui" and self.composition is False:
                if not self._try_helper():
                    self.phase = "A"

    def on_auto_start(self, regions: List[Dict[str, Any]]) -> None:
        self.auto = True
        self._helper_fails = 0
        self.state.set_regions(regions)
        self.state.clear()
        self._retry_wait = RETRY_MIN_S
        self._start_display()  # exibição sempre ligada; caminho principal é o front
        self.push()

    def _stop_helper_async(self) -> None:
        """helper.stop() pode esperar o lock de um start travado (0.8.8)."""
        def halt() -> None:
            try:
                self.helper.stop()
            except Exception:  # noqa: BLE001
                pass
        t = threading.Thread(target=halt, daemon=True)
        t.start()
        t.join(0.35)

    def on_auto_stop(self) -> None:
        self.auto = False
        self._want_helper = False
        self._stop_helper_async()
        self.state.clear()
        self.phase = "off"
        self.push()

    def on_event(self, name: str, payload: Dict[str, Any]) -> None:
        if not self.auto:
            return
        if self.phase == "off":
            # Tradutor ligado mas exibição desligada (falha antiga no ligar):
            # religa a exibição em vez de descartar as boxes para sempre.
            self._start_display()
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
        if self.hidden:
            return  # guarda o estado, mas nada é desenhado sobre a tela de configuração
        before = self.phase
        self._maybe_retry_helper()
        if changed or self.phase != before:
            self.push()

    def push(self) -> None:
        if self.hidden:
            if self.phase == "B" and not self._helper_starting:
                self.helper.send([], self.style)
            self.emit("overlay_state", self.view([]))
            return
        self._maybe_retry_helper()
        items = self.state.items()
        if self.phase == "B" and not self._helper_starting and not self.helper.send(items, self.style):
            # Helper caiu: tenta subir de novo já; se não der, Fase A temporária com retry.
            if not self._try_helper() or not self.helper.send(items, self.style):
                self.phase = "A"
                self._retry_at = self.now() + self._retry_wait
        self.emit("overlay_state", self.view(items))

    def view(self, items: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        items = self.state.items() if items is None else items
        shown = items if self.phase in ("ui", "A") and not self.hidden else []
        return {"phase": self.phase, "auto": self.auto, "items": shown,
                "boxes": len(self.state.items()),  # total guardado, mesmo na Fase B/oculto
                "visible_without_qam": self.phase in ("ui", "B") and not self.hidden,
                "composition": self.composition,
                "configuring": self.configuring, "qam_open": self.qam_open, "style": dict(self.style),
                "helper_error": self.helper.error,
                "helper_stage": getattr(self.helper, "stage", ""), **self.config()}

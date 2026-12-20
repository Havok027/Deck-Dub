"""Atalho de botão pelo /dev/input/event* (só stdlib). Plano B quando o Steam não entrega os botões ao plugin.

Lê só eventos de tecla/botão (EV_KEY), em modo somente leitura e sem bloquear. Só roda quando há atalho
gravado ou uma gravação em andamento; sem isso não abre nenhum dispositivo (zero consumo)."""
import glob
import os
import select
import struct
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

EV_KEY = 1
FMT = "llHHi"
SIZE = struct.calcsize(FMT)
MAX_CODES = 4
DEBOUNCE_S = 3.0
RESCAN_S = 10.0


def parse_events(buf: bytes) -> List[Tuple[int, int]]:
    """Devolve [(código, valor)] dos eventos de tecla: 1 = apertou, 0 = soltou (repetição ignorada)."""
    out: List[Tuple[int, int]] = []
    for off in range(0, len(buf) - SIZE + 1, SIZE):
        _s, _u, typ, code, val = struct.unpack_from(FMT, buf, off)
        if typ == EV_KEY and val in (0, 1):
            out.append((code, val))
    return out


def pack_event(code: int, val: int) -> bytes:
    return struct.pack(FMT, 0, 0, EV_KEY, code, val)


def clean_codes(raw: Any) -> List[int]:
    if not isinstance(raw, (list, tuple)):
        return []
    out = sorted({int(c) for c in raw if isinstance(c, (int, float)) and 0 < int(c) < 0x300})
    return out[:MAX_CODES]


class ComboTracker:
    """Acompanha os botões segurados; dispara uma vez quando toda a combinação está apertada."""

    def __init__(self, combo: List[int] = (), debounce: float = DEBOUNCE_S, now: Callable[[], float] = time.monotonic) -> None:  # type: ignore[assignment]
        self.combo: Set[int] = set(combo)
        self.debounce, self.now = debounce, now
        self.held: Set[int] = set()
        self.matched = False
        self.last = -1e9
        self.rec: Optional[Dict[str, Any]] = None

    def set_combo(self, combo: List[int]) -> None:
        self.combo, self.matched = set(combo), False

    def feed(self, code: int, val: int) -> bool:
        if val:
            self.held.add(code)
        else:
            self.held.discard(code)
        r = self.rec
        if r is not None:
            if val:
                r["union"].add(code)
            elif r["union"] and not self.held:
                r["done"].set()
            return False
        match = bool(self.combo) and self.combo <= self.held
        fired = False
        if match and not self.matched:
            t = self.now()
            if t - self.last >= self.debounce:
                self.last, fired = t, True
        self.matched = match
        return fired


class InputWatcher:
    def __init__(self, on_fire: Callable[[], None], lister: Optional[Callable[[], List[str]]] = None,
                 opener: Optional[Callable[[str], int]] = None) -> None:
        self.on_fire = on_fire
        self.lister = lister or (lambda: sorted(glob.glob("/dev/input/event*")))
        self.opener = opener or (lambda p: os.open(p, os.O_RDONLY | os.O_NONBLOCK))
        self.tracker = ComboTracker()
        self._fds: Dict[int, str] = {}
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.error = ""

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def set_combo(self, codes: List[int]) -> None:
        self.tracker.set_combo(codes)
        if codes:
            self.ensure()
        elif self.tracker.rec is None:
            self.stop()

    def ensure(self) -> None:
        with self._lock:
            if self.running:
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        t = self._thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(3)
        self._close_all()

    def record(self, timeout: float = 10.0) -> List[int]:
        """Espera o usuário apertar e soltar uma combinação; devolve os códigos (vazio se não houve)."""
        done = threading.Event()
        self.tracker.held.clear()
        self.tracker.rec = {"union": set(), "done": done}
        self.ensure()
        try:
            done.wait(timeout)
            return clean_codes(list(self.tracker.rec["union"]))
        finally:
            self.tracker.rec = None
            if not self.tracker.combo:
                self.stop()

    def _scan(self) -> None:
        paths = set(self.lister())
        for fd, p in list(self._fds.items()):
            if p not in paths:
                self._drop(fd)
        known = set(self._fds.values())
        for p in paths - known:
            try:
                self._fds[self.opener(p)] = p
            except OSError as e:
                self.error = f"{os.path.basename(p)}: {e.strerror or e}"

    def _drop(self, fd: int) -> None:
        self._fds.pop(fd, None)
        try:
            os.close(fd)
        except OSError:
            pass

    def _close_all(self) -> None:
        for fd in list(self._fds):
            self._drop(fd)

    def _loop(self) -> None:
        last_scan = -1e9
        while not self._stop.is_set():
            if time.monotonic() - last_scan >= RESCAN_S:
                self._scan()
                last_scan = time.monotonic()
            if not self._fds:
                self._stop.wait(1.0)
                continue
            try:
                ready, _, _ = select.select(list(self._fds), [], [], 1.0)
            except (OSError, ValueError):
                self._close_all()
                continue
            for fd in ready:
                try:
                    buf = os.read(fd, SIZE * 64)
                except BlockingIOError:
                    continue
                except OSError:
                    self._drop(fd)
                    continue
                if not buf:  # um dispositivo de entrada nunca devolve fim de arquivo
                    self._drop(fd)
                    continue
                for code, val in parse_events(buf):
                    if self.tracker.feed(code, val):
                        try:
                            self.on_fire()
                        except Exception:  # noqa: BLE001
                            pass

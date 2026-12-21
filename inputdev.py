"""Monitor do atalho de botões em jogo (evdev + hidraw Valve).

A combinação é gravada pela interface como IDs de botão do Steam. Em jogo,
este monitor lê os controles direto do sistema e traduz os eventos para os
mesmos IDs. As tabelas de botões e os formatos de relatório dos controles
Valve seguem o modelo validado no Steamcord (Necrosiak, BSD-3-Clause,
https://github.com/Necrosiak/Steamcord), também usado pela referência
Crosshair enviada para esta release.

Tudo é isolado e somente leitura: se algo falhar, só o atalho para; o plugin
segue normal. A thread só existe com uma combinação válida, ativada e com
cobertura conhecida no backend.
"""
import ctypes
import fcntl
import glob
import os
import re
import select
import struct
import threading
import time
from typing import Any, Callable, Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

EV_KEY = 0x01
EV_ABS = 0x03
EV_MAX = 0x1F
KEY_MAX = 0x2FF
BTN_SOUTH = 0x130
ABS_HAT0X, ABS_HAT0Y = 0x10, 0x11
VENDOR_VALVE = 0x28DE
STEAM_VIRTUAL_GAMEPAD = 0x11FF
_EVENT = struct.Struct("llHHi")
FMT = _EVENT.format
SIZE = _EVENT.size
MAX_CODES = 4  # compatibilidade com o formato antigo de códigos evdev
RESCAN_S = 3.0

# evdev -> IDs do Steam. Um botão físico pode corresponder a dois IDs porque
# o Steam numera Menu/View de forma diferente entre builds.
EVDEV_TO_STEAM = {
    0x130: (0,),    # A
    0x131: (1,),    # B
    0x134: (2,),    # X
    0x133: (3,),    # Y
    0x220: (20,),   # D-Cima
    0x221: (21,),   # D-Baixo
    0x222: (22,),   # D-Esquerda
    0x223: (23,),   # D-Direita
    0x136: (30,),   # LB
    0x137: (31,),   # RB
    0x13A: (9, 35),   # View / Select
    0x13B: (8, 36),   # Menu / Start
    0x13C: (34,),   # Guia
}
EVDEV_TRIGGERS = {0x02: 28, 0x05: 29}  # ABS_Z -> LT, ABS_RZ -> RT
TRIGGER_THRESHOLD = 100
XBOX_VENDORS = {0x045E}
EVDEV_IDS = frozenset(i for ids in EVDEV_TO_STEAM.values() for i in ids)
EVDEV_TRIGGER_IDS = frozenset(EVDEV_TRIGGERS.values())

# Controles Valve lidos por hidraw: Steam Controller e Steam Deck.
HID_TRITON_PRODUCTS = {0x1302, 0x1303, 0x1304, 0x1305}
HID_TRITON_STATE_REPORTS = {0x42, 0x45, 0x47}
HID_TRITON_WIRELESS = 0x79
HID_TRITON_DISCONNECT = 1
HID_TRITON_TO_STEAM = {
    0x00000001: 0, 0x00000002: 1, 0x00000004: 2, 0x00000008: 3,
    0x00002000: 20, 0x00000400: 21, 0x00001000: 22, 0x00000800: 23,
    0x00040000: 32, 0x00000100: 33, 0x00020000: 44, 0x00000080: 45,
}
HID_DECK_PRODUCTS = {0x1205}
HID_DECK_STATE = 0x09
HID_DECK_TO_STEAM = {
    0x00000080: 0, 0x00000020: 1, 0x00000040: 2, 0x00000010: 3,
    0x00000100: 20, 0x00000800: 21, 0x00000400: 22, 0x00000200: 23,
    0x00008000: 32, 0x00010000: 33, 1 << 41: 44, 1 << 42: 45,
}
HID_IDS = frozenset(HID_TRITON_TO_STEAM.values()) | frozenset(HID_DECK_TO_STEAM.values())

# IDs que o backend sabe ler durante o jogo. L3/R3 e outros botões fora desta
# lista podem ser gravados pela interface, mas não têm cobertura garantida
# em jogo; a interface avisa em vez de prometer o que não foi validado.
SUPPORTED_BUTTONS = HID_IDS | EVDEV_IDS | EVDEV_TRIGGER_IDS


def clean_buttons(raw: Any) -> List[int]:
    """Valida exatamente dois IDs distintos do Steam; qualquer outro formato vira []."""
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        return []
    out: List[int] = []
    for value in raw:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 255:
            return []
        out.append(value)
    return sorted(out) if out[0] != out[1] else []


def sanitize_shortcut(raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        raw = {}
    buttons = clean_buttons(raw.get("buttons"))
    return {
        "v": 2,
        "enabled": bool(raw.get("enabled", False)) and len(buttons) == 2,
        "buttons": buttons,
    }


def shortcut_supported(buttons: Sequence[int]) -> bool:
    clean = clean_buttons(list(buttons))
    return len(clean) == 2 and set(clean) <= SUPPORTED_BUTTONS


def buttons_from_mask(lo: Any, hi: Any) -> List[int]:
    """Migra a máscara antiga (bits = IDs do Steam) se ela tiver 2 botões."""
    try:
        lo_i, hi_i = int(str(lo), 10), int(str(hi), 10)
    except (TypeError, ValueError):
        return []
    if lo_i < 0 or hi_i < 0:
        return []
    buttons = [bit for bit in range(32) if lo_i & (1 << bit)]
    buttons += [bit + 32 for bit in range(32) if hi_i & (1 << bit)]
    return clean_buttons(buttons)


def buttons_from_evdev_codes(raw: Any) -> List[int]:
    """Migra códigos evdev antigos quando eles mapeiam sem ambiguidade p/ 2 IDs."""
    if not isinstance(raw, (list, tuple)):
        return []
    mapped: Set[int] = set()
    for code in raw:
        if isinstance(code, bool) or not isinstance(code, int):
            return []
        ids = EVDEV_TO_STEAM.get(code)
        if not ids:
            return []
        # Menu/View têm dois IDs possíveis; usa o primeiro, que é o nome
        # atual da interface (Menu/View), sem inventar uma segunda combinação.
        mapped.add(ids[0])
    return clean_buttons(sorted(mapped))


def clean_codes(raw: Any) -> List[int]:
    """Compatibilidade: limpa a lista antiga de códigos evdev."""
    if not isinstance(raw, (list, tuple)):
        return []
    out = sorted({
        int(c) for c in raw
        if isinstance(c, (int, float)) and not isinstance(c, bool) and 0 < int(c) < 0x300
    })
    return out[:MAX_CODES]


def parse_events(buf: bytes) -> List[Tuple[int, int]]:
    """Eventos EV_KEY crus (compatibilidade/testes): 1 apertou, 0 soltou."""
    out: List[Tuple[int, int]] = []
    for off in range(0, len(buf) - SIZE + 1, SIZE):
        _s, _us, typ, code, val = _EVENT.unpack_from(buf, off)
        if typ == EV_KEY and val in (0, 1):
            out.append((code, val))
    return out


def pack_event(code: int, val: int, typ: int = EV_KEY) -> bytes:
    return _EVENT.pack(0, 0, typ, code, val)


def steam_buttons(table: Dict[int, int], raw: int) -> FrozenSet[int]:
    return frozenset(steam for bit, steam in table.items() if raw & bit)


def parse_hid_report(data: bytes) -> Optional[FrozenSet[int]]:
    """IDs do Steam segurados num relatório hidraw, ou None se não for estado."""
    if len(data) >= 16 and data[0] == 0x01 and data[2] == HID_DECK_STATE:
        return steam_buttons(HID_DECK_TO_STEAM, int.from_bytes(data[8:16], "little"))
    if data and data[0] in HID_TRITON_STATE_REPORTS and len(data) >= 6:
        return steam_buttons(HID_TRITON_TO_STEAM, int.from_bytes(data[2:6], "little"))
    if len(data) >= 2 and data[0] == HID_TRITON_WIRELESS and data[1] == HID_TRITON_DISCONNECT:
        return frozenset()
    return None


def apply_evdev_events(held: Iterable[int], data: bytes, xinput: bool = False) -> FrozenSet[int]:
    """Atualiza IDs do Steam segurados com uma leva de eventos evdev."""
    out = set(held)
    for offset in range(0, len(data) - SIZE + 1, SIZE):
        _s, _us, etype, code, value = _EVENT.unpack_from(data, offset)
        if etype == EV_KEY and code in EVDEV_TO_STEAM:
            if value == 2:  # auto-repetição
                continue
            for steam_id in EVDEV_TO_STEAM[code]:
                (out.add if value else out.discard)(steam_id)
        elif etype == EV_ABS and code in (ABS_HAT0X, ABS_HAT0Y):
            negative, positive = (22, 23) if code == ABS_HAT0X else (20, 21)
            out.discard(negative)
            out.discard(positive)
            if value < 0:
                out.add(negative)
            elif value > 0:
                out.add(positive)
        elif etype == EV_ABS and xinput and code in EVDEV_TRIGGERS:
            (out.add if value > TRIGGER_THRESHOLD else out.discard)(EVDEV_TRIGGERS[code])
    return frozenset(out)


class _InputId(ctypes.Structure):
    _fields_ = [
        ("bustype", ctypes.c_ushort),
        ("vendor", ctypes.c_ushort),
        ("product", ctypes.c_ushort),
        ("version", ctypes.c_ushort),
    ]


def _ioc(direction: int, typ: int, nr: int, size: int) -> int:
    return (direction << 30) | (size << 16) | (typ << 8) | nr


def _eviocgid() -> int:
    return _ioc(2, ord("E"), 0x02, ctypes.sizeof(_InputId))


def _eviocgbit(ev: int, size: int) -> int:
    return _ioc(2, ord("E"), 0x20 + ev, size)


def _test_bit(buf: bytes, bit: int) -> bool:
    idx = bit // 8
    return idx < len(buf) and bool(buf[idx] & (1 << (bit % 8)))


def _bits(fd: int, ev_type: int, max_code: int) -> bytes:
    size = (max_code + 8) // 8
    buf = bytearray(size)
    try:
        fcntl.ioctl(fd, _eviocgbit(ev_type, size), buf, True)
    except OSError:
        return bytes()
    return bytes(buf)


def _ident(fd: int) -> Tuple[int, int, int]:
    ident = _InputId()
    try:
        fcntl.ioctl(fd, _eviocgid(), ident, True)
    except OSError:
        return (0, 0, 0)
    return (ident.bustype, ident.vendor, ident.product)


def _node_num(path: str) -> int:
    digits = re.sub(r"\D", "", os.path.basename(path))
    return int(digits) if digits else 0


def _open_device(path: str) -> int:
    return os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0))


def list_evdev_gamepads() -> List[str]:
    """Controles clássicos e o virtual do Steam que dá para abrir de verdade."""
    found: List[str] = []
    for path in sorted(glob.glob("/dev/input/event*"), key=_node_num):
        try:
            fd = _open_device(path)
        except OSError:
            continue
        try:
            if not _test_bit(_bits(fd, 0, EV_MAX), EV_KEY):
                continue
            if not _test_bit(_bits(fd, EV_KEY, KEY_MAX), BTN_SOUTH):
                continue
            _bus, vendor, product = _ident(fd)
            if vendor == VENDOR_VALVE and product != STEAM_VIRTUAL_GAMEPAD:
                continue  # controles Valve físicos são lidos em hidraw
            found.append(path)
        except OSError:
            continue
        finally:
            os.close(fd)
    return found


def list_hid_controllers() -> List[str]:
    """Controles Valve (hidraw) que dá para abrir de verdade."""
    found: List[str] = []
    for dev in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            with open(os.path.join(dev, "device", "uevent"), encoding="utf-8") as fh:
                uevent = fh.read()
        except OSError:
            continue
        match = re.search(r"^HID_ID=[0-9A-Fa-f]+:([0-9A-Fa-f]+):([0-9A-Fa-f]+)$", uevent, re.M)
        if not match or int(match.group(1), 16) != VENDOR_VALVE:
            continue
        product = int(match.group(2), 16)
        if product not in HID_TRITON_PRODUCTS and product not in HID_DECK_PRODUCTS:
            continue
        path = "/dev/" + os.path.basename(dev)
        try:
            os.close(_open_device(path))
        except OSError:
            continue
        found.append(path)
    return found


def discover_controllers() -> List[Tuple[str, str]]:
    return [(p, "evdev") for p in list_evdev_gamepads()] + [(p, "hid") for p in list_hid_controllers()]


class HotkeyMonitor:
    """Lê controles numa thread própria e dispara uma vez por apertada."""

    def __init__(
        self,
        on_fire: Callable[[], None],
        discover: Optional[Callable[[], List[Tuple[str, str]]]] = None,
        opener: Optional[Callable[[str], int]] = None,
        ident: Optional[Callable[[int], Tuple[int, int, int]]] = None,
        log: Any = None,
    ) -> None:
        self.on_fire = on_fire
        self.discover = discover or discover_controllers
        self.opener = opener or _open_device
        self.ident = ident or _ident
        self.log = log
        self.lock = threading.RLock()
        self.thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.combo: List[int] = []
        self.active = False
        self.devices: Dict[str, Dict[str, Any]] = {}
        self.denied = 0
        self.fired = False
        self.last_seen: List[int] = []
        self.last_seen_at: Optional[float] = None
        self.error = ""

    @property
    def running(self) -> bool:
        return bool(self.thread and self.thread.is_alive())

    def configure(self, combo: Sequence[int], active: bool) -> None:
        clean = clean_buttons(list(combo))
        with self.lock:
            self.combo = clean
            self.active = bool(active) and shortcut_supported(clean)
            self.fired = False

    def ensure_running(self) -> None:
        with self.lock:
            if not self.active or self.running:
                return
            self.stop_event = threading.Event()
            self.thread = threading.Thread(
                target=self._run, args=(self.stop_event,), name="deck-dub-hotkey", daemon=True
            )
            self.thread.start()

    def stop(self) -> None:
        with self.lock:
            thread = self.thread
            self.active = False
            self.stop_event.set()
            self.thread = None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)
        self._close_all()

    def status(self) -> Dict[str, Any]:
        with self.lock:
            return {
                "running": self.running,
                "devices": len(self.devices),
                "denied": self.denied,
                "covered": self._covered(),
                "last_seen": list(self.last_seen),
                "last_seen_age": None if self.last_seen_at is None
                else int(time.monotonic() - self.last_seen_at),
                "error": self.error,
            }

    def _covered(self) -> bool:
        if not self.active or not self.devices:
            return False
        provided: Set[int] = set()
        for device in self.devices.values():
            provided |= set(device["provides"])
        return set(self.combo) <= provided

    def _log_error(self, message: str) -> None:
        self.error = message
        try:
            if self.log is not None:
                self.log.error(message)
        except Exception:
            pass

    def _run(self, stop_event: threading.Event) -> None:
        last_scan = 0.0
        try:
            while not stop_event.is_set():
                with self.lock:
                    if not self.active:
                        if self.thread is threading.current_thread():
                            self.thread = None
                        return
                try:
                    now = time.monotonic()
                    if now - last_scan >= RESCAN_S:
                        self._rescan()
                        last_scan = now
                    by_fd = {d["fd"]: d for d in list(self.devices.values())}
                    if by_fd:
                        try:
                            ready, _, _ = select.select(list(by_fd), [], [], 0.05)
                        except (OSError, ValueError):
                            self._close_all()
                            last_scan = 0.0
                            ready = []
                        for fd in ready:
                            self._read(by_fd[fd])
                    else:
                        stop_event.wait(0.1)
                    self._tick(time.monotonic())
                except Exception as exc:  # nunca derruba a thread por erro isolado
                    self._log_error(f"Erro no monitor de atalho: {exc}")
                    stop_event.wait(0.5)
        finally:
            self._close_all()
            with self.lock:
                if self.thread is threading.current_thread():
                    self.thread = None
                self.fired = False

    def _rescan(self) -> None:
        try:
            found = self.discover()
        except Exception as exc:
            self._log_error(f"Erro ao procurar controles: {exc}")
            return
        wanted = {path: kind for path, kind in found}
        with self.lock:
            for path in list(self.devices):
                if path not in wanted:
                    self._drop(path)
            denied = 0
            for path, kind in wanted.items():
                if path in self.devices:
                    continue
                try:
                    fd = self.opener(path)
                except PermissionError:
                    denied += 1
                    continue
                except OSError:
                    continue
                xinput = False
                if kind == "evdev":
                    _bus, vendor, product = self.ident(fd)
                    xinput = vendor in XBOX_VENDORS or (
                        vendor, product
                    ) == (VENDOR_VALVE, STEAM_VIRTUAL_GAMEPAD)
                    provides = EVDEV_IDS | (EVDEV_TRIGGER_IDS if xinput else frozenset())
                else:
                    provides = HID_IDS
                self.devices[path] = {
                    "path": path,
                    "kind": kind,
                    "fd": fd,
                    "held": frozenset(),
                    "xinput": xinput,
                    "provides": provides,
                }
            self.denied = denied

    def _drop(self, path: str) -> None:
        with self.lock:
            device = self.devices.pop(path, None)
        if device is not None:
            try:
                os.close(device["fd"])
            except OSError:
                pass

    def _close_all(self) -> None:
        for path in list(self.devices):
            self._drop(path)

    def _read(self, device: Dict[str, Any]) -> None:
        size = SIZE * 64 if device["kind"] == "evdev" else 64
        held = device["held"]
        for _ in range(200):
            try:
                data = os.read(device["fd"], size)
            except BlockingIOError:
                break
            except OSError:
                self._drop(device["path"])  # desconectou ou acordou da suspensão
                return
            if not data:
                break
            if device["kind"] == "evdev":
                # Avalia cada borda: apertar e soltar podem vir na mesma leitura.
                for offset in range(0, len(data) - SIZE + 1, SIZE):
                    held = apply_evdev_events(
                        held, data[offset:offset + SIZE], device.get("xinput", False)
                    )
                    with self.lock:
                        device["held"] = held
                    self._tick(time.monotonic())
            else:
                parsed = parse_hid_report(data)
                if parsed is not None:
                    held = parsed
                    with self.lock:
                        device["held"] = held
                    self._tick(time.monotonic())
        with self.lock:
            device["held"] = held

    def _held(self) -> Set[int]:
        held: Set[int] = set()
        for device in self.devices.values():
            held |= set(device["held"])
        return held

    def _tick(self, now: float) -> None:
        fire = False
        with self.lock:
            held = self._held()
            if held:
                if (
                    self.last_seen_at is None
                    or now - self.last_seen_at > 1.0
                    or len(held) >= len(self.last_seen)
                ):
                    self.last_seen = sorted(held)
                self.last_seen_at = now
            if self.active and set(self.combo) <= held:
                if not self.fired:
                    self.fired = True
                    fire = True
            else:
                self.fired = False
        if fire:
            try:
                self.on_fire()
            except Exception as exc:
                self._log_error(f"Erro no atalho: {exc}")

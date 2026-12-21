"""Helper do overlay Fase B: janela X11 transparente, sem entrada (click-through), marcada com
GAMESCOPE_EXTERNAL_OVERLAY = 1 para o Gamescope desenhar por cima do jogo. Só stdlib (ctypes + libX11/libXfixes).

Entrada (stdin): uma linha JSON por atualização: {"items":[{"rect":[x,y,w,h],"text":"..."}]} (frações da tela).
Saída (stdout): linhas "STAGE <etapa>" durante a subida, depois READY ou ERR <motivo>. Sai quando o stdin fecha.

0.8.4 — o teste da 0.8.3 no Legion Go S deu só "(timeout)": o helper não respondia em 3 s e
ninguém sabia em que etapa ele estava. Agora:
- cada etapa emite STAGE (libs/display/visual/font/window), então um timeout diz onde travou;
- a sondagem de DISPLAY é rápida e determinística: só displays com socket existente em
  /tmp/.X11-unix, com o :0 (display do Steam, onde o Gamescope procura o external overlay)
  primeiro, e cada tentativa roda num processo filho sondador com timeout — um XOpenDisplay
  que bloqueia não trava mais a subida inteira;
- GAMESCOPE_NO_FOCUS=1 junto do GAMESCOPE_EXTERNAL_OVERLAY=1 (como o mangoapp), flags
  gravadas antes do map, e _NET_WM_WINDOW_OPACITY no máximo para a janela ser a escolhida
  entre os external overlays.

0.8.5 — no teste da 0.8.4 o helper morreu com exit -11 (SIGSEGV) no Legion Go S.
Auditoria ctypes: faltavam argtypes na maioria das funções — sem eles, XID
(Window/Atom/Colormap/Font/região, unsigned long) e ponteiros passados como int
do Python são convertidos para C int de 32 bits e truncados. Agora todas as
assinaturas são declaradas, retornos são validados, cada sub-etapa da janela emite
STAGE e o faulthandler registra a linha de um eventual novo crash no stderr.
Este helper virou reserva: o caminho principal é a composição do Steam no front
(ver overlay.py), como fazem Decky Translator e Gamu Translator."""
import ctypes
import faulthandler
import ctypes.util
import glob
import json
import os
import select
import subprocess
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

CardOk = 0
PROBE_TIMEOUT_S = 0.7
DISPLAY_DEADLINE_S = 5.0
MAX_DISPLAYS = 3


def stage(name: str) -> None:
    print(f"STAGE {name}", flush=True)


# 0.8.9.2 — limitador de largura das boxes: a quebra já existia, mas o limite
# era a largura do texto inteiro numa linha, então o parágrafo atravessava a
# tela. Agora o limite é a largura da escrita original com uma folga calibrada.
PARA_WIDTH_FACTOR = 1.15   # parágrafo/texto longo: quebra perto da largura original
LABEL_WIDTH_FACTOR = 1.45  # rótulo curto: tradução costuma ser mais longa
MAX_BOX_SCREEN = 0.92      # teto: nenhuma box passa de 92% da largura da tela
LONG_TEXT_CHARS = 64


def wrap(text: str, max_w: int, width_of) -> List[str]:  # type: ignore[no-untyped-def]
    """Quebra o texto em linhas que cabem em max_w (width_of mede uma string em pixels).

    Palavra sozinha mais larga que o limite é partida por caracteres, senão ela
    furaria o limitador e voltaria a atravessar a tela."""
    lines: List[str] = []
    cur = ""
    for word in text.split():
        while word and width_of(word) > max_w:
            room = max_w - (width_of(cur) + width_of(" ") if cur else 0)
            take = 1
            while take < len(word) and width_of(word[:take + 1]) <= room:
                take += 1
            head, word = word[:take], word[take:]
            lines.append(f"{cur} {head}".strip())
            cur = ""
        if not word:
            continue
        trial = f"{cur} {word}".strip()
        if cur and width_of(trial) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def is_long_text(rect: List[float], text: str, sh: int, line_h: int,
                 layout: Optional[Dict[str, Any]] = None) -> bool:
    """Parágrafo (rect de várias linhas) ou tradução longa: folga menor."""
    if isinstance(layout, dict):
        try:
            if int(layout.get("lines", 0)) > 1:
                return True
        except (TypeError, ValueError):
            pass
    _x, _y, _w, h = to_px(rect, 1000, sh) if sh else (0, 0, 0, 0)
    return len(str(text)) > LONG_TEXT_CHARS or (line_h > 0 and h >= 1.8 * line_h)


def max_text_width(rect: List[float], sw: int, margin: int, text: str,
                   sh: int = 0, line_h: int = 0,
                   layout: Optional[Dict[str, Any]] = None) -> int:
    """Largura máxima do texto traduzido: folga sobre a escrita original,
    nunca a largura do texto inteiro, com teto de 92% da tela."""
    _x, _y, w, _h = to_px(rect, sw, sh or sw)
    factor = PARA_WIDTH_FACTOR if is_long_text(rect, text, sh, line_h, layout) else LABEL_WIDTH_FACTOR
    cap = int(sw * MAX_BOX_SCREEN) - 2 * margin
    return max(24, min(cap, int(round(w * factor))))


# 0.8.10 — calibração pela escrita original (mesma regra da camada React):
# o tamanho do painel é teto, não tamanho fixo de todas as boxes. Letra
# original pequena reduz a fonte da tradução; título grande não passa do
# teto. Se a tradução quebraria em mais altura que o bloco original, a fonte
# diminui antes de a box crescer sobre o bloco vizinho.
MIN_FONT_LOGICAL = 10
GLYPH_TO_FONT = 1.32  # altura do glifo -> tamanho nominal aproximado da fonte


def _layout_num(layout: Optional[Dict[str, Any]], key: str) -> float:
    if not isinstance(layout, dict):
        return 0.0
    try:
        return float(layout.get(key, 0) or 0)
    except (TypeError, ValueError):
        return 0.0


def calibrated_font_px(panel_px: int, layout: Optional[Dict[str, Any]], sh: int,
                       min_px: int) -> int:
    panel_px = max(1, int(panel_px))
    min_px = max(1, min(panel_px, int(min_px)))
    glyph_h = _layout_num(layout, "glyph_h")
    if glyph_h <= 0 or sh <= 0:
        return panel_px
    original = int(round(glyph_h * sh * GLYPH_TO_FONT))
    return max(min_px, min(panel_px, original))


def line_pitch(font_px: int, layout: Optional[Dict[str, Any]], sh: int) -> int:
    font_px = max(1, int(font_px))
    original = 0.0
    try:
        lines = int((layout or {}).get("lines", 0))
    except (TypeError, ValueError):
        lines = 0
    if lines > 1 and sh > 0:
        original = (_layout_num(layout, "line_h") + _layout_num(layout, "line_gap")) * sh
    pitch = original if original > 0 else font_px * 1.25
    return max(1, int(round(max(font_px * 1.12, min(font_px * 1.40, pitch)))))


def choose_font_px(panel_px: int, min_px: int, layout: Optional[Dict[str, Any]],
                   sh: int, rect_h_px: int, margin: int, measure) -> int:  # type: ignore[no-untyped-def]
    """Menor redução necessária para caber na altura original, até o mínimo.

    `measure(px)` devolve (nº de linhas quebradas, altura por linha).
    """
    px = calibrated_font_px(panel_px, layout, sh, min_px)
    floor = max(1, min(px, int(min_px)))
    target_h = max(1, int(rect_h_px) + int(margin))
    for _ in range(10):
        lines, pitch = measure(px)
        if px <= floor or int(lines) * int(pitch) + int(margin) <= target_h:
            return px
        next_px = max(floor, int(px * 0.92))
        if next_px >= px:
            next_px = px - 1
        px = next_px
    return px


def to_px(rect: List[float], sw: int, sh: int) -> Tuple[int, int, int, int]:
    x, y, w, h = rect
    return int(x * sw), int(y * sh), max(1, int(w * sw)), max(1, int(h * sh))


# 0.8.6 — estilo das boxes vindo do painel do QAM (mesmos padrões do overlay.py).
# O tamanho/margem são px na escala lógica de 1280 de largura (UI do Steam); aqui
# são escalados para a resolução real, senão a letra fica minúscula no Legion Go S
# (foi o que se viu no teste da 0.8.5: fonte fixa de 16/20 px em 1920x1200).
DEFAULT_STYLE: Dict[str, Any] = {"opacity": 85, "text_size": 16, "text_color": "yellow", "margin": 12}
TEXT_RGB = {"white": 0xFFFFFF, "yellow": 0xFFD94D}


def clean_style(raw: Any) -> Dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}

    def num(key: str, lo: float, hi: float) -> int:
        try:
            return int(round(max(lo, min(hi, float(raw.get(key, DEFAULT_STYLE[key]))))))
        except (TypeError, ValueError):
            return int(DEFAULT_STYLE[key])

    return {"opacity": num("opacity", 0, 100), "text_size": num("text_size", 12, 28),
            "text_color": raw.get("text_color") if raw.get("text_color") in TEXT_RGB else "yellow",
            "margin": num("margin", 0, 24)}


def scale_px(px: float, sw: int) -> int:
    """px lógicos (1280 de largura) -> px reais da tela."""
    return max(1, int(round(px * sw / 1280.0)))


def xft_font_name(px: int) -> bytes:
    """Fonte escalável (Xft/fontconfig) no tamanho exato pedido.

    0.8.7 — causa do "tamanho do texto não funcionou" no teste da 0.8.6: a fonte
    core do X11 ("-*-fixed-medium-r-*-*-{px}-...") só existe em poucos tamanhos
    bitmap no XWayland do SteamOS; para quase todo px do slider o XLoadQueryFont
    falhava e caíamos sempre na mesma "fixed" de reserva (20/16), então mudar o
    tamanho não mudava nada na tela — opacidade/cor/margem, desenhados à mão,
    funcionavam. Com Xft o tamanho é contínuo e o texto sai em UTF-8."""
    return f"sans-serif:bold:pixelsize={max(8, int(px))}".encode()


class XRenderColor(ctypes.Structure):
    _fields_ = [("red", ctypes.c_ushort), ("green", ctypes.c_ushort),
                ("blue", ctypes.c_ushort), ("alpha", ctypes.c_ushort)]


class XftColor(ctypes.Structure):
    _fields_ = [("pixel", ctypes.c_ulong), ("color", XRenderColor)]


class XGlyphInfo(ctypes.Structure):
    _fields_ = [("width", ctypes.c_ushort), ("height", ctypes.c_ushort),
                ("x", ctypes.c_short), ("y", ctypes.c_short),
                ("xOff", ctypes.c_short), ("yOff", ctypes.c_short)]


class XftFont(ctypes.Structure):
    _fields_ = [("ascent", ctypes.c_int), ("descent", ctypes.c_int),
                ("height", ctypes.c_int), ("max_advance_width", ctypes.c_int),
                ("charset", ctypes.c_void_p), ("pattern", ctypes.c_void_p)]


def load_xft():  # type: ignore[no-untyped-def]
    """libXft (fonte escalável) se existir; None = desenha com a fonte core.

    Assinaturas completas, como nas demais libs (XID/ponteiro nunca truncado)."""
    for name in ("libXft.so.2", "libXft.so"):
        try:
            lib = ctypes.CDLL(name)
            break
        except OSError:
            lib = None
    if lib is None:
        return None
    vp, ul, i = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int
    sig = {
        "XftFontOpenName": (vp, [vp, i, ctypes.c_char_p]),
        "XftFontClose": (None, [vp, vp]),
        "XftDrawCreate": (vp, [vp, ul, vp, ul]),
        "XftDrawDestroy": (None, [vp]),
        "XftDrawStringUtf8": (None, [vp, ctypes.POINTER(XftColor), vp, i, i, ctypes.c_char_p, i]),
        "XftTextExtentsUtf8": (None, [vp, vp, ctypes.c_char_p, i, ctypes.POINTER(XGlyphInfo)]),
        "XftColorAllocValue": (i, [vp, vp, ul, ctypes.POINTER(XRenderColor), ctypes.POINTER(XftColor)]),
        "XftColorFree": (None, [vp, vp, ul, ctypes.POINTER(XftColor)]),
    }
    try:
        for fname, (restype, argtypes) in sig.items():
            fn = getattr(lib, fname)
            fn.restype, fn.argtypes = restype, argtypes
    except AttributeError:
        return None
    return lib


def premult_argb(rgb: int, opacity_pct: int) -> int:
    """ARGB pré-multiplicado (visual de 32 bits): alfa da opacidade, cor escalada."""
    a = max(0, min(255, int(round(255 * opacity_pct / 100.0))))
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return (a << 24) | ((r * a // 255) << 16) | ((g * a // 255) << 8) | (b * a // 255)


def box_rect(rect: List[float], sw: int, sh: int, margin: int,
             text_w: int, text_h: int, multiline: bool = False,
             max_bw: int = 0) -> Tuple[int, int, int, int]:
    """Caixa desenhada: cobre o rect do texto original, cresce para caber a
    tradução com a margem configurada e nunca sai da tela (clamp nas bordas).

    0.8.9.2: max_bw é o limitador (largura original + folga); box de várias
    linhas ancora no canto superior esquerdo do rect e cresce para baixo, em
    vez de centrada invadindo a coluna vizinha. Uma linha segue centrada."""
    x, y, w, h = to_px(rect, sw, sh)
    bw = min(sw - 8, max(w + 2 * margin, text_w + 2 * margin))
    if max_bw:
        bw = min(bw, max_bw, int(sw * MAX_BOX_SCREEN))
    bh = min(sh - 8, max(h + margin, text_h + margin))
    if multiline:
        bx = x - margin
        by = y - margin // 2
    else:
        bx = int(round(x + w / 2 - bw / 2))
        by = int(round(y + h / 2 - bh / 2))
    bx = max(4, min(bx, sw - bw - 4))
    by = max(4, min(by, sh - bh - 4))
    return bx, by, max(1, bw), max(1, bh)


def fail(msg: str, code: int) -> None:
    print(f"ERR {msg}", flush=True)
    sys.exit(code)


def candidate_displays(env: Optional[Dict[str, str]] = None, socket_dir: str = "/tmp/.X11-unix") -> List[str]:
    """Displays a tentar, em ordem determinística e curta.

    Só entram displays com socket existente (nada de :0/:1/:2 às cegas). O :0 vem primeiro:
    é o display do Steam e é dele que o Gamescope tira o external overlay — janela no
    display do jogo não é desenhada por cima dele. Depois o DISPLAY do ambiente e os
    demais sockets em ordem numérica."""
    env = os.environ if env is None else env
    found = []
    for sock in glob.glob(os.path.join(socket_dir, "X*")):
        num = os.path.basename(sock)[1:]
        if num.isdigit():
            found.append(int(num))
    found.sort()
    order: List[str] = []
    for name in [":0", env.get("DISPLAY", "")] + [f":{n}" for n in found]:
        # DISPLAY pode vir como ":0.0" ou "host:0"; só aceita o formato local ":N[.M]".
        base = name.split(".")[0] if name.startswith(":") else ""
        if base[1:].isdigit() and int(base[1:]) in found and base not in order:
            order.append(base)
    return order[:MAX_DISPLAYS]


def candidate_auths(env: Optional[Dict[str, str]] = None, home: str = "") -> List[str]:
    """Arquivos de autorização a tentar, poucos e só os que existem. "" = sem XAUTHORITY
    (é como o overlay de referência roda no display do Steam)."""
    env = os.environ if env is None else env
    home = home or os.path.expanduser("~")
    out = [""]
    for cand in (env.get("XAUTHORITY", ""), os.path.join(home, ".Xauthority"), "/home/deck/.Xauthority"):
        if cand and cand not in out and os.path.isfile(cand):
            out.append(cand)
    return out


def load_libs():  # type: ignore[no-untyped-def]
    """Carrega libX11/libXfixes pelos sonames usuais (rápido, sem ldconfig); só cai para
    find_library se os sonames não existirem. Levanta OSError com o motivo real."""
    errors = []
    for names in (("libX11.so.6", "X11"), ("libXfixes.so.3", "Xfixes")):
        lib = None
        for name in names:
            try:
                lib = ctypes.CDLL(name)
                break
            except OSError as e:
                errors.append(f"{name}: {e}")
                found = ctypes.util.find_library(name) if name == names[1] else None
                if found:
                    try:
                        lib = ctypes.CDLL(found)
                        break
                    except OSError as e2:
                        errors.append(f"{found}: {e2}")
        if lib is None:
            raise OSError("; ".join(errors[-2:]))
        if names[0].startswith("libX11"):
            x11 = lib
        else:
            xfix = lib
    # Assinaturas completas de TODAS as funções usadas. Sem argtypes, o ctypes
    # converte int do Python para C int (32 bits): Window/Atom/Colormap/Font/
    # região são XID (unsigned long, 64 bits) e ponteiros idem — truncar qualquer
    # um deles é receita de SIGSEGV (exit -11) no aparelho, como no teste da 0.8.4.
    vp, ul, i, ui = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_uint
    sig = {
        "XOpenDisplay": (vp, [ctypes.c_char_p]),
        "XCloseDisplay": (i, [vp]),
        "XDefaultScreen": (i, [vp]),
        "XDisplayWidth": (i, [vp, i]),
        "XDisplayHeight": (i, [vp, i]),
        "XDefaultRootWindow": (ul, [vp]),
        "XMatchVisualInfo": (i, [vp, i, i, i, ctypes.POINTER(XVisualInfo)]),
        "XLoadQueryFont": (ctypes.POINTER(XFontStruct), [vp, ctypes.c_char_p]),
        "XFreeFont": (i, [vp, ctypes.POINTER(XFontStruct)]),
        "XCreateColormap": (ul, [vp, ul, vp, i]),
        "XCreateWindow": (ul, [vp, ul, i, i, ui, ui, ui, i, ui, vp, ul,
                               ctypes.POINTER(XSetWindowAttributes)]),
        "XInternAtom": (ul, [vp, ctypes.c_char_p, i]),
        "XChangeProperty": (i, [vp, ul, ul, ul, i, i, vp, i]),
        "XCreateGC": (vp, [vp, ul, ul, vp]),
        "XSetFont": (i, [vp, vp, ul]),
        "XMapRaised": (i, [vp, ul]),
        "XFlush": (i, [vp]),
        "XClearWindow": (i, [vp, ul]),
        "XSetForeground": (i, [vp, vp, ul]),
        "XFillRectangle": (i, [vp, ul, vp, i, i, ui, ui]),
        "XDrawString": (i, [vp, ul, vp, i, i, ctypes.c_char_p, i]),
        "XTextWidth": (i, [ctypes.POINTER(XFontStruct), ctypes.c_char_p, i]),
        "XConnectionNumber": (i, [vp]),
        "XPending": (i, [vp]),
        "XNextEvent": (i, [vp, vp]),
        "XDestroyWindow": (i, [vp, ul]),
    }
    for name, (restype, argtypes) in sig.items():
        fn = getattr(x11, name)
        fn.restype, fn.argtypes = restype, argtypes
    xfix.XFixesCreateRegion.restype = ul
    xfix.XFixesCreateRegion.argtypes = [vp, vp, i]
    xfix.XFixesSetWindowShapeRegion.restype = None
    xfix.XFixesSetWindowShapeRegion.argtypes = [vp, ul, i, i, i, ul]
    return x11, xfix


class XVisualInfo(ctypes.Structure):
    _fields_ = [("visual", ctypes.c_void_p), ("visualid", ctypes.c_ulong), ("screen", ctypes.c_int), ("depth", ctypes.c_int),
                ("cls", ctypes.c_int), ("red_mask", ctypes.c_ulong), ("green_mask", ctypes.c_ulong), ("blue_mask", ctypes.c_ulong),
                ("colormap_size", ctypes.c_int), ("bits_per_rgb", ctypes.c_int)]


class XSetWindowAttributes(ctypes.Structure):
    _fields_ = [("background_pixmap", ctypes.c_ulong), ("background_pixel", ctypes.c_ulong), ("border_pixmap", ctypes.c_ulong),
                ("border_pixel", ctypes.c_ulong), ("bit_gravity", ctypes.c_int), ("win_gravity", ctypes.c_int),
                ("backing_store", ctypes.c_int), ("backing_planes", ctypes.c_ulong), ("backing_pixel", ctypes.c_ulong),
                ("save_under", ctypes.c_int), ("event_mask", ctypes.c_long), ("do_not_propagate_mask", ctypes.c_long),
                ("override_redirect", ctypes.c_int), ("colormap", ctypes.c_ulong), ("cursor", ctypes.c_ulong)]


class XFontStruct(ctypes.Structure):
    _fields_ = [("ext_data", ctypes.c_void_p), ("fid", ctypes.c_ulong), ("direction", ctypes.c_uint), ("min_char", ctypes.c_uint),
                ("max_char", ctypes.c_uint), ("min_b1", ctypes.c_uint), ("max_b1", ctypes.c_uint), ("all_chars_exist", ctypes.c_int),
                ("default_char", ctypes.c_uint), ("n_properties", ctypes.c_int), ("properties", ctypes.c_void_p),
                ("min_bounds", ctypes.c_char * 12), ("max_bounds", ctypes.c_char * 12), ("per_char", ctypes.c_void_p),
                ("ascent", ctypes.c_int), ("descent", ctypes.c_int)]


def _probe(display: str, auth: str, timeout: float) -> bool:
    """Tenta abrir o display num processo filho com timeout: se o XOpenDisplay bloquear
    (display errado, auth pendurada), quem morre é o filho, não a subida do helper."""
    try:
        rc = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--probe", display, auth or "-"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=max(0.1, timeout)).returncode
    except (OSError, subprocess.TimeoutExpired):
        return False
    return rc == 0


def open_display(x11, deadline: float, probe: Callable[[str, str, float], bool] = _probe):  # type: ignore[no-untyped-def]
    """Abre o primeiro display que responder dentro do prazo, ou None.

    A sondagem (filho com timeout) prova que a combinação display+auth abre rápido; só
    então o XOpenDisplay de verdade roda aqui, já sabendo que não vai travar."""
    displays = candidate_displays()
    auths = candidate_auths()
    tried = []
    for name in displays:
        for auth in auths:
            left = deadline - time.monotonic()
            if left <= 0.15:
                stage(f"display deadline tried={','.join(tried) or 'none'}")
                return None
            stage(f"display {name} auth={'yes' if auth else 'no'}")
            tried.append(name)
            if not probe(name, auth, min(PROBE_TIMEOUT_S, left)):
                continue
            if auth:
                os.environ["XAUTHORITY"] = auth
            else:
                os.environ.pop("XAUTHORITY", None)
            d = x11.XOpenDisplay(name.encode())
            if d:
                os.environ["DISPLAY"] = name
                stage(f"display ok {name}")
                return d
    stage(f"display none tried={','.join(tried) or 'no-socket'}")
    return None


def probe_main(argv: List[str]) -> int:
    """Filho sondador: abre e fecha o display; 0 = abriu."""
    display, auth = argv[0], argv[1] if len(argv) > 1 else "-"
    if auth and auth != "-":
        os.environ["XAUTHORITY"] = auth
    else:
        os.environ.pop("XAUTHORITY", None)
    try:
        x11, _ = load_libs()
    except OSError:
        return 3
    d = x11.XOpenDisplay(display.encode())
    if not d:
        return 2
    x11.XCloseDisplay(ctypes.c_void_p(d))
    return 0


def main() -> None:
    # Se cair com SIGSEGV (exit -11, como na 0.8.4), o stderr capturado pelo pai
    # traz a linha exata do helper onde morreu, em vez de silêncio.
    faulthandler.enable(file=sys.stderr)
    started = time.monotonic()
    stage("libs")
    try:
        x11, xfix = load_libs()
    except OSError as e:
        fail(f"libs: {e}", 2)
    stage("display")
    dpy = open_display(x11, started + DISPLAY_DEADLINE_S)
    if not dpy:
        fail("no_display", 2)
    dpy = ctypes.c_void_p(dpy)
    screen = x11.XDefaultScreen(dpy)
    sw, sh = x11.XDisplayWidth(dpy, screen), x11.XDisplayHeight(dpy, screen)
    root = x11.XDefaultRootWindow(dpy)
    stage("visual")
    vi = XVisualInfo()
    if not x11.XMatchVisualInfo(dpy, screen, 32, 4, ctypes.byref(vi)):  # 4 = TrueColor
        fail("no_argb_visual", 3)
    stage("font")
    xft = load_xft()  # fonte escalável: tamanho do slider vale de verdade (0.8.7)
    fonts: Dict[int, Any] = {}
    xft_fonts: Dict[int, Any] = {}

    def load_font(px: int):  # type: ignore[no-untyped-def]
        """Fonte core no tamanho pedido (cache por tamanho); reserva sem Xft."""
        if px in fonts:
            return fonts[px]
        font = None
        for cand in (px, px - 2, px + 2, px - 4, 20, 16):
            if cand < 8:
                continue
            font = x11.XLoadQueryFont(dpy, f"-*-fixed-medium-r-*-*-{cand}-*-*-*-*-*-*-*".encode())
            if font:
                break
        if not font:
            font = x11.XLoadQueryFont(dpy, b"fixed")
        if font:
            fonts[px] = font
        return font

    def load_xft_font(px: int):  # type: ignore[no-untyped-def]
        if xft is None:
            return None
        if px not in xft_fonts:
            xft_fonts[px] = xft.XftFontOpenName(dpy, screen, xft_font_name(px)) or None
        return xft_fonts[px]

    font = load_font(scale_px(DEFAULT_STYLE["text_size"], sw))
    if not font and not load_xft_font(scale_px(DEFAULT_STYLE["text_size"], sw)):
        fail("no_font", 3)
    stage("window/colormap")
    cmap = x11.XCreateColormap(dpy, root, ctypes.c_void_p(vi.visual), 0)
    if not cmap:
        fail("no_colormap", 3)
    attrs = XSetWindowAttributes()
    attrs.background_pixel, attrs.border_pixel, attrs.override_redirect, attrs.colormap = 0, 0, 1, cmap
    attrs.event_mask = 1 << 15  # ExposureMask
    # CWBackPixel | CWBorderPixel | CWOverrideRedirect | CWEventMask | CWColormap
    stage("window/create")
    win = x11.XCreateWindow(dpy, root, 0, 0, sw, sh, 0, 32, 1, ctypes.c_void_p(vi.visual),
                            (1 << 1) | (1 << 3) | (1 << 9) | (1 << 11) | (1 << 13), ctypes.byref(attrs))
    if not win:
        fail("no_window", 3)
    stage("window/properties")
    # Flags antes do map: o Gamescope lê as propriedades quando a janela é mapeada.
    for prop, val in (("GAMESCOPE_EXTERNAL_OVERLAY", 1), ("GAMESCOPE_NO_FOCUS", 1),
                      ("_NET_WM_WINDOW_OPACITY", 0xFFFFFFFF)):
        atom = x11.XInternAtom(dpy, prop.encode(), 0)
        v = ctypes.c_ulong(val)
        x11.XChangeProperty(dpy, win, atom, 6, 32, 0, ctypes.byref(v), 1)  # 6 = XA_CARDINAL, 0 = PropModeReplace
    stage("window/shape")
    region = xfix.XFixesCreateRegion(dpy, None, 0)
    xfix.XFixesSetWindowShapeRegion(dpy, win, 2, 0, 0, region)  # 2 = ShapeInput vazio: clique passa direto
    stage("window/gc")
    gc = x11.XCreateGC(dpy, win, 0, None)
    if not gc:
        fail("no_gc", 3)
    if font:
        x11.XSetFont(dpy, gc, font.contents.fid)
    stage("window/map")
    x11.XMapRaised(dpy, win)
    x11.XFlush(dpy)
    print("READY", flush=True)

    items: List[Any] = []
    style: Dict[str, Any] = dict(DEFAULT_STYLE)
    xft_draw = xft.XftDrawCreate(dpy, win, ctypes.c_void_p(vi.visual), cmap) if xft else None

    def draw() -> None:
        x11.XClearWindow(dpy, win)
        panel_px = scale_px(style["text_size"], sw)
        min_px = min(panel_px, scale_px(MIN_FONT_LOGICAL, sw))
        margin = scale_px(style["margin"], sw)
        use_xft = bool(xft_draw)
        xft_color = None
        if use_xft:
            rgb = TEXT_RGB[style["text_color"]]
            rc = XRenderColor(((rgb >> 16) & 0xFF) * 257, ((rgb >> 8) & 0xFF) * 257,
                              (rgb & 0xFF) * 257, 0xFFFF)
            xft_color = XftColor()
            if not xft.XftColorAllocValue(dpy, ctypes.c_void_p(vi.visual), cmap,
                                          ctypes.byref(rc), ctypes.byref(xft_color)):
                xft_color = None
                use_xft = False  # sem cor Xft: fonte core neste desenho

        font_cache: Dict[int, Any] = {}

        def font_for(px: int):  # type: ignore[no-untyped-def]
            if px in font_cache:
                return font_cache[px]
            xf = load_xft_font(px) if use_xft else None
            cur = None if xf else (load_font(px) or font)
            if xf:
                xfnt = XftFont.from_address(xf)
                ascent, descent = xfnt.ascent, xfnt.descent
            elif cur:
                ascent, descent = cur.contents.ascent, cur.contents.descent
            else:
                font_cache[px] = None
                return None

            def width_of(t: str, _xf=xf, _cur=cur) -> int:
                if _xf:
                    b = t.encode("utf-8", "replace")
                    ext = XGlyphInfo()
                    xft.XftTextExtentsUtf8(dpy, _xf, b, len(b), ctypes.byref(ext))
                    return int(ext.xOff or ext.width)
                b = t.encode("latin-1", "replace")
                return int(x11.XTextWidth(_cur, b, len(b)))

            info = {"xf": xf, "cur": cur, "ascent": ascent, "descent": descent,
                    "line_h": ascent + descent + 2, "width_of": width_of}
            font_cache[px] = info
            return info

        for it in items:
            text = str(it["text"])
            layout = it.get("layout") if isinstance(it.get("layout"), dict) else {}
            _rx, _ry, _rw, rect_h = to_px(it["rect"], sw, sh)
            measured: Dict[int, Any] = {}

            def measure(px: int):  # type: ignore[no-untyped-def]
                if px not in measured:
                    info = font_for(px)
                    if not info:
                        measured[px] = (1, px, [text], 0, info)
                    else:
                        max_w = max_text_width(it["rect"], sw, margin, text, sh,
                                               info["line_h"], layout)
                        wrapped = wrap(text, max_w, info["width_of"]) or [text]
                        pitch = max(line_pitch(px, layout, sh),
                                    min(info["line_h"], int(round(px * 1.40))))
                        measured[px] = (len(wrapped), pitch, wrapped, max_w, info)
                lines_n, pitch, _wrapped, _max_w, _info = measured[px]
                return lines_n, pitch

            px = choose_font_px(panel_px, min_px, layout, sh, rect_h, margin, measure)
            _lines_n, pitch, lines, max_text_w, info = measured[px]
            if not info:
                continue
            xf, cur, ascent = info["xf"], info["cur"], info["ascent"]
            width_of = info["width_of"]
            if cur:
                x11.XSetFont(dpy, gc, cur.contents.fid)
            text_w = max(width_of(ln) for ln in lines)
            multiline = len(lines) > 1
            bx, by, bw, bh = box_rect(it["rect"], sw, sh, margin, text_w,
                                      len(lines) * pitch, multiline,
                                      max_text_w + 2 * margin)
            if style["opacity"] > 0:
                x11.XSetForeground(dpy, gc, ctypes.c_ulong(premult_argb(0x000000, style["opacity"])))
                x11.XFillRectangle(dpy, win, gc, bx, by, bw, bh)
            ty = by + (margin // 2 if multiline
                       else max(0, (bh - len(lines) * pitch) // 2)) + ascent + 1

            def line_x(ln: str, _bx=bx, _bw=bw, _multiline=multiline,
                       _width_of=width_of) -> int:
                return _bx + margin if _multiline else _bx + max(2, (_bw - _width_of(ln)) // 2)

            if xf and xft_color is not None:
                for ln in lines:
                    b = ln.encode("utf-8", "replace")
                    xft.XftDrawStringUtf8(xft_draw, ctypes.byref(xft_color), xf,
                                          line_x(ln), ty, b, len(b))
                    ty += pitch
            else:
                x11.XSetForeground(dpy, gc, ctypes.c_ulong(premult_argb(TEXT_RGB[style["text_color"]], 100)))
                for ln in lines:
                    b = ln.encode("latin-1", "replace")
                    x11.XDrawString(dpy, win, gc, line_x(ln), ty, b, len(b))
                    ty += pitch
        if xft_color is not None:
            xft.XftColorFree(dpy, ctypes.c_void_p(vi.visual), cmap, ctypes.byref(xft_color))
        x11.XFlush(dpy)
    xfd = x11.XConnectionNumber(dpy)
    ev = ctypes.create_string_buffer(192)
    while True:
        r, _, _ = select.select([sys.stdin, xfd], [], [], 1.0)
        if sys.stdin in r:
            line = sys.stdin.readline()
            if not line:
                break
            try:
                payload = json.loads(line)
                items = payload.get("items", [])
                style = clean_style(payload.get("style"))
            except ValueError:
                continue
            draw()
        while x11.XPending(dpy):
            x11.XNextEvent(dpy, ev)
            if int.from_bytes(ev.raw[:4], "little") == 12:  # Expose
                draw()
    if xft_draw:
        xft.XftDrawDestroy(xft_draw)
    if xft:
        for f in xft_fonts.values():
            if f:
                xft.XftFontClose(dpy, f)
    for f in fonts.values():
        x11.XFreeFont(dpy, f)
    x11.XDestroyWindow(dpy, win)
    x11.XCloseDisplay(dpy)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--probe":
        sys.exit(probe_main(sys.argv[2:]))
    main()

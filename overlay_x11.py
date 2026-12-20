"""Helper do overlay Fase B: janela X11 transparente, sem entrada (click-through), marcada com
GAMESCOPE_EXTERNAL_OVERLAY = 1 para o Gamescope desenhar por cima do jogo. Só stdlib (ctypes + libX11/libXfixes).

Entrada (stdin): uma linha JSON por atualização: {"items":[{"rect":[x,y,w,h],"text":"..."}]} (frações da tela).
Saída (stdout): READY ou ERR <motivo>. Sai quando o stdin fecha."""
import ctypes
import ctypes.util
import glob
import json
import os
import select
import sys
from typing import Any, List, Tuple

CardOk = 0


def wrap(text: str, max_w: int, width_of) -> List[str]:  # type: ignore[no-untyped-def]
    """Quebra o texto em linhas que cabem em max_w (width_of mede uma string em pixels)."""
    lines: List[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width_of(trial) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def to_px(rect: List[float], sw: int, sh: int) -> Tuple[int, int, int, int]:
    x, y, w, h = rect
    return int(x * sw), int(y * sh), max(1, int(w * sw)), max(1, int(h * sh))


def fail(msg: str, code: int) -> None:
    print(f"ERR {msg}", flush=True)
    sys.exit(code)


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


def open_display(x11):  # type: ignore[no-untyped-def]
    # O backend do Decky pode subir sem DISPLAY/XAUTHORITY: descobre pelos sockets do
    # XWayland do Gamescope e pelos arquivos de autorização usuais. Sem isso o helper
    # não sobe e a tradução só aparece com o QAM aberto (Fase A).
    names = [os.environ.get("DISPLAY", "")]
    names += [":" + os.path.basename(s)[1:] for s in sorted(glob.glob("/tmp/.X11-unix/X*"))]
    names += [":0", ":1", ":2"]
    auths = [os.environ.get("XAUTHORITY", ""), "/run/user/1000/gdm/Xauthority",
             os.path.expanduser("~/.Xauthority"), "/home/deck/.Xauthority"]
    auths += sorted(glob.glob("/run/user/*/xauth_*"))
    auths += sorted(glob.glob("/run/user/*/.mutter-Xwaylandauth.*"))
    seen = set()
    for n in names:
        if not n or n in seen:
            continue
        seen.add(n)
        for a in auths:
            if a and os.path.exists(a):
                os.environ["XAUTHORITY"] = a
            elif a:
                continue
            d = x11.XOpenDisplay(n.encode())
            if d:
                return d
        os.environ.pop("XAUTHORITY", None)
        d = x11.XOpenDisplay(n.encode())
        if d:
            return d
    return None


def main() -> None:
    xl, xf = ctypes.util.find_library("X11"), ctypes.util.find_library("Xfixes")
    if not xl or not xf:
        fail("no_xlib", 2)
    x11, xfix = ctypes.CDLL(xl), ctypes.CDLL(xf)
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XCreateGC.restype = ctypes.c_void_p
    x11.XLoadQueryFont.restype = ctypes.POINTER(XFontStruct)
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XCreateColormap.restype = ctypes.c_ulong
    x11.XCreateWindow.restype = ctypes.c_ulong
    x11.XDefaultRootWindow.restype = ctypes.c_ulong
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XTextWidth.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    xfix.XFixesCreateRegion.restype = ctypes.c_ulong
    dpy = open_display(x11)
    if not dpy:
        fail("no_display", 2)
    dpy = ctypes.c_void_p(dpy)
    screen = x11.XDefaultScreen(dpy)
    sw, sh = x11.XDisplayWidth(dpy, screen), x11.XDisplayHeight(dpy, screen)
    root = x11.XDefaultRootWindow(dpy)
    vi = XVisualInfo()
    if not x11.XMatchVisualInfo(dpy, screen, 32, 4, ctypes.byref(vi)):  # 4 = TrueColor
        fail("no_argb_visual", 3)
    font = None
    for pat in (b"-*-fixed-medium-r-*-*-20-*-*-*-*-*-*-*", b"-*-fixed-medium-r-*-*-16-*-*-*-*-*-*-*", b"fixed"):
        font = x11.XLoadQueryFont(dpy, pat)
        if font:
            break
    if not font:
        fail("no_font", 3)
    cmap = x11.XCreateColormap(dpy, root, ctypes.c_void_p(vi.visual), 0)
    attrs = XSetWindowAttributes()
    attrs.background_pixel, attrs.border_pixel, attrs.override_redirect, attrs.colormap = 0, 0, 1, cmap
    attrs.event_mask = 1 << 15  # ExposureMask
    # CWBackPixel | CWBorderPixel | CWOverrideRedirect | CWEventMask | CWColormap
    win = x11.XCreateWindow(dpy, root, 0, 0, sw, sh, 0, 32, 1, ctypes.c_void_p(vi.visual),
                            (1 << 1) | (1 << 3) | (1 << 9) | (1 << 11) | (1 << 13), ctypes.byref(attrs))
    atom = x11.XInternAtom(dpy, b"GAMESCOPE_EXTERNAL_OVERLAY", 0)
    val = ctypes.c_ulong(1)
    x11.XChangeProperty(dpy, win, atom, 6, 32, 0, ctypes.byref(val), 1)  # 6 = XA_CARDINAL, 0 = PropModeReplace
    region = xfix.XFixesCreateRegion(dpy, None, 0)
    xfix.XFixesSetWindowShapeRegion(dpy, win, 2, 0, 0, region)  # 2 = ShapeInput vazio: clique passa direto
    gc = x11.XCreateGC(dpy, win, 0, None)
    x11.XSetFont(dpy, gc, font.contents.fid)
    x11.XMapRaised(dpy, win)
    x11.XFlush(dpy)
    print("READY", flush=True)

    items: List[Any] = []
    ascent, descent = font.contents.ascent, font.contents.descent
    line_h = ascent + descent + 2

    def width_of(s: str) -> int:
        b = s.encode("latin-1", "replace")
        return int(x11.XTextWidth(font, b, len(b)))

    def draw() -> None:
        x11.XClearWindow(dpy, win)
        for it in items:
            x, y, w, h = to_px(it["rect"], sw, sh)
            x11.XSetForeground(dpy, gc, ctypes.c_ulong(0xE80E101E))  # ARGB pré-multiplicado: fundo escuro quase opaco
            x11.XFillRectangle(dpy, win, gc, x, y, w, h)
            lines = wrap(str(it["text"]), max(1, w - 8), width_of)[: max(1, h // line_h)]
            x11.XSetForeground(dpy, gc, ctypes.c_ulong(0xFFFFFFFF))
            ty = y + max(0, (h - len(lines) * line_h) // 2) + ascent + 1
            for ln in lines:
                b = ln.encode("latin-1", "replace")
                x11.XDrawString(dpy, win, gc, x + max(2, (w - width_of(ln)) // 2), ty, b, len(b))
                ty += line_h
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
                items = json.loads(line).get("items", [])
            except ValueError:
                continue
            draw()
        while x11.XPending(dpy):
            x11.XNextEvent(dpy, ev)
            if int.from_bytes(ev.raw[:4], "little") == 12:  # Expose
                draw()
    x11.XDestroyWindow(dpy, win)
    x11.XCloseDisplay(dpy)


if __name__ == "__main__":
    main()

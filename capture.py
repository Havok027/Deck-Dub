"""Captura de uma foto do jogo no modo Jogo (Gamescope) via PipeWire + GStreamer.

O Gamescope publica a imagem composta como um nó do PipeWire chamado "gamescope".
Os programas externos (gst-launch-1.0, pw-dump) rodam com o ambiente limpo do Decky."""
import base64
import glob
import json
import os
import shutil
import signal
import struct
import subprocess
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

Run = Callable[[List[str], float], Tuple[int, str, str]]
CAPTURE_TIMEOUT = 4.0  # por tentativa; o orçamento total limita o print (0.8.8)
FRAME_BUDGET_S = 14.0
ELEMENTS = ("pipewiresrc", "videoconvert", "pngenc", "jpegenc", "videoscale", "videocrop", "decodebin")
MIN_FULL_BYTES = 20_000  # foto inteira real passa de 100 KB; quadro vazio/corrompido fica em poucos KB; é refeito até 3 vezes
WARMUP_BUFFERS = 5  # como o Decky Translator: pede 5 quadros ao PipeWire; o pngenc snapshot grava um só e encerra
TRIES = 2  # só repete quadro fraco; alvo que falhou não é tentado 3x (0.8.8)
MAX_PREVIEW_RAW = 12_000_000
MAX_CROP_W = 1280  # recortes mais largos são reduzidos: o texto de legenda continua legível e o OCR roda mais rápido


def runtime_dir() -> str:
    d = os.environ.get("XDG_RUNTIME_DIR", "")
    if d and os.path.exists(os.path.join(d, "pipewire-0")):
        return d
    for p in sorted(glob.glob("/run/user/*")):
        if os.path.exists(os.path.join(p, "pipewire-0")):
            return p
    return d


def _env() -> Dict[str, str]:
    env = dict(os.environ)
    orig = env.pop("LD_LIBRARY_PATH_ORIG", None)  # o Decky empacota o Python e muda esta variável
    env.pop("LD_LIBRARY_PATH", None)
    if orig:
        env["LD_LIBRARY_PATH"] = orig
    rt = runtime_dir()
    if rt:
        env["XDG_RUNTIME_DIR"] = rt
        env["PIPEWIRE_RUNTIME_DIR"] = rt
        if not env.get("GAMESCOPE_WAYLAND_DISPLAY"):
            for sock in sorted(glob.glob(os.path.join(rt, "gamescope-*"))):
                if not sock.endswith(".lock"):
                    env["GAMESCOPE_WAYLAND_DISPLAY"] = os.path.basename(sock)
                    break
    return env


def default_run(cmd: List[str], timeout: float) -> Tuple[int, str, str]:
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_env(), start_new_session=True)
    except FileNotFoundError:
        return 127, "", f"{cmd[0]} não encontrado"
    except OSError as e:
        return 126, "", str(e)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # Mata o grupo inteiro: filho do gst pendurado segurava o communicate()
        # e o print ficava "em andamento" por minutos (0.8.8).
        for sig, wait_s in ((signal.SIGINT, 1.0), (signal.SIGKILL, 1.0)):
            try:
                os.killpg(p.pid, sig)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    p.send_signal(sig)
                except OSError:
                    pass
            try:
                p.communicate(timeout=wait_s)
                break
            except subprocess.TimeoutExpired:
                continue
        return 124, "", "tempo esgotado"
    return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def find_gamescope_node(run: Run = default_run, timeout: float = 3.0) -> Optional[Dict[str, Any]]:
    rc, out, _ = run(["pw-dump"], timeout)
    if rc != 0:
        return None
    try:
        items = json.loads(out)
    except ValueError:
        return None
    best: Optional[Dict[str, Any]] = None
    for it in items if isinstance(items, list) else []:
        if it.get("type") != "PipeWire:Interface:Node":
            continue
        props = (it.get("info") or {}).get("props") or {}
        name = str(props.get("node.name", ""))
        cls = str(props.get("media.class", ""))
        if name == "gamescope" or ("gamescope" in name and "Video" in cls):
            cand = {"id": it.get("id"), "serial": props.get("object.serial"), "class": cls, "name": name}
            if best is None or "Video/Source" in cls:
                best = cand
    return best


def diagnose(run: Run = default_run, which: Callable[[str], Optional[str]] = shutil.which) -> List[Dict[str, Any]]:
    checks: List[Dict[str, Any]] = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "ok": ok, "detail": detail})

    gst = which("gst-launch-1.0")
    add("gst", bool(gst), gst or "não encontrado")
    insp = which("gst-inspect-1.0")
    for el in ELEMENTS:
        if not insp:
            add(el, False, "gst-inspect-1.0 ausente")
            continue
        rc, _, _ = run(["gst-inspect-1.0", "--exists", el], 8)
        add(el, rc == 0)
    rt = runtime_dir()
    add("socket", bool(rt) and os.path.exists(os.path.join(rt, "pipewire-0")), rt or "sem pasta de execução")
    if not which("pw-dump"):
        add("pwdump", False, "não encontrado")
        add("node", False, "sem pw-dump")
    else:
        add("pwdump", True)
        node = find_gamescope_node(run)
        add("node", node is not None, f"id {node['id']} ({node['class']})" if node else "só existe no modo Jogo")
    rc, out, _ = run(["pgrep", "-c", "gamescope"], 5)
    add("gamescope", rc == 0, out.strip())
    return checks


def image_size(path: str) -> Tuple[int, int]:
    try:
        with open(path, "rb") as fh:
            head = fh.read(200_000)
    except OSError:
        return 0, 0
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
        w, h = struct.unpack(">II", head[16:24])
        return w, h
    if head[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(head):
            if head[i] != 0xFF:
                i += 1
                continue
            marker = head[i + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", head[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", head[i + 2:i + 4])[0]
    return 0, 0


def _ctl_capture(out_dir: str, run: Run, which: Callable[[str], Optional[str]],
                 timeout: float, t0: float) -> Tuple[Optional[Dict[str, Any]], str]:
    """Foto pelo próprio Gamescope (`gamescopectl screenshot <arquivo>`).

    É o caminho do print manual (0.8.8): rápido e sem depender do nó PipeWire,
    que no teste da 0.8.7 falhava e ainda segurava o "em andamento"."""
    if not which("gamescopectl"):
        return None, "gamescopectl: não encontrado"
    out = os.path.join(out_dir, "capture.png")
    try:
        os.remove(out)
    except OSError:
        pass
    rc, _out, err = run(["gamescopectl", "screenshot", out], max(1.0, timeout))
    size = os.path.getsize(out) if os.path.isfile(out) else 0
    if size > 1000:
        w, h = image_size(out)
        return ({"ok": True, "file": out, "w": w, "h": h, "bytes": size, "tries": 1,
                 "method": "gamescopectl screenshot",
                 "ms": int((time.monotonic() - t0) * 1000)}), ""
    return None, f"gamescopectl: {err.strip() or 'rc ' + str(rc)} ({size} bytes)"


def capture_frame(out_dir: str, run: Run = default_run,
                  which: Callable[[str], Optional[str]] = shutil.which,
                  budget_s: float = FRAME_BUDGET_S, prefer_ctl: bool = False) -> Dict[str, Any]:
    """Tira uma foto do jogo dentro de um orçamento total de tempo.

    0.8.8: antes eram até 3 voltas x 3 alvos x 10 s (+ sondagens de 8 s), então
    um print que falhava segurava o "já existe uma captura em andamento" por
    mais de um minuto. Agora cada alvo é tentado uma vez (só quadro fraco
    repete), tudo dentro de `budget_s`, e o gamescopectl entra como fallback
    (ou primeiro, no print manual)."""
    t0 = time.monotonic()
    deadline = t0 + max(3.0, budget_s)

    def left() -> float:
        return deadline - time.monotonic()

    def fail(code: str, detail: str = "") -> Dict[str, Any]:
        return {"ok": False, "error": code, "detail": detail[:300], "ms": int((time.monotonic() - t0) * 1000)}

    os.makedirs(out_dir, exist_ok=True)
    details: List[str] = []
    ctl_tried = False
    if prefer_ctl:
        ctl_tried = True
        res, detail = _ctl_capture(out_dir, run, which, min(5.0, left()), t0)
        if res:
            return res
        details.append(detail)
    if not which("gst-launch-1.0"):
        if not ctl_tried and left() > 1:
            res, detail = _ctl_capture(out_dir, run, which, min(5.0, left()), t0)
            if res:
                return res
            details.append(detail)
        return fail("no_gst", "; ".join(details))
    node = find_gamescope_node(run, timeout=min(3.0, max(0.5, left())))
    targets: List[str] = []
    if node and node.get("id") is not None:
        targets.append(f"path={node['id']}")
        if node.get("serial") is not None:
            targets.append(f"target-object={node['serial']}")
    targets.append("target-object=gamescope")
    rc, _, _ = run(["gst-inspect-1.0", "--exists", "pngenc"], min(3.0, max(0.5, left())))
    enc, ext = (["pngenc"], "png") if rc == 0 else (["jpegenc", "quality=95"], "jpg")
    out = os.path.join(out_dir, f"capture.{ext}")
    best: Optional[Dict[str, Any]] = None
    for attempt in range(TRIES):
        if attempt and best is None:
            break  # só repete se veio quadro fraco; falha não ganha volta nova
        for tgt in targets:
            if left() <= 0.5:
                break
            for old in glob.glob(os.path.join(out_dir, "capture.*")):
                try:
                    os.remove(old)
                except OSError:
                    pass
            snap = ["pngenc", "snapshot=true"] if ext == "png" else enc
            cmd = ["gst-launch-1.0", "-q", "-e", "pipewiresrc", tgt, "do-timestamp=true",
                   f"num-buffers={WARMUP_BUFFERS}", "!", "videoconvert", "!", *snap, "!", "filesink", f"location={out}"]
            rc, _, err = run(cmd, min(CAPTURE_TIMEOUT, max(0.5, left())))
            size = os.path.getsize(out) if os.path.isfile(out) else 0
            if size > 1000:
                w, h = image_size(out)
                res = {"ok": True, "file": out, "w": w, "h": h, "bytes": size, "tries": attempt + 1,
                       "method": f"{tgt} {enc[0]}", "ms": int((time.monotonic() - t0) * 1000)}
                if size >= MIN_FULL_BYTES:
                    return res
                if best is None or size > best["bytes"]:
                    keep = os.path.join(out_dir, "weak_frame.tmp")
                    shutil.copyfile(out, keep)
                    best = dict(res, file=keep, weak=True)
                details.append(f"{tgt}: quadro pequeno ({size} bytes)")
                break  # alvo respondeu: repetir nele, não nos outros
            details.append(f"{tgt}: {err.strip() or 'rc ' + str(rc)}")
            if "target not found" in err:
                break
    if best is not None:
        final = os.path.join(out_dir, f"capture.{ext}")
        shutil.move(best["file"], final)
        best["file"] = final
        return best
    if not ctl_tried and left() > 1:
        res, detail = _ctl_capture(out_dir, run, which, min(5.0, left()), t0)
        if res:
            return res
        details.append(detail)
    last = "; ".join(details)
    if node is None and not prefer_ctl:
        return fail("no_node", last)
    return fail("timeout" if "tempo esgotado" in last else "gst_failed", last)

def _b64(path: str, mime: str, max_raw: int) -> Optional[str]:
    try:
        if os.path.getsize(path) > max_raw:
            return None
        with open(path, "rb") as fh:
            return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")
    except OSError:
        return None


def preview_data_url(path: str, run: Run = default_run, max_raw: int = MAX_PREVIEW_RAW, width: int = 960,
                     name: str = "preview.jpg") -> Optional[str]:
    """Miniatura em JPEG (largura `width`) como data URL. Se o GStreamer não converter, manda o PNG original
    (como o Decky Translator faz) em vez de ficar sem imagem."""
    prev = os.path.join(os.path.dirname(path), name)
    dec = ["pngdec"] if path.endswith(".png") else ["jpegdec"]
    for decoder in (["decodebin"], dec):
        try:
            os.remove(prev)
        except OSError:
            pass
        cmd = ["gst-launch-1.0", "-q", "filesrc", f"location={path}", "!", *decoder, "!", "videoconvert", "!",
               "videoscale", "!", f"video/x-raw,width={int(width)}", "!", "videoconvert", "!", "jpegenc", "quality=80", "!",
               "filesink", f"location={prev}"]
        rc, _, _ = run(cmd, 6)
        if rc == 0 and os.path.isfile(prev) and os.path.getsize(prev) > 500:
            url = _b64(prev, "image/jpeg", max_raw)
            if url:
                return url
    return _b64(path, "image/png" if path.endswith(".png") else "image/jpeg", max_raw)


def crop_pixels(crop: Any, size: Tuple[int, int]) -> Optional[Tuple[int, int, int, int]]:
    """Recorte [x, y, w, h] em frações -> (esquerda, topo, direita, base) em pixels, todos pares.
    São as margens a cortar de cada lado, como o videocrop pede."""
    W, H = size
    try:
        x, y, w, h = [float(v) for v in crop]
    except (TypeError, ValueError):
        return None
    if W < 8 or H < 8 or not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1):
        return None
    left = min(int(round(x * W)) // 2 * 2, W - 4)
    top = min(int(round(y * H)) // 2 * 2, H - 4)
    cw = max(4, min(int(round(w * W)) // 2 * 2, (W - left) // 2 * 2))
    ch = max(4, min(int(round(h * H)) // 2 * 2, (H - top) // 2 * 2))
    return left, top, W - left - cw, H - top - ch


_TARGET: Dict[str, str] = {}


def capture_region(out_dir: str, crop: Any, size: Tuple[int, int], run: Run = default_run,
                   which: Callable[[str], Optional[str]] = shutil.which,
                   max_w: Optional[int] = MAX_CROP_W) -> Dict[str, Any]:
    """Fotografa só um retângulo da tela (já recortado e, se largo, reduzido). Mais leve que a foto inteira.
    Lembra o alvo do PipeWire que funcionou para não consultar o pw-dump a cada vez.
    `max_w=None` não reduz (0.8.9.1: tela inteira do Automático vai na maior
    resolução para a 2ª passada em quadrantes não ampliar imagem já reduzida)."""
    t0 = time.monotonic()

    def fail(code: str, detail: str = "") -> Dict[str, Any]:
        return {"ok": False, "error": code, "detail": detail[:300], "ms": int((time.monotonic() - t0) * 1000)}

    px = crop_pixels(crop, size)
    if px is None:
        return fail("no_size")
    if not which("gst-launch-1.0"):
        return fail("no_gst")
    os.makedirs(out_dir, exist_ok=True)
    left, top, right, bottom = px
    cw = size[0] - left - right
    scale: List[str] = []
    if max_w and cw > max_w:
        scale = ["!", "videoscale", "!", f"video/x-raw,width={int(max_w)}"]
    out = os.path.join(out_dir, "region.png")

    def targets_now() -> List[str]:
        node = find_gamescope_node(run)
        t: List[str] = []
        if node and node.get("id") is not None:
            t.append(f"path={node['id']}")
            if node.get("serial") is not None:
                t.append(f"target-object={node['serial']}")
        return t + ["target-object=gamescope"]

    rounds: List[List[str]] = ([[_TARGET["t"]]] if _TARGET.get("t") else []) + [[]]  # [] = descobrir de novo
    last = ""
    deadline = t0 + 10.0  # orçamento do recorte: ciclo automático nunca empilha gst (0.8.8)
    for r in rounds:
        if time.monotonic() > deadline:
            break
        targets = r or targets_now()
        for tgt in targets:
            if time.monotonic() > deadline:
                break
            try:
                os.remove(out)
            except OSError:
                pass
            cmd = ["gst-launch-1.0", "-q", "-e", "pipewiresrc", tgt, "do-timestamp=true", "num-buffers=3", "!", "videoconvert", "!",
                   "videocrop", f"left={left}", f"top={top}", f"right={right}", f"bottom={bottom}", *scale,
                   "!", "videoconvert", "!", "pngenc", "snapshot=true", "!", "filesink", f"location={out}"]
            rc, _, err = run(cmd, min(CAPTURE_TIMEOUT, max(0.5, deadline - time.monotonic())))
            if rc == 0 and os.path.isfile(out) and os.path.getsize(out) > 200:
                _TARGET["t"] = tgt
                w, h = image_size(out)
                return {"ok": True, "file": out, "w": w, "h": h, "bytes": os.path.getsize(out), "rect_space": "crop",
                        "ms": int((time.monotonic() - t0) * 1000)}
            last = f"{tgt}: {err.strip() or 'rc ' + str(rc)}"
        _TARGET.clear()
    return fail("timeout" if "tempo esgotado" in last else "gst_failed", last)

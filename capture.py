"""Captura de uma foto do jogo no modo Jogo (Gamescope) via PipeWire + GStreamer.

O Gamescope publica a imagem composta como um nó do PipeWire chamado "gamescope".
Os programas externos (gst-launch-1.0, pw-dump) rodam com o ambiente limpo do Decky."""
import base64
import glob
import json
import os
import shutil
import struct
import subprocess
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

Run = Callable[[List[str], float], Tuple[int, str, str]]
CAPTURE_TIMEOUT = 10.0
ELEMENTS = ("pipewiresrc", "videoconvert", "pngenc", "jpegenc", "videoscale", "decodebin")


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
    return env


def default_run(cmd: List[str], timeout: float) -> Tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=_env())
    except FileNotFoundError:
        return 127, "", f"{cmd[0]} não encontrado"
    except subprocess.TimeoutExpired:
        return 124, "", "tempo esgotado"
    except OSError as e:
        return 126, "", str(e)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def find_gamescope_node(run: Run = default_run) -> Optional[Dict[str, Any]]:
    rc, out, _ = run(["pw-dump"], 8)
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


def capture_frame(out_dir: str, run: Run = default_run,
                  which: Callable[[str], Optional[str]] = shutil.which) -> Dict[str, Any]:
    """Tira uma foto do jogo. Devolve ok/arquivo/tamanho/tempo ou o código do erro."""
    t0 = time.monotonic()

    def fail(code: str, detail: str = "") -> Dict[str, Any]:
        return {"ok": False, "error": code, "detail": detail[:300], "ms": int((time.monotonic() - t0) * 1000)}

    if not which("gst-launch-1.0"):
        return fail("no_gst")
    os.makedirs(out_dir, exist_ok=True)
    node = find_gamescope_node(run)
    targets: List[str] = []
    if node and node.get("id") is not None:
        targets.append(f"path={node['id']}")
        if node.get("serial") is not None:
            targets.append(f"target-object={node['serial']}")
    targets.append("target-object=gamescope")
    rc, _, _ = run(["gst-inspect-1.0", "--exists", "pngenc"], 8)
    enc, ext = (["pngenc"], "png") if rc == 0 else (["jpegenc", "quality=95"], "jpg")
    out = os.path.join(out_dir, f"capture.{ext}")
    last = ""
    for tgt in targets:
        for old in glob.glob(os.path.join(out_dir, "capture.*")):
            try:
                os.remove(old)
            except OSError:
                pass
        cmd = ["gst-launch-1.0", "-q", "pipewiresrc", tgt, "num-buffers=1", "!", "videoconvert", "!",
               *enc, "!", "filesink", f"location={out}"]
        rc, _, err = run(cmd, CAPTURE_TIMEOUT)
        if rc == 0 and os.path.isfile(out) and os.path.getsize(out) > 1000:
            w, h = image_size(out)
            return {"ok": True, "file": out, "w": w, "h": h, "bytes": os.path.getsize(out),
                    "method": f"{tgt} {enc[0]}", "ms": int((time.monotonic() - t0) * 1000)}
        last = f"{tgt}: {err.strip() or 'rc ' + str(rc)}"
    if node is None:
        return fail("no_node", last)
    return fail("timeout" if "tempo esgotado" in last else "gst_failed", last)


def preview_data_url(path: str, run: Run = default_run, max_raw: int = 6_000_000) -> Optional[str]:
    """Miniatura em JPEG (960 px de largura) como data URL; sem o GStreamer, usa o arquivo se for pequeno."""
    prev = os.path.join(os.path.dirname(path), "preview.jpg")
    try:
        os.remove(prev)
    except OSError:
        pass
    cmd = ["gst-launch-1.0", "-q", "filesrc", f"location={path}", "!", "decodebin", "!", "videoconvert", "!",
           "videoscale", "!", "video/x-raw,width=960", "!", "videoconvert", "!", "jpegenc", "quality=80", "!",
           "filesink", f"location={prev}"]
    rc, _, _ = run(cmd, 15)
    src, mime = (prev, "image/jpeg") if rc == 0 and os.path.isfile(prev) else (path, "image/png" if path.endswith(".png") else "image/jpeg")
    try:
        if os.path.getsize(src) > max_raw:
            return None
        with open(src, "rb") as fh:
            return f"data:{mime};base64," + base64.b64encode(fh.read()).decode("ascii")
    except OSError:
        return None

"""MangoHud independente do plugin: acha e lê o log que o próprio MangoHud grava (sem injetar nada e sem tokens).

Se não houver log recente, orienta o comando de opções de inicialização do jogo."""
import glob
import os
import re
import time
from typing import Any, Dict, List, Optional

LOG_DIR = "/tmp/MangoHud"
LOG_COMMAND = f"MANGOHUD_CONFIG=output_folder={LOG_DIR},autostart_log=1,log_interval=1000 mangohud %command%"
MAX_AGE_S = 600
KEEP = ("fps", "frametime", "cpu_load", "gpu_load", "cpu_temp", "gpu_temp", "cpu_power", "gpu_power", "battery")
CONFIGS = ("~/.config/MangoHud/MangoHud.conf", "/home/deck/.config/MangoHud/MangoHud.conf")
_OUT_RE = re.compile(r"^\s*output_folder\s*=\s*(\S+)", re.M)


def config_folders(paths: Optional[List[str]] = None) -> List[str]:
    out: List[str] = []
    for p in paths if paths is not None else CONFIGS:
        try:
            with open(os.path.expanduser(p), encoding="utf-8", errors="replace") as fh:
                m = _OUT_RE.search(fh.read(20000))
        except OSError:
            continue
        if m:
            out.append(os.path.expanduser(m.group(1)))
    return out


def candidate_dirs(extra: Optional[List[str]] = None) -> List[str]:
    dirs = list(extra or []) + [LOG_DIR, "/tmp", "/home/deck/MangoHud", "/home/deck/mangohud_logs", "/home/deck"]
    seen: List[str] = []
    for d in dirs:
        d = os.path.expanduser(d)
        if d not in seen and os.path.isdir(d):
            seen.append(d)
    return seen


def find_log(dirs: List[str], max_age: float = MAX_AGE_S, now: Optional[float] = None) -> Optional[str]:
    """Log principal mais recente (ignora *_summary.csv) com no máximo `max_age` segundos."""
    now = time.time() if now is None else now
    best, best_m = None, 0.0
    for d in dirs:
        for p in glob.glob(os.path.join(d, "*.csv")):
            if p.endswith("_summary.csv"):
                continue
            try:
                m = os.path.getmtime(p)
            except OSError:
                continue
            if now - m <= max_age and m > best_m:
                best, best_m = p, m
    return best


def read_log(path: str) -> Dict[str, Any]:
    """Última linha de medidas do log (lê só o começo e o fim do arquivo)."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096).decode("utf-8", "replace").splitlines()
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - 2048))
            tail = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return {}
    cols: List[str] = []
    for line in head:
        if line.lower().startswith("fps,"):
            cols = [c.strip().lower() for c in line.split(",")]
            break
    if not cols:
        return {}
    for line in reversed(tail[1:] if size > 2048 else tail):
        parts = line.split(",")
        if len(parts) != len(cols) or line.lower().startswith("fps,"):
            continue
        out: Dict[str, Any] = {}
        for c, v in zip(cols, parts):
            if c in KEEP:
                try:
                    out[c] = round(float(v), 1)
                except ValueError:
                    pass
        if out:
            return out
    return {}


def discover(extra: Optional[List[str]] = None, now: Optional[float] = None) -> Dict[str, Any]:
    now = time.time() if now is None else now
    path = find_log(candidate_dirs(config_folders() + list(extra or [])), now=now)
    if not path:
        return {"found": False, "command": LOG_COMMAND, "dir": LOG_DIR}
    return {"found": True, "file": os.path.basename(path), "age": int(max(0, now - os.path.getmtime(path))),
            "stats": read_log(path), "command": LOG_COMMAND, "dir": LOG_DIR}

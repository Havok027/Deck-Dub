"""OCR local do Deck-Dub: instala o RapidOCR (ONNX) numa pasta própria e lê o texto de imagens.

Nada é instalado no SteamOS: tudo vai para <pasta de dados do plugin>/ocr e roda com o Python do
sistema (o Python embutido do Decky não serve para bibliotecas nativas)."""
import json
import os
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

PKGS = ["rapidocr", "onnxruntime"]
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"
MARK = "@@RESULT@@"
MIN_FREE = 1_500_000_000
STEPS = ("python", "pip", "packages", "opencv", "models")

Stream = Callable[[List[str], Dict[str, str], Callable[[str], None], float], int]
Probe = Callable[[List[str], Dict[str, str]], Tuple[int, str]]


def stream_cmd(cmd: List[str], env: Dict[str, str], log: Callable[[str], None], timeout: float) -> int:
    """Roda o comando e manda cada linha da saída para o log em tempo real."""
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True,
                             errors="replace", bufsize=1)
    except OSError as e:
        log(f"! {e}")
        return 127
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        for line in p.stdout or []:
            line = line.rstrip()
            if line:
                log(line[:300])
        return p.wait()
    finally:
        timer.cancel()


def probe_cmd(cmd: List[str], env: Dict[str, str]) -> Tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=30, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        return 127, str(e)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def fetch_file(url: str, path: str) -> None:
    from translator import TranslateError, _http  # reaproveita certificados e a reserva com curl
    status, body = _http(url, None, {"User-Agent": "Deck-Dub"}, 60)
    if status != 200:
        raise TranslateError("server", f"HTTP {status}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)


class OcrManager:
    def __init__(self, base: str, plugin_dir: str, stream: Stream = stream_cmd, probe: Probe = probe_cmd,
                 fetch: Callable[[str, str], None] = fetch_file,
                 which: Callable[[str], Optional[str]] = shutil.which,
                 free: Callable[[str], int] = lambda p: shutil.disk_usage(p).free,
                 run: Callable[..., Any] = subprocess.run) -> None:
        self.base = base
        self.site = os.path.join(base, "site")
        self.boot = os.path.join(base, "bootstrap")
        self.logfile = os.path.join(base, "install.log")
        self.ready_file = os.path.join(base, "ready.json")
        self.worker = os.path.join(plugin_dir, "ocr_worker.py")
        self._stream, self._probe, self._fetch, self._which, self._free, self._run = stream, probe, fetch, which, free, run
        self._lock = threading.Lock()
        self._running = False
        self.step = ""
        self.error = ""

    # ------------------------------------------------------------ estado
    def _log(self, line: str) -> None:
        try:
            os.makedirs(self.base, exist_ok=True)
            with open(self.logfile, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass

    def _tail(self, n: int = 14) -> List[str]:
        try:
            with open(self.logfile, "rb") as fh:
                fh.seek(0, os.SEEK_END)
                fh.seek(max(0, fh.tell() - 8000))
                return fh.read().decode("utf-8", "replace").splitlines()[-n:]
        except OSError:
            return []

    def _ready(self) -> Dict[str, Any]:
        try:
            with open(self.ready_file, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def status(self) -> Dict[str, Any]:
        ready = self._ready()
        if self._running:
            state = "installing"
        elif ready:
            state = "ready"
        elif self.error:
            state = "error"
        else:
            state = "none"
        return {"state": state, "step": self.step, "error": self.error, "log": self._tail(),
                "python": ready.get("python", "")}

    # ------------------------------------------------------------ instalação
    def _env(self, boot: bool = False, site: bool = False) -> Dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        orig = env.pop("LD_LIBRARY_PATH_ORIG", None)  # o Decky muda essas variáveis ao empacotar o Python
        env.pop("LD_LIBRARY_PATH", None)
        if orig:
            env["LD_LIBRARY_PATH"] = orig
        paths = ([self.boot] if boot else []) + ([self.site] if site else [])
        if paths:
            env["PYTHONPATH"] = os.pathsep.join(paths)
        env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
        env["PIP_NO_INPUT"] = "1"
        env.setdefault("HOME", self.base)
        return env

    def _find_python(self) -> Tuple[str, Tuple[int, ...]]:
        env = self._env()
        for cand in ("/usr/bin/python3", self._which("python3") or "", "/usr/bin/python"):
            if not cand:
                continue
            rc, out = self._probe([cand, "-c", "import sys;print('.'.join(map(str,sys.version_info[:3])))"], env)
            if rc == 0:
                try:
                    return cand, tuple(int(x) for x in out.strip().splitlines()[-1].split("."))
                except (ValueError, IndexError):
                    continue
        return "", ()

    def start_install(self) -> bool:
        with self._lock:
            if self._running:
                return False
            self._running = True
        self.error = ""
        self.step = "python"
        try:
            os.makedirs(self.base, exist_ok=True)
            open(self.logfile, "w").close()
        except OSError:
            pass
        threading.Thread(target=self._thread, daemon=True).start()
        return True

    def _thread(self) -> None:
        try:
            ok, err = self._do_install()
        except Exception as e:  # noqa: BLE001
            self._log(f"! erro inesperado: {e!r}")
            ok, err = False, "install_failed"
        self.error = "" if ok else err
        self._log("== Pronto ==" if ok else f"== Falhou: {err} ==")
        self._running = False

    def _do_install(self) -> Tuple[bool, str]:
        log = self._log
        self.step = "python"
        py, ver = self._find_python()
        if not py or ver < (3, 8):
            log("Python 3.8+ do sistema não encontrado")
            return False, "no_python"
        log(f"Python: {py} {'.'.join(map(str, ver))}")
        free = self._free(self.base)
        log(f"Espaço livre: {free // 1_000_000} MB")
        if free < MIN_FREE:
            return False, "no_space"
        env = self._env()
        self.step = "pip"
        rc, _ = self._probe([py, "-m", "pip", "--version"], env)
        if rc != 0:
            log("pip não encontrado; baixando o instalador (get-pip.py)")
            getpip = os.path.join(self.base, "get-pip.py")
            try:
                self._fetch(GET_PIP_URL, getpip)
            except Exception as e:  # noqa: BLE001
                log(f"! não consegui baixar o get-pip.py: {e!r}")
                return False, "pip_failed"
            rc = self._stream([py, getpip, "--target", self.boot, "--no-warn-script-location",
                               "--progress-bar", "off"], env, log, 600)
            if rc != 0:
                return False, "pip_failed"
            env = self._env(boot=True)
        pip = [py, "-m", "pip"]
        flags = ["--target", self.site, "--no-warn-script-location", "--progress-bar", "off", "--no-cache-dir"]
        self.step = "packages"
        rc = self._stream(pip + ["install", "--upgrade", *flags, *PKGS], env, log, 1800)
        if rc != 0:
            return False, "install_failed"
        self.step = "opencv"
        rc = self._stream(pip + ["install", "--force-reinstall", "--no-deps", *flags, "opencv-python-headless"],
                          env, log, 900)
        if rc != 0:
            log("aviso: não troquei o OpenCV pela versão sem janelas; seguindo com a instalada")
        self.step = "models"
        rc = self._stream([py, self.worker, "--selftest"], self._env(site=True), log, 900)
        if rc != 0:
            return False, "selftest_failed"
        with open(self.ready_file, "w", encoding="utf-8") as fh:
            json.dump({"python": py, "version": ".".join(map(str, ver)), "at": time.time()}, fh)
        return True, ""

    # ------------------------------------------------------------ leitura
    def read_image(self, image: str) -> Dict[str, Any]:
        ready = self._ready()
        if not ready:
            return {"ok": False, "error": "not_ready"}
        if not image or not os.path.isfile(image):
            return {"ok": False, "error": "no_capture"}
        t0 = time.monotonic()
        try:
            p = self._run([ready["python"], self.worker, "--image", image], capture_output=True, timeout=120,
                          env=self._env(site=True))
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "timeout", "detail": "o OCR demorou mais de 120 s"}
        except (OSError, subprocess.SubprocessError) as e:
            return {"ok": False, "error": "ocr_failed", "detail": str(e)[:300]}
        out = p.stdout.decode("utf-8", "replace")
        for line in reversed(out.splitlines()):
            if line.startswith(MARK):
                try:
                    res = json.loads(line[len(MARK):])
                except ValueError:
                    break
                if res.get("ok"):
                    res["total_ms"] = int((time.monotonic() - t0) * 1000)
                    return res
                return {"ok": False, "error": "ocr_failed", "detail": str(res.get("error", ""))[:300]}
        return {"ok": False, "error": "ocr_failed", "detail": p.stderr.decode("utf-8", "replace")[-300:]}

    def remove(self) -> bool:
        if self._running:
            return False
        shutil.rmtree(self.base, ignore_errors=True)
        self.error = ""
        self.step = ""
        return True

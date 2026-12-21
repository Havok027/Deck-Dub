"""OCR local do Deck-Dub: instala o RapidOCR (ONNX) numa pasta própria, baixa os modelos por idioma
e lê o texto de imagens.

Nada é instalado no SteamOS: tudo vai para <pasta de dados do plugin>/ocr e roda com o Python do
sistema (o Python embutido do Decky não serve para bibliotecas nativas)."""
import json
import os
import shutil
import signal
import subprocess
import threading
import time
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from ocr_server import WorkerProcess, kill_process_group

PKGS = ["rapidocr", "onnxruntime"]
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"
MARK = "@@RESULT@@"
MIN_FREE = 1_500_000_000

# Modelos PP-OCRv5 em ONNX: um detector e um classificador comuns, mais um reconhecedor por família de escrita.
PADDLE = "https://github.com/MeKo-Christian/paddleocr-onnx/releases/download/v1.0.0"
MONKT = "https://huggingface.co/monkt/paddleocr-onnx/resolve/main/languages"
CLS_URL = "https://huggingface.co/SWHL/RapidOCR/resolve/main/PP-OCRv3/ch_ppocr_mobile_v2.0_cls_train.onnx"
SHARED_FILES: List[Tuple[str, str, int]] = [
    (f"{PADDLE}/PP-OCRv5_mobile_det.onnx", "det.onnx", 4_748_769),
    (CLS_URL, "cls.onnx", 581_639),
]
FAMILIES: Dict[str, Dict[str, Any]] = {
    "english": {"label": "English", "files": [
        (f"{MONKT}/english/rec.onnx", "english_rec.onnx", 7_830_888), (f"{MONKT}/english/dict.txt", "english_dict.txt", 1_416)]},
    "ch": {"label": "中文 / 日本語 / English", "files": [
        (f"{PADDLE}/PP-OCRv5_mobile_rec.onnx", "ch_rec.onnx", 16_517_247), (f"{MONKT}/chinese/dict.txt", "ch_dict.txt", 74_012)]},
    "korean": {"label": "한국어", "files": [
        (f"{MONKT}/korean/rec.onnx", "korean_rec.onnx", 13_401_252), (f"{MONKT}/korean/dict.txt", "korean_dict.txt", 47_451)]},
    "latin": {"label": "Latin (PT, ES, FR, DE, IT...)", "files": [
        (f"{MONKT}/latin/rec.onnx", "latin_rec.onnx", 7_862_832), (f"{MONKT}/latin/dict.txt", "latin_dict.txt", 1_634)]},
    "eslav": {"label": "Кириллица (RU, UK...)", "files": [
        (f"{MONKT}/eslav/rec.onnx", "eslav_rec.onnx", 7_870_092), (f"{MONKT}/eslav/dict.txt", "eslav_dict.txt", 1_663)]},
    "greek": {"label": "Ελληνικά", "files": [
        (f"{MONKT}/greek/rec.onnx", "greek_rec.onnx", 7_791_200), (f"{MONKT}/greek/dict.txt", "greek_dict.txt", 1_103)]},
    "thai": {"label": "ไทย", "files": [
        (f"{MONKT}/thai/rec.onnx", "thai_rec.onnx", 7_873_480), (f"{MONKT}/thai/dict.txt", "thai_dict.txt", 1_767)]},
}
# Do mais leve para o mais pesado: serve de ordem de desempate na detecção de idioma.
FAMILY_ORDER = ["english", "latin", "eslav", "greek", "thai", "korean", "ch"]
DEFAULT_FAMILY = "english"

Stream = Callable[[List[str], Dict[str, str], Callable[[str], None], float], int]
Probe = Callable[[List[str], Dict[str, str]], Tuple[int, str]]
Download = Callable[[str, str, int, Callable[[str], None]], None]


def clean_env() -> Dict[str, str]:
    """Ambiente sem as variáveis de Python/bibliotecas que o Decky muda ao empacotar o seu Python."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    orig = env.pop("LD_LIBRARY_PATH_ORIG", None)
    env.pop("LD_LIBRARY_PATH", None)
    if orig:
        env["LD_LIBRARY_PATH"] = orig
    return env


def stream_cmd(cmd: List[str], env: Dict[str, str], log: Callable[[str], None], timeout: float) -> int:
    """Roda o comando e manda cada linha da saída para o log em tempo real."""
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True,
                             errors="replace", bufsize=1, start_new_session=True)
    except OSError as e:
        log(f"! {e}")
        return 127
    def _kill_group() -> None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            p.kill()
    timer = threading.Timer(timeout, _kill_group)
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


def size_ok(path: str, expected: int) -> bool:
    try:
        n = os.path.getsize(path)
    except OSError:
        return False
    return expected * 0.5 <= n <= expected * 2  # pega página de erro salva no lugar do modelo


def download_file(url: str, dest: str, expected: int, log: Callable[[str], None]) -> None:
    """Baixa para .part, confere o tamanho e só então renomeia. Tenta o urllib e, se falhar, o curl."""
    part = dest + ".part"
    log(f"baixando {os.path.basename(dest)} (~{expected // 1000} KB)")
    try:
        from translator import _ssl_context
        req = urllib.request.Request(url, headers={"User-Agent": "Deck-Dub"})
        with urllib.request.urlopen(req, timeout=60, context=_ssl_context()) as r, open(part, "wb") as fh:
            shutil.copyfileobj(r, fh, 65536)
    except Exception as e:  # noqa: BLE001
        log(f"urllib falhou ({repr(e)[:120]}); tentando curl")
        try:
            p = subprocess.run(["curl", "-L", "--fail", "-sS", "--max-time", "600", "-o", part, url],
                               capture_output=True, env=clean_env(), timeout=620)
        except (OSError, subprocess.SubprocessError) as e2:
            raise RuntimeError(f"curl: {e2}")
        if p.returncode != 0:
            raise RuntimeError(f"curl {p.returncode}: {p.stderr.decode('utf-8', 'replace')[:200]}")
    if not size_ok(part, expected):
        size = os.path.getsize(part) if os.path.exists(part) else 0
        try:
            os.remove(part)
        except OSError:
            pass
        raise RuntimeError(f"tamanho inesperado: {size} bytes (esperado ~{expected})")
    os.replace(part, dest)


class ModelStore:
    """Modelos do OCR: detector e classificador comuns + um reconhecedor por família de idioma."""

    def __init__(self, dirpath: str, download: Download = download_file) -> None:
        self.dir = dirpath
        self._download = download

    def files_for(self, family: str) -> List[Tuple[str, str, int]]:
        return SHARED_FILES + list(FAMILIES[family]["files"])

    def _have(self, name: str, size: int) -> bool:
        return size_ok(os.path.join(self.dir, name), size)

    def installed(self, family: str) -> bool:
        return family in FAMILIES and all(self._have(n, s) for _, n, s in self.files_for(family))

    def size_mb(self, family: str) -> float:
        """Quanto falta baixar para esta família (o detector comum conta só se ainda não existir)."""
        missing = [s for _, n, s in self.files_for(family) if not self._have(n, s)]
        return round(sum(missing) / 1_000_000, 1)

    def ensure(self, family: str, log: Callable[[str], None]) -> bool:
        if family not in FAMILIES:
            return False
        os.makedirs(self.dir, exist_ok=True)
        for url, name, size in self.files_for(family):
            if self._have(name, size):
                continue
            ok = False
            for attempt in (1, 2):
                try:
                    self._download(url, os.path.join(self.dir, name), size, log)
                    ok = True
                    break
                except Exception as e:  # noqa: BLE001
                    log(f"! {name}: {e} (tentativa {attempt}/2)")
            if not ok:
                return False
        return True


def crop_args(crop: Any) -> List[str]:
    """Valida o recorte [x, y, w, h] em frações; devolve os argumentos da linha de comando ou []."""
    try:
        x, y, w, h = [float(v) for v in crop]
    except (TypeError, ValueError):
        return []
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1):
        return []
    return ["--crop", f"{x:.4f}", f"{y:.4f}", f"{w:.4f}", f"{h:.4f}"]


class OcrManager:
    def __init__(self, base: str, plugin_dir: str, stream: Stream = stream_cmd, probe: Probe = probe_cmd,
                 fetch: Callable[[str, str], None] = fetch_file,
                 which: Callable[[str], Optional[str]] = shutil.which,
                 free: Callable[[str], int] = lambda p: shutil.disk_usage(p).free,
                 popen: Callable[..., Any] = subprocess.Popen, models: Optional[ModelStore] = None) -> None:
        self.base = base
        self.site = os.path.join(base, "site")
        self.boot = os.path.join(base, "bootstrap")
        self.logfile = os.path.join(base, "install.log")
        self.ready_file = os.path.join(base, "ready.json")
        self.worker = os.path.join(plugin_dir, "ocr_worker.py")
        self.models = models or ModelStore(os.path.join(base, "models"))
        self._stream, self._probe, self._fetch, self._which, self._free, self._popen = stream, probe, fetch, which, free, popen
        self._lock = threading.Lock()
        self._running = False
        self._dl: Dict[str, Any] = {"family": "", "running": False, "error": ""}
        self.step = ""
        self.error = ""
        self._server: Optional[WorkerProcess] = None
        self.server_factory: Callable[..., WorkerProcess] = WorkerProcess
        # Fechar ao desligar/sair do jogo precisa vencer corridas: a trava de
        # servidor impede criar um leitor depois do fechamento, e a época
        # invalida leituras avulsas iniciadas antes dele. Instalação/download
        # usam outros caminhos e não são encerrados aqui.
        self._server_lock = threading.Lock()
        self._server_enabled = True
        self._ocr_epoch = 0
        self._active_workers: set = set()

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
        families = [{"id": f, "label": FAMILIES[f]["label"], "installed": self.models.installed(f),
                    "size_mb": self.models.size_mb(f)} for f in FAMILY_ORDER]
        return {"state": state, "step": self.step, "error": self.error, "log": self._tail(),
                "python": ready.get("python", ""), "families": families, "download": dict(self._dl)}

    # ------------------------------------------------------------ instalação
    def _env(self, boot: bool = False, site: bool = False) -> Dict[str, str]:
        env = clean_env()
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
            if self._running or self._dl["running"]:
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
        if not self.models.ensure(DEFAULT_FAMILY, log):
            return False, "models_failed"
        rc = self._stream([py, self.worker, "selftest", "--models", self.models.dir, "--lang", DEFAULT_FAMILY],
                          self._env(site=True), log, 900)
        if rc != 0:
            return False, "selftest_failed"
        with open(self.ready_file, "w", encoding="utf-8") as fh:
            json.dump({"python": py, "version": ".".join(map(str, ver)), "at": time.time()}, fh)
        return True, ""

    # ------------------------------------------------------------ modelos de outros idiomas
    def install_family(self, family: str) -> bool:
        if family not in FAMILIES:
            return False
        with self._lock:
            if self._running or self._dl["running"]:
                return False
            self._dl = {"family": family, "running": True, "error": ""}
        threading.Thread(target=self._family_thread, args=(family,), daemon=True).start()
        return True

    def _family_thread(self, family: str) -> None:
        ok = False
        try:
            ok = self.models.ensure(family, self._log)
        except Exception as e:  # noqa: BLE001
            self._log(f"! erro inesperado: {e!r}")
        self._log(f"== Modelo {family}: {'pronto' if ok else 'falhou'} ==")
        self._dl = {"family": family, "running": False, "error": "" if ok else "models_failed"}

    # ------------------------------------------------------------ leitura
    @staticmethod
    def _stopped() -> Dict[str, Any]:
        return {"ok": False, "error": "ocr_stopped",
                "detail": "leitor encerrado ao desligar a tradução ou sair do jogo"}

    def _worker(self, args: List[str], timeout: float) -> Dict[str, Any]:
        """Leitura avulsa (manual/guia/diagnóstico) em grupo próprio rastreado.

        Se a tradução for desligada ou o jogo sair durante a leitura, o grupo
        inteiro é encerrado. Um pedido manual novo, iniciado depois, captura a
        época nova e funciona normalmente.
        """
        with self._server_lock:
            epoch = self._ocr_epoch
        ready = self._ready()
        if not ready:
            return {"ok": False, "error": "not_ready"}
        t0 = time.monotonic()
        proc = None
        try:
            proc = self._popen([ready["python"], self.worker, *args],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=self._env(site=True), start_new_session=True)
            with self._server_lock:
                self._active_workers.add(proc)
                stopped = epoch != self._ocr_epoch
            if stopped:
                kill_process_group(proc)
                return self._stopped()
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                kill_process_group(proc)
                try:
                    proc.communicate(timeout=1)
                except Exception:  # noqa: BLE001
                    pass
                with self._server_lock:
                    stopped = epoch != self._ocr_epoch
                if stopped:
                    return self._stopped()
                return {"ok": False, "error": "timeout", "detail": f"o OCR demorou mais de {int(timeout)} s"}
        except (OSError, subprocess.SubprocessError) as e:
            with self._server_lock:
                stopped = epoch != self._ocr_epoch
            if stopped:
                return self._stopped()
            return {"ok": False, "error": "ocr_failed", "detail": str(e)[:300]}
        finally:
            if proc is not None:
                with self._server_lock:
                    self._active_workers.discard(proc)
        with self._server_lock:
            stopped = epoch != self._ocr_epoch
        if stopped:
            return self._stopped()
        out = (stdout or b"").decode("utf-8", "replace")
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
        return {"ok": False, "error": "ocr_failed", "detail": (stderr or b"").decode("utf-8", "replace")[-300:]}

    def read_image(self, image: str, lang: str = DEFAULT_FAMILY, crop: Any = None) -> Dict[str, Any]:
        if not self._ready():
            return {"ok": False, "error": "not_ready"}
        if not image or not os.path.isfile(image):
            return {"ok": False, "error": "no_capture"}
        lang = lang if lang in FAMILIES else DEFAULT_FAMILY
        if not self.models.installed(lang):
            return {"ok": False, "error": "lang_missing"}
        return self._worker(["read", "--image", image, "--models", self.models.dir, "--lang", lang,
                             *crop_args(crop)], 120)

    def detect_regions(self, image: str) -> Dict[str, Any]:
        if not self._ready():
            return {"ok": False, "error": "not_ready"}
        if not image or not os.path.isfile(image):
            return {"ok": False, "error": "no_capture"}
        # 0.7.1: acha todos os lugares com texto lendo a tela; sem o modelo de inglês, cai na detecção pela cor
        if self.models.installed(DEFAULT_FAMILY):
            return self._worker(["find", "--image", image, "--models", self.models.dir, "--max", "12"], 120)
        return self._worker(["detect", "--image", image], 60)

    def detect_language(self, image: str, crop: Any = None) -> Dict[str, Any]:
        if not self._ready():
            return {"ok": False, "error": "not_ready"}
        if not image or not os.path.isfile(image):
            return {"ok": False, "error": "no_capture"}
        fams = [f for f in FAMILY_ORDER if self.models.installed(f)]
        if len(fams) < 2:
            return {"ok": False, "error": "few_langs"}
        return self._worker(["langs", "--image", image, "--models", self.models.dir, "--families", ",".join(fams),
                             *crop_args(crop)], 180)

    # ------------------------------------------------------------ leitor persistente
    def enable_server(self) -> None:
        """Autoriza o leitor persistente a subir sob demanda.

        Chamado ao ligar a tradução e em usos manuais explícitos da tela/região.
        Não inicia processo nenhum: o OCR só sobe na primeira leitura.
        """
        with self._server_lock:
            self._server_enabled = True

    def _srv(self) -> Optional[Tuple[WorkerProcess, int]]:
        ready = self._ready()
        if not ready:
            return None
        with self._server_lock:
            if not self._server_enabled:
                return None
            if self._server is None:
                self._server = self.server_factory([ready["python"], self.worker, "serve", "--threads", "2"],
                                                   env=self._env(site=True))
            return self._server, self._server.epoch()

    def _checked(self, image: str, lang: str) -> Optional[Dict[str, Any]]:
        if not self._ready():
            return {"ok": False, "error": "not_ready"}
        if not image or not os.path.isfile(image):
            return {"ok": False, "error": "no_capture"}
        if lang not in FAMILIES or not self.models.installed(lang):
            return {"ok": False, "error": "lang_missing"}
        return None

    def _request_server(self, req: Dict[str, Any]) -> Dict[str, Any]:
        srv = self._srv()
        if srv is None:
            # _checked já validou prontidão/modelo; aqui é o fechamento ao
            # desligar/sair do jogo vencendo um ciclo destacado.
            return self._stopped()
        server, epoch = srv
        return server.request(req, 45, epoch=epoch)

    def scan_image(self, image: str, key: str, lang: str = DEFAULT_FAMILY, crop: Any = None) -> Dict[str, Any]:
        """Lê só se a área mudou e parou de mudar. `crop` só é usado se a imagem for a tela inteira."""
        bad = self._checked(image, lang)
        if bad:
            return bad
        req: Dict[str, Any] = {"cmd": "scan", "image": image, "key": key, "lang": lang, "models": self.models.dir}
        if crop_args(crop):
            req["crop"] = [float(v) for v in crop]
        return self._request_server(req)

    def read_fast(self, image: str, lang: str = DEFAULT_FAMILY, crop: Any = None) -> Dict[str, Any]:
        bad = self._checked(image, lang)
        if bad:
            return bad
        req: Dict[str, Any] = {"cmd": "read", "image": image, "lang": lang, "models": self.models.dir}
        if crop_args(crop):
            req["crop"] = [float(v) for v in crop]
        return self._request_server(req)

    def server_info(self) -> Dict[str, Any]:
        with self._server_lock:
            srv = self._server
        return {"alive": bool(srv and srv.alive()), "starts": srv.starts if srv else 0}

    def idle_check(self) -> None:
        with self._server_lock:
            srv = self._server
        if srv:
            srv.idle_check()

    def shutdown_server(self) -> None:
        """Fecha todos os processos de leitura OCR, sem tocar instalação/download.

        Idempotente e limitado: primeiro fecha a porta para novos leitores e
        invalida pedidos antigos; depois mata o persistente e as leituras
        avulsas ativas, sempre pelo grupo inteiro. Um uso manual/ligar posterior
        reabre sob demanda.
        """
        with self._server_lock:
            self._server_enabled = False
            self._ocr_epoch += 1
            srv, self._server = self._server, None
            active = list(self._active_workers)
        if srv is not None:
            srv.close()
        for proc in active:
            kill_process_group(proc)

    def remove(self) -> bool:
        self.shutdown_server()
        if self._running or self._dl["running"]:
            return False
        shutil.rmtree(self.base, ignore_errors=True)
        self.error = ""
        self.step = ""
        self._dl = {"family": "", "running": False, "error": ""}
        return True

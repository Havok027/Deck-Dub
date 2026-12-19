import asyncio
import json
import os
import sys
import tempfile
import time
from typing import Any, Dict, List, Set

import decky  # type: ignore

_HERE = getattr(decky, "DECKY_PLUGIN_DIR", None) or os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
_VENDOR = os.path.join(_HERE, "py_modules", "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

from capture import capture_frame, diagnose, preview_data_url  # noqa: E402
from ocr import OcrManager  # noqa: E402
from regions import RegionStore  # noqa: E402
from translator import DEFAULTS, GEMINI_MODELS, SCHEMA, cooldown_restore, cooldown_snapshot, public_view, sanitize  # noqa: E402
from translator import translate as run_translate  # noqa: E402

SETTINGS_FILE = "settings.json"
HEALTH_FILE = "health.json"
TEST_SAMPLE = "Press any button to continue."


class Plugin:
    _capturing = False
    _last: Dict[str, Any] = {}
    _tasks: Set[Any] = set()
    _ocr: Any = None

    # Cada método async vira um callable no front (nome idêntico).
    async def ping(self) -> Dict[str, Any]:
        return {"ok": True, "version": getattr(decky, "DECKY_PLUGIN_VERSION", "")}

    async def get_settings(self) -> Dict[str, Any]:
        return public_view(self._load())

    async def get_models(self) -> List[str]:
        return list(GEMINI_MODELS)

    async def set_settings(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        data = self._load()
        data.update(sanitize(patch))
        self._save(data)
        return public_view(data)

    async def translate(self, text: str) -> Dict[str, Any]:
        return await self._run(str(text))

    async def test_translation(self) -> Dict[str, Any]:
        return await self._run(TEST_SAMPLE)

    async def diagnose_capture(self) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(diagnose)

    async def capture_now(self, delay: int = 5) -> Dict[str, Any]:
        """Espera `delay` s (tempo de voltar ao jogo), tira a foto e avisa com o evento capture_done."""
        if Plugin._capturing:
            return {"started": False, "error": "busy"}
        delay = max(0, min(30, int(delay)))
        Plugin._capturing = True
        task = asyncio.create_task(self._capture_job(delay))
        Plugin._tasks.add(task)
        task.add_done_callback(Plugin._tasks.discard)
        return {"started": True, "delay": delay}

    async def get_last_capture(self) -> Dict[str, Any]:
        return {"has": True, **Plugin._last} if Plugin._last else {"has": False}

    def _runtime_base(self) -> str:
        return getattr(decky, "DECKY_PLUGIN_RUNTIME_DIR", "") or tempfile.gettempdir()

    def _ocr_mgr(self) -> OcrManager:
        if Plugin._ocr is None:
            Plugin._ocr = OcrManager(os.path.join(self._runtime_base(), "ocr"), _HERE)
        return Plugin._ocr

    async def ocr_status(self) -> Dict[str, Any]:
        return self._ocr_mgr().status()

    async def ocr_install(self) -> Dict[str, Any]:
        return {"started": self._ocr_mgr().start_install()}

    async def ocr_remove(self) -> Dict[str, Any]:
        return {"removed": self._ocr_mgr().remove()}

    def _last_image(self) -> str:
        return str(Plugin._last.get("file", "")) if Plugin._last.get("ok") else ""

    async def ocr_read(self, lang: str = "english", crop: Any = None) -> Dict[str, Any]:
        """Lê o texto da última captura (ou só de um recorte [x, y, w, h] em frações) no idioma pedido."""
        res = await asyncio.to_thread(self._ocr_mgr().read_image, self._last_image(), str(lang), crop)
        if res.get("ok"):
            decky.logger.info(f"OCR ({lang}) leu {len(res.get('lines', []))} linhas em {res.get('ms')} ms")
        else:
            decky.logger.warning(f"OCR falhou: {res.get('error')} {res.get('detail', '')}")
        return res

    async def ocr_detect_regions(self) -> Dict[str, Any]:
        """Sugere retângulos de legenda a partir da última captura (texto claro com contorno escuro)."""
        return await asyncio.to_thread(self._ocr_mgr().detect_regions, self._last_image())

    async def ocr_detect_lang(self, crop: Any = None) -> Dict[str, Any]:
        """Descobre qual modelo instalado lê melhor a região."""
        return await asyncio.to_thread(self._ocr_mgr().detect_language, self._last_image(), crop)

    async def ocr_install_family(self, family: str) -> Dict[str, Any]:
        return {"started": self._ocr_mgr().install_family(str(family))}

    def _regions(self) -> RegionStore:
        return RegionStore(os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "regions.json"))

    async def get_regions(self, key: str = "default") -> Dict[str, Any]:
        return self._regions().get(key)

    async def save_regions(self, key: str, name: str, regions: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self._regions().put(key, name, regions)

    async def _capture_job(self, delay: int) -> None:
        res: Dict[str, Any]
        try:
            await asyncio.sleep(delay)
            res = await asyncio.to_thread(capture_frame, self._capture_dir())
            if res.get("ok"):
                res["preview"] = await asyncio.to_thread(preview_data_url, res["file"])
        except Exception as e:  # noqa: BLE001
            decky.logger.error(f"captura falhou: {e!r}")
            res = {"ok": False, "error": "gst_failed", "detail": repr(e)[:200], "ms": 0}
        finally:
            Plugin._capturing = False
        res["at"] = time.time()
        Plugin._last = res
        if res.get("ok"):
            decky.logger.info(f"captura ok {res.get('w')}x{res.get('h')} em {res.get('ms')} ms via {res.get('method')}")
        else:
            decky.logger.warning(f"captura falhou: {res.get('error')} {res.get('detail', '')}")
        await decky.emit("capture_done", bool(res.get("ok")), int(res.get("ms", 0)), str(res.get("error", "")))

    def _capture_dir(self) -> str:
        return os.path.join(self._runtime_base(), "capture")

    async def _run(self, text: str) -> Dict[str, Any]:
        res = await asyncio.to_thread(run_translate, text, self._load())
        self._save_health()
        if res.get("ok"):
            decky.logger.info(f"traduzido via {res.get('service')}/{res.get('model')} em {res.get('ms')} ms")
        else:
            decky.logger.warning(f"tradução falhou: {res.get('error')} {res.get('detail', '')}")
        return res

    def _path(self) -> str:
        return os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, SETTINGS_FILE)

    def _load(self) -> Dict[str, Any]:
        try:
            with open(self._path(), encoding="utf-8") as fh:
                stored = json.load(fh)
        except (OSError, ValueError):
            stored = {}
        if isinstance(stored, dict) and stored.get("schema") != SCHEMA:
            # Versão antiga: o modelo padrão antigo dá lugar ao modo automático.
            stored = {k: v for k, v in stored.items() if k != "gemini_model"}
        return {**DEFAULTS, **sanitize(stored)}

    def _save(self, data: Dict[str, Any]) -> None:
        path = self._path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, path)

    def _health_path(self) -> str:
        return os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, HEALTH_FILE)

    def _save_health(self) -> None:
        """Guarda quais modelos estão descansando, para não repetir a espera depois de reiniciar."""
        try:
            os.makedirs(decky.DECKY_PLUGIN_SETTINGS_DIR, exist_ok=True)
            with open(self._health_path(), "w", encoding="utf-8") as fh:
                json.dump(cooldown_snapshot(), fh)
        except OSError:
            pass

    async def _main(self):
        try:
            with open(self._health_path(), encoding="utf-8") as fh:
                cooldown_restore(json.load(fh))
        except (OSError, ValueError):
            pass
        decky.logger.info("Deck-Dub iniciado")

    async def _unload(self):
        decky.logger.info("Deck-Dub encerrado")

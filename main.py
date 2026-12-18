import asyncio
import json
import os
import sys
from typing import Any, Dict, List

import decky  # type: ignore

_HERE = getattr(decky, "DECKY_PLUGIN_DIR", None) or os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
_VENDOR = os.path.join(_HERE, "py_modules", "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

from translator import DEFAULTS, GEMINI_MODELS, SCHEMA, public_view, sanitize  # noqa: E402
from translator import translate as run_translate  # noqa: E402

SETTINGS_FILE = "settings.json"
TEST_SAMPLE = "Press any button to continue."


class Plugin:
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

    async def _run(self, text: str) -> Dict[str, Any]:
        res = await asyncio.to_thread(run_translate, text, self._load())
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

    async def _main(self):
        decky.logger.info("Deck-Dub iniciado")

    async def _unload(self):
        decky.logger.info("Deck-Dub encerrado")

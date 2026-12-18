import os
import sys
from typing import Any, Dict

import decky  # type: ignore

_HERE = getattr(decky, "DECKY_PLUGIN_DIR", None) or os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
_VENDOR = os.path.join(_HERE, "py_modules", "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

SETTINGS_FILE = "settings.json"
DEFAULTS: Dict[str, Any] = {"target_lang": "pt-BR"}


class Plugin:
    # Cada método async vira um callable no front (nome idêntico).
    async def ping(self) -> Dict[str, Any]:
        return {"ok": True, "version": getattr(decky, "DECKY_PLUGIN_VERSION", "")}

    async def get_setting(self, key: str, default: Any = None) -> Any:
        return self._read().get(key, DEFAULTS.get(key, default))

    async def set_setting(self, key: str, value: Any) -> bool:
        import json

        data = self._read()
        data[key] = value
        path = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, SETTINGS_FILE)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        return True

    def _read(self) -> Dict[str, Any]:
        import json

        path = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, SETTINGS_FILE)
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {}

    async def _main(self):
        decky.logger.info("Deck-Dub iniciado")

    async def _unload(self):
        decky.logger.info("Deck-Dub encerrado")

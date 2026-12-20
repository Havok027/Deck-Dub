"""Regiões da tela onde o OCR atua, salvas por jogo, com limites de consumo.

As coordenadas são frações (0 a 1) da tela. Desde a 0.8.3 não há modo manual: toda região
salva é automática (perfis antigos com "manual" são migrados na leitura) e deve ficar rente
ao texto. Custo estimado = área (% da tela) x 2 / intervalo (s)."""
import json
import os
import re
from typing import Any, Dict, List, Tuple

from ocr import DEFAULT_FAMILY, FAMILIES

LIMITS: Dict[str, Any] = {
    "max_regions": 12,
    "max_auto": 12,
    "budget": 60,
    "min_interval": 1,
    "max_interval": 10,
    "min_size": 0.015,
    "fullscreen_area": 0.6,
    "pause_battery": 15,
}
_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{1,24}$")


def _num(v: Any, lo: float, hi: float, default: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, f))


def cost(r: Dict[str, Any]) -> int:
    if not r["enabled"]:
        return 0
    return int(round(r["w"] * r["h"] * 100 * 2 / r["interval"]))


def clean_region(raw: Any, index: int) -> Dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    m = LIMITS["min_size"]
    x = _num(raw.get("x"), 0.0, 1.0 - m, 0.1)
    y = _num(raw.get("y"), 0.0, 1.0 - m, 0.75)
    w = _num(raw.get("w"), m, 1.0, 0.8)
    h = _num(raw.get("h"), m, 1.0, 0.15)
    w, h = min(w, 1.0 - x), min(h, 1.0 - y)
    rid = str(raw.get("id", ""))[:24]
    lang = raw.get("lang")
    return {
        "id": rid if _KEY_RE.match(rid) else f"r{index + 1}",
        "name": str(raw.get("name", ""))[:40],
        "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4),
        "lang": lang if lang in FAMILIES else DEFAULT_FAMILY,
        "mode": "auto",  # 0.8.3: sem modo manual; perfil antigo é migrado
        "interval": int(_num(raw.get("interval"), LIMITS["min_interval"], LIMITS["max_interval"], 2)),
        "enabled": raw.get("enabled") is not False,
    }


def sanitize(regions: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Valida as regiões e aplica os limites. Devolve (regiões, avisos)."""
    warnings: List[str] = []
    items = regions if isinstance(regions, list) else []
    out = [clean_region(r, i) for i, r in enumerate(items[:50])]
    seen = set()
    for i, r in enumerate(out):  # ids repetidos viram novos
        while r["id"] in seen:
            r["id"] = f"r{i + 1}x{len(seen)}"
        seen.add(r["id"])
    if len(out) > LIMITS["max_regions"]:
        out = out[:LIMITS["max_regions"]]
        warnings.append("max_regions")
    for r in out:
        if r["w"] * r["h"] >= LIMITS["fullscreen_area"] and r["enabled"]:
            # Tela cheia automática gastaria demais e juntaria textos distantes: desliga e avisa.
            # O caminho certo é "Achar textos", que cria regiões rentes a cada escrita.
            r["enabled"] = False
            warnings.append("fullscreen_disabled")
    # Sem modo manual para rebaixar: se o custo passar do teto, espaça a verificação
    # das regiões mais caras (intervalo maior) até caber ou chegar ao intervalo máximo.
    while sum(cost(r) for r in out) > LIMITS["budget"]:
        cand = [r for r in out if cost(r) > 0 and r["interval"] < LIMITS["max_interval"]]
        if not cand:
            break
        worst = max(cand, key=cost)
        worst["interval"] += 1
        if "budget" not in warnings:
            warnings.append("budget")
    return out, sorted(set(warnings), key=warnings.index)


def summary(key: str, name: str, regions: List[Dict[str, Any]], warnings: List[str]) -> Dict[str, Any]:
    per = {r["id"]: cost(r) for r in regions}
    return {"key": key, "name": name, "regions": regions, "warnings": warnings,
            "cost": {"total": sum(per.values()), "budget": LIMITS["budget"], "per": per}, "limits": dict(LIMITS)}


class RegionStore:
    def __init__(self, path: str) -> None:
        self.path = path

    def _read(self) -> Dict[str, Any]:
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) and isinstance(data.get("profiles"), dict) else {"profiles": {}}
        except (OSError, ValueError):
            return {"profiles": {}}

    @staticmethod
    def _key(key: Any) -> str:
        k = str(key or "default")
        return k if _KEY_RE.match(k) else "default"

    def get(self, key: Any) -> Dict[str, Any]:
        k = self._key(key)
        prof = self._read()["profiles"].get(k) or {}
        regions, warnings = sanitize(prof.get("regions", []))
        return summary(k, str(prof.get("name", "")), regions, warnings)

    def put(self, key: Any, name: Any, regions: Any) -> Dict[str, Any]:
        k = self._key(key)
        clean, warnings = sanitize(regions)
        data = self._read()
        data["profiles"][k] = {"name": str(name or "")[:80], "regions": clean}
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, self.path)
        return summary(k, data["profiles"][k]["name"], clean, warnings)

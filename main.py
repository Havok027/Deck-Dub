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

from auto import FULL_REGION, AutoRunner, Deps, TranslationCache, clean_panel_settings, read_battery  # noqa: E402
from capture import capture_frame, capture_region, diagnose, preview_data_url  # noqa: E402
from inputdev import (  # noqa: E402
    HotkeyMonitor,
    buttons_from_evdev_codes,
    buttons_from_mask,
    clean_buttons,
    sanitize_shortcut,
    shortcut_supported,
)
from mango import discover as mango_discover  # noqa: E402
from ocr import OcrManager  # noqa: E402
from overlay import HELPER, Helper, OverlayController, style_from_settings  # noqa: E402
from regions import LIMITS, RegionStore  # noqa: E402
from screen import ScreenDeps, translate_screen  # noqa: E402
from translator import DEFAULTS, GEMINI_MODELS, SCHEMA, cooldown_restore, cooldown_snapshot, public_view, sanitize  # noqa: E402
from translator import translate as run_translate  # noqa: E402

SETTINGS_FILE = "settings.json"
HEALTH_FILE = "health.json"
TEST_SAMPLE = "Press any button to continue."


class Plugin:
    _capturing = False
    _capture_token = 0
    _capture_started = 0.0
    _capture_delay = 0
    _capture_task: Any = None
    _capture_suspend = False
    _last: Dict[str, Any] = {}
    _tasks: Set[Any] = set()
    _ocr: Any = None
    _auto: Any = None
    _cache: Any = None
    _loop: Any = None
    _screen: Any = (0, 0)
    _shots = 0
    _screening = False
    _screen_res: Dict[str, Any] = {}
    _ovl: Any = None
    _inp: Any = None
    _exit_pending = ""  # jogo saiu durante o Ligando…: desliga ao concluir (0.8.9.1)
    _shortcut_recording_until = 0.0
    _shortcut_last_toggle: Any = None  # (origem, instante monotônico)
    _last_app_key = "default"
    _last_app_name = ""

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
        # Painel do QAM (0.8.6): estilo redesenha já (sem retraduzir) e modo/tempo
        # de captura valem do próximo ciclo, sem reiniciar o automático.
        self._overlay().set_style(style_from_settings(data))
        if Plugin._auto is not None and Plugin._auto.running:
            Plugin._auto.refresh_regions()
            if "ocr_language" in patch or "mode" in patch:
                Plugin._auto.force_read()  # idioma/modo novo: relê já, sem esperar o ciclo
        return public_view(data)

    async def translate(self, text: str) -> Dict[str, Any]:
        return await self._run(str(text))

    async def test_translation(self) -> Dict[str, Any]:
        return await self._run(TEST_SAMPLE)

    async def diagnose_capture(self) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(diagnose)

    async def capture_now(self, delay: int = 5) -> Dict[str, Any]:
        """Espera `delay` s (tempo de voltar ao jogo), tira a foto e avisa com capture_done.

        0.8.8: job com token + watchdog. Se uma captura passar do prazo
        (contagem + orçamento + folga), ela é considerada travada: é cancelada
        e uma nova pode começar — nunca mais "já existe uma captura em
        andamento" para sempre, como no teste da 0.8.7."""
        delay = max(0, min(30, int(delay)))
        if Plugin._capturing:
            age = time.monotonic() - Plugin._capture_started
            limit = Plugin._capture_delay + 25
            if age < limit:
                return {"started": False, "error": "busy", "retry_in": max(1, int(limit - age))}
            decky.logger.warning(f"captura travada há {age:.0f} s: cancelando e liberando")
            if Plugin._capture_task is not None:
                Plugin._capture_task.cancel()
            Plugin._capturing = False
            Plugin._capture_suspend = False
            self._sync_suspension()
        Plugin._capture_token += 1
        Plugin._capturing = True
        Plugin._capture_started = time.monotonic()
        Plugin._capture_delay = delay
        task = asyncio.create_task(self._capture_job(delay, Plugin._capture_token))
        Plugin._capture_task = task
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
        out = self._regions().put(key, name, regions)
        # Geometria mudou: limpa as boxes antigas e força leitura nova com as regiões novas.
        self._overlay().on_regions_saved(out["regions"])
        if Plugin._auto is not None and Plugin._auto.running:
            Plugin._auto.refresh_regions()
            Plugin._auto.force_read()
        return out

    # ------------------------------------------------------------ tradução automática
    def _auto_dir(self) -> str:
        return os.path.join(self._runtime_base(), "auto")

    def _auto_capture(self, crop: Any) -> Dict[str, Any]:
        """Foto só do recorte. Sem o tamanho da tela (ou sem o videocrop), tira a foto inteira e o leitor recorta."""
        d = self._auto_dir()
        Plugin._shots += 1
        if Plugin._shots % 100 == 0:
            Plugin._screen = (0, 0)  # de tempos em tempos confere se a resolução do jogo mudou
        if not Plugin._screen[0]:
            full = capture_frame(d)
            if not full.get("ok"):
                return full
            Plugin._screen = (int(full.get("w", 0)), int(full.get("h", 0)))
            if crop is None or not Plugin._screen[0]:
                return {"ok": True, "file": full["file"], "crop": crop, "rect_space": "screen"}
        # Tela inteira (Automático) sem reduzir: a 2ª passada em quadrantes
        # precisa do detalhe original do texto pequeno (0.8.9.1).
        try:
            full = bool(crop) and float(crop[2]) >= 0.95 and float(crop[3]) >= 0.95
        except (TypeError, ValueError, IndexError):
            full = False
        res = capture_region(d, crop, Plugin._screen, max_w=None if full else 1280)
        if res.get("ok"):
            return res
        full = capture_frame(d)
        if full.get("ok"):
            Plugin._screen = (int(full.get("w", 0)) or Plugin._screen[0], int(full.get("h", 0)) or Plugin._screen[1])
            return {"ok": True, "file": full["file"], "crop": crop, "rect_space": "screen"}
        return full

    def _auto_translate(self, text: str) -> Dict[str, Any]:
        res = run_translate(text, self._load())
        self._save_health()
        if res.get("ok"):
            decky.logger.info(f"auto: traduzido via {res.get('service')}/{res.get('model')} em {res.get('ms')} ms")
        else:
            decky.logger.warning(f"auto: tradução falhou: {res.get('error')} {res.get('detail', '')}")
        return res

    def _overlay(self) -> OverlayController:
        if Plugin._ovl is None:
            Plugin._ovl = OverlayController(os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "overlay.json"),
                                            Helper(os.path.join(_HERE, HELPER)), self._emit_json)
            Plugin._ovl.set_style(style_from_settings(self._load()))
        return Plugin._ovl

    def _emit_json(self, name: str, payload: Dict[str, Any]) -> None:
        loop = Plugin._loop
        if loop is None:
            return
        try:
            asyncio.run_coroutine_threadsafe(decky.emit(name, json.dumps(payload, ensure_ascii=False)), loop)
        except Exception:  # noqa: BLE001
            pass

    def _auto_emit(self, name: str, payload: Dict[str, Any]) -> None:
        if name == "auto_translation":
            decky.logger.info(f"auto: região {payload.get('region')} com {len(payload.get('items', []))} box(es) "
                              f"traduzida(s) separadamente; overlay fase {self._overlay().phase}")
        try:
            self._overlay().on_event(name, payload)  # só texto, sem rede: não gasta tokens
        except Exception as e:  # noqa: BLE001
            decky.logger.warning(f"overlay falhou: {e!r}")
        loop = Plugin._loop
        if loop is None:
            return
        try:
            asyncio.run_coroutine_threadsafe(decky.emit(name, json.dumps(payload, ensure_ascii=False)), loop)
        except Exception:  # noqa: BLE001
            pass

    def _auto_runner(self) -> AutoRunner:
        if Plugin._auto is None:
            Plugin._cache = TranslationCache(os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "cache.json"))
            Plugin._cache.load()
            mgr = self._ocr_mgr()
            deps = Deps(
                capture=self._auto_capture,
                scan=lambda img, key, lang, crop: mgr.scan_image(img, key, lang, crop),
                read=lambda img, lang, crop: mgr.read_fast(img, lang, crop),
                translate=self._auto_translate,
                regions=lambda key: self._regions().get(key)["regions"],
                battery=read_battery,
                emit=self._auto_emit,
                settings=self._load,
            )
            Plugin._auto = AutoRunner(deps, Plugin._cache, pause_pct=int(LIMITS["pause_battery"]))
        return Plugin._auto

    async def auto_start(self, key: str = "default", name: str = "") -> Dict[str, Any]:
        runner = self._auto_runner()
        if not runner.begin_transition("starting"):
            # Já ligando/desligando: ignora (não enfileira) — apertar de novo
            # não alterna o estado (0.8.9.1).
            return {"ok": True, "started": False, "ignored": True, "transition": getattr(runner, "transition", "")}
        runner.key = str(key)  # já vale p/ saída do jogo durante o Ligando…
        Plugin._last_app_key, Plugin._last_app_name = str(key), str(name)
        try:
            if self._ocr_mgr().status()["state"] != "ready":
                return {"ok": False, "error": "not_ready"}
            regs = [r for r in self._regions().get(key)["regions"] if r["enabled"]]
            mode, _capture, lang = clean_panel_settings(self._load())
            if mode == "auto":
                fam = next((f for f in self._ocr_mgr().status()["families"] if f["id"] == lang), None)
                if fam is not None and not fam["installed"]:
                    # Idioma escolhido sem modelo baixado: erro claro no painel, sem
                    # ligar um ciclo que só falharia (o download é pelo seletor).
                    return {"ok": False, "error": "lang_missing"}
            if mode == "manual" and not regs:
                # Manual = regiões fixas: sem área marcada não há o que ler.
                return {"ok": False, "error": "no_auto_regions"}
            if mode == "auto":
                regs = [dict(FULL_REGION)]  # Automático sempre tela inteira (0.8.9.1)
            Plugin._loop = asyncio.get_running_loop()
            Plugin._screen = (0, 0)  # o jogo pode ter mudado de resolução: aprende de novo na primeira foto
            self._ocr_mgr().enable_server()  # reabre sob demanda após desligar/sair do jogo (0.9.0)
            started = self._auto_runner().start(str(key))
            # Ligado a partir do painel: fica suspenso/oculto até o QAM fechar.
            Plugin._auto.set_suspended(self._overlay().hidden or Plugin._capture_suspend)
            if started or not self._overlay().auto or self._overlay().phase == "off":
                # Também religa a exibição se o ciclo já rodava mas o overlay caiu
                # (na 0.8.8 um AttributeError aqui derrubava o ligar e nenhuma box
                # aparecia; agora a falha é registrada e o botão não quebra).
                try:
                    self._overlay().on_auto_start(regs)  # helper em 2º plano: não espera (0.8.8)
                except Exception as e:  # noqa: BLE001
                    decky.logger.error(f"overlay não ligou: {e!r}")
                ovl = self._overlay()
                decky.logger.info(f"overlay fase {ovl.phase} {ovl.helper.error}".strip())
                if ovl.phase == "A":
                    decky.logger.warning(
                        "overlay na Fase A: a tradução só aparece com o QAM/menu aberto; "
                        f"tentando a Fase B de novo em seguida (erro do helper: {ovl.helper.error or '?'})")
            decky.logger.info(f"tradução automática {'ligada' if started else 'já estava ligada'} ({key})")
            result = {"ok": True, "started": started}

        finally:
            runner.end_transition("starting")
            if Plugin._exit_pending and not runner.running \
                    and runner.key in (Plugin._exit_pending, "default"):
                # Saiu durante o Ligando… e o ligar falhou: tradutor continua
                # desligado e nenhum OCR pode restar consumindo.
                Plugin._exit_pending = ""
                await self._shutdown_ocr()
        if Plugin._exit_pending and Plugin._auto is not None and Plugin._auto.running \
                and Plugin._auto.key in (Plugin._exit_pending, "default"):
            app, Plugin._exit_pending = Plugin._exit_pending, ""
            await self._stop_auto(f"saiu do jogo {app} durante o ligar")
        return result

    async def _shutdown_ocr(self) -> None:
        """Fecha o OCR sem travar o painel e sem criar gerente só para fechar."""
        mgr = Plugin._ocr
        if mgr is None:
            return
        try:
            await asyncio.to_thread(mgr.shutdown_server)
        except Exception as e:  # noqa: BLE001 - desligar nunca pode travar o painel
            decky.logger.warning(f"fechar OCR ao desligar falhou: {e!r}")

    async def _stop_auto(self, reason: str) -> bool:
        runner = Plugin._auto
        if runner is None or not runner.running:
            if Plugin._ovl is not None and Plugin._ovl.auto:
                Plugin._ovl.on_auto_stop()  # limpa boxes/helper mesmo sem ciclo
            # Mesmo já desligado, pode haver OCR vivo de uso anterior/manual:
            # desligar ou sair do jogo limpa para não restar consumo (0.9.0).
            await self._shutdown_ocr()
            return False
        if not runner.begin_transition("stopping"):
            return False  # já em transição: ignora, não enfileira (0.8.9.1)
        try:
            # Fechar o OCR primeiro acorda um ciclo preso numa leitura e fecha
            # a porta para um ciclo destacado recriar o processo depois.
            await self._shutdown_ocr()
            try:
                await asyncio.to_thread(runner.stop)  # join curto (1,2 s) mesmo com ciclo preso
            except Exception as e:  # noqa: BLE001
                decky.logger.warning(f"parar ciclo ao desligar falhou: {e!r}")
            try:
                self._overlay().on_auto_stop()  # limpa boxes, helper e composição
            except Exception as e:  # noqa: BLE001
                decky.logger.warning(f"limpar overlay ao desligar falhou: {e!r}")
        finally:
            runner.end_transition("stopping")
        decky.logger.info(f"tradução automática desligada ({reason}); OCR fechado")
        return True

    async def auto_stop(self) -> Dict[str, Any]:
        runner = Plugin._auto
        if runner is not None and getattr(runner, "transition", ""):
            return {"ok": True, "ignored": True, "transition": getattr(runner, "transition", "")}
        stopped = await self._stop_auto("botão/atalho")
        return {"ok": True, "stopped": stopped}

    async def game_exited(self, appid: str = "") -> Dict[str, Any]:
        """O jogo saiu/trocou (front avisa): desativa o tradutor e fecha o OCR (0.9.0).

        Com o tradutor ligado, só desliga se o app que saiu é o dele — fechar
        uma ferramenta/outro app com o jogo aberto não desliga nada. Ligado sem
        jogo (chave "default"), sair de qualquer jogo desativa. Com o tradutor
        já desligado, sair de um jogo também limpa um OCR que tenha restado de
        uso anterior. Fechar o QAM, suspender ou trocar de aba não passa por aqui.
        """
        app = str(appid or "")
        if Plugin._auto is not None and getattr(Plugin._auto, "transition", "") == "starting" and app \
                and Plugin._auto.key in (app, "default"):
            Plugin._exit_pending = app  # desliga assim que o ligar concluir
            return {"ok": True, "stopped": False, "pending": True}
        if not app:
            return {"ok": True, "stopped": False}
        if Plugin._auto is not None and Plugin._auto.running \
                and Plugin._auto.key not in (app, "default"):
            return {"ok": True, "stopped": False}
        stopped = await self._stop_auto(f"saiu do jogo {app}")
        return {"ok": True, "stopped": stopped}

    async def auto_status(self) -> Dict[str, Any]:
        st = self._auto_runner().status()
        st["ocr_server"] = self._ocr_mgr().server_info()
        view = self._overlay().view()
        st["overlay"] = {"phase": view["phase"], "boxes": view["boxes"],
                         "helper_error": view["helper_error"], "qam_open": view["qam_open"]}
        return st

    async def translate_region_now(self, key: str, region_id: str) -> Dict[str, Any]:
        """Leitura imediata de uma região (diagnóstico): foto, OCR e tradução box a box."""
        regs = self._regions().get(key)["regions"]
        r = next((x for x in regs if x["id"] == region_id), None)
        if r is None:
            return {"ok": False, "error": "unknown"}
        if self._ocr_mgr().status()["state"] != "ready":
            return {"ok": False, "error": "not_ready"}
        Plugin._loop = asyncio.get_running_loop()
        Plugin._screen = (0, 0)
        self._ocr_mgr().enable_server()  # uso manual explícito após desligar/sair do jogo
        return await asyncio.to_thread(self._auto_runner().once, str(key), r)

    # ------------------------------------------------------------ tradução da tela congelada (0.8.0)
    def _screen_deps(self, key: str) -> ScreenDeps:
        self._auto_runner()  # garante o cache de traduções
        mgr = self._ocr_mgr()
        return ScreenDeps(
            capture=lambda: capture_frame(os.path.join(self._runtime_base(), "screen")),
            regions=lambda: self._regions().get(key)["regions"],
            read=lambda img, lang, crop: mgr.read_fast(img, lang, crop),
            translate=self._auto_translate,
            cache=Plugin._cache,
            preview=lambda f: preview_data_url(f, width=1280, name="screen.jpg"),
        )

    async def screen_translate(self, key: str = "default", name: str = "", delay: int = 0) -> Dict[str, Any]:
        """Espera `delay` s (tempo de fechar o menu), tira a foto, lê as áreas, traduz e avisa com screen_done."""
        if Plugin._screening:
            return {"started": False, "error": "busy"}
        if self._ocr_mgr().status()["state"] != "ready":
            return {"started": False, "error": "not_ready"}
        delay = max(0, min(15, int(delay)))
        Plugin._screening = True
        Plugin._loop = asyncio.get_running_loop()
        self._ocr_mgr().enable_server()  # uso manual explícito após desligar/sair do jogo
        task = asyncio.create_task(self._screen_job(str(key), delay))
        Plugin._tasks.add(task)
        task.add_done_callback(Plugin._tasks.discard)
        return {"started": True, "delay": delay}

    async def _screen_job(self, key: str, delay: int) -> None:
        res: Dict[str, Any]
        try:
            await asyncio.sleep(delay)
            res = await asyncio.wait_for(
                asyncio.to_thread(lambda: translate_screen(self._screen_deps(key))), timeout=60)
        except asyncio.TimeoutError:
            res = {"ok": False, "error": "timeout", "detail": "a tradução da tela não respondeu no prazo"}
        except Exception as e:  # noqa: BLE001
            decky.logger.error(f"tradução da tela falhou: {e!r}")
            res = {"ok": False, "error": "unknown", "detail": repr(e)[:200]}
        finally:
            Plugin._screening = False
        Plugin._screen_res = res
        if res.get("ok"):
            decky.logger.info(f"tela traduzida: {len(res.get('items', []))} itens em {res.get('ms')} ms; captura {res.get('capture')}")
            if not res.get("frame"):
                decky.logger.warning("imagem da tela não pôde ser preparada (miniatura e PNG falharam); a página mostrará só o texto")
        else:
            decky.logger.warning(f"tradução da tela falhou: {res.get('error')} {res.get('detail', '')}")
        await decky.emit("screen_done", bool(res.get("ok")), len(res.get("items", [])), str(res.get("error", "")))

    async def get_screen_result(self) -> Dict[str, Any]:
        return Plugin._screen_res or {"ok": False, "error": "no_screen"}

    # ------------------------------------------------------------ atalho de botões (0.9.0)
    def _shortcut_path(self) -> str:
        return os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "shortcut.json")

    def _input_path(self) -> str:
        return os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "input.json")

    @staticmethod
    def _read_json(path: str) -> Dict[str, Any]:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _shortcut_cfg(self) -> Dict[str, Any]:
        """Lê o atalho novo e migra os formatos antigos sem quebrar a instalação.

        Formatos anteriores: máscara lo/hi da interface e códigos evdev do
        plano B. Só migram se representarem exatamente 2 botões; qualquer
        outra coisa é descartada com segurança e o usuário grava de novo.
        """
        raw = self._read_json(self._shortcut_path())
        if raw.get("v") == 2 or "buttons" in raw:
            return sanitize_shortcut(raw)
        buttons = buttons_from_mask(raw.get("lo"), raw.get("hi"))
        if not buttons:
            legacy = self._read_json(self._input_path())
            buttons = buttons_from_evdev_codes(legacy.get("codes"))
        cfg = sanitize_shortcut({"enabled": bool(buttons), "buttons": buttons})
        if buttons:
            self._shortcut_save(cfg)
            # O plano B antigo não pode continuar disparando em paralelo.
            try:
                os.remove(self._input_path())
            except OSError:
                pass
        return cfg

    def _shortcut_save(self, cfg: Dict[str, Any]) -> Dict[str, Any]:
        clean = sanitize_shortcut(cfg)
        os.makedirs(decky.DECKY_PLUGIN_SETTINGS_DIR, exist_ok=True)
        tmp = self._shortcut_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(clean, fh)
        os.replace(tmp, self._shortcut_path())
        return clean

    def _monitor(self) -> HotkeyMonitor:
        if Plugin._inp is None:
            Plugin._inp = HotkeyMonitor(self._schedule_shortcut_toggle, log=decky.logger)
        return Plugin._inp

    def _sync_shortcut_monitor(self) -> None:
        try:
            cfg = self._shortcut_cfg()
            active = (
                cfg["enabled"]
                and shortcut_supported(cfg["buttons"])
                and time.monotonic() >= Plugin._shortcut_recording_until
            )
            monitor = self._monitor() if active else Plugin._inp
            if monitor is None:
                return
            monitor.configure(cfg["buttons"], active)
            if active:
                monitor.ensure_running()
        except Exception as e:  # noqa: BLE001 - atalho nunca derruba o plugin
            decky.logger.error(f"Erro ao configurar o atalho: {e!r}")

    def _shortcut_state(self) -> Dict[str, Any]:
        cfg = self._shortcut_cfg()
        info: Dict[str, Any] = {}
        if Plugin._inp is not None:
            try:
                info = Plugin._inp.status()
            except Exception as e:  # noqa: BLE001
                decky.logger.error(f"Erro ao ler o estado do atalho: {e!r}")
        return {
            "enabled": cfg["enabled"],
            "buttons": list(cfg["buttons"]),
            "supported": shortcut_supported(cfg["buttons"]),
            "running": bool(info.get("running", False)),
            "covered": bool(info.get("covered", False)),
            "devices": int(info.get("devices", 0)),
            "denied": int(info.get("denied", 0)),
        }

    async def get_shortcut(self) -> Dict[str, Any]:
        self._sync_shortcut_monitor()
        return self._shortcut_state()

    async def set_shortcut(self, buttons: List[int]) -> Dict[str, Any]:
        clean = clean_buttons(buttons)
        if len(clean) != 2:
            raise ValueError("A combinação precisa de exatamente 2 botões diferentes")
        Plugin._loop = asyncio.get_running_loop()
        self._shortcut_save({"enabled": True, "buttons": clean})
        Plugin._shortcut_recording_until = 0.0
        self._sync_shortcut_monitor()
        return self._shortcut_state()

    async def clear_shortcut(self) -> Dict[str, Any]:
        self._shortcut_save({"enabled": False, "buttons": []})
        Plugin._shortcut_recording_until = 0.0
        self._sync_shortcut_monitor()
        return self._shortcut_state()

    async def set_shortcut_enabled(self, enabled: bool) -> Dict[str, Any]:
        cfg = self._shortcut_cfg()
        cfg["enabled"] = bool(enabled) and len(cfg["buttons"]) == 2
        self._shortcut_save(cfg)
        self._sync_shortcut_monitor()
        return self._shortcut_state()

    async def set_shortcut_recording(self, active: bool) -> Dict[str, Any]:
        # Enquanto grava, nem o backend nem o toggle podem disparar. O prazo
        # é uma trava de segurança caso a página feche sem avisar o fim.
        Plugin._shortcut_recording_until = time.monotonic() + 15 if active else 0.0
        self._sync_shortcut_monitor()
        return {"ok": True}

    def _schedule_shortcut_toggle(self) -> None:
        loop = Plugin._loop
        if loop is not None:
            asyncio.run_coroutine_threadsafe(self.shortcut_toggle("backend"), loop)

    async def shortcut_toggle(
        self, source: str = "ui", key: str = "", name: str = ""
    ) -> Dict[str, Any]:
        """Liga/desliga pelo atalho, deduplicando interface × backend.

        A mesma apertada pode chegar pelos dois caminhos; se a origem for
        diferente e estiver dentro da janela curta, é a mesma apertada.
        Transições Ligando…/Desligando… e gravação em andamento ignoram o
        disparo, sem enfileirar uma alternância surpresa depois.
        """
        origin = "backend" if str(source) == "backend" else "ui"
        now = time.monotonic()
        if now < Plugin._shortcut_recording_until:
            return {"ok": True, "ignored": True, "recording": True}
        last = Plugin._shortcut_last_toggle
        if last is not None and last[0] != origin and now - last[1] < 1.5:
            return {"ok": True, "ignored": True, "deduped": True}
        runner = Plugin._auto
        if runner is not None and getattr(runner, "transition", ""):
            return {"ok": True, "ignored": True, "transition": getattr(runner, "transition", "")}
        cfg = self._shortcut_cfg()
        if not cfg["enabled"] or len(cfg["buttons"]) != 2:
            return {"ok": True, "ignored": True, "disabled": True}
        Plugin._shortcut_last_toggle = (origin, now)
        if runner is not None and runner.running:
            await self.auto_stop()
            return {"ok": True, "action": "off"}
        app_key = str(key or Plugin._last_app_key or "default")
        app_name = str(name or Plugin._last_app_name or "")
        result = await self.auto_start(app_key, app_name)
        if not result.get("ok"):
            return {"ok": False, "action": "on", "error": result.get("error", "unknown")}
        return {"ok": True, "action": "on", "ignored": bool(result.get("ignored"))}

    # ------------------------------------------------------------ overlay e MangoHud
    async def get_overlay(self) -> Dict[str, Any]:
        return self._overlay().view()

    async def set_overlay(self, enabled: bool, helper: bool) -> Dict[str, Any]:
        # Compatibilidade: desde a 0.8.4 a exibição fica sempre ligada; argumentos ignorados.
        self._overlay().set_config(bool(enabled), bool(helper))
        return self._overlay().view()

    async def set_overlay_composition(self, available: bool) -> Dict[str, Any]:
        """Front informa se achou o hook de composição do Steam (0.8.5).

        Com o hook, as boxes são compostas por cima do jogo sem QAM pelo próprio
        front; sem ele, o backend tenta o helper X11 como reserva."""
        self._overlay().set_composition(bool(available))
        decky.logger.info(f"overlay: composição do Steam {'disponível' if available else 'NÃO encontrada'}; "
                          f"fase {self._overlay().phase}")
        return self._overlay().view()

    async def set_overlay_configuring(self, active: bool) -> Dict[str, Any]:
        """Telas de configuração (áreas/guia) pausam e limpam as boxes ao abrir e
        retomam ao fechar, com leitura forçada para republicar boxes frescas."""
        configuring = self._overlay().set_configuring(bool(active))
        self._sync_suspension()
        if not self._overlay().hidden and Plugin._auto is not None and Plugin._auto.running:
            Plugin._auto.force_read()
        return self._overlay().view()

    async def set_overlay_qam(self, open_: bool) -> Dict[str, Any]:
        """UI do plugin abriu/fechou (painel do QAM ou página do plugin, 0.8.6).

        O front avisa ao montar/desmontar (sem alwaysRender, o Decky desmonta o
        conteúdo ao fechar o QAM). Com a UI na frente as boxes somem e as
        checagens pausam; ao fechar, as boxes voltam com leitura nova."""
        self._overlay().set_qam(bool(open_))
        self._sync_suspension()
        if not self._overlay().hidden and Plugin._auto is not None and Plugin._auto.running:
            Plugin._auto.force_read()
        return self._overlay().view()

    def _sync_suspension(self) -> None:
        if Plugin._auto is not None:
            # Durante o print manual o automático também pausa: nada de disputar
            # o PipeWire/Gamescope com a foto (0.8.8).
            Plugin._auto.set_suspended(self._overlay().hidden or Plugin._capture_suspend)

    async def mango_status(self) -> Dict[str, Any]:
        return await asyncio.to_thread(mango_discover)

    async def _housekeeping(self) -> None:
        while True:
            await asyncio.sleep(30)
            try:
                if Plugin._ocr is not None:
                    Plugin._ocr.idle_check()
                if Plugin._cache is not None:
                    await asyncio.to_thread(Plugin._cache.save)
            except Exception as e:  # noqa: BLE001
                decky.logger.warning(f"manutenção falhou: {e!r}")

    async def _capture_job(self, delay: int, token: int = 0) -> None:
        res: Dict[str, Any]
        try:
            Plugin._capture_suspend = True
            self._sync_suspension()
            await asyncio.sleep(delay)
            # Print manual: gamescopectl primeiro (rápido, sem nó PipeWire),
            # PipeWire como reserva, tudo num orçamento curto (0.8.8).
            res = await asyncio.wait_for(
                asyncio.to_thread(capture_frame, self._capture_dir(), budget_s=14.0, prefer_ctl=True),
                timeout=18)
            if res.get("ok"):
                try:
                    res["preview"] = await asyncio.wait_for(
                        asyncio.to_thread(preview_data_url, res["file"]), timeout=8)
                except asyncio.TimeoutError:
                    res["preview"] = ""
        except asyncio.TimeoutError:
            decky.logger.warning("captura estourou o orçamento: liberando para tentar de novo")
            res = {"ok": False, "error": "timeout", "detail": "a captura não respondeu no prazo", "ms": 0}
        except asyncio.CancelledError:
            return  # job travado cancelado por um novo pedido; o novo é quem avisa
        except Exception as e:  # noqa: BLE001
            decky.logger.error(f"captura falhou: {e!r}")
            res = {"ok": False, "error": "gst_failed", "detail": repr(e)[:200], "ms": 0}
        finally:
            if token == Plugin._capture_token:
                Plugin._capturing = False
                Plugin._capture_suspend = False
                self._sync_suspension()
        if token != Plugin._capture_token:
            return  # resultado velho não sobrescreve o print novo
        res["at"] = time.time()
        if res.get("ok") and res.get("w"):
            Plugin._screen = (int(res["w"]), int(res["h"]))
        Plugin._last = res
        if res.get("ok"):
            decky.logger.info(f"captura ok {res.get('w')}x{res.get('h')} em {res.get('ms')} ms via {res.get('method')}")
        else:
            decky.logger.warning(f"captura falhou: {res.get('error')} {res.get('detail', '')}")
        await decky.emit("capture_done", bool(res.get("ok")), int(res.get("ms", 0)),
                         str(res.get("error", "")), str(res.get("detail", ""))[:300])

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
        Plugin._loop = asyncio.get_running_loop()
        # NUNCA ligar o tradutor ao carregar/boot (0.8.8): só pelo botão/atalho.
        # O monitor do atalho só sobe com combinação válida e suportada.
        self._sync_shortcut_monitor()
        task = asyncio.create_task(self._housekeeping())
        Plugin._tasks.add(task)
        task.add_done_callback(Plugin._tasks.discard)
        decky.logger.info("Deck-Dub iniciado")

    async def _unload(self):
        """Unload limpo e com prazo (0.8.8): para o ciclo, mata helper/OCR/
        watcher e cancela jobs — nenhum filho órfão segurando CPU/GPU."""
        for t in list(Plugin._tasks):
            t.cancel()
        Plugin._capturing = False
        Plugin._capture_suspend = False

        def halt() -> None:
            for fn in (
                # OCR primeiro: acorda ciclo preso numa leitura e impede recriação.
                lambda: Plugin._ocr.shutdown_server() if Plugin._ocr is not None else None,
                lambda: Plugin._auto.stop(wait_s=0.8) if Plugin._auto is not None else None,
                lambda: Plugin._ovl.on_auto_stop() if Plugin._ovl is not None else None,
                lambda: Plugin._inp.stop() if Plugin._inp is not None else None,
            ):
                try:
                    fn()
                except Exception:  # noqa: BLE001
                    pass

        try:
            await asyncio.wait_for(asyncio.to_thread(halt), timeout=4)
        except asyncio.TimeoutError:
            decky.logger.warning("unload: filhos demoraram; seguindo mesmo assim")
        decky.logger.info("Deck-Dub encerrado")

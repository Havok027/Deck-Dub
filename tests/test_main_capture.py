"""0.8.8: print manual com watchdog — captura travada libera e dá para tentar de novo."""
import asyncio
import logging
import os
import sys
import time
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

decky = types.ModuleType("decky")
decky.logger = logging.getLogger("decky-test")
decky.DECKY_PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
decky.DECKY_PLUGIN_RUNTIME_DIR = "/tmp"
decky.DECKY_PLUGIN_SETTINGS_DIR = "/tmp"
decky.DECKY_PLUGIN_VERSION = "0.8.8"
_events = []


async def _emit(name, *args):
    _events.append((name, args))


decky.emit = _emit
sys.modules["decky"] = decky

import main  # noqa: E402


class CaptureWatchdogTest(unittest.TestCase):
    def setUp(self):
        main.Plugin._capturing = False
        main.Plugin._capture_task = None
        main.Plugin._last = {}
        _events.clear()

    def test_stuck_capture_is_cancelled_and_retry_works(self):
        async def scenario():
            plugin = main.Plugin()
            calls = []

            def fake_capture(out_dir, budget_s=14.0, prefer_ctl=False):
                calls.append(prefer_ctl)
                if len(calls) == 1:
                    time.sleep(2)  # captura travada (thread daemon do to_thread)
                return {"ok": True, "file": "/tmp/x.png", "w": 1280, "h": 800, "ms": 10,
                        "method": "gamescopectl screenshot"}

            old_cap, old_prev = main.capture_frame, main.preview_data_url
            main.capture_frame = fake_capture
            main.preview_data_url = lambda f: "data:image/png;base64,x"
            try:
                r1 = await plugin.capture_now(0)
                self.assertTrue(r1["started"])
                await asyncio.sleep(0.1)
                r2 = await plugin.capture_now(0)  # ainda dentro do prazo: busy com retry_in
                self.assertFalse(r2["started"])
                self.assertGreater(r2["retry_in"], 0)
                # Watchdog: job velho demais é cancelado e um novo começa.
                main.Plugin._capture_started -= 999
                r3 = await plugin.capture_now(0)
                self.assertTrue(r3["started"])
                await asyncio.sleep(0.5)
                self.assertFalse(main.Plugin._capturing)
                self.assertTrue(main.Plugin._last.get("ok"))
                done = [a for n, a in _events if n == "capture_done"]
                self.assertEqual(len(done), 1)  # só o job novo avisa
                self.assertTrue(done[0][0])
                self.assertTrue(all(calls))  # print manual prefere gamescopectl
            finally:
                main.capture_frame, main.preview_data_url = old_cap, old_prev

        asyncio.run(scenario())

    def test_failed_capture_emits_detail(self):
        async def scenario():
            plugin = main.Plugin()
            old_cap = main.capture_frame
            main.capture_frame = lambda *a, **k: {"ok": False, "error": "gst_failed",
                                                  "detail": "path=57: no target", "ms": 5}
            try:
                r = await plugin.capture_now(0)
                self.assertTrue(r["started"])
                await asyncio.sleep(0.5)
                self.assertFalse(main.Plugin._capturing)
                done = [a for n, a in _events if n == "capture_done"]
                self.assertEqual(done[0][2], "gst_failed")
                self.assertIn("no target", done[0][3])  # detalhe vai para o guia
            finally:
                main.capture_frame = old_cap

        asyncio.run(scenario())


class GameExitedTest(unittest.TestCase):
    """0.8.9: sair do jogo desativa o tradutor e limpa as boxes."""

    def setUp(self):
        self.old_auto, self.old_ovl, self.old_ocr = main.Plugin._auto, main.Plugin._ovl, main.Plugin._ocr
        self.old_exit_pending = main.Plugin._exit_pending
        main.Plugin._exit_pending = ""

        class FakeAuto:
            running = True
            key = "12345"
            stopped = False
            transition = ""

            def begin_transition(self, name):
                if self.transition:
                    return False
                self.transition = name
                return True

            def end_transition(self, name=""):
                if not name or self.transition == name:
                    self.transition = ""

            def stop(self, wait_s=1.2):
                self.running = False
                self.stopped = True
                return True

            def start(self, key):
                self.key = key
                self.running = True
                return True

            def set_suspended(self, suspended):
                self.suspended = suspended

        class FakeOvl:
            auto = True
            cleared = False
            hidden = False
            phase = "B"

            class helper:
                error = ""

            def on_auto_start(self, regions):
                self.auto = True
                self.cleared = False

            def on_auto_stop(self):
                self.auto = False
                self.cleared = True

        class FakeOcr:
            shutdowns = 0
            enables = 0
            state = "ready"

            def status(self):
                return {"state": self.state,
                        "families": [{"id": "english", "installed": True}]}

            def enable_server(self):
                self.enables += 1

            def shutdown_server(self):
                self.shutdowns += 1

        self.auto, self.ovl, self.ocr = FakeAuto(), FakeOvl(), FakeOcr()
        main.Plugin._auto, main.Plugin._ovl, main.Plugin._ocr = self.auto, self.ovl, self.ocr

    def tearDown(self):
        main.Plugin._auto, main.Plugin._ovl, main.Plugin._ocr = self.old_auto, self.old_ovl, self.old_ocr
        main.Plugin._exit_pending = self.old_exit_pending

    def test_exit_of_translator_game_stops_and_clears(self):
        async def scenario():
            plugin = main.Plugin()
            r = await plugin.game_exited("999")  # outro app fechou: não desliga nem fecha OCR
            self.assertFalse(r["stopped"])
            self.assertTrue(self.auto.running)
            self.assertEqual(self.ocr.shutdowns, 0)
            r = await plugin.game_exited("12345")  # saiu do jogo do tradutor
            self.assertTrue(r["stopped"])
            self.assertFalse(self.auto.running)
            self.assertTrue(self.ovl.cleared)  # boxes/helper/composição limpos
            self.assertEqual(self.ocr.shutdowns, 1)
            r = await plugin.game_exited("12345")  # repetido: já desligado, limpeza idempotente
            self.assertFalse(r["stopped"])
            self.assertEqual(self.ocr.shutdowns, 2)

        asyncio.run(scenario())

    def test_started_without_game_stops_on_any_game_exit(self):
        self.auto.key = "default"
        r = asyncio.run(main.Plugin().game_exited("777"))
        self.assertTrue(r["stopped"])
        self.assertFalse(self.auto.running)
        self.assertEqual(self.ocr.shutdowns, 1)

    def test_button_stop_closes_ocr_even_if_runner_already_stopped(self):
        async def scenario():
            plugin = main.Plugin()
            r = await plugin.auto_stop()  # botão/atalho com tradutor ligado
            self.assertTrue(r["stopped"])
            self.assertEqual(self.ocr.shutdowns, 1)
            r = await plugin.auto_stop()  # já desligado, mas limpa OCR residual
            self.assertFalse(r["stopped"])
            self.assertEqual(self.ocr.shutdowns, 2)
            self.assertTrue(self.ovl.cleared)

        asyncio.run(scenario())

    def test_exit_pending_during_starting_stops_and_closes_ocr(self):
        async def scenario():
            plugin = main.Plugin()
            plugin._auto_runner = lambda: self.auto
            plugin._ocr_mgr = lambda: self.ocr
            plugin._overlay = lambda: self.ovl
            plugin._load = lambda: {"mode": "auto", "ocr_language": "english"}
            plugin._regions = lambda: type("Regions", (), {
                "get": lambda self, key: {"regions": []}})()
            self.auto.running = False
            main.Plugin._exit_pending = "12345"  # jogo saiu durante o Ligando…
            r = await plugin.auto_start("12345", "Jogo")
            self.assertTrue(r["ok"] and r["started"])
            self.assertFalse(self.auto.running)
            self.assertTrue(self.ovl.cleared)
            self.assertEqual(self.ocr.enables, 1)
            self.assertEqual(self.ocr.shutdowns, 1)
            self.assertEqual(main.Plugin._exit_pending, "")

        asyncio.run(scenario())

    def test_exit_pending_during_failed_start_still_closes_ocr(self):
        async def scenario():
            plugin = main.Plugin()
            plugin._auto_runner = lambda: self.auto
            plugin._ocr_mgr = lambda: self.ocr
            self.auto.running = False
            self.ocr.state = "none"
            main.Plugin._exit_pending = "12345"
            r = await plugin.auto_start("12345", "Jogo")
            self.assertEqual(r["error"], "not_ready")
            self.assertFalse(self.auto.running)
            self.assertEqual(self.ocr.shutdowns, 1)
            self.assertEqual(main.Plugin._exit_pending, "")

        asyncio.run(scenario())


if __name__ == "__main__":
    unittest.main()


class TransitionGuardTest(unittest.TestCase):
    """0.8.9.1: pedido repetido durante Ligando…/Desligando… é ignorado."""

    def test_stop_during_transition_is_ignored(self):
        async def scenario():
            plugin = main.Plugin()
            old_auto, old_ovl = main.Plugin._auto, main.Plugin._ovl

            class FakeAuto:
                running = True
                key = "12345"
                transition = "starting"

            try:
                main.Plugin._auto = FakeAuto()
                r = await plugin.auto_stop()  # no meio do Ligando…: ignora
                self.assertTrue(r["ignored"])
                self.assertEqual(r["transition"], "starting")
                r = await plugin.game_exited("12345")  # sair do jogo não se perde
                self.assertTrue(r["pending"])
                self.assertEqual(main.Plugin._exit_pending, "12345")
            finally:
                main.Plugin._auto, main.Plugin._ovl = old_auto, old_ovl
                main.Plugin._exit_pending = ""

        asyncio.run(scenario())

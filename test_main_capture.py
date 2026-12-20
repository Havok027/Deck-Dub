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


if __name__ == "__main__":
    unittest.main()

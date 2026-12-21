"""0.9.0: persistência/migração do atalho e deduplicação interface × backend."""
import asyncio
import json
import logging
import os
import sys
import tempfile
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

decky = types.ModuleType("decky")
decky.logger = logging.getLogger("decky-shortcut-test")
decky.DECKY_PLUGIN_DIR = ROOT
decky.DECKY_PLUGIN_RUNTIME_DIR = "/tmp"
decky.DECKY_PLUGIN_SETTINGS_DIR = tempfile.mkdtemp()
decky.DECKY_PLUGIN_VERSION = "0.9.0"


async def _emit(_name, *_args):
    return None


decky.emit = _emit
sys.modules.setdefault("decky", decky)

import main  # noqa: E402


class FakeMonitor:
    def __init__(self):
        self.combo = []
        self.active = False
        self.running = False

    def configure(self, combo, active):
        self.combo = list(combo)
        self.active = bool(active)
        self.running = bool(active)

    def ensure_running(self):
        self.running = self.active

    def status(self):
        return {"running": self.running, "covered": self.active, "devices": 1 if self.active else 0,
                "denied": 0}

    def stop(self):
        self.running = False


class FakeRunner:
    def __init__(self, running=False, transition=""):
        self.running = running
        self.transition = transition
        self.key = "123"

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
        return True


class ShortcutMainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        main.decky.DECKY_PLUGIN_SETTINGS_DIR = self.tmp
        self.old_inp, self.old_auto = main.Plugin._inp, main.Plugin._auto
        main.Plugin._inp = FakeMonitor()
        main.Plugin._auto = FakeRunner()
        main.Plugin._shortcut_recording_until = 0.0
        main.Plugin._shortcut_last_toggle = None
        main.Plugin._last_app_key, main.Plugin._last_app_name = "123", "Jogo"

    def tearDown(self):
        main.Plugin._inp, main.Plugin._auto = self.old_inp, self.old_auto
        main.Plugin._shortcut_recording_until = 0.0
        main.Plugin._shortcut_last_toggle = None

    def write(self, name, data):
        with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as fh:
            json.dump(data, fh)

    def test_migrates_old_mask_and_removes_legacy_input(self):
        self.write("shortcut.json", {"lo": str((1 << 30) | (1 << 31)), "hi": "0"})
        self.write("input.json", {"codes": [0x130, 0x131]})
        plugin = main.Plugin()
        state = asyncio.run(plugin.get_shortcut())
        self.assertEqual(state["buttons"], [30, 31])
        self.assertTrue(state["enabled"] and state["supported"] and state["covered"])
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "input.json")))
        with open(os.path.join(self.tmp, "shortcut.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {"v": 2, "enabled": True, "buttons": [30, 31]})

    def test_migrates_evdev_codes_or_discards_unsafe_legacy(self):
        self.write("input.json", {"codes": [0x136, 0x137]})
        self.assertEqual(main.Plugin()._shortcut_cfg()["buttons"], [30, 31])
        os.remove(os.path.join(self.tmp, "shortcut.json"))
        self.write("input.json", {"codes": [0x136, 0x13D, 0x137]})
        self.assertEqual(main.Plugin()._shortcut_cfg()["buttons"], [])

    def test_set_clear_and_enabled_persist(self):
        plugin = main.Plugin()

        async def scenario():
            state = await plugin.set_shortcut([31, 30])
            self.assertEqual(state["buttons"], [30, 31])
            state = await plugin.set_shortcut_enabled(False)
            self.assertFalse(state["enabled"])
            self.assertFalse(main.Plugin._inp.active)
            state = await plugin.clear_shortcut()
            self.assertEqual(state["buttons"], [])
            with self.assertRaises(ValueError):
                await plugin.set_shortcut([30])

        asyncio.run(scenario())

    def test_unsupported_combo_saves_but_monitor_stays_off(self):
        state = asyncio.run(main.Plugin().set_shortcut([30, 38]))
        self.assertEqual(state["buttons"], [30, 38])
        self.assertTrue(state["enabled"])
        self.assertFalse(state["supported"])
        self.assertFalse(main.Plugin._inp.active)

    def test_dedupes_ui_and_backend_and_recording_blocks(self):
        plugin = main.Plugin()
        asyncio.run(plugin.set_shortcut([30, 31]))
        calls = []

        async def fake_start(key, name):
            calls.append(("on", key, name))
            main.Plugin._auto.running = True
            return {"ok": True, "started": True}

        async def fake_stop():
            calls.append(("off",))
            main.Plugin._auto.running = False
            return {"ok": True, "stopped": True}

        plugin.auto_start, plugin.auto_stop = fake_start, fake_stop

        async def scenario():
            first = await plugin.shortcut_toggle("ui", "123", "Jogo")
            duplicate = await plugin.shortcut_toggle("backend")
            self.assertEqual(first["action"], "on")
            self.assertTrue(duplicate["deduped"])
            self.assertEqual(calls, [("on", "123", "Jogo")])
            await plugin.set_shortcut_recording(True)
            blocked = await plugin.shortcut_toggle("backend")
            self.assertTrue(blocked["recording"])
            self.assertEqual(len(calls), 1)
            await plugin.set_shortcut_recording(False)
            main.Plugin._shortcut_last_toggle = None
            off = await plugin.shortcut_toggle("backend")
            self.assertEqual(off["action"], "off")

        asyncio.run(scenario())

    def test_shortcut_off_closes_ocr(self):
        plugin = main.Plugin()
        asyncio.run(plugin.set_shortcut([30, 31]))
        old_ovl, old_ocr = main.Plugin._ovl, main.Plugin._ocr

        class FakeOvl:
            auto = True
            cleared = False

            def on_auto_stop(self):
                self.auto = False
                self.cleared = True

        class FakeOcr:
            shutdowns = 0

            def shutdown_server(self):
                self.shutdowns += 1

        ovl, ocr = FakeOvl(), FakeOcr()
        try:
            main.Plugin._auto = FakeRunner(running=True)
            main.Plugin._ovl, main.Plugin._ocr = ovl, ocr
            result = asyncio.run(plugin.shortcut_toggle("backend"))
            self.assertEqual(result["action"], "off")
            self.assertFalse(main.Plugin._auto.running)
            self.assertTrue(ovl.cleared)
            self.assertEqual(ocr.shutdowns, 1)
        finally:
            main.Plugin._ovl, main.Plugin._ocr = old_ovl, old_ocr

    def test_transition_ignores_shortcut(self):
        plugin = main.Plugin()
        asyncio.run(plugin.set_shortcut([30, 31]))
        main.Plugin._auto = FakeRunner(running=True, transition="stopping")
        result = asyncio.run(plugin.shortcut_toggle("backend"))
        self.assertTrue(result["ignored"])
        self.assertEqual(result["transition"], "stopping")


if __name__ == "__main__":
    unittest.main()

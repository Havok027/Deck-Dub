import os
import struct
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import inputdev  # noqa: E402


class ShortcutValidationTest(unittest.TestCase):
    def test_exactly_two_distinct_steam_buttons(self):
        self.assertEqual(inputdev.clean_buttons([31, 30]), [30, 31])
        self.assertEqual(inputdev.clean_buttons([30]), [])
        self.assertEqual(inputdev.clean_buttons([30, 31, 0]), [])
        self.assertEqual(inputdev.clean_buttons([30, 30]), [])
        self.assertEqual(inputdev.clean_buttons([30, "31"]), [])
        self.assertEqual(inputdev.clean_buttons([True, 31]), [])

    def test_supported_coverage_excludes_unknown_thumbstick_ids(self):
        self.assertTrue(inputdev.shortcut_supported([30, 31]))  # LB + RB
        self.assertTrue(inputdev.shortcut_supported([0, 35]))   # A + Select
        self.assertFalse(inputdev.shortcut_supported([30, 38]))  # sem cobertura conhecida
        self.assertFalse(inputdev.shortcut_supported([30]))

    def test_migration_from_mask_and_evdev_codes(self):
        self.assertEqual(inputdev.buttons_from_mask(str((1 << 30) | (1 << 31)), "0"), [30, 31])
        self.assertEqual(inputdev.buttons_from_mask(str(1 << 30), "0"), [])
        self.assertEqual(inputdev.buttons_from_evdev_codes([0x136, 0x137]), [30, 31])
        self.assertEqual(inputdev.buttons_from_evdev_codes([0x136, 0x13D]), [])
        self.assertEqual(inputdev.sanitize_shortcut({"enabled": True, "buttons": [31, 30]}),
                         {"v": 2, "enabled": True, "buttons": [30, 31]})


class MappingTest(unittest.TestCase):
    def test_evdev_face_bumpers_hat_and_triggers(self):
        held = frozenset()
        held = inputdev.apply_evdev_events(held, inputdev.pack_event(0x130, 1))
        held = inputdev.apply_evdev_events(held, inputdev.pack_event(0x136, 1))
        self.assertEqual(held, frozenset({0, 30}))
        held = inputdev.apply_evdev_events(
            held, inputdev.pack_event(inputdev.ABS_HAT0Y, -1, inputdev.EV_ABS))
        self.assertIn(20, held)
        held = inputdev.apply_evdev_events(
            held, inputdev.pack_event(0x02, 200, inputdev.EV_ABS), xinput=True)
        self.assertIn(28, held)
        held = inputdev.apply_evdev_events(held, inputdev.pack_event(0x130, 2))
        self.assertIn(0, held)  # repetição não solta nem duplica
        held = inputdev.apply_evdev_events(held, inputdev.pack_event(0x130, 0))
        self.assertNotIn(0, held)

    def test_hid_deck_and_triton_reports(self):
        deck = bytearray(16)
        deck[0], deck[2] = 0x01, inputdev.HID_DECK_STATE
        deck[8:16] = (0x00000080 | 0x00008000).to_bytes(8, "little")  # A + L5
        self.assertEqual(inputdev.parse_hid_report(bytes(deck)), frozenset({0, 32}))
        triton = bytes([0x42, 0]) + (0x00000001 | 0x00040000).to_bytes(4, "little")
        self.assertEqual(inputdev.parse_hid_report(triton), frozenset({0, 32}))
        self.assertEqual(inputdev.parse_hid_report(bytes([0x79, 1])), frozenset())
        self.assertIsNone(inputdev.parse_hid_report(b"lixo"))

    def test_raw_event_compatibility(self):
        buf = inputdev.pack_event(304, 1) + inputdev.pack_event(304, 2) + inputdev.pack_event(304, 0)
        buf += struct.pack(inputdev.FMT, 0, 0, 3, 1, 5)
        self.assertEqual(inputdev.parse_events(buf), [(304, 1), (304, 0)])
        self.assertEqual(inputdev.clean_codes([5, 3, 3, 0, "x", 99999]), [3, 5])


class MonitorTest(unittest.TestCase):
    def monitor(self, buttons):
        fired = []
        monitor = inputdev.HotkeyMonitor(lambda: fired.append(True), discover=lambda: [])
        monitor.configure(buttons, True)
        return monitor, fired

    def test_fires_once_while_held_and_again_after_release(self):
        monitor, fired = self.monitor([30, 31])
        monitor.devices = {"fake": {"held": frozenset({30, 31}), "provides": inputdev.EVDEV_IDS}}
        monitor._tick(100.0)
        monitor._tick(100.1)
        self.assertEqual(len(fired), 1)
        monitor.devices["fake"]["held"] = frozenset({30})
        monitor._tick(100.2)
        monitor.devices["fake"]["held"] = frozenset({30, 31})
        monitor._tick(100.3)
        self.assertEqual(len(fired), 2)
        self.assertTrue(monitor.status()["covered"])

    def test_unsupported_combo_never_starts_thread(self):
        monitor, _fired = self.monitor([30, 38])
        monitor.ensure_running()
        self.assertFalse(monitor.active)
        self.assertFalse(monitor.running)

    def test_fifo_evdev_device_fires_in_game_model(self):
        import tempfile
        import time

        directory = tempfile.mkdtemp()
        path = os.path.join(directory, "event0")
        os.mkfifo(path)
        keep = os.open(path, os.O_RDWR)
        fired = threading.Event()
        monitor = inputdev.HotkeyMonitor(
            fired.set,
            discover=lambda: [(path, "evdev")],
            ident=lambda fd: (0, inputdev.VENDOR_VALVE, inputdev.STEAM_VIRTUAL_GAMEPAD),
        )
        try:
            monitor.configure([30, 31], True)
            monitor.ensure_running()
            deadline = time.time() + 3
            while not monitor.devices and time.time() < deadline:
                time.sleep(0.02)
            os.write(keep, inputdev.pack_event(0x136, 1) + inputdev.pack_event(0x137, 1))
            self.assertTrue(fired.wait(3))
        finally:
            monitor.stop()
            os.close(keep)


if __name__ == "__main__":
    unittest.main()

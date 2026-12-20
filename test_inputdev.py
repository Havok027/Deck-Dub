import os
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import inputdev  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_only_key_press_and_release(self):
        buf = inputdev.pack_event(304, 1) + inputdev.pack_event(304, 2) + inputdev.pack_event(304, 0)
        buf += inputdev.struct.pack(inputdev.FMT, 0, 0, 3, 1, 5)  # EV_ABS ignorado
        self.assertEqual(inputdev.parse_events(buf), [(304, 1), (304, 0)])

    def test_partial_tail_is_ignored(self):
        self.assertEqual(inputdev.parse_events(inputdev.pack_event(1, 1) + b"\x00\x01"), [(1, 1)])

    def test_clean_codes(self):
        self.assertEqual(inputdev.clean_codes([5, 3, 3, 0, "x", 99999]), [3, 5])
        self.assertEqual(len(inputdev.clean_codes(list(range(1, 20)))), inputdev.MAX_CODES)
        self.assertEqual(inputdev.clean_codes("abc"), [])


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.t = [100.0]
        self.tr = inputdev.ComboTracker([10, 11], debounce=3.0, now=lambda: self.t[0])

    def test_fires_once_when_all_held(self):
        self.assertFalse(self.tr.feed(10, 1))
        self.assertTrue(self.tr.feed(11, 1))
        self.assertFalse(self.tr.feed(12, 1))  # continua segurando: não repete

    def test_debounce_blocks_quick_repeat(self):
        self.tr.feed(10, 1)
        self.assertTrue(self.tr.feed(11, 1))
        self.tr.feed(11, 0)
        self.t[0] += 1
        self.assertFalse(self.tr.feed(11, 1))
        self.tr.feed(11, 0)
        self.t[0] += 3
        self.assertTrue(self.tr.feed(11, 1))

    def test_empty_combo_never_fires(self):
        tr = inputdev.ComboTracker([])
        self.assertFalse(tr.feed(1, 1))

    def test_record_collects_union_until_release(self):
        done = threading.Event()
        self.tr.rec = {"union": set(), "done": done}
        self.tr.feed(20, 1)
        self.tr.feed(21, 1)
        self.tr.feed(20, 0)
        self.assertFalse(done.is_set())
        self.tr.feed(21, 0)
        self.assertTrue(done.is_set())
        self.assertEqual(self.tr.rec["union"], {20, 21})


class WatcherTest(unittest.TestCase):
    def test_fifo_device_fires_and_record(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "event0")
        os.mkfifo(path)
        keep = os.open(path, os.O_RDWR)  # mantém o "dispositivo" aberto
        fired = threading.Event()
        w = inputdev.InputWatcher(fired.set, lister=lambda: [path])
        try:
            w.set_combo([30, 31])
            os.write(keep, inputdev.pack_event(30, 1) + inputdev.pack_event(31, 1))
            self.assertTrue(fired.wait(3))
            w.tracker.set_combo([])
            res = {}
            th = threading.Thread(target=lambda: res.update(c=w.record(5)))
            th.start()
            time.sleep(0.3)
            os.write(keep, inputdev.pack_event(40, 1) + inputdev.pack_event(41, 1) + inputdev.pack_event(40, 0) + inputdev.pack_event(41, 0))
            th.join(6)
            self.assertEqual(res.get("c"), [40, 41])
        finally:
            w.stop()
            os.close(keep)

    def test_no_threads_without_combo(self):
        w = inputdev.InputWatcher(lambda: None, lister=lambda: [])
        w.set_combo([])
        self.assertFalse(w.running)


if __name__ == "__main__":
    unittest.main()

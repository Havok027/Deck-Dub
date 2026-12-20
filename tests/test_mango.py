import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import mango  # noqa: E402

LOG = """os,cpu,gpu,ram,kernel,driver,cpuscheduler
Linux,AMD,AMD,16,6.5,Mesa,none
fps,frametime,cpu_load,gpu_load,cpu_temp,gpu_temp,battery
59.8,16.7,30.2,70.1,55,60,80
60.1,16.6,31.0,72.5,56,61,79
"""


def write(d, name, text, age=0):
    p = os.path.join(d, name)
    with open(p, "w") as fh:
        fh.write(text)
    t = time.time() - age
    os.utime(p, (t, t))
    return p


class MangoTest(unittest.TestCase):
    def test_reads_last_row(self):
        d = tempfile.mkdtemp()
        p = write(d, "game_2026.csv", LOG)
        st = mango.read_log(p)
        self.assertEqual((st["fps"], st["gpu_load"], st["battery"]), (60.1, 72.5, 79.0))

    def test_find_log_ignores_summary_and_old(self):
        d = tempfile.mkdtemp()
        write(d, "a_summary.csv", LOG)
        write(d, "old.csv", LOG, age=5000)
        self.assertIsNone(mango.find_log([d]))
        p = write(d, "new.csv", LOG, age=5)
        self.assertEqual(mango.find_log([d]), p)

    def test_config_output_folder(self):
        d = tempfile.mkdtemp()
        c = write(d, "MangoHud.conf", "fps\noutput_folder=/home/deck/logs\n")
        self.assertEqual(mango.config_folders([c]), ["/home/deck/logs"])

    def test_discover_not_found_gives_command(self):
        d = tempfile.mkdtemp()
        old = mango.candidate_dirs
        mango.candidate_dirs = lambda extra=None: [d]
        try:
            r = mango.discover()
        finally:
            mango.candidate_dirs = old
        self.assertFalse(r["found"])
        self.assertIn("mangohud %command%", r["command"])

    def test_discover_found(self):
        d = tempfile.mkdtemp()
        write(d, "g.csv", LOG, age=3)
        old = mango.candidate_dirs
        mango.candidate_dirs = lambda extra=None: [d]
        try:
            r = mango.discover()
        finally:
            mango.candidate_dirs = old
        self.assertTrue(r["found"])
        self.assertEqual(r["stats"]["fps"], 60.1)

    def test_garbage_log_is_safe(self):
        d = tempfile.mkdtemp()
        self.assertEqual(mango.read_log(write(d, "x.csv", "lixo\n\x00\x01")), {})
        self.assertEqual(mango.read_log(os.path.join(d, "nao_existe.csv")), {})


if __name__ == "__main__":
    unittest.main()

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import capture as cap  # noqa: E402
from test_capture import PW_DUMP, png_bytes  # noqa: E402


class CropPixelsTest(unittest.TestCase):
    def test_margins_are_even_and_add_up(self):
        l, t, r, b = cap.crop_pixels([0.1, 0.78, 0.8, 0.16], (1920, 1200))
        self.assertEqual((l, t), (192, 936))
        self.assertTrue(all(v % 2 == 0 for v in (l, t, r, b)))
        self.assertEqual(1920 - l - r, 1536)
        self.assertEqual(1200 - t - b, 192)

    def test_rejects_bad_input(self):
        for crop in (None, [0.1], [1.0, 0, 0.5, 0.5], [0, 0, 0, 0.5], ["a", 0, 1, 1]):
            self.assertIsNone(cap.crop_pixels(crop, (1920, 1080)), crop)
        self.assertIsNone(cap.crop_pixels([0, 0, 1, 1], (0, 0)))

    def test_full_screen_and_edges(self):
        self.assertEqual(cap.crop_pixels([0, 0, 1, 1], (1280, 720)), (0, 0, 0, 0))
        l, t, r, b = cap.crop_pixels([0.99, 0.99, 1, 1], (1280, 720))
        self.assertGreaterEqual(1280 - l - r, 4)
        self.assertGreaterEqual(720 - t - b, 4)


def runner(tmp, fail_targets=(), log=None):
    log = log if log is not None else []

    def run(cmd, timeout):
        log.append(cmd)
        if cmd[0] == "pw-dump":
            return 0, PW_DUMP, ""
        if cmd[0] == "gst-launch-1.0":
            tgt = [c for c in cmd if c.startswith(("path=", "target-object="))][0]
            if tgt in fail_targets:
                return 1, "", "no target"
            loc = [c for c in cmd if c.startswith("location=")][0][9:]
            with open(loc, "wb") as fh:
                fh.write(png_bytes(64, 32))
            return 0, "", ""
        return 0, "", ""
    return run, log


class CaptureRegionTest(unittest.TestCase):
    def setUp(self):
        cap._TARGET.clear()
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name

    def tearDown(self):
        cap._TARGET.clear()
        self._t.cleanup()

    def which(self, name):
        return "/usr/bin/" + name

    def test_pipeline_has_crop_and_remembers_target(self):
        run, log = runner(self.d)
        res = cap.capture_region(self.d, [0.1, 0.78, 0.8, 0.16], (1920, 1200), run, self.which)
        self.assertTrue(res["ok"])
        cmd = [c for c in log if c[0] == "gst-launch-1.0"][0]
        self.assertIn("videocrop", cmd)
        self.assertIn("left=192", cmd)
        self.assertIn("video/x-raw,width=1280", cmd)  # 1536 px de largura é reduzido
        self.assertEqual(cap._TARGET["t"], "path=57")
        n = len([c for c in log if c[0] == "pw-dump"])
        cap.capture_region(self.d, [0.1, 0.78, 0.8, 0.16], (1920, 1200), run, self.which)
        self.assertEqual(len([c for c in log if c[0] == "pw-dump"]), n)  # não consultou de novo

    def test_narrow_crop_is_not_scaled(self):
        run, log = runner(self.d)
        cap.capture_region(self.d, [0.1, 0.8, 0.4, 0.1], (1920, 1200), run, self.which)
        self.assertFalse(any(str(c).startswith("video/x-raw,width") for c in log[-1]))

    def test_stale_target_is_rediscovered(self):
        cap._TARGET["t"] = "path=999"
        run, log = runner(self.d, fail_targets=("path=999",))
        res = cap.capture_region(self.d, [0, 0.8, 1, 0.1], (1280, 720), run, self.which)
        self.assertTrue(res["ok"])
        self.assertEqual(cap._TARGET["t"], "path=57")

    def test_failures(self):
        run, _ = runner(self.d, fail_targets=("path=57", "target-object=1234", "target-object=gamescope"))
        self.assertEqual(cap.capture_region(self.d, [0, 0.8, 1, 0.1], (1280, 720), run, self.which)["error"], "gst_failed")
        self.assertEqual(cap.capture_region(self.d, [0, 0.8, 1, 0.1], (0, 0), run, self.which)["error"], "no_size")
        self.assertEqual(cap.capture_region(self.d, [0, 0.8, 1, 0.1], (1280, 720), run, lambda n: None)["error"], "no_gst")


if __name__ == "__main__":
    unittest.main()

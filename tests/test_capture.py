import json
import os
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import capture as cap  # noqa: E402

PW_DUMP = json.dumps([
    {"id": 31, "type": "PipeWire:Interface:Node", "info": {"props": {"node.name": "alsa_output.x", "media.class": "Audio/Sink"}}},
    {"id": 57, "type": "PipeWire:Interface:Node",
     "info": {"props": {"node.name": "gamescope", "media.class": "Video/Source", "object.serial": 1234}}},
    {"id": 58, "type": "PipeWire:Interface:Port", "info": {"props": {"node.name": "gamescope"}}},
])


def png_bytes(w, h):
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + os.urandom(3 * w) for _ in range(h))  # ruído: não comprime, passa do mínimo de 1 KB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def fake_run(tmp, fail_targets=(), have_png=True, node=True):
    calls = []

    def run(cmd, timeout):
        calls.append(cmd)
        if cmd[0] == "pw-dump":
            return (0, PW_DUMP, "") if node else (0, "[]", "")
        if cmd[0] == "gst-inspect-1.0":
            return (0, "", "") if (cmd[-1] != "pngenc" or have_png) else (1, "", "")
        if cmd[0] == "gamescopectl":
            return 1, "", "sem gamescope"
        if cmd[0] == "pgrep":
            return 0, "1\n", ""
        if cmd[0] == "gst-launch-1.0":
            if "filesrc" in cmd:  # miniatura: falha de propósito para cair no arquivo original
                return 1, "", "sem decodebin"
            tgt = [c for c in cmd if c.startswith(("path=", "target-object="))][0]
            if tgt in fail_targets:
                return 1, "", "no target"
            loc = [c for c in cmd if c.startswith("location=")][0][9:]
            with open(loc, "wb") as fh:
                fh.write(png_bytes(128, 64))
            return 0, "", ""
        raise AssertionError(cmd)

    run.calls = calls
    return run


class CaptureTest(unittest.TestCase):
    def test_find_node(self):
        n = cap.find_gamescope_node(fake_run(None))
        self.assertEqual((n["id"], n["serial"]), (57, 1234))
        self.assertIsNone(cap.find_gamescope_node(fake_run(None, node=False)))

    def test_image_size_png(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.png")
            open(p, "wb").write(png_bytes(128, 64))
            self.assertEqual(cap.image_size(p), (128, 64))
            self.assertEqual(cap.image_size(os.path.join(d, "nada")), (0, 0))

    def test_capture_ok_first_target(self):
        with tempfile.TemporaryDirectory() as d:
            r = cap.capture_frame(d, fake_run(d), lambda x: "/usr/bin/" + x)
            self.assertTrue(r["ok"])
            self.assertEqual((r["w"], r["h"], r["method"]), (128, 64, "path=57 pngenc"))

    def test_capture_falls_to_next_target(self):
        with tempfile.TemporaryDirectory() as d:
            r = cap.capture_frame(d, fake_run(d, fail_targets=("path=57",)), lambda x: "/x")
            self.assertTrue(r["ok"])
            self.assertTrue(r["method"].startswith("target-object=1234"))

    def test_capture_uses_jpeg_when_no_png_encoder(self):
        with tempfile.TemporaryDirectory() as d:
            run = fake_run(d, have_png=False)
            r = cap.capture_frame(d, run, lambda x: "/x")
            self.assertTrue(r["file"].endswith(".jpg"))
            self.assertIn("jpegenc", r["method"])

    def test_capture_errors(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cap.capture_frame(d, fake_run(d), lambda x: None)["error"], "no_gst")
            r = cap.capture_frame(d, fake_run(d, fail_targets=("target-object=gamescope",), node=False), lambda x: "/x")
            self.assertEqual(r["error"], "no_node")
            r = cap.capture_frame(d, fake_run(d, fail_targets=("path=57", "target-object=1234", "target-object=gamescope")), lambda x: "/x")
            self.assertEqual(r["error"], "gst_failed")

    def test_small_frames_are_retried_then_best_is_used(self):
        with tempfile.TemporaryDirectory() as d:
            base = fake_run(d)

            def run(cmd, timeout):
                if cmd[0] == "gst-launch-1.0" and "filesrc" not in cmd:
                    loc = [c for c in cmd if c.startswith("location=")][0][9:]
                    with open(loc, "wb") as fh:
                        fh.write(png_bytes(40, 20))  # ~2,4 KB: acima de 1 KB, abaixo do mínimo da foto inteira
                    return 0, "", ""
                return base(cmd, timeout)

            old = cap.time.sleep
            cap.time.sleep = lambda s: None
            try:
                r = cap.capture_frame(d, run, lambda x: "/x")
            finally:
                cap.time.sleep = old
            self.assertTrue(r["ok"] and r.get("weak"))
            self.assertTrue(os.path.isfile(r["file"]))

    def test_capture_command_uses_snapshot_and_buffers(self):
        with tempfile.TemporaryDirectory() as d:
            run = fake_run(d)
            cap.capture_frame(d, run, lambda x: "/x")
            cmd = [c for c in run.calls if c[0] == "gst-launch-1.0"][0]
            self.assertIn("snapshot=true", cmd)
            self.assertIn("num-buffers=5", cmd)
            self.assertIn("-e", cmd)

    def test_diagnose(self):
        ids = {c["id"]: c for c in cap.diagnose(fake_run(None), lambda x: "/usr/bin/" + x)}
        self.assertTrue(ids["gst"]["ok"] and ids["node"]["ok"] and ids["pngenc"]["ok"] and ids["gamescope"]["ok"])
        ids = {c["id"]: c for c in cap.diagnose(fake_run(None, node=False), lambda x: None)}
        self.assertFalse(ids["gst"]["ok"] or ids["node"]["ok"] or ids["pwdump"]["ok"])

    def test_preview_falls_back_to_original_when_small(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "capture.png")
            open(p, "wb").write(png_bytes(128, 64))
            url = cap.preview_data_url(p, fake_run(d))
            self.assertTrue(url.startswith("data:image/png;base64,"))
            self.assertIsNone(cap.preview_data_url(p, fake_run(d), max_raw=10))


    def test_preview_retries_with_explicit_decoder(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "capture.png")
            open(p, "wb").write(png_bytes(128, 64))
            seen = []

            def run(cmd, timeout):
                seen.append(cmd)
                if "pngdec" in cmd:
                    loc = [c for c in cmd if c.startswith("location=") and c.endswith(".jpg")][0][9:]
                    open(loc, "wb").write(b"\xff\xd8" + b"x" * 900)
                    return 0, "", ""
                return 1, "", "decodebin falhou"

            url = cap.preview_data_url(p, run)
            self.assertTrue(url.startswith("data:image/jpeg;base64,"))
            self.assertEqual(len(seen), 2)


class GamescopectlTest(unittest.TestCase):
    """0.8.8: print manual pelo gamescopectl, fallback e orçamento curto."""

    def test_prefer_ctl_for_manual_photo(self):
        with tempfile.TemporaryDirectory() as d:
            base = fake_run(d)
            def run(cmd, timeout):
                if cmd[0] == "gamescopectl":
                    with open(cmd[2], "wb") as fh:
                        fh.write(png_bytes(128, 64))
                    return 0, "", ""
                return base(cmd, timeout)
            r = cap.capture_frame(d, run, lambda x: "/x", prefer_ctl=True)
            self.assertTrue(r["ok"])
            self.assertEqual(r["method"], "gamescopectl screenshot")

    def test_ctl_is_fallback_when_pipewire_fails(self):
        with tempfile.TemporaryDirectory() as d:
            base = fake_run(d, fail_targets=("path=57", "target-object=1234", "target-object=gamescope"))
            def run(cmd, timeout):
                if cmd[0] == "gamescopectl":
                    with open(cmd[2], "wb") as fh:
                        fh.write(png_bytes(128, 64))
                    return 0, "", ""
                return base(cmd, timeout)
            r = cap.capture_frame(d, run, lambda x: "/x")
            self.assertTrue(r["ok"])
            self.assertEqual(r["method"], "gamescopectl screenshot")

    def test_failed_targets_are_not_retried_three_times(self):
        with tempfile.TemporaryDirectory() as d:
            run = fake_run(d, fail_targets=("path=57", "target-object=1234", "target-object=gamescope"))
            r = cap.capture_frame(d, run, lambda x: "/x")
            self.assertFalse(r["ok"])
            launches = [c for c in run.calls if c[0] == "gst-launch-1.0"]
            self.assertEqual(len(launches), 3)  # 1x por alvo, sem voltas (antes: até 9)
            self.assertIn("gamescopectl", r["detail"])


if __name__ == "__main__":
    unittest.main()

import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ocr_worker as worker  # noqa: E402

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    HAVE_IMG = True
except ImportError:
    HAVE_IMG = False


class FakeOut:
    txts = ("Hello world",)
    boxes = ([[0, 0], [10, 0], [10, 5], [0, 5]],)
    scores = (0.95,)


def shot(path, text=None, size=(400, 100)):
    img = Image.new("RGB", size, (30, 40, 70))
    if text:
        ImageDraw.Draw(img).rectangle((20, 30, 200, 60), fill=(240, 240, 240))
    img.save(path)


@unittest.skipUnless(HAVE_IMG, "sem Pillow/numpy")
class ServerTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.a = os.path.join(self._t.name, "a.png")
        self.loads = 0
        self.clock = [0.0]

        def fake_load(models, lang, threads=2):
            self.loads += 1
            return lang

        self.patches = [mock.patch.object(worker, "load_engine", fake_load),
                        mock.patch.object(worker, "recognize", lambda eng, path: FakeOut())]
        for p in self.patches:
            p.start()
        self.s = worker.Server(2, now=lambda: self.clock[0])

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self._t.cleanup()

    def scan(self, **kw):
        return self.s.handle({"cmd": "scan", "image": self.a, "key": "g:r1", "lang": "english", "models": "m", **kw})

    def test_reads_only_after_change_then_stable(self):
        shot(self.a)
        self.assertEqual(self.scan()["state"], "changing")  # primeira vez: ainda não conhece a área
        self.assertEqual(self.scan()["state"], "read")     # parou: lê
        self.assertEqual(self.scan()["state"], "idle")     # nada mudou: não lê
        self.assertEqual(self.scan()["state"], "idle")
        self.assertEqual(self.loads, 1)
        shot(self.a, text=True)
        self.assertEqual(self.scan()["state"], "changing")
        shot(self.a, text=True)
        res = self.scan()
        self.assertEqual((res["state"], res["lines"][0]["text"]), ("read", "Hello world"))

    def test_areas_are_independent_and_crop_works(self):
        shot(self.a)
        self.scan()
        self.assertEqual(self.scan(key="g:r2")["state"], "changing")
        res = self.scan(crop=[0, 0, 0.5, 1.0])  # outro recorte: a forma da miniatura muda
        self.assertEqual(res["state"], "changing")

    def test_model_reused_per_language_and_unloaded_when_idle(self):
        shot(self.a)
        self.s.handle({"cmd": "read", "image": self.a, "lang": "english", "models": "m"})
        self.s.handle({"cmd": "read", "image": self.a, "lang": "english", "models": "m"})
        self.assertEqual(self.loads, 1)
        self.s.handle({"cmd": "read", "image": self.a, "lang": "korean", "models": "m"})
        self.assertEqual(self.loads, 2)
        self.clock[0] += worker.IDLE_UNLOAD + 1
        self.s.maybe_unload()
        self.assertIsNone(self.s.engine)

    def test_serve_loop_protocol(self):
        shot(self.a)
        reqs = "\n".join(json.dumps(r) for r in (
            {"id": 1, "cmd": "ping"},
            {"id": 2, "cmd": "read", "image": self.a, "lang": "english", "models": "m", "crop": [0, 0, 0.5, 0.5]},
            {"id": 3, "cmd": "nada"},
            {"id": 4, "cmd": "read", "image": "/nao/existe.png", "lang": "english", "models": "m"},
            {"id": 5, "cmd": "bye"}, {"id": 6, "cmd": "ping"})) + "\n"
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            self.assertEqual(worker.serve(2, io.StringIO(reqs)), 0)
        out = [json.loads(l[len(worker.MARK):]) for l in buf.getvalue().splitlines() if l.startswith(worker.MARK)]
        self.assertEqual([o["id"] for o in out], [1, 2, 3, 4, 5])
        self.assertTrue(out[0]["ok"] and out[1]["ok"])
        self.assertFalse(out[2]["ok"] or out[3]["ok"])


if __name__ == "__main__":
    unittest.main()

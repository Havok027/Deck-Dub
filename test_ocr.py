import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import ocr  # noqa: E402
import ocr_worker as worker  # noqa: E402


try:  # no CI não há Pillow nem numpy: os testes que dependem deles são pulados
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAVE_IMG = True
except ImportError:
    HAVE_IMG = False


class FakeNew:
    txts = ("Olá", "Mundo")
    boxes = ([[0, 0], [10, 0], [10, 5], [0, 5]], [[0, 10], [10, 10], [10, 15], [0, 15]])
    scores = (0.98, 0.5)


def subtitle_image(path, with_text=True, w=1920, h=1080):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (w, h), (40, 60, 90))
    if with_text:
        d = ImageDraw.Draw(img)
        font = ImageFont.load_default(size=56)
        d.text((w // 2, int(h * 0.86)), "Eu nao sei se vamos conseguir chegar a tempo", fill="white", font=font,
               anchor="mm", stroke_width=4, stroke_fill="black")
    img.save(path)


class WorkerParseTest(unittest.TestCase):
    def test_new_api(self):
        lines = worker.parse(FakeNew())
        self.assertEqual([l["text"] for l in lines], ["Olá", "Mundo"])
        self.assertEqual(lines[1]["score"], 0.5)
        self.assertEqual(lines[0]["box"][2], [10.0, 5.0])

    def test_empty_and_old_api(self):
        class Empty:
            txts, boxes, scores = None, None, None
        self.assertEqual(worker.parse(Empty()), [])
        out = ([[[[0, 0], [4, 0], [4, 2], [0, 2]], "texto", 0.9]], [0.1])
        self.assertEqual(worker.parse(out)[0]["text"], "texto")
        self.assertEqual(worker.parse((None, 0.1)), [])

    def test_rects_are_fractions_of_full_image(self):
        lines = worker.to_rects(worker.parse(FakeNew()), (100, 200), (1000, 500))
        self.assertEqual(lines[0]["rect"], [0.1, 0.4, 0.11, 0.41])

    def test_usage_error(self):
        self.assertEqual(worker.main([]), 2)

    def test_opt(self):
        a = ["read", "--crop", "0.1", "0.2", "0.3", "0.4", "--lang", "korean"]
        self.assertEqual(worker.opt(a, "--crop", 4), ["0.1", "0.2", "0.3", "0.4"])
        self.assertEqual(worker.opt(a, "--lang"), "korean")
        self.assertIsNone(worker.opt(a, "--nada"))
        self.assertEqual(worker.opt(["--lang"], "--lang", default="x"), "x")


@unittest.skipUnless(HAVE_IMG, "sem Pillow/numpy")
class DetectTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.p = os.path.join(self._t.name, "a.png")

    def tearDown(self):
        self._t.cleanup()

    def test_finds_outlined_subtitle_at_bottom(self):
        subtitle_image(self.p)
        rects = worker.detect_subtitles(self.p)
        self.assertGreaterEqual(len(rects), 1)
        x, y, w, h = rects[0]
        self.assertGreater(y, 0.70)
        self.assertLess(y + h, 1.0001)
        self.assertGreater(w, 0.3)
        self.assertLess(h, 0.2)

    def test_nothing_on_plain_images(self):
        from PIL import Image
        for color in ((120, 120, 120), (255, 255, 255), (10, 10, 10)):
            Image.new("RGB", (1280, 720), color).save(self.p)
            self.assertEqual(worker.detect_subtitles(self.p), [], color)

    def test_prepare_crop_and_fractions(self):
        subtitle_image(self.p, with_text=False, w=1000, h=500)
        tmp, size, off = worker.prepare(self.p, ["0.1", "0.2", "0.5", "0.4"])
        from PIL import Image
        self.assertEqual(size, (1000, 500))
        self.assertEqual(off, (100, 100))
        self.assertEqual(Image.open(tmp).size, (500, 200))
        os.remove(tmp)

    def test_cli_detect_prints_marker(self):
        subtitle_image(self.p)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(worker.main(["detect", "--image", self.p]), 0)
        line = [l for l in buf.getvalue().splitlines() if l.startswith(worker.MARK)][-1]
        self.assertTrue(json.loads(line[len(worker.MARK):])["ok"])


@unittest.skipUnless(HAVE_IMG, "sem Pillow/numpy")
class LangsTest(unittest.TestCase):
    def run_langs(self, scores):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.png")
            Image.new("RGB", (200, 100), "white").save(p)

            class Out:
                def __init__(self, fam):
                    n = scores[fam]
                    self.txts = ("x" * 10,) * n
                    self.boxes = ([[0, 0], [1, 0], [1, 1], [0, 1]],) * n
                    self.scores = (0.9,) * n

            orig = (worker.load_engine, worker.recognize)
            worker.load_engine = lambda models, fam, threads=2: fam
            worker.recognize = lambda eng, path: Out(eng)
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    worker.main(["langs", "--image", p, "--models", d, "--families", ",".join(scores)])
            finally:
                worker.load_engine, worker.recognize = orig
            line = [l for l in buf.getvalue().splitlines() if l.startswith(worker.MARK)][-1]
            return json.loads(line[len(worker.MARK):])

    def test_picks_best_family(self):
        r = self.run_langs({"english": 1, "korean": 6})
        self.assertEqual(r["best"], "korean")

    def test_tie_prefers_first_listed(self):
        r = self.run_langs({"english": 6, "latin": 6, "ch": 6})
        self.assertEqual(r["best"], "english")

    def test_nothing_read_gives_no_best(self):
        self.assertEqual(self.run_langs({"english": 0, "korean": 0})["best"], "")


class StoreTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name
        self._shared, self._eng = ocr.SHARED_FILES, ocr.FAMILIES["english"]["files"]
        ocr.SHARED_FILES = [("u/det", "det.onnx", 100), ("u/cls", "cls.onnx", 10)]
        ocr.FAMILIES["english"]["files"] = [("u/rec", "english_rec.onnx", 60), ("u/dict", "english_dict.txt", 8)]
        self.calls = []

    def tearDown(self):
        ocr.SHARED_FILES, ocr.FAMILIES["english"]["files"] = self._shared, self._eng
        self._t.cleanup()

    def store(self, fail=()):
        def dl(url, dest, expected, log):
            self.calls.append(url)
            if url in fail:
                raise RuntimeError("falhou")
            open(dest, "wb").write(b"x" * expected)
        return ocr.ModelStore(os.path.join(self.tmp, "m"), download=dl)

    def test_ensure_downloads_only_missing(self):
        s = self.store()
        self.assertFalse(s.installed("english"))
        self.assertEqual(s.size_mb("english"), round(178 / 1e6, 1))
        self.assertTrue(s.ensure("english", lambda l: None))
        self.assertTrue(s.installed("english"))
        self.assertEqual(self.calls, ["u/det", "u/cls", "u/rec", "u/dict"])
        self.calls.clear()
        self.assertTrue(s.ensure("english", lambda l: None))
        self.assertEqual(self.calls, [])

    def test_retry_then_fail(self):
        s = self.store(fail=("u/rec",))
        self.assertFalse(s.ensure("english", lambda l: None))
        self.assertEqual(self.calls.count("u/rec"), 2)
        self.assertFalse(s.installed("english"))
        self.assertFalse(s.ensure("naoexiste", lambda l: None))

    def test_wrong_size_counts_as_missing(self):
        s = self.store()
        os.makedirs(s.dir)
        open(os.path.join(s.dir, "det.onnx"), "wb").write(b"<html>erro</html>")  # página de erro no lugar do modelo
        s.ensure("english", lambda l: None)
        self.assertIn("u/det", self.calls)

    def test_size_ok_window(self):
        p = os.path.join(self.tmp, "f")
        open(p, "wb").write(b"x" * 100)
        self.assertTrue(ocr.size_ok(p, 100) and ocr.size_ok(p, 150) and ocr.size_ok(p, 60))
        self.assertFalse(ocr.size_ok(p, 300) or ocr.size_ok(p, 40) or ocr.size_ok(p + "x", 100))


class FakeModels:
    def __init__(self, tmp, ok=True, installed=("english",)):
        self.dir = os.path.join(tmp, "m")
        self.ok = ok
        self.have = set(installed)
        self.ensured = []

    def ensure(self, family, log):
        self.ensured.append(family)
        if self.ok:
            self.have.add(family)
        return self.ok

    def installed(self, family):
        return family in self.have

    def size_mb(self, family):
        return 7.8


class Rig:
    """Monta um OcrManager com comandos de mentira e guarda o que foi chamado."""

    def __init__(self, tmp, has_pip=True, py="/usr/bin/python3", ver="3.13.1", free=10**10,
                 fail_on=None, fetch_ok=True, models_ok=True):
        self.cmds = []
        self.fail_on = fail_on or ()
        self.fetch_ok = fetch_ok
        self.fetched = []
        self.models = FakeModels(tmp, ok=models_ok)

        def probe(cmd, env):
            if cmd[1] == "-c":
                return (0, ver + "\n") if cmd[0] == py else (127, "")
            if cmd[1:3] == ["-m", "pip"]:
                return (0, "pip 24") if has_pip else (1, "No module named pip")
            raise AssertionError(cmd)

        def stream(cmd, env, log, timeout):
            self.cmds.append((cmd, env))
            log("$ " + " ".join(cmd[:4]))
            for key in self.fail_on:
                if key in " ".join(cmd):
                    return 1
            return 0

        def fetch(url, path):
            self.fetched.append(url)
            if not self.fetch_ok:
                raise OSError("sem rede")
            open(path, "w").write("# get-pip")

        self.m = ocr.OcrManager(os.path.join(tmp, "ocr"), tmp, stream=stream, probe=probe, fetch=fetch,
                                which=lambda x: None, free=lambda p: free, models=self.models)
        os.makedirs(self.m.base, exist_ok=True)

    def install(self):
        return self.m._do_install()

    def wait(self):
        for _ in range(200):
            if not self.m._running and not self.m._dl["running"]:
                return
            time.sleep(0.02)


class InstallTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_happy_path_with_system_pip(self):
        r = Rig(self.tmp)
        self.assertEqual(r.install(), (True, ""))
        joined = [" ".join(c) for c, _ in r.cmds]
        self.assertEqual(len(joined), 3)
        self.assertIn("rapidocr onnxruntime", joined[0])
        self.assertIn("--target " + r.m.site, joined[0])
        self.assertIn("opencv-python-headless", joined[1])
        self.assertIn("selftest --models " + r.models.dir + " --lang english", joined[2])
        self.assertEqual(r.cmds[2][1]["PYTHONPATH"], r.m.site)
        self.assertEqual(r.models.ensured, ["english"])
        self.assertEqual(r.m.status()["python"], "/usr/bin/python3")

    def test_bootstraps_pip_when_missing(self):
        r = Rig(self.tmp, has_pip=False)
        self.assertEqual(r.install(), (True, ""))
        self.assertEqual(r.fetched, [ocr.GET_PIP_URL])
        self.assertEqual(r.cmds[1][1]["PYTHONPATH"], r.m.boot)

    def test_errors(self):
        self.assertEqual(Rig(self.tmp, py="/outro").install(), (False, "no_python"))
        self.assertEqual(Rig(self.tmp, ver="3.6.9").install(), (False, "no_python"))
        self.assertEqual(Rig(self.tmp, free=100).install(), (False, "no_space"))
        self.assertEqual(Rig(self.tmp, has_pip=False, fetch_ok=False).install(), (False, "pip_failed"))
        self.assertEqual(Rig(self.tmp, has_pip=False, fail_on=("get-pip",)).install(), (False, "pip_failed"))
        self.assertEqual(Rig(self.tmp, fail_on=("rapidocr",)).install(), (False, "install_failed"))
        self.assertEqual(Rig(self.tmp, models_ok=False).install(), (False, "models_failed"))
        self.assertEqual(Rig(self.tmp, fail_on=("selftest",)).install(), (False, "selftest_failed"))

    def test_opencv_failure_is_not_fatal(self):
        self.assertEqual(Rig(self.tmp, fail_on=("opencv-python-headless",)).install(), (True, ""))

    def test_thread_sets_state(self):
        r = Rig(self.tmp)
        self.assertEqual(r.m.status()["state"], "none")
        self.assertTrue(r.m.start_install())
        r.wait()
        st = r.m.status()
        self.assertEqual(st["state"], "ready")
        self.assertTrue(any("Pronto" in l for l in st["log"]))
        self.assertEqual([f["id"] for f in st["families"]], ocr.FAMILY_ORDER)
        r2 = Rig(self.tmp + "/b", fail_on=("rapidocr",))
        r2.m.start_install()
        r2.wait()
        self.assertEqual((r2.m.status()["state"], r2.m.status()["error"]), ("error", "install_failed"))

    def test_install_family(self):
        r = Rig(self.tmp)
        self.assertFalse(r.m.install_family("naoexiste"))
        self.assertTrue(r.m.install_family("korean"))
        r.wait()
        self.assertEqual(r.models.ensured, ["korean"])
        st = r.m.status()
        self.assertEqual(st["download"], {"family": "korean", "running": False, "error": ""})
        self.assertTrue([f for f in st["families"] if f["id"] == "korean"][0]["installed"])
        r.models.ok = False
        r.m.install_family("latin")
        r.wait()
        self.assertEqual(r.m.status()["download"]["error"], "models_failed")

    def test_remove(self):
        r = Rig(self.tmp)
        r.install()
        self.assertTrue(r.m.remove())
        self.assertFalse(os.path.exists(r.m.base))
        self.assertEqual(r.m.status()["state"], "none")


class ReadTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name
        self.img = os.path.join(self.tmp, "a.png")
        open(self.img, "wb").write(b"x")

    def tearDown(self):
        self._t.cleanup()

    def mgr(self, stdout=b"", stderr=b"", exc=None, ready=True, installed=("english", "korean"), popen=None):
        calls = []

        class FakePopen:
            """Espelha a parte da API do subprocess.Popen usada pelo OcrManager."""

            def __init__(self, cmd, **kw):
                calls.append((cmd, kw))
                self.pid = 999999
                self.returncode = None

            def communicate(self, timeout=None):
                if exc:
                    raise exc
                self.returncode = 0
                return stdout, stderr

            def poll(self):
                return self.returncode

            def kill(self):
                self.returncode = -9

            def wait(self, timeout=None):
                if self.returncode is None:
                    self.returncode = 0
                return self.returncode

        self.n = getattr(self, "n", 0) + 1  # pasta própria por gerente, para o "pronto" de um não vazar para o outro
        m = ocr.OcrManager(os.path.join(self.tmp, f"ocr{self.n}"), self.tmp, popen=popen or FakePopen,
                           models=FakeModels(self.tmp, installed=installed))
        if ready:
            os.makedirs(m.base, exist_ok=True)
            json.dump({"python": "/usr/bin/python3"}, open(m.ready_file, "w"))
        m.calls = calls
        return m

    @staticmethod
    def good(**extra):
        payload = {"ok": True, "lines": [{"text": "Oi", "score": 0.9, "box": [], "rect": []}], "ms": 1200, **extra}
        return "ruído\n".encode() + (ocr.MARK + json.dumps(payload)).encode() + b"\n"

    def test_read_builds_command_with_lang_and_crop(self):
        m = self.mgr(stdout=self.good())
        r = m.read_image(self.img, "korean", [0.1, 0.7, 0.8, 0.2])
        self.assertTrue(r["ok"])
        cmd, kw = m.calls[0]
        self.assertEqual(cmd[2:], ["read", "--image", self.img, "--models", m.models.dir, "--lang", "korean",
                                   "--crop", "0.1000", "0.7000", "0.8000", "0.2000"])
        self.assertEqual(kw["env"]["PYTHONPATH"], m.site)

    def test_read_defaults_and_errors(self):
        m = self.mgr(stdout=self.good())
        m.read_image(self.img, "xx")
        self.assertIn("english", m.calls[0][0])
        self.assertNotIn("--crop", m.calls[0][0])
        self.assertEqual(self.mgr(ready=False).read_image(self.img)["error"], "not_ready")
        self.assertEqual(self.mgr().read_image(self.tmp + "/nada.png")["error"], "no_capture")
        self.assertEqual(self.mgr(installed=("english",)).read_image(self.img, "korean")["error"], "lang_missing")
        r = self.mgr(stdout=(ocr.MARK + json.dumps({"ok": False, "error": "boom"})).encode()).read_image(self.img)
        self.assertEqual((r["error"], r["detail"]), ("ocr_failed", "boom"))
        self.assertEqual(self.mgr(stderr=b"Traceback").read_image(self.img)["error"], "ocr_failed")
        self.assertEqual(self.mgr(exc=subprocess.TimeoutExpired("x", 120)).read_image(self.img)["error"], "timeout")

    def test_detect_regions(self):
        m = self.mgr(stdout=(ocr.MARK + json.dumps({"ok": True, "rects": [[0.1, 0.8, 0.8, 0.1]]})).encode())
        self.assertEqual(m.detect_regions(self.img)["rects"], [[0.1, 0.8, 0.8, 0.1]])
        self.assertEqual(m.calls[0][0][2:6], ["find", "--image", self.img, "--models"])
        m2 = self.mgr(installed=("korean",), stdout=(ocr.MARK + json.dumps({"ok": True, "rects": []})).encode())
        m2.detect_regions(self.img)
        self.assertEqual(m2.calls[0][0][2:], ["detect", "--image", self.img])
        self.assertEqual(self.mgr(ready=False).detect_regions(self.img)["error"], "not_ready")

    def test_detect_language_needs_two_families(self):
        self.assertEqual(self.mgr(installed=("english",)).detect_language(self.img)["error"], "few_langs")
        m = self.mgr(stdout=(ocr.MARK + json.dumps({"ok": True, "best": "korean", "scores": []})).encode())
        self.assertEqual(m.detect_language(self.img, [0, 0.5, 1, 0.5])["best"], "korean")
        cmd = m.calls[0][0]
        self.assertEqual(cmd[cmd.index("--families") + 1], "english,korean")
        self.assertIn("--crop", cmd)

    def test_shutdown_closes_persistent_ocr_and_enable_restarts_it(self):
        m = self.mgr()
        script = (
            "import json,sys\n"
            "for line in sys.stdin:\n"
            " req=json.loads(line)\n"
            " print('@@RESULT@@'+json.dumps({'id':req['id'],'ok':True,'state':'idle','lines':[],'ms':1}),flush=True)\n"
        )
        m.server_factory = lambda cmd, env=None: ocr.WorkerProcess([sys.executable, "-c", script], env=env)
        try:
            self.assertTrue(m.scan_image(self.img, "g:r1")["ok"])
            self.assertTrue(m.server_info()["alive"])
            m.shutdown_server()
            m.shutdown_server()  # idempotente
            self.assertEqual(m.server_info(), {"alive": False, "starts": 0})
            # Ciclo destacado/manual antigo não recria o processo após fechar.
            self.assertEqual(m.scan_image(self.img, "g:r1")["error"], "ocr_stopped")
            self.assertFalse(m.server_info()["alive"])
            m.enable_server()
            self.assertTrue(m.read_fast(self.img)["ok"])
            self.assertTrue(m.server_info()["alive"])
        finally:
            m.shutdown_server()

    def test_shutdown_kills_active_one_shot_and_manual_retry_works(self):
        started = threading.Event()
        killed = threading.Event()
        made = []

        class BlockingPopen:
            pid = 999998

            def __init__(self, cmd, **kw):
                self.returncode = None
                made.append(self)
                started.set()

            def communicate(self, timeout=None):
                killed.wait(5)
                return b"", b""

            def poll(self):
                return self.returncode

            def kill(self):
                self.returncode = -9
                killed.set()

            def wait(self, timeout=None):
                return self.returncode

        class GoodPopen:
            pid = 999997
            returncode = 0

            def __init__(self, cmd, **kw):
                made.append(self)

            def communicate(self, timeout=None):
                return ReadTest.good(), b""

            def poll(self):
                return 0

            def kill(self):
                pass

            def wait(self, timeout=None):
                return 0

        factories = [BlockingPopen, GoodPopen]
        m = self.mgr(popen=lambda cmd, **kw: factories.pop(0)(cmd, **kw))
        out = []
        th = threading.Thread(target=lambda: out.append(m.read_image(self.img)))
        th.start()
        self.assertTrue(started.wait(2))
        m.shutdown_server()
        th.join(2)
        self.assertFalse(th.is_alive())
        self.assertTrue(killed.is_set())
        self.assertEqual(out[0]["error"], "ocr_stopped")
        # Uso manual posterior não fica bloqueado pelo fechamento anterior.
        self.assertTrue(m.read_image(self.img)["ok"])
        self.assertEqual(len(made), 2)

    def test_shutdown_does_not_cancel_install_or_download_state(self):
        m = self.mgr()
        m._running = True
        m._dl = {"family": "korean", "running": True, "error": ""}
        m.shutdown_server()
        self.assertTrue(m._running)
        self.assertTrue(m._dl["running"])

    def test_crop_args_validation(self):
        self.assertEqual(ocr.crop_args(None), [])
        self.assertEqual(ocr.crop_args([0.1, 0.2]), [])
        self.assertEqual(ocr.crop_args([1.5, 0, 1, 1]), [])
        self.assertEqual(ocr.crop_args([0, 0, 0, 1]), [])
        self.assertEqual(ocr.crop_args(["a", 0, 1, 1]), [])
        self.assertEqual(ocr.crop_args([0, 0, 1, 1]), ["--crop", "0.0000", "0.0000", "1.0000", "1.0000"])


if __name__ == "__main__":
    unittest.main()

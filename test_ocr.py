import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import ocr  # noqa: E402
import ocr_worker as worker  # noqa: E402


class FakeNew:
    txts = ("Olá", "Mundo")
    boxes = ([[0, 0], [10, 0], [10, 5], [0, 5]], [[0, 10], [10, 10], [10, 15], [0, 15]])
    scores = (0.98, 0.5)


class WorkerParseTest(unittest.TestCase):
    def test_new_api(self):
        lines = worker.parse(FakeNew())
        self.assertEqual([l["text"] for l in lines], ["Olá", "Mundo"])
        self.assertEqual(lines[1]["score"], 0.5)
        self.assertEqual(lines[0]["box"][2], [10.0, 5.0])

    def test_new_api_empty_and_none(self):
        class Empty:
            txts, boxes, scores = None, None, None
        self.assertEqual(worker.parse(Empty()), [])

    def test_old_api(self):
        out = ([[[[0, 0], [4, 0], [4, 2], [0, 2]], "texto", 0.9]], [0.1])
        self.assertEqual(worker.parse(out)[0]["text"], "texto")
        self.assertEqual(worker.parse((None, 0.1)), [])

    def test_main_usage_error(self):
        self.assertEqual(worker.main([]), 2)


class Rig:
    """Monta um OcrManager com comandos de mentira e guarda o que foi chamado."""

    def __init__(self, tmp, has_pip=True, py="/usr/bin/python3", ver="3.13.1", free=10**10,
                 fail_on=None, fetch_ok=True):
        self.cmds = []
        self.fail_on = fail_on or ()
        self.fetch_ok = fetch_ok
        self.fetched = []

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
                                which=lambda x: None, free=lambda p: free)
        os.makedirs(self.m.base, exist_ok=True)

    def install(self):
        return self.m._do_install()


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
        self.assertIn("install --upgrade", joined[0])
        self.assertIn("rapidocr onnxruntime", joined[0])
        self.assertIn("--target " + r.m.site, joined[0])
        self.assertIn("opencv-python-headless", joined[1])
        self.assertIn("--selftest", joined[2])
        self.assertEqual(r.cmds[2][1]["PYTHONPATH"], r.m.site)
        self.assertNotIn("PYTHONPATH", r.cmds[0][1])
        self.assertEqual(r.m.status()["python"], "/usr/bin/python3")
        self.assertEqual(r.m._ready()["version"], "3.13.1")

    def test_bootstraps_pip_when_missing(self):
        r = Rig(self.tmp, has_pip=False)
        self.assertEqual(r.install(), (True, ""))
        self.assertEqual(r.fetched, [ocr.GET_PIP_URL])
        self.assertTrue(r.cmds[0][0][1].endswith("get-pip.py"))
        self.assertEqual(r.cmds[1][1]["PYTHONPATH"], r.m.boot)  # pip novo vem do bootstrap

    def test_errors(self):
        self.assertEqual(Rig(self.tmp, py="/outro").install(), (False, "no_python"))
        self.assertEqual(Rig(self.tmp, ver="3.6.9").install(), (False, "no_python"))
        self.assertEqual(Rig(self.tmp, free=100).install(), (False, "no_space"))
        self.assertEqual(Rig(self.tmp, has_pip=False, fetch_ok=False).install(), (False, "pip_failed"))
        self.assertEqual(Rig(self.tmp, has_pip=False, fail_on=("get-pip",)).install(), (False, "pip_failed"))
        self.assertEqual(Rig(self.tmp, fail_on=("rapidocr",)).install(), (False, "install_failed"))
        self.assertEqual(Rig(self.tmp, fail_on=("--selftest",)).install(), (False, "selftest_failed"))

    def test_opencv_failure_is_not_fatal(self):
        r = Rig(self.tmp, fail_on=("opencv-python-headless",))
        self.assertEqual(r.install(), (True, ""))

    def test_thread_sets_state_and_blocks_double_start(self):
        r = Rig(self.tmp)
        self.assertEqual(r.m.status()["state"], "none")
        self.assertTrue(r.m.start_install())
        for _ in range(100):
            if r.m.status()["state"] != "installing":
                break
            import time
            time.sleep(0.02)
        st = r.m.status()
        self.assertEqual(st["state"], "ready")
        self.assertTrue(any("Pronto" in l for l in st["log"]))
        r2 = Rig(self.tmp + "/b", fail_on=("rapidocr",))
        r2.m.start_install()
        for _ in range(100):
            if r2.m.status()["state"] != "installing":
                break
            import time
            time.sleep(0.02)
        self.assertEqual((r2.m.status()["state"], r2.m.status()["error"]), ("error", "install_failed"))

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

    def mgr(self, stdout=b"", stderr=b"", exc=None, ready=True):
        calls = []

        def run(cmd, **kw):
            calls.append((cmd, kw))
            if exc:
                raise exc
            return subprocess.CompletedProcess(cmd, 0, stdout, stderr)

        m = ocr.OcrManager(os.path.join(self.tmp, "ocr"), self.tmp, run=run)
        if ready:
            os.makedirs(m.base, exist_ok=True)
            json.dump({"python": "/usr/bin/python3"}, open(m.ready_file, "w"))
        m.calls = calls
        return m

    def test_reads_result_line_amid_noise(self):
        payload = {"ok": True, "lines": [{"text": "Oi", "score": 0.9, "box": []}], "ms": 1200, "load_ms": 800}
        out = b"log ruidoso\n" + (ocr.MARK + json.dumps(payload)).encode() + b"\n"
        m = self.mgr(stdout=out)
        r = m.read_image(self.img)
        self.assertTrue(r["ok"])
        self.assertEqual(r["lines"][0]["text"], "Oi")
        cmd, kw = m.calls[0]
        self.assertEqual(cmd[2:], ["--image", self.img])
        self.assertEqual(kw["env"]["PYTHONPATH"], m.site)

    def test_errors(self):
        self.assertEqual(self.mgr(ready=False).read_image(self.img)["error"], "not_ready")
        self.assertEqual(self.mgr().read_image(self.tmp + "/nada.png")["error"], "no_capture")
        r = self.mgr(stdout=(ocr.MARK + json.dumps({"ok": False, "error": "boom"})).encode()).read_image(self.img)
        self.assertEqual((r["error"], r["detail"]), ("ocr_failed", "boom"))
        r = self.mgr(stderr=b"Traceback ...").read_image(self.img)
        self.assertEqual(r["error"], "ocr_failed")
        r = self.mgr(exc=subprocess.TimeoutExpired("x", 120)).read_image(self.img)
        self.assertEqual(r["error"], "timeout")


if __name__ == "__main__":
    unittest.main()

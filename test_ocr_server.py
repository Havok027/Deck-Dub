import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ocr_server import WorkerProcess  # noqa: E402

FAKE = r'''
import json, sys
for line in sys.stdin:
    req = json.loads(line)
    print("barulho qualquer", flush=True)
    if req.get("cmd") == "die":
        sys.exit(3)
    if req.get("cmd") == "hang":
        import time; time.sleep(30)
    if req.get("cmd") == "fail":
        print("@@RESULT@@" + json.dumps({"id": req["id"], "ok": False, "error": "boom"}), flush=True)
        continue
    print("@@RESULT@@" + json.dumps({"id": req["id"], "ok": True, "echo": req.get("v")}), flush=True)
'''


class WorkerProcessTest(unittest.TestCase):
    def setUp(self):
        self.t = 0.0
        self.w = WorkerProcess([sys.executable, "-c", FAKE], idle_s=10, now=lambda: self.t)

    def tearDown(self):
        self.w.close()

    def test_roundtrip_reuses_process(self):
        self.assertEqual(self.w.request({"cmd": "x", "v": 1}, 10)["echo"], 1)
        self.assertEqual(self.w.request({"cmd": "x", "v": 2}, 10)["echo"], 2)
        self.assertEqual(self.w.starts, 1)

    def test_error_result_is_mapped(self):
        res = self.w.request({"cmd": "fail"}, 10)
        self.assertEqual((res["ok"], res["error"], res["detail"]), (False, "ocr_failed", "boom"))

    def test_dead_process_is_restarted_next_time(self):
        res = self.w.request({"cmd": "die"}, 10)
        self.assertFalse(res["ok"])
        self.assertEqual(self.w.request({"cmd": "x", "v": 5}, 10)["echo"], 5)
        self.assertEqual(self.w.starts, 2)

    def test_timeout_kills_and_recovers(self):
        res = self.w.request({"cmd": "hang"}, 0.5)
        self.assertEqual(res["error"], "timeout")
        self.assertFalse(self.w.alive())
        self.assertEqual(self.w.request({"cmd": "x", "v": 7}, 10)["echo"], 7)

    def test_idle_shutdown(self):
        self.w.request({"cmd": "x"}, 10)
        self.assertFalse(self.w.idle_check())
        self.t += 11
        self.assertTrue(self.w.idle_check())
        self.assertFalse(self.w.alive())

    def test_missing_executable(self):
        w = WorkerProcess(["/nao/existe/python"])
        self.assertEqual(w.request({"cmd": "x"}, 2)["error"], "ocr_failed")


    def test_circuit_breaker_stops_restart_loop(self):
        # 0.8.8: worker morrendo repetido não é recriado sem parar.
        for _ in range(3):
            self.assertFalse(self.w.request({"cmd": "die"}, 10)["ok"])
        starts = self.w.starts
        res = self.w.request({"cmd": "x", "v": 1}, 10)
        self.assertFalse(res["ok"])
        self.assertIn("pausado", res["detail"])
        self.assertEqual(self.w.starts, starts)  # não subiu outro processo
        self.t += 200  # cooldown passou: volta a tentar
        self.assertEqual(self.w.request({"cmd": "x", "v": 9}, 10)["echo"], 9)


if __name__ == "__main__":
    unittest.main()

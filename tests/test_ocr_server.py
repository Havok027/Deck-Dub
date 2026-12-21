import os
import sys
import threading
import time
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
    if req.get("cmd") == "spawn_hang":
        import subprocess, time
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        print(f"CHILD {child.pid}", flush=True)
        time.sleep(30)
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

    def test_close_interrupts_hang_and_repeated_close_does_not_trip_breaker(self):
        for _ in range(3):
            out = []
            th = threading.Thread(target=lambda: out.append(self.w.request({"cmd": "hang"}, 30)))
            th.start()
            time.sleep(0.15)
            self.w.close()
            self.w.close()  # idempotente
            th.join(2)
            self.assertFalse(th.is_alive())
            self.assertEqual(out[0]["error"], "ocr_stopped")
            self.assertFalse(self.w.alive())
        # Fechamento intencional não é falha: religar sobe limpo, sem cooldown.
        self.assertEqual(self.w.request({"cmd": "x", "v": 11}, 10)["echo"], 11)

    def test_queued_request_does_not_restart_after_close(self):
        out = []
        first = threading.Thread(target=lambda: out.append(self.w.request({"cmd": "hang"}, 30)))
        second = threading.Thread(target=lambda: out.append(self.w.request({"cmd": "x", "v": 1}, 30)))
        first.start()
        time.sleep(0.15)
        second.start()
        time.sleep(0.15)  # segundo já capturou a época e espera no lock
        self.w.close()
        first.join(2)
        second.join(2)
        self.assertFalse(first.is_alive() or second.is_alive())
        self.assertEqual([r["error"] for r in out], ["ocr_stopped", "ocr_stopped"])
        self.assertEqual(self.w.starts, 1)
        self.assertFalse(self.w.alive())
        self.assertEqual(self.w.request({"cmd": "x", "v": 2}, 10)["echo"], 2)
        self.assertEqual(self.w.starts, 2)

    def test_close_kills_child_process_group(self):
        out = []
        th = threading.Thread(target=lambda: out.append(self.w.request({"cmd": "spawn_hang"}, 30)))
        th.start()
        child_pid = None
        for _ in range(50):
            for line in self.w.tail:
                if line.startswith("CHILD "):
                    child_pid = int(line.split()[1])
            if child_pid:
                break
            time.sleep(0.05)
        self.assertIsNotNone(child_pid)
        self.w.close()
        th.join(2)
        self.assertFalse(th.is_alive())
        self.assertEqual(out[0]["error"], "ocr_stopped")
        for _ in range(50):
            try:
                with open(f"/proc/{child_pid}/stat", encoding="utf-8") as fh:
                    state = fh.read().rsplit(") ", 1)[-1].split()[0]
                if state == "Z":
                    break
            except OSError:
                break
            time.sleep(0.05)
        else:
            self.fail("filho do OCR continuou vivo após o fechamento")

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

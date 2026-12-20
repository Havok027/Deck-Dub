import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import overlay  # noqa: E402
import overlay_x11  # noqa: E402

REGS = [{"id": "r1", "x": 0.1, "y": 0.7, "w": 0.8, "h": 0.2, "enabled": True},
        {"id": "r2", "x": 0.0, "y": 0.0, "w": 0.2, "h": 0.1, "enabled": False}]


class FakeHelper:
    def __init__(self, ok=True):
        self.ok, self.error, self.sent, self.alive = ok, "" if ok else "no_display", [], False
        self.starts = 0

    def start(self):
        self.starts += 1
        self.alive = self.ok
        if self.ok:
            self.error = ""
        return self.ok

    def send(self, items):
        if not self.alive:
            return False
        self.sent.append(items)
        return True

    def stop(self):
        self.alive = False


def ctl(helper, cfg=None, now=None):
    d = tempfile.mkdtemp()
    path = os.path.join(d, "overlay.json")
    if cfg is not None:
        with open(path, "w") as fh:
            json.dump(cfg, fh)
    events = []
    kw = {"now": now} if now else {}
    return overlay.OverlayController(path, helper, lambda n, p: events.append((n, p)), **kw), events


class StateTest(unittest.TestCase):
    def test_only_enabled_regions_with_text(self):
        s = overlay.OverlayState()
        s.set_regions(REGS)
        self.assertTrue(s.set_text("r1", "Olá", [0.1, 0.7, 0.8, 0.2]))
        self.assertFalse(s.set_text("r1", "Olá", [0.1, 0.7, 0.8, 0.2]))  # igual: nada a avisar
        s.set_text("r2", "x", [0, 0, 0.2, 0.1])
        self.assertEqual([i["id"] for i in s.items()], ["r1"])
        self.assertTrue(s.clear("r1"))
        self.assertEqual(s.items(), [])

    def test_boxes_keep_their_own_rects(self):
        s = overlay.OverlayState()
        s.set_regions(REGS)
        boxes = [{"id": f"r1.{i}", "rect": [0.2, 0.08 + i * 0.12, 0.6, 0.04], "text": f"T{i}"} for i in range(7)]
        self.assertTrue(s.set_items("r1", boxes))
        items = s.items()
        self.assertEqual(len(items), 7)
        self.assertEqual([i["text"] for i in items], [f"T{i}" for i in range(7)])
        self.assertEqual(items[3]["rect"], boxes[3]["rect"])

    def test_text_is_capped(self):
        s = overlay.OverlayState()
        s.set_regions(REGS)
        s.set_text("r1", "a" * 5000, [0.1, 0.7, 0.8, 0.2])
        self.assertEqual(len(s.items()[0]["text"]), overlay.MAX_TEXT)


class ControllerTest(unittest.TestCase):
    def test_phase_b_when_helper_starts(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "B")
        self.assertTrue(c.view()["visible_without_qam"])
        boxes = [{"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "Olá"},
                 {"id": "r1.1", "rect": [0.2, 0.6, 0.6, 0.04], "text": "Tchau"}]
        c.on_event("auto_translation", {"region": "r1", "items": boxes})
        self.assertEqual([i["text"] for i in h.sent[-1]], ["Olá", "Tchau"])  # boxes separadas no helper
        self.assertEqual(h.sent[-1][0]["rect"], boxes[0]["rect"])
        self.assertEqual(ev[-1][1]["items"], [])  # na Fase B o front não desenha nada

    def test_fallback_to_phase_a_is_flagged_as_qam_only(self):
        c, ev = ctl(FakeHelper(ok=False))
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "A")
        self.assertFalse(c.view()["visible_without_qam"])  # Fase A só aparece com o QAM aberto
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "Olá"}]})
        self.assertEqual(ev[-1][1]["items"][0]["text"], "Olá")
        self.assertEqual(ev[-1][1]["helper_error"], "no_display")

    def test_phase_a_retries_helper_with_backoff(self):
        t = [0.0]
        h = FakeHelper(ok=False)
        c, ev = ctl(h, now=lambda: t[0])
        c.on_auto_start(REGS)
        self.assertEqual((c.phase, h.starts), ("A", 1))
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        self.assertEqual(h.starts, 1)  # ainda na espera
        h.ok = True  # o XWayland apareceu
        t[0] += overlay.RETRY_MIN_S + 1
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        self.assertEqual(c.phase, "B")
        self.assertEqual(h.sent[-1][0]["text"], "Oi")

    def test_helper_dies_midway_is_restarted(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        h.alive = False
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        self.assertEqual(c.phase, "B")  # tentou subir de novo em vez de cair na Fase A em silêncio
        self.assertEqual(h.sent[-1][0]["text"], "Oi")

    def test_helper_dies_and_cannot_restart_falls_back_to_a(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        h.alive, h.ok, h.error = False, False, "no_display"
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        self.assertEqual(c.phase, "A")
        self.assertEqual(ev[-1][1]["items"][0]["text"], "Oi")

    def test_helper_off_in_old_config_is_ignored(self):
        # Configuração antiga desligando o helper deixava a tradução só com o QAM aberto.
        h = FakeHelper()
        c, _ = ctl(h, {"enabled": True, "helper": False})
        c.on_auto_start(REGS)
        self.assertEqual((c.phase, h.alive), ("B", True))

    def test_disabled_and_stop(self):
        h = FakeHelper()
        c, ev = ctl(h, {"enabled": False})
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "off")
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "x"}]})
        self.assertEqual(c.state.items(), [])
        c2, ev2 = ctl(FakeHelper())
        c2.on_auto_start(REGS)
        c2.on_auto_stop()
        self.assertEqual((c2.phase, ev2[-1][1]["auto"]), ("off", False))

    def test_events_ignored_when_auto_is_off(self):
        c, ev = ctl(FakeHelper())
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "x"}]})
        self.assertEqual(ev, [])


class X11HelperPureTest(unittest.TestCase):
    def test_wrap(self):
        w = overlay_x11.wrap("aa bb cc dd", 5, len)
        self.assertEqual(w, ["aa bb", "cc dd"])

    def test_to_px(self):
        self.assertEqual(overlay_x11.to_px([0.5, 0.25, 0.25, 0.5], 1000, 800), (500, 200, 250, 400))


@unittest.skipUnless(shutil.which("Xvfb"), "Xvfb ausente")
class X11HelperIntegrationTest(unittest.TestCase):
    def test_helper_starts_draws_and_stops(self):
        xv = subprocess.Popen(["Xvfb", ":93", "-screen", "0", "800x600x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        old = os.environ.get("DISPLAY")
        os.environ["DISPLAY"] = ":93"
        try:
            for _ in range(30):
                if os.path.exists('/tmp/.X11-unix/X93'):
                    break
                time.sleep(0.2)
            time.sleep(0.5)
            h = overlay.Helper(os.path.join(ROOT, overlay.HELPER))
            ok = h.start()
            if not ok:  # ambiente sem ARGB/fonte/libs: o helper avisa e a Fase A assume (validado no aparelho)
                self.assertTrue(h.error)
                self.assertFalse(h.running)
                self.skipTest(f"helper indisponível neste ambiente: {h.error}")
            self.assertTrue(h.send([{"rect": [0.1, 0.7, 0.8, 0.2], "text": "Texto de teste com acentuação"}]))
            time.sleep(0.3)
            self.assertTrue(h.running)
            h.stop()
            self.assertFalse(h.running)
        finally:
            xv.terminate()
            if old is None:
                os.environ.pop("DISPLAY", None)
            else:
                os.environ["DISPLAY"] = old


class HelperFailTest(unittest.TestCase):
    def test_no_display_reports_error(self):
        env = dict(os.environ)
        for k in ("DISPLAY", "XAUTHORITY"):
            os.environ.pop(k, None)
        try:
            h = overlay.Helper(os.path.join(ROOT, overlay.HELPER))
            ok = h.start()
        finally:
            os.environ.update({k: v for k, v in env.items() if k in ("DISPLAY", "XAUTHORITY")})
        if not ok:
            self.assertTrue(h.error)  # no_display / no_xlib: a Fase A assume
            self.assertFalse(h.running)


if __name__ == "__main__":
    unittest.main()

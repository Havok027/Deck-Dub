import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import screen  # noqa: E402
from auto import TranslationCache  # noqa: E402


def L(text, x0, y0, x1, y1, score=0.95):
    return {"text": text, "score": score, "rect": [x0, y0, x1, y1]}


MENU = [L("PLAY", 0.45, 0.50, 0.52, 0.54), L("OPTIONS", 0.44, 0.60, 0.53, 0.64), L("QUIT", 0.46, 0.70, 0.51, 0.74)]
DIALOG = [L("Long time back humans put this rock,", 0.1, 0.80, 0.9, 0.84), L("and nobody remembers why.", 0.1, 0.86, 0.6, 0.90)]


class PlanTest(unittest.TestCase):
    def test_menu_is_translated_line_by_line(self):
        items = screen.plan_items(MENU, "r1")
        self.assertEqual([i["original"] for i in items], ["PLAY", "OPTIONS", "QUIT"])
        self.assertEqual(len({i["id"] for i in items}), 3)

    def test_dialog_is_one_block(self):
        items = screen.plan_items(DIALOG, "r2")
        self.assertEqual(len(items), 1)
        self.assertIn("rock", items[0]["original"])
        x, y, w, h = items[0]["rect"]
        self.assertLessEqual(x + w, 1.0001)
        self.assertLessEqual(y + h, 1.0001)

    def test_ignores_low_score_and_noise(self):
        lines = [L("PLAY", 0.4, 0.5, 0.5, 0.54, score=0.2), L("1.1.0A", 0.4, 0.9, 0.5, 0.94), L("-", 0.1, 0.1, 0.2, 0.2)]
        self.assertEqual(screen.plan_items(lines, "r"), [])

    def test_mixed_scene_is_not_joined_into_one_block(self):
        lines = MENU + DIALOG + [L("Health is low", 0.05, 0.05, 0.25, 0.09)]
        items = screen.plan_items(lines, "r")
        originals = [i["original"] for i in items]
        self.assertEqual(len(items), 5)  # 3 botões + diálogo de 2 linhas + aviso
        self.assertIn("PLAY", originals)
        self.assertTrue(any(o.startswith("Long time back") for o in originals))
        self.assertFalse(any("PLAY" in o and "Long" in o for o in originals))

    def test_single_short_line_is_block(self):
        self.assertEqual(len(screen.plan_items([L("QUIT", 0.4, 0.5, 0.5, 0.54)], "r")), 1)


class TranslateScreenTest(unittest.TestCase):
    def deps(self, lines_by_area=None, cap_ok=True, tr_ok=True, regions=None):
        self.calls = []
        lines_by_area = lines_by_area or {}

        def read(file, lang, crop):
            return {"ok": True, "lines": lines_by_area.get(round(crop[1], 2), [])}

        def translate(text):
            self.calls.append(text)
            return {"ok": True, "text": text.upper() + "-PT"} if tr_ok else {"ok": False, "error": "quota"}

        regs = regions if regions is not None else [
            {"id": "a", "x": 0.4, "y": 0.4, "w": 0.2, "h": 0.4, "lang": "english", "enabled": True},
            {"id": "b", "x": 0.1, "y": 0.8, "w": 0.8, "h": 0.15, "lang": "english", "enabled": True},
            {"id": "c", "x": 0.0, "y": 0.0, "w": 0.1, "h": 0.1, "lang": "english", "enabled": False}]
        return screen.ScreenDeps(
            capture=lambda: {"ok": True, "file": "/x.png", "w": 1920, "h": 1200} if cap_ok else {"ok": False, "error": "no_node"},
            regions=lambda: regs, read=read, translate=translate, cache=TranslationCache(), preview=lambda f: "data:image/jpeg;base64,xx")

    def test_full_flow_with_cache(self):
        d = self.deps({0.4: MENU, 0.8: DIALOG})
        d.cache.put("PLAY", "JOGAR")
        out = screen.translate_screen(d)
        self.assertTrue(out["ok"])
        texts = {i["original"]: i["text"] for i in out["items"]}
        self.assertEqual(texts["PLAY"], "JOGAR")
        self.assertEqual(texts["OPTIONS"], "OPTIONS-PT")
        self.assertNotIn("PLAY", self.calls)
        self.assertEqual(len(out["items"]), 4)
        self.assertEqual(out["frame"][:10], "data:image")

    def test_no_regions(self):
        self.assertEqual(screen.translate_screen(self.deps(regions=[]))["error"], "no_regions")

    def test_capture_error(self):
        self.assertEqual(screen.translate_screen(self.deps(cap_ok=False))["error"], "no_node")

    def test_no_text_means_no_calls(self):
        d = self.deps({})
        out = screen.translate_screen(d)
        self.assertTrue(out["ok"])
        self.assertEqual(out["items"], [])
        self.assertEqual(self.calls, [])
        self.assertEqual(out["skipped"], 2)

    def test_translation_failure_reported(self):
        out = screen.translate_screen(self.deps({0.4: MENU}, tr_ok=False))
        self.assertFalse(out["ok"])
        self.assertEqual(out["error"], "quota")

    def test_disabled_area_is_skipped(self):
        d = self.deps({0.0: MENU})
        self.assertEqual(screen.translate_screen(d)["items"], [])


if __name__ == "__main__":
    unittest.main()

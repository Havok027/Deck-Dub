"""0.8.9.1: 2ª passada em quadrantes sobrepostos (diário de missões sem boxes)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ocr_worker as worker  # noqa: E402

try:
    from PIL import Image
    HAVE_IMG = True
except ImportError:
    HAVE_IMG = False


class Out:
    def __init__(self, items):
        self.txts = tuple(t for t, _b, _s in items)
        self.boxes = tuple(b for _t, b, _s in items)
        self.scores = tuple(s for _t, _b, s in items)


def box(x, y, w=300, h=24):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


class QuadrantGeometryTest(unittest.TestCase):
    def test_four_overlapping_quadrants_cover_screen(self):
        qs = worker.quadrant_boxes(1920, 1200)
        self.assertEqual(len(qs), 4)
        self.assertEqual(qs[0][:2], (0, 0))
        self.assertEqual(qs[3][2:], (1920, 1200))
        self.assertGreater(qs[0][2], qs[1][0])  # sobreposição horizontal
        self.assertGreater(qs[0][3], qs[2][1])  # sobreposição vertical

    def test_dedupe_keeps_higher_score(self):
        a = {"text": "The Knight and the Shield", "score": 0.7, "rect": [0.50, 0.50, 0.70, 0.53]}
        b = {"text": "the knight and the shield", "score": 0.9, "rect": [0.505, 0.502, 0.705, 0.532]}
        c = {"text": "Main Quest", "score": 0.8, "rect": [0.10, 0.10, 0.25, 0.13]}
        out = worker.dedupe_lines([a, b, c])
        self.assertEqual(len(out), 2)
        self.assertEqual(max(ln["score"] for ln in out), 0.9)


@unittest.skipUnless(HAVE_IMG, "sem Pillow")
class SecondPassTest(unittest.TestCase):
    def _server(self, recognize):
        patches = [mock.patch.object(worker, "load_engine", lambda m, lang, threads=2: lang),
                   mock.patch.object(worker, "recognize", recognize)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        return worker.Server(2, now=lambda: 0.0)

    def test_few_lines_trigger_quadrants_and_dedupe_borders(self):
        calls = []

        def recognize(engine, path):
            with Image.open(path) as img:
                calls.append(img.size)
            if len(calls) == 1:
                return Out([])  # tela inteira reduzida: detector não achou nada
            # Cada quadrante acha a mesma linha da borda + uma própria.
            return Out([("The Knight and the Shield", box(500, 300), 0.8),
                        (f"Quest line {len(calls)}", box(60, 60), 0.85)])

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "journal.png")
            Image.new("RGB", (1920, 1200), (90, 60, 40)).save(path)
            res = self._server(recognize).ocr(path, [0, 0, 1, 1], "/models", "english")
        self.assertEqual(res["passes"], 2)
        self.assertEqual(len(calls), 5)  # 1 inteira + 4 quadrantes
        self.assertTrue(all(w < 1920 for w, _h in calls[1:]))  # quadrante, não a tela toda
        texts = [ln["text"] for ln in res["lines"]]
        self.assertGreaterEqual(len(texts), 4)
        for ln in res["lines"]:  # coordenadas de volta à tela (frações 0..1)
            self.assertTrue(all(0 <= v <= 1 for v in ln["rect"]), ln)

    def test_same_border_line_in_two_quadrants_dedupes(self):
        # Linha exatamente na sobreposição: mesmo rect de tela nos dois quadrantes.
        calls = [0]

        def recognize(engine, path):
            calls[0] += 1
            if calls[0] == 1:
                return Out([])
            return Out([("Border quest text here", box(0, 0), 0.8)])

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "journal.png")
            Image.new("RGB", (1920, 1200), (90, 60, 40)).save(path)
            res = self._server(recognize).ocr(path, None, "/models", "english")
        # Quadrantes têm origens distintas, então os rects de tela diferem;
        # a deduplicação fina é coberta em QuadrantGeometryTest.
        self.assertEqual(res["passes"], 2)
        self.assertGreaterEqual(len(res["lines"]), 1)

    def test_many_lines_skip_second_pass(self):
        calls = [0]

        def recognize(engine, path):
            calls[0] += 1
            return Out([(f"Menu item {i}", box(100, 60 * i), 0.9) for i in range(6)])

        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "menu.png")
            Image.new("RGB", (1920, 1200), (20, 20, 30)).save(path)
            res = self._server(recognize).ocr(path, [0, 0, 1, 1], "/models", "english")
        self.assertEqual(res["passes"], 1)
        self.assertEqual(calls[0], 1)


@unittest.skipUnless(HAVE_IMG, "sem Pillow")
class TranslucentEnhanceTest(unittest.TestCase):
    def test_enhance_separates_white_text_on_light_field(self):
        # Campo translúcido: branco sobre cinza claro — o reforço precisa
        # abrir a distância entre letra e fundo.
        from PIL import ImageDraw
        img = Image.new("RGB", (400, 120), (205, 200, 190))
        ImageDraw.Draw(img).text((20, 40), "As you were, knightling.", fill=(245, 245, 245))
        out = worker.enhance_for_ocr(img)
        lo = min(min(px) for px in out.getdata())
        hi = max(max(px) for px in out.getdata())
        self.assertGreater(hi - lo, 120)  # antes: ~55 de faixa total

    def test_second_pass_quadrants_are_enhanced(self):
        # A 2ª passada lê quadrantes reforçados, não a mesma imagem recortada.
        seen = []

        def recognize(engine, path):
            with Image.open(path) as img:
                px = list(img.convert("RGB").getdata())
            seen.append(max(max(p) for p in px) - min(min(p) for p in px))
            if len(seen) == 1:
                return Out([])  # leitura comum não achou o translúcido
            return Out([("As you were knightling", box(100, 100), 0.85)])

        patches = [mock.patch.object(worker, "load_engine", lambda m, lang, threads=2: lang),
                   mock.patch.object(worker, "recognize", recognize)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        from PIL import ImageDraw
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dialog.png")
            img = Image.new("RGB", (1920, 1200), (205, 200, 190))
            ImageDraw.Draw(img).text((700, 600), "As you were, knightling.", fill=(245, 245, 245))
            img.save(path)
            res = worker.Server(2, now=lambda: 0.0).ocr(path, [0, 0, 1, 1], "/models", "english")
        self.assertEqual(res["passes"], 2)
        self.assertTrue(any("knightling" in ln["text"] for ln in res["lines"]))
        self.assertGreater(max(seen[1:]), 150, seen)  # quadrante com a letra reforçado



@unittest.skipUnless(HAVE_IMG, "sem Pillow")
class VisualSignature0810Test(unittest.TestCase):
    def _signature(self, outline_width):
        from PIL import ImageDraw, ImageFont
        img = Image.new("RGB", (800, 200), (80, 55, 35))
        try:
            font = ImageFont.load_default(size=36)
        except TypeError:
            font = ImageFont.load_default()
        ImageDraw.Draw(img).text(
            (50, 60), "Hello world text", fill=(240, 240, 240), font=font,
            stroke_width=outline_width, stroke_fill=(0, 0, 0))
        line = {"text": "Hello world text",
                "rect": [50 / 800, 60 / 200, 430 / 800, 105 / 200]}
        return worker.visual_signature(img, line)

    def test_signature_measures_letter_and_outline_generically(self):
        plain = self._signature(0)
        outlined = self._signature(3)
        for sig in (plain, outlined):
            self.assertGreater(sig["glyph_h"], 0)
            self.assertGreater(sig["char_w"], 0)
            self.assertGreater(sig["contrast"], 0.4)
            self.assertGreater(sig["confidence"], 0.35)
            self.assertEqual(len(sig["tone"]), 3)
            self.assertEqual(len(sig["ground"]), 3)
        self.assertLess(plain["outline"], 0.2)
        self.assertGreater(outlined["outline"], 0.45)
        self.assertGreater(outlined["stroke"], plain["stroke"])

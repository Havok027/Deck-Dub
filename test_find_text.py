import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import ocr_worker as worker  # noqa: E402


def line(x0, y0, x1, y1, text="HELLO", score=0.9):
    return {"text": text, "score": score, "rect": [x0, y0, x1, y1]}


class GroupLinesTest(unittest.TestCase):
    def test_stacked_menu_buttons_stay_separate_boxes(self):
        # 0.8.3: cada botão é uma box rente à escrita; unir o menu unia as traduções.
        lines = [line(0.1, 0.30 + i * 0.07, 0.25, 0.34 + i * 0.07) for i in range(4)]
        areas = worker.group_lines(lines)
        self.assertEqual(len(areas), 4)
        self.assertTrue(all(a["lines"] == 1 for a in areas))

    def test_two_line_subtitle_is_one_tight_box(self):
        lines = [line(0.1, 0.80, 0.9, 0.84, "Long time back humans put this rock,"),
                 line(0.1, 0.86, 0.6, 0.90, "and nobody remembers why.")]
        areas = worker.group_lines(lines)
        self.assertEqual(len(areas), 1)
        x, y, w, h = areas[0]["rect"]
        self.assertAlmostEqual(x, 0.096, places=3)
        self.assertGreaterEqual(y, 0.79)  # rente: sem a folga antiga de 0,4x a linha
        self.assertLessEqual(y + h, 0.91)

    def test_same_row_words_join(self):
        lines = [line(0.10, 0.10, 0.18, 0.14), line(0.20, 0.10, 0.28, 0.14), line(0.30, 0.10, 0.38, 0.14)]
        self.assertEqual(len(worker.group_lines(lines)), 1)

    def test_far_apart_stay_separate(self):
        lines = [line(0.05, 0.05, 0.25, 0.09), line(0.20, 0.85, 0.80, 0.90)]
        areas = worker.group_lines(lines)
        self.assertEqual(len(areas), 2)
        self.assertGreater(areas[0]["chars"], 0)

    def test_ignores_low_score_and_noise(self):
        lines = [line(0.1, 0.1, 0.3, 0.14, score=0.2), line(0.1, 0.5, 0.3, 0.54, text="-"), line(0.1, 0.8, 0.5, 0.85, "OK THEN")]
        areas = worker.group_lines(lines)
        self.assertEqual(len(areas), 1)
        self.assertGreater(areas[0]["rect"][1], 0.7)

    def test_rect_is_xywh_inside_screen_and_limited(self):
        lines = [line(0.0, 0.0, 0.2, 0.04), line(0.8, 0.96, 1.0, 1.0)] + [line(0.1, 0.1 + i * 0.12, 0.2, 0.14 + i * 0.12) for i in range(2, 9)]
        areas = worker.group_lines(lines, max_areas=3)
        self.assertLessEqual(len(areas), 3)
        for a in areas:
            x, y, w, h = a["rect"]
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x + w, 1.0001)
            self.assertLessEqual(y + h, 1.0001)

    def test_big_logo_stays_apart_from_small_text(self):
        logo = line(0.30, 0.20, 0.60, 0.40, "DIVINUM")
        play = line(0.40, 0.45, 0.50, 0.49, "PLAY")
        areas = worker.group_lines([logo, play])
        self.assertEqual(len(areas), 2)

    def test_spaced_menu_buttons_stay_separate(self):
        lines = [line(0.42, 0.45 + i * 0.10, 0.52, 0.49 + i * 0.10, w) for i, w in enumerate(("PLAY", "OPTIONS", "EXTRAS", "QUIT"))]
        areas = worker.group_lines(lines)
        self.assertEqual(len(areas), 4)

    def test_seven_subtitles_in_scene(self):
        lines = [line(0.2, 0.08 + i * 0.12, 0.8, 0.12 + i * 0.12, f"Subtitle {i}") for i in range(7)]
        self.assertEqual(len(worker.group_lines(lines)), 7)

    def test_unaligned_far_texts_do_not_join(self):
        lines = [line(0.05, 0.10, 0.15, 0.14), line(0.70, 0.22, 0.90, 0.26)]
        self.assertEqual(len(worker.group_lines(lines)), 2)

    def test_empty(self):
        self.assertEqual(worker.group_lines([]), [])


if __name__ == "__main__":
    unittest.main()

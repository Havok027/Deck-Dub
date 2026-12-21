import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auto  # noqa: E402


def L(text, y=0.1, x=0.1, score=0.9):
    return {"text": text, "score": score, "rect": [x, y, x + 0.2, y + 0.05]}


REGION = {"id": "r1", "x": 0.1, "y": 0.7, "w": 0.8, "h": 0.2, "lang": "english", "mode": "auto",
          "interval": 2, "enabled": True}


class Fake:
    """Mundo falso: cada chamada fica registrada e as respostas são fáceis de programar."""

    def __init__(self):
        self.t = 0.0
        self.scans = []
        self.scan_answers = []
        self.reads = 0
        self.read_answers = []
        self.translations = []
        self.tr_ok = True
        self.captures = 0
        self.cap_ok = True
        self.emitted = []
        self.batt = (80, False)
        self.regions = [dict(REGION)]
        self.settings = {}

    def deps(self):
        def capture(crop):
            self.captures += 1
            return {"ok": True, "file": "x.png"} if self.cap_ok else {"ok": False, "error": "gst_failed"}

        def scan(img, key, lang, crop):
            self.scans.append(key)
            return self.scan_answers.pop(0) if self.scan_answers else {"ok": True, "state": "idle"}

        def translate(text):
            self.translations.append(text)
            return {"ok": True, "text": "PT:" + text} if self.tr_ok else {"ok": False, "error": "quota"}

        def read_now(img, lang, crop):
            self.reads += 1
            return self.read_answers.pop(0) if self.read_answers else {"ok": True, "lines": [L("Hello there")]}

        return auto.Deps(capture=capture, scan=scan, read=read_now,
                         translate=translate, regions=lambda k: self.regions, battery=lambda: self.batt,
                         emit=lambda n, p: self.emitted.append((n, p)), settings=lambda: self.settings)

    def runner(self, **kw):
        r = auto.AutoRunner(self.deps(), auto.TranslationCache(), now=lambda: self.t, **kw)
        r.key = "g"
        return r


def read(*lines):
    return {"ok": True, "state": "read", "lines": list(lines), "ms": 5}


class TextTest(unittest.TestCase):
    def test_reading_order_and_confidence(self):
        text = auto.norm_text([L("two", y=0.5), L("one", y=0.1), L("noise", y=0.3, score=0.2), L("  ", y=0.2)])
        self.assertEqual(text, "one two")

    def test_has_words(self):
        for t in ("", "  ", "12 34", "!!", "a 1", "|"):
            self.assertFalse(auto.has_words(t), t)
        for t in ("Hello", "ok 12", "안녕", "привет"):
            self.assertTrue(auto.has_words(t), t)

    def test_same_text_tolerates_small_ocr_noise(self):
        self.assertTrue(auto.same_text("Hello there friend", "hello there friend"))
        self.assertTrue(auto.same_text("Long time back humans put this rock.", "Long time back humans put this rock,"))
        self.assertFalse(auto.same_text("Hello", "Goodbye now"))


class CacheTest(unittest.TestCase):
    def test_lru_and_normalization(self):
        c = auto.TranslationCache(limit=2)
        c.put("A  b", "1")
        c.put("c", "2")
        self.assertEqual(c.get("a B"), "1")
        c.put("d", "3")
        self.assertIsNone(c.get("c"))
        self.assertEqual(len(c), 2)

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "sub", "c.json")
            c = auto.TranslationCache(p)
            c.put("Hello", "Olá")
            c.save()
            c2 = auto.TranslationCache(p)
            c2.load()
            self.assertEqual(c2.get("hello"), "Olá")
            open(p, "w").write("não é json")
            c3 = auto.TranslationCache(p)
            c3.load()
            self.assertEqual(len(c3), 0)


class BatteryTest(unittest.TestCase):
    def test_reads_battery_and_ignores_others(self):
        with tempfile.TemporaryDirectory() as d:
            for name, typ in (("AC", "Mains"), ("BAT0", "Battery")):
                os.makedirs(os.path.join(d, name))
                open(os.path.join(d, name, "type"), "w").write(typ + "\n")
            open(os.path.join(d, "BAT0", "capacity"), "w").write("42\n")
            open(os.path.join(d, "BAT0", "status"), "w").write("Discharging\n")
            self.assertEqual(auto.read_battery(d), (42, False))
            open(os.path.join(d, "BAT0", "status"), "w").write("Charging\n")
            self.assertEqual(auto.read_battery(d), (42, True))
        self.assertIsNone(auto.read_battery("/nao/existe"))


class RunnerTest(unittest.TestCase):
    def test_changing_then_stable_reads_and_translates_once(self):
        f = Fake()
        r = f.runner()
        f.scan_answers = [{"ok": True, "state": "changing"}, read(L("Hello there"))]
        r.cycle(REGION)
        self.assertEqual(f.translations, [])
        r.cycle(REGION)
        self.assertEqual(f.translations, ["Hello there"])
        st = r.status()["regions"][0]
        self.assertEqual(st["last_translation"], "PT:Hello there")
        self.assertEqual(f.emitted[-1][0], "auto_translation")

    def test_no_words_never_reaches_translation(self):
        f = Fake()
        r = f.runner()
        for txt in ("", "123 45", "!!"):
            f.scan_answers = [read(L(txt))]
            r.cycle(REGION)
        f.scan_answers = [read()]
        r.cycle(REGION)
        self.assertEqual(f.translations, [])
        self.assertEqual(r.tot["no_text"], 4)

    def test_same_text_is_not_translated_again_and_cache_is_used(self):
        f = Fake()
        r = f.runner()
        f.scan_answers = [read(L("Hello there")), read(L("Hello there")), read(L("Other line")), read(L("Hello there"))]
        for _ in range(4):
            r.cycle(REGION)
        self.assertEqual(f.translations, ["Hello there", "Other line"])
        self.assertEqual(r.tot["same"], 1)
        self.assertEqual(r.tot["cached"], 1)

    def test_idle_interval_backs_off(self):
        f = Fake()
        r = f.runner()
        waits = []
        for _ in range(7):
            r.cycle(REGION)
            waits.append(round(r.states["r1"]["next_at"] - f.t))
        self.assertEqual(waits, [2, 2, 4, 4, 4, 8, 8])  # 1x nas 2 primeiras paradas, 2x até a 5ª, depois 4x
        f.scan_answers = [{"ok": True, "state": "changing"}]
        r.cycle(REGION)
        self.assertEqual(round(r.states["r1"]["next_at"] - f.t), 2)

    def test_failed_translation_retries_later_without_new_ocr(self):
        f = Fake()
        r = f.runner()
        f.tr_ok = False
        f.scan_answers = [read(L("Hello there"))]
        r.cycle(REGION)
        self.assertTrue(r.status()["regions"][0]["pending"])
        f.tr_ok = True
        r.cycle(REGION)  # ainda cedo para repetir
        self.assertEqual(len(f.translations), 1)
        f.t += 20
        r.cycle(REGION)
        self.assertEqual(len(f.translations), 2)
        self.assertEqual(r.status()["regions"][0]["last_translation"], "PT:Hello there")
        self.assertFalse(r.status()["regions"][0]["pending"])

    def test_rate_limit_per_minute(self):
        f = Fake()
        r = f.runner(max_per_min=2)
        for i in range(4):
            f.scan_answers = [read(L(f"Line number {chr(97 + i)}x"))]
            r.cycle(REGION)
        self.assertEqual(len(f.translations), 2)
        self.assertEqual(r.tot["rate_limited"], 2)
        f.t += 61
        f.scan_answers = [read(L("Fresh start here"))]
        r.cycle(REGION)
        self.assertEqual(len(f.translations), 4)  # a pendente da pausa por limite volta junto com a nova
        self.assertFalse(r.status()['regions'][0]['pending'])

    def test_capture_failure_backs_off(self):
        f = Fake()
        r = f.runner()
        f.cap_ok = False
        r.cycle(REGION)
        self.assertEqual(f.scans, [])
        self.assertEqual(r.status()["regions"][0]["last_error"], "gst_failed")
        self.assertGreaterEqual(r.states["r1"]["next_at"], 5)

    def test_low_battery_pauses_but_charging_does_not(self):
        f = Fake()
        r = f.runner()
        r.wait = lambda s: None
        f.batt = (10, False)
        r.tick()
        self.assertEqual(r.paused, "battery")
        self.assertEqual(f.captures, 0)
        f.batt = (10, True)
        r.tick()
        self.assertEqual(r.paused, "")
        self.assertEqual(f.captures, 1)

    def test_only_enabled_regions_run_no_manual_mode(self):
        # Manual: só regiões ativadas rodam. (Automático ignora regiões: 0.8.9.1.)
        f = Fake()
        f.settings = {"mode": "manual"}
        f.regions = [dict(REGION), {**REGION, "id": "r2", "mode": "manual"}, {**REGION, "id": "r3", "enabled": False}]
        r = f.runner()
        r.wait = lambda s: None
        r.tick()
        self.assertEqual(f.scans, ["g:r1", "g:r2"])

    def test_once_translates_even_if_same_and_skips_without_words(self):
        f = Fake()
        r = f.runner()
        a = r.once("g", REGION)
        b = r.once("g", REGION)
        self.assertTrue(a["found"] and b["found"])
        self.assertEqual(a["translation"], "PT:Hello there")
        f.deps_read = None
        r.d.read = lambda i, l, c: {"ok": True, "lines": []}
        c = r.once("g", REGION)
        self.assertFalse(c["found"])
        self.assertEqual(len(f.translations), 1)  # a segunda veio do cache

    def test_force_read_bypasses_scan_and_translates(self):
        # 0.8.4: ao ligar o automático / sair da configuração, lê já, sem esperar estabilizar.
        f = Fake()
        r = f.runner()
        r.force_read()
        r.cycle(REGION)
        self.assertEqual(f.scans, [])
        self.assertEqual(f.reads, 1)
        self.assertEqual(f.translations, ["Hello there"])
        self.assertEqual(r.tot["ocr"], 1)

    def test_animated_scene_eventually_reads(self):
        # Menu com água/árvores animadas: a área nunca "para de mudar" e Leituras ficava em 0.
        f = Fake()
        r = f.runner()
        f.scan_answers = [{"ok": True, "state": "changing"}] * 3
        r.cycle(REGION)
        f.t += 4
        r.cycle(REGION)
        self.assertEqual(f.translations, [])
        f.t += 5  # 9 s mudando: lê mesmo assim
        r.cycle(REGION)
        self.assertEqual(f.reads, 1)
        self.assertEqual(f.translations, ["Hello there"])

    def test_empty_read_is_retried_periodically(self):
        # 1ª leitura pegou a tela errada (sem texto): "sem mudança" não pode travar para sempre.
        f = Fake()
        r = f.runner()
        f.t = 1
        f.scan_answers = [read()]
        r.cycle(REGION)
        self.assertEqual(r.tot["no_text"], 1)
        f.t += 10
        r.cycle(REGION)  # ainda cedo: scan idle, sem re-ler
        self.assertEqual(f.reads, 0)
        f.t += 15  # passou FORCE_REREAD_S sem boxes: re-lê e acha o menu
        r.cycle(REGION)
        self.assertEqual(f.reads, 1)
        self.assertEqual(f.translations, ["Hello there"])

    def test_start_and_stop_thread(self):
        f = Fake()
        r = f.runner()
        self.assertTrue(r.start("g"))
        self.assertFalse(r.start("g"))
        self.assertTrue(r.running)
        r.stop()
        self.assertFalse(r.running)



def BOX(text, x0, y0, x1, y1, score=0.95):
    return {"text": text, "score": score, "rect": [x0, y0, x1, y1]}


class PlanBoxesTest(unittest.TestCase):
    def test_seven_subtitles_in_scene_stay_separate(self):
        lines = [BOX(f"Subtitle number {i} here", 0.2, 0.08 + i * 0.12, 0.8, 0.12 + i * 0.12) for i in range(7)]
        boxes = auto.plan_boxes(lines, "r1")
        self.assertEqual(len(boxes), 7)
        self.assertEqual([b["original"] for b in boxes], [ln["text"] for ln in lines])
        self.assertEqual(len({b["id"] for b in boxes}), 7)

    def test_menu_buttons_are_not_joined(self):
        lines = [BOX(w, 0.42, 0.45 + i * 0.10, 0.52, 0.49 + i * 0.10)
                 for i, w in enumerate(("PLAY", "OPTIONS", "EXTRAS", "QUIT"))]
        self.assertEqual([b["original"] for b in auto.plan_boxes(lines, "r")],
                         ["PLAY", "OPTIONS", "EXTRAS", "QUIT"])

    def test_two_line_subtitle_is_one_box(self):
        lines = [BOX("Long time back humans put this rock,", 0.1, 0.80, 0.9, 0.84),
                 BOX("and nobody remembers why.", 0.1, 0.86, 0.6, 0.90)]
        boxes = auto.plan_boxes(lines, "r")
        self.assertEqual(len(boxes), 1)
        self.assertEqual(boxes[0]["original"],
                         "Long time back humans put this rock, and nobody remembers why.")

    def test_finished_sentence_does_not_join_next_caption(self):
        lines = [BOX("We need to go now.", 0.2, 0.80, 0.8, 0.84),
                 BOX("Wait for me here", 0.2, 0.86, 0.8, 0.90)]
        self.assertEqual(len(auto.plan_boxes(lines, "r")), 2)

    def test_rect_is_tight_around_writing(self):
        boxes = auto.plan_boxes([BOX("Hello there", 0.30, 0.80, 0.70, 0.84)], "r")
        x, y, w, h = boxes[0]["rect"]
        self.assertAlmostEqual(x, 0.296, places=3)
        self.assertLessEqual(y, 0.80)
        self.assertGreaterEqual(y, 0.794)  # folga vertical mínima, não 0,4x a linha
        self.assertAlmostEqual(x + w, 0.704, places=3)
        self.assertLessEqual(y + h, 0.8461)

    def test_crop_rects_convert_to_screen(self):
        region = {"x": 0.1, "y": 0.7, "w": 0.8, "h": 0.2}
        out = auto.to_screen_rects([BOX("Hello", 0.25, 0.5, 0.75, 0.75)], region)
        self.assertEqual([round(v, 3) for v in out[0]["rect"]], [0.3, 0.8, 0.7, 0.85])


def STYLED(text, x0, y0, x1, y1, glyph_h=0.018, tone=(0.95, 0.95, 0.95),
           ground=(0.25, 0.18, 0.12), outline=0.05, stroke=0.35, confidence=0.9):
    line = BOX(text, x0, y0, x1, y1)
    line["style"] = {"glyph_h": glyph_h, "line_h": y1 - y0, "char_w": (x1 - x0) / max(1, len(text)),
                     "stroke": stroke, "density": 0.15, "contrast": 0.7,
                     "outline": outline, "confidence": confidence,
                     "tone": list(tone), "ground": list(ground)}
    return line


class Calibration0810Test(unittest.TestCase):
    def test_title_larger_than_paragraph_stays_separate(self):
        lines = [
            STYLED("Mission title here", 0.55, 0.30, 0.85, 0.34, glyph_h=0.030),
            STYLED("The paragraph below explains the mission in enough detail to continue here.",
                   0.55, 0.35, 0.95, 0.375, glyph_h=0.018),
            STYLED("It keeps going on the next line with the same letter size as before.",
                   0.55, 0.385, 0.95, 0.41, glyph_h=0.018),
        ]
        boxes = auto.plan_boxes(lines, "r")
        self.assertEqual([b["original"] for b in boxes],
                         ["Mission title here",
                          "The paragraph below explains the mission in enough detail to continue here. "
                          "It keeps going on the next line with the same letter size as before."])
        self.assertEqual(boxes[1]["layout"]["lines"], 2)
        self.assertAlmostEqual(boxes[1]["layout"]["glyph_h"], 0.018)
        self.assertGreater(boxes[1]["layout"]["line_gap"], 0)

    def test_generic_visual_difference_separates_without_named_colors(self):
        # Distância relativa grande entre tons, mesmo fundo/tamanho: outro bloco.
        lines = [
            STYLED("First block of text here", 0.2, 0.40, 0.8, 0.425,
                   tone=(0.95, 0.95, 0.95)),
            STYLED("Second block of text here", 0.2, 0.435, 0.8, 0.46,
                   tone=(0.45, 0.20, 0.85)),
        ]
        self.assertEqual(len(auto.plan_boxes(lines, "r")), 2)

    def test_outline_difference_separates_blocks(self):
        lines = [
            STYLED("Outlined caption text here", 0.2, 0.40, 0.8, 0.425,
                   outline=0.85, stroke=0.75),
            STYLED("Plain caption text follows", 0.2, 0.435, 0.8, 0.46,
                   outline=0.05, stroke=0.35),
        ]
        self.assertEqual(len(auto.plan_boxes(lines, "r")), 2)

    def test_small_visual_variation_does_not_break_paragraph(self):
        lines = [
            STYLED("A long paragraph line with enough words to be a real continuation of text.",
                   0.2, 0.40, 0.9, 0.425, glyph_h=0.018, tone=(0.95, 0.95, 0.95), outline=0.10),
            STYLED("The next line varies a little in sampling but remains the same paragraph block.",
                   0.2, 0.435, 0.9, 0.461, glyph_h=0.0195, tone=(0.90, 0.92, 0.94), outline=0.18),
        ]
        self.assertEqual(len(auto.plan_boxes(lines, "r")), 1)

    def test_no_chain_fusion_when_extremes_are_incompatible(self):
        # A combina com B e B com C, mas A e C diferem demais no tamanho.
        lines = [
            STYLED("First long line of a block with enough words to look like a paragraph here.",
                   0.2, 0.300, 0.9, 0.325, glyph_h=0.018),
            STYLED("Middle long line of a block with enough words to look like a paragraph here.",
                   0.2, 0.333, 0.9, 0.362, glyph_h=0.021),
            STYLED("Last long line of a block with enough words to look like a paragraph here.",
                   0.2, 0.370, 0.9, 0.404, glyph_h=0.0245),
        ]
        boxes = auto.plan_boxes(lines, "r")
        self.assertEqual(len(boxes), 2)
        self.assertIn("First long line", boxes[0]["original"])
        self.assertIn("Middle long line", boxes[0]["original"])
        self.assertEqual(boxes[1]["original"],
                         "Last long line of a block with enough words to look like a paragraph here.")

    def test_short_list_items_do_not_become_paragraph(self):
        lines = [
            STYLED("First quest.", 0.2, 0.40, 0.45, 0.425),
            STYLED("Second quest.", 0.2, 0.435, 0.47, 0.46),
            STYLED("Third quest.", 0.2, 0.47, 0.44, 0.495),
        ]
        self.assertEqual([b["original"] for b in auto.plan_boxes(lines, "r")],
                         ["First quest.", "Second quest.", "Third quest."])


class BoxesRunnerTest(unittest.TestCase):
    def test_seven_boxes_translated_and_emitted_separately(self):
        f = Fake()
        r = f.runner()
        lines = [BOX(f"Subtitle number {i} here", 0.2, 0.08 + i * 0.12, 0.8, 0.12 + i * 0.12) for i in range(7)]
        f.scan_answers = [read(*lines)]
        r.cycle(REGION)
        self.assertEqual(sorted(f.translations), sorted(ln["text"] for ln in lines))
        name, payload = f.emitted[-1]
        self.assertEqual(name, "auto_translation")
        self.assertEqual(len(payload["items"]), 7)
        for it in payload["items"]:  # mapeamento 1:1, nada unido
            self.assertEqual(it["text"], "PT:" + it["original"])
            self.assertNotIn("Subtitle number 0", it["original"] if it["original"] != lines[0]["text"] else "")

    def test_region_crop_capture_places_boxes_on_screen(self):
        f = Fake()
        deps = f.deps()
        deps.capture = lambda crop: {"ok": True, "file": "x.png", "rect_space": "crop"}
        r = auto.AutoRunner(deps, auto.TranslationCache(), now=lambda: f.t)
        r.key = "g"
        f.scan_answers = [read(BOX("Hello there", 0.25, 0.5, 0.75, 0.75))]
        r.cycle(REGION)  # REGION: x=0.1 y=0.7 w=0.8 h=0.2
        item = f.emitted[-1][1]["items"][0]
        self.assertAlmostEqual(item["rect"][0], 0.296, places=3)
        self.assertAlmostEqual(item["rect"][1], 0.794, places=3)



class ModeTest(unittest.TestCase):
    """0.8.6: modo manual/automático, tempo de captura e suspensão com QAM aberto."""

    def test_clean_mode_settings(self):
        self.assertEqual(auto.clean_mode_settings({}), ("auto", 1.5))
        self.assertEqual(auto.clean_mode_settings({"mode": "manual", "capture_time": 99}), ("manual", 5.0))
        self.assertEqual(auto.clean_mode_settings({"mode": "x", "capture_time": "a"}), ("auto", 1.5))

    def test_auto_uses_capture_time_and_full_screen_without_regions(self):
        f = Fake()
        f.regions = []
        f.settings = {"mode": "auto", "capture_time": 3.0}
        r = f.runner()
        regs = r._auto_regions()
        self.assertEqual([x["id"] for x in regs], ["auto-full"])
        self.assertEqual(regs[0]["interval"], 3.0)
        f.regions = [dict(REGION)]
        r.refresh_regions()
        regs = r._auto_regions()
        self.assertEqual([x["id"] for x in regs], ["auto-full"])  # 0.8.9.1: ignora regiões do Manual
        self.assertEqual(regs[0]["interval"], 3.0)  # tempo do painel manda

    def test_manual_keeps_fixed_regions_and_intervals(self):
        f = Fake()
        f.settings = {"mode": "manual", "capture_time": 0.5}
        r = f.runner()
        self.assertEqual(r._auto_regions()[0]["interval"], REGION["interval"])
        f.regions = []
        r.refresh_regions()
        self.assertEqual(r._auto_regions(), [])  # manual sem áreas: nada a ler

    def test_ocr_language_applies_to_auto_and_full_screen(self):
        # 0.8.7: idioma do painel manda no automático (inclusive tela inteira);
        # no manual, região existente mantém o idioma dela.
        self.assertEqual(auto.clean_panel_settings({}), ("auto", 1.5, "english"))
        self.assertEqual(auto.clean_panel_settings({"ocr_language": "ch"}), ("auto", 1.5, "ch"))
        self.assertEqual(auto.clean_panel_settings({"ocr_language": "x"})[2], "english")
        f = Fake()
        f.regions = []
        f.settings = {"mode": "auto", "capture_time": 2.0, "ocr_language": "korean"}
        r = f.runner()
        self.assertEqual(r._auto_regions()[0]["lang"], "korean")
        f.regions = [dict(REGION)]
        r.refresh_regions()
        self.assertEqual(r._auto_regions()[0]["lang"], "korean")
        f.settings = {"mode": "manual", "ocr_language": "korean"}
        r.refresh_regions()
        self.assertEqual(r._auto_regions()[0]["lang"], REGION["lang"])

    def test_lang_missing_backs_off_without_download_loop(self):
        f = Fake()
        f.settings = {"mode": "auto", "ocr_language": "thai"}
        f.scan_answers = [{"ok": False, "error": "lang_missing"}]
        r = f.runner()
        reg = r._auto_regions()[0]
        r.cycle(reg)
        st = r.states[reg["id"]]
        self.assertEqual(st["last_error"], "lang_missing")
        self.assertGreaterEqual(st["next_at"] - f.t, 30)

    def test_suspended_tick_does_not_capture(self):
        f = Fake()
        r = f.runner()
        r.wait = lambda s: None
        r.set_suspended(True)
        r.tick()
        self.assertEqual(f.captures, 0)
        self.assertEqual(r.paused, "ui")
        r.set_suspended(False)
        r.tick()
        self.assertGreater(f.captures, 0)

    def test_capture_time_spaces_cycles(self):
        f = Fake()
        f.settings = {"mode": "auto", "capture_time": 4.0}
        r = f.runner()
        r.cycle(r._auto_regions()[0])
        self.assertGreaterEqual(r.states["auto-full"]["next_at"] - f.t, 4.0)


class StopStuckTest(unittest.TestCase):
    """0.8.8: desligar não espera ciclo preso em captura/OCR (join era 8 s)."""

    def test_stop_detaches_stuck_loop_and_allows_restart(self):
        import threading, time as _time
        f = Fake()
        r = f.runner()
        started = threading.Event()
        release = threading.Event()
        orig_tick = r.tick
        def stuck(gen=-1, ev=None):
            started.set()
            release.wait(5)
        r.tick = stuck
        self.assertTrue(r.start("default"))
        self.assertTrue(started.wait(2))
        t0 = _time.monotonic()
        self.assertFalse(r.stop(wait_s=0.2))  # destacou, não esperou os 5 s
        self.assertLess(_time.monotonic() - t0, 1.5)
        self.assertFalse(r.running)
        r.tick = orig_tick
        self.assertTrue(r.start("default"))  # religar já funciona
        release.set()
        r.stop(wait_s=0.5)

    def test_detached_cycle_does_not_call_ocr_after_stop(self):
        import threading
        f = Fake()
        r = f.runner()
        ev = threading.Event()
        orig_capture = r.d.capture
        def capture_then_stop(crop):
            res = orig_capture(crop)
            ev.set()  # desligou enquanto a foto era tirada
            return res
        r.d.capture = capture_then_stop
        r.cycle(REGION, gen=r._gen, ev=ev)
        self.assertEqual(f.captures, 1)
        self.assertEqual(f.scans, [])
        self.assertEqual(f.reads, 0)
        self.assertEqual(f.translations, [])

    def test_capture_failures_back_off_with_cap(self):
        f = Fake()
        f.cap_ok = False
        r = f.runner()
        waits = []
        for _ in range(8):
            r.cycle(REGION)
            waits.append(r.states[REGION["id"]]["next_at"] - f.t)
        self.assertEqual(waits[:6], [5, 10, 20, 40, 80, 120])
        self.assertTrue(all(w <= 120 for w in waits))


if __name__ == "__main__":
    unittest.main()


class TransitionTest(unittest.TestCase):
    """0.8.9.1: Ligando…/Desligando… — uma transição por vez, repetido ignorado."""

    def test_repeated_transition_is_ignored_not_queued(self):
        r = Fake().runner()
        self.assertTrue(r.begin_transition("starting"))
        self.assertFalse(r.begin_transition("starting"))  # apertar de novo: ignora
        self.assertFalse(r.begin_transition("stopping"))  # nem alterna no meio
        self.assertEqual(r.status()["transition"], "starting")
        r.end_transition("stopping")  # fim de outra transição não limpa
        self.assertEqual(r.transition, "starting")
        r.end_transition("starting")
        self.assertEqual(r.transition, "")
        self.assertTrue(r.begin_transition("stopping"))


class JournalTest(unittest.TestCase):
    """0.8.9.1: diário de missões — parágrafo longo, score 0,5 e tela densa."""

    def test_paragraph_with_periods_is_one_box(self):
        lines = [
            BOX("Sir Lionstone does not seem to have been returning to the city.", 0.55, 0.50, 0.95, 0.525),
            BOX("He will have to enter Koinyx through the Windtorn Fields.", 0.55, 0.535, 0.95, 0.56),
            BOX("Meet with Gynni in Clesseia to tell her what happened", 0.55, 0.57, 0.85, 0.595),
        ]
        boxes = auto.plan_boxes(lines, "auto-full")
        self.assertEqual(len(boxes), 1)
        self.assertIn("Sir Lionstone", boxes[0]["original"])
        self.assertIn("Meet with Gynni", boxes[0]["original"])

    def test_score_half_line_is_accepted(self):
        boxes = auto.plan_boxes([BOX("The Knight and the Shield", 0.1, 0.1, 0.5, 0.13, score=0.5)], "r")
        self.assertEqual(len(boxes), 1)

    def test_dense_screen_keeps_more_than_twelve_boxes(self):
        lines = [BOX(f"Quest entry number {i} here", 0.1, 0.02 + i * 0.045, 0.5, 0.045 + i * 0.045)
                 for i in range(16)]
        self.assertEqual(len(auto.plan_boxes(lines, "auto-full")), 16)


class DedupeAndStaleTest(unittest.TestCase):
    def test_overlapping_boxes_dedupe_before_cap(self):
        # 0.8.9.2: mesma escrita lida duas vezes (rects quase iguais) vira uma
        # box só, a de maior score; box distinta encostada continua.
        lines = [BOX("The Knight and the Shield", 0.55, 0.30, 0.80, 0.34, score=0.70),
                 BOX("The Knight and the Shield", 0.555, 0.302, 0.805, 0.342, score=0.92),
                 BOX("Main Quest", 0.30, 0.25, 0.42, 0.29, score=0.90)]
        boxes = auto.plan_boxes(lines, "r")
        self.assertEqual([b["original"] for b in boxes],
                         ["Main Quest", "The Knight and the Shield"])
        self.assertNotIn("_score", boxes[0])

    def test_same_text_contained_in_paragraph_dedupes(self):
        boxes = auto.dedupe_boxes([
            {"rect": [0.55, 0.30, 0.33, 0.16], "original": "Long paragraph text here", "_score": 0.8},
            {"rect": [0.56, 0.31, 0.30, 0.05], "original": "Long paragraph text here", "_score": 0.9},
            {"rect": [0.10, 0.30, 0.20, 0.04], "original": "Other label", "_score": 0.9},
        ])
        self.assertEqual(len(boxes), 2)

    def test_sustained_change_clears_stale_boxes_once(self):
        # Diálogo novo: cena mudando por vários ciclos limpa a box antiga uma
        # vez, sem piscar no primeiro ciclo de animação normal.
        f = Fake()
        r = f.runner()
        f.scan_answers = [read(L("Quest objective here"))]
        r.cycle(REGION)
        self.assertEqual(len(r.states["r1"]["last_items"]), 1)
        f.scan_answers = [{"ok": True, "state": "changing"}] * 4
        r.cycle(REGION)  # 1º ciclo mudando: ainda não limpa (anti-flicker)
        self.assertEqual(len(r.states["r1"]["last_items"]), 1)
        f.t += 3
        r.cycle(REGION)  # mudança sustentada: limpa
        self.assertEqual(r.states["r1"]["last_items"], [])
        clears = [e for e in f.emitted if e[0] == "auto_clear"]
        self.assertEqual(len(clears), 1)
        f.t += 2
        r.cycle(REGION)  # continua mudando: não emite de novo
        self.assertEqual(len([e for e in f.emitted if e[0] == "auto_clear"]), 1)

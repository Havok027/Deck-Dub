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
    """Espelha a API do Helper real (`running`); `alive` é só alias, como lá.

    Na 0.8.8 o fake tinha `alive` e o Helper real não — o controlador
    consultava `helper.alive`, os testes passavam e no aparelho o ligar
    morria com AttributeError sem nenhuma box (0.8.9)."""

    def __init__(self, ok=True):
        self.ok, self.error, self.sent, self.running = ok, "" if ok else "no_display", [], False
        self.starts = 0

    @property
    def alive(self):
        return self.running

    @alive.setter
    def alive(self, value):
        self.running = bool(value)

    def start(self):
        self.starts += 1
        self.running = self.ok
        if self.ok:
            self.error = ""
        return self.ok

    def send(self, items, style=None):
        if not self.running:
            return False
        self.sent.append(items)
        self.styles = getattr(self, "styles", []) + [style]
        return True

    def stop(self):
        self.running = False


def ctl(helper, cfg=None, now=None, composition=False):
    # composition=False: front sem hook do Steam -> caminho do helper X11 (testes
    # antigos). O caminho principal (composição) tem testes próprios abaixo.
    d = tempfile.mkdtemp()
    path = os.path.join(d, "overlay.json")
    if cfg is not None:
        with open(path, "w") as fh:
            json.dump(cfg, fh)
    events = []
    kw = {"now": now} if now else {}
    c = overlay.OverlayController(path, helper, lambda n, p: events.append((n, p)), **kw)
    if composition is not None:
        c.set_composition(composition)
    return c, events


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

    def test_old_disabled_config_is_migrated_to_on(self):
        # 0.8.4: no teste real a tela por cima do jogo estava desligada na config salva e
        # nada aparecia sem o QAM. Exibir deixou de ser opcional.
        h = FakeHelper()
        c, ev = ctl(h, {"enabled": False, "helper": False})
        self.assertEqual(c.config(), {"enabled": True, "helper": True})
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "B")
        c.set_config(False, False)  # front antigo tentando desligar: ignorado
        self.assertEqual(c.phase, "B")
        self.assertTrue(c.view()["enabled"])
        c.on_auto_stop()
        self.assertEqual(c.phase, "off")

    def test_configuring_pauses_and_clears_boxes(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        box = {"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "Olá"}
        c.on_event("auto_translation", {"region": "r1", "items": [box]})
        self.assertEqual(h.sent[-1], [box])
        c.set_configuring(True)  # entrou em Áreas de texto/guia
        self.assertEqual(h.sent[-1], [])  # helper limpo já
        self.assertEqual(ev[-1][1]["items"], [])
        self.assertTrue(ev[-1][1]["configuring"])
        # Tradução nova durante a configuração não redesenha sobre a prévia.
        sent_before = len(h.sent)
        c.on_event("auto_translation", {"region": "r1", "items": [{**box, "text": "Tchau"}]})
        self.assertEqual(len(h.sent), sent_before)
        c.set_configuring(True)  # guia -> editor: contador
        c.set_configuring(False)
        self.assertTrue(c.configuring)
        self.assertEqual(len(h.sent), sent_before)
        c.set_configuring(False)  # saiu de tudo: retoma com o estado mais recente
        self.assertFalse(c.configuring)
        self.assertEqual([i["text"] for i in h.sent[-1]], ["Tchau"])

    def test_configuring_hides_phase_a_items(self):
        c, ev = ctl(FakeHelper(ok=False))
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        self.assertEqual(len(ev[-1][1]["items"]), 1)
        c.set_configuring(True)
        self.assertEqual(ev[-1][1]["items"], [])
        c.set_configuring(False)
        self.assertEqual(len(ev[-1][1]["items"]), 1)

    def test_regions_saved_clears_old_boxes(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "Oi"}]})
        c.on_regions_saved(REGS)
        self.assertEqual(h.sent[-1], [])
        self.assertEqual(c.state.items(), [])

    def test_events_ignored_when_auto_is_off(self):
        c, ev = ctl(FakeHelper())
        c.on_event("auto_translation", {"region": "r1", "items": [{"id": "r1.0", "rect": [0, 0, 0.5, 0.05], "text": "x"}]})
        self.assertEqual(ev, [])


class CompositionTest(unittest.TestCase):
    """0.8.5: caminho principal é front + composição Notification do Steam."""

    BOX = {"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "JOGAR"}

    def test_ui_phase_is_default_and_helper_never_starts(self):
        h = FakeHelper()
        c, ev = ctl(h, composition=None)  # front ainda não informou
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "ui")
        self.assertEqual(h.starts, 0)  # helper X11 nem é tentado
        self.assertTrue(c.view()["visible_without_qam"])
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual([i["text"] for i in ev[-1][1]["items"]], ["JOGAR"])  # front desenha
        self.assertEqual(h.sent, [])

    def test_composition_reported_available_stops_helper(self):
        h = FakeHelper()
        c, ev = ctl(h)  # sem composição: helper assume
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "B")
        c.set_composition(True)  # front achou o hook depois
        self.assertEqual(c.phase, "ui")
        self.assertFalse(h.alive)  # sem boxes duplas
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual([i["text"] for i in ev[-1][1]["items"]], ["JOGAR"])

    def test_no_composition_falls_back_to_helper_then_phase_a(self):
        h = FakeHelper(ok=False)
        c, ev = ctl(h, composition=None)
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "ui")
        c.set_composition(False)  # Steam não expôs o hook
        self.assertEqual(c.phase, "A")  # helper também falhou: motivo exposto
        self.assertEqual(c.view()["helper_error"], "no_display")
        self.assertFalse(c.view()["visible_without_qam"])
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual([i["text"] for i in ev[-1][1]["items"]], ["JOGAR"])

    def test_configuring_pauses_ui_boxes(self):
        c, ev = ctl(FakeHelper(), composition=True)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(len(ev[-1][1]["items"]), 1)
        c.set_configuring(True)
        self.assertEqual(ev[-1][1]["items"], [])
        self.assertFalse(ev[-1][1]["visible_without_qam"])
        c.set_configuring(False)
        self.assertEqual(len(ev[-1][1]["items"]), 1)


class QamAndStyleTest(unittest.TestCase):
    """0.8.6: boxes ocultas com o QAM aberto e estilo ajustável nas duas camadas."""

    BOX = {"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "JOGAR"}

    def test_qam_open_hides_phase_b_and_close_redraws(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual([i["text"] for i in h.sent[-1]], ["JOGAR"])
        c.set_qam(True)
        self.assertEqual(h.sent[-1], [])  # helper limpo já ao abrir o QAM
        self.assertTrue(c.view()["qam_open"])
        self.assertFalse(c.view()["visible_without_qam"])
        c.on_event("auto_translation", {"region": "r1", "items": [{**self.BOX, "text": "OPÇÕES"}]})
        self.assertEqual(h.sent[-1], [])  # nada desenhado com o QAM aberto
        c.set_qam(False)
        self.assertEqual([i["text"] for i in h.sent[-1]], ["OPÇÕES"])  # volta ao fechar
        self.assertTrue(c.view()["visible_without_qam"])

    def test_qam_counter_and_ui_phase(self):
        c, ev = ctl(FakeHelper(), composition=True)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(len(ev[-1][1]["items"]), 1)
        c.set_qam(True)
        c.set_qam(True)   # painel -> página: continua oculto
        c.set_qam(False)
        self.assertEqual(ev[-1][1]["items"], [])
        c.set_qam(False)
        self.assertEqual(len(ev[-1][1]["items"]), 1)

    def test_style_defaults_and_cleaning(self):
        self.assertEqual(overlay.DEFAULT_STYLE,
                         {"opacity": 85, "text_size": 16, "text_color": "yellow", "margin": 12})
        self.assertEqual(overlay.clean_style({"opacity": 250, "text_size": 99,
                                              "text_color": "roxo", "margin": -3}),
                         {"opacity": 100, "text_size": 28, "text_color": "yellow", "margin": 0})
        self.assertEqual(overlay.style_from_settings({"box_opacity": 50, "box_text_size": 20,
                                                      "box_text_color": "white", "box_margin": 4}),
                         {"opacity": 50, "text_size": 20, "text_color": "white", "margin": 4})

    def test_style_reaches_helper_and_view(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        c.set_style({"opacity": 40, "text_size": 22, "text_color": "white", "margin": 6})
        self.assertEqual(h.styles[-1], {"opacity": 40, "text_size": 22,
                                        "text_color": "white", "margin": 6})
        self.assertEqual([i["text"] for i in h.sent[-1]], ["JOGAR"])  # redesenha sem retraduzir
        self.assertEqual(c.view()["style"]["opacity"], 40)


class StyleWhileQamOpenTest(unittest.TestCase):
    def test_set_style_pushes_even_hidden(self):
        # 0.8.7: slider mexido com o QAM aberto — o estilo novo é empurrado já
        # (front recebe, helper limpo com ele) e vale ao fechar, sem retraduzir.
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        c.set_qam(True)
        n = len(ev)
        c.set_style({"opacity": 85, "text_size": 26, "text_color": "yellow", "margin": 12})
        self.assertGreater(len(ev), n)
        self.assertEqual(ev[-1][1]["style"]["text_size"], 26)
        self.assertEqual(ev[-1][1]["items"], [])  # continua oculto com QAM aberto
        c.set_qam(False)
        self.assertEqual(h.styles[-1]["text_size"], 26)
        self.assertEqual([i["text"] for i in h.sent[-1]], ["JOGAR"])

    BOX = {"id": "b1", "rect": [0.4, 0.4, 0.2, 0.1], "text": "JOGAR"}


class X11SignaturesTest(unittest.TestCase):
    """0.8.5: exit -11 no aparelho — nenhuma função X11 sem argtypes/restype."""

    def test_all_signatures_declared(self):
        try:
            x11, xfix = overlay_x11.load_libs()
        except OSError as e:
            self.skipTest(f"libs X11 ausentes: {e}")
        import ctypes
        for name in ("XOpenDisplay", "XCloseDisplay", "XDefaultScreen", "XDisplayWidth",
                     "XDisplayHeight", "XDefaultRootWindow", "XMatchVisualInfo",
                     "XLoadQueryFont", "XCreateColormap", "XCreateWindow", "XInternAtom",
                     "XChangeProperty", "XCreateGC", "XSetFont", "XMapRaised", "XFlush",
                     "XClearWindow", "XSetForeground", "XFillRectangle", "XDrawString",
                     "XTextWidth", "XConnectionNumber", "XPending", "XNextEvent",
                     "XDestroyWindow"):
            fn = getattr(x11, name)
            self.assertIsNotNone(fn.argtypes, name)
            self.assertIsNotNone(fn.restype, name)
        # XID é unsigned long (64 bits), nunca C int truncado.
        self.assertIs(x11.XCreateWindow.argtypes[1], ctypes.c_ulong)   # parent
        self.assertIs(x11.XChangeProperty.argtypes[1], ctypes.c_ulong)  # window
        self.assertIs(x11.XChangeProperty.argtypes[2], ctypes.c_ulong)  # atom
        self.assertIs(x11.XSetFont.argtypes[2], ctypes.c_ulong)         # font
        self.assertIs(xfix.XFixesSetWindowShapeRegion.argtypes[1], ctypes.c_ulong)
        self.assertIs(xfix.XFixesSetWindowShapeRegion.argtypes[5], ctypes.c_ulong)


class X11HelperPureTest(unittest.TestCase):
    def test_wrap(self):
        w = overlay_x11.wrap("aa bb cc dd", 5, len)
        self.assertEqual(w, ["aa bb", "cc dd"])

    def test_to_px(self):
        self.assertEqual(overlay_x11.to_px([0.5, 0.25, 0.25, 0.5], 1000, 800), (500, 200, 250, 400))

    def test_style_scale_and_alpha(self):
        # 16px lógicos viram 24px reais em 1920 de largura (não minúsculo).
        self.assertEqual(overlay_x11.scale_px(16, 1920), 24)
        self.assertEqual(overlay_x11.scale_px(16, 1280), 16)
        self.assertEqual(overlay_x11.premult_argb(0x000000, 85) >> 24, 217)  # alfa 85%
        self.assertEqual(overlay_x11.premult_argb(0xFFD94D, 100), 0xFFFFD94D)
        self.assertEqual(overlay_x11.premult_argb(0xFFFFFF, 0), 0)

    def test_xft_font_size_is_continuous(self):
        # 0.8.7: causa do tamanho não refletir — fonte core bitmap só tem poucos
        # tamanhos; a Xft pede o pixelsize exato de cada valor do slider.
        names = {overlay_x11.xft_font_name(overlay_x11.scale_px(n, 1920)) for n in (12, 16, 20, 24, 28)}
        self.assertEqual(len(names), 5)
        self.assertIn(b"pixelsize=24", overlay_x11.xft_font_name(24))
        xft = overlay_x11.load_xft()
        if xft is not None:
            for name in ("XftFontOpenName", "XftDrawCreate", "XftDrawStringUtf8",
                         "XftTextExtentsUtf8", "XftColorAllocValue"):
                fn = getattr(xft, name)
                self.assertIsNotNone(fn.argtypes, name)  # restype None = void, válido

    def test_limiter_paragraph_wraps_near_original_width(self):
        # 0.8.9.2: parágrafo do diário (~1/3 da tela) quebra em várias linhas
        # perto da largura original, não numa linha atravessando a tela.
        rect = [0.55, 0.30, 0.33, 0.16]
        text = ("Ele nao parece estar voltando para a cidade, mas sim partido em "
                "uma missao perigosa para encontrar a origem do perigo.")
        width_of = lambda t: len(t) * 16  # noqa: E731
        max_w = overlay_x11.max_text_width(rect, 1920, 18, text, 1200, 30)
        self.assertAlmostEqual(max_w, 0.33 * 1920 * 1.15, delta=2)
        lines = overlay_x11.wrap(text, max_w, width_of)
        self.assertGreaterEqual(len(lines), 3)
        self.assertTrue(all(width_of(ln) <= max_w for ln in lines))
        bx, by, bw, bh = overlay_x11.box_rect(rect, 1920, 1200, 18,
                                              max(width_of(ln) for ln in lines),
                                              len(lines) * 30, True, max_w + 36)
        self.assertLessEqual(bw, max_w + 36)
        self.assertLess(bx + bw, 1920 * 0.95)  # não invade a coluna vizinha
        # Âncora superior esquerda: começa no rect original, cresce p/ baixo.
        self.assertAlmostEqual(bx, 0.55 * 1920 - 18, delta=2)
        self.assertAlmostEqual(by, 0.30 * 1200 - 9, delta=2)

    def test_limiter_label_gets_more_slack_and_screen_cap(self):
        # Rótulo curto: 1,45x a largura original (tradução mais longa cabe).
        rect = [0.30, 0.25, 0.10, 0.03]
        max_w = overlay_x11.max_text_width(rect, 1920, 18, "MISSAO PRINCIPAL", 1200, 30)
        self.assertAlmostEqual(max_w, 0.10 * 1920 * 1.45, delta=2)
        # Teto de 92% da tela mesmo com rect largo.
        wide = overlay_x11.max_text_width([0.02, 0.8, 0.96, 0.04], 1920, 18,
                                          "Legenda bem larga da tela inteira", 1200, 30)
        self.assertLessEqual(wide + 36, 1920 * 0.92 + 1)
        # Uma linha continua centrada no rect.
        bx, by, bw, bh = overlay_x11.box_rect(rect, 1920, 1200, 18, 200, 30,
                                              False, max_w + 36)
        self.assertAlmostEqual(bx + bw / 2, (0.30 + 0.05) * 1920, delta=2)

    def test_wrap_breaks_overlong_word(self):
        lines = overlay_x11.wrap("a" * 30, 10, len)
        self.assertTrue(all(len(ln) <= 10 for ln in lines))
        self.assertEqual("".join(lines), "a" * 30)

    def test_box_rect_grows_and_clamps(self):
        # Texto maior que o rect: caixa cresce com a margem, sem sair da tela.
        bx, by, bw, bh = overlay_x11.box_rect([0.9, 0.9, 0.08, 0.04], 1920, 1200, 18, 300, 30)
        self.assertGreaterEqual(bw, 300 + 36)
        self.assertLessEqual(bx + bw, 1920 - 4)
        self.assertLessEqual(by + bh, 1200 - 4)
        bx, by, bw, bh = overlay_x11.box_rect([0.0, 0.0, 0.05, 0.03], 1920, 1200, 18, 200, 30)
        self.assertGreaterEqual(bx, 4)
        self.assertGreaterEqual(by, 4)

    def test_calibrated_font_uses_original_letter_with_panel_cap(self):
        # Letra original pequena reduz; título grande não passa do painel.
        self.assertEqual(overlay_x11.calibrated_font_px(24, {"glyph_h": 0.0125}, 1200, 15), 20)
        self.assertEqual(overlay_x11.calibrated_font_px(24, {"glyph_h": 0.03}, 1200, 15), 24)
        self.assertEqual(overlay_x11.calibrated_font_px(24, {}, 1200, 15), 24)
        self.assertEqual(overlay_x11.calibrated_font_px(24, {"glyph_h": 0.004}, 1200, 15), 15)

    def test_line_pitch_uses_original_spacing_clamped(self):
        layout = {"lines": 3, "line_h": 0.025, "line_gap": 0.01}
        self.assertEqual(overlay_x11.line_pitch(24, layout, 1200), 34)  # teto 1,40x
        self.assertEqual(overlay_x11.line_pitch(24, {"lines": 1}, 1200), 30)

    def test_choose_font_shrinks_before_box_grows(self):
        def measure(px):
            lines = 4 if px > 18 else 3
            return lines, int(round(px * 1.25))
        px = overlay_x11.choose_font_px(
            24, 15, {"glyph_h": 0.03, "lines": 3}, 1200, 90, 12, measure)
        self.assertLessEqual(px, 18)
        self.assertGreaterEqual(px, 15)

    def test_layout_survives_overlay_state(self):
        state = overlay.OverlayState()
        state.set_regions([{"id": "r1", "enabled": True}])
        layout = {"glyph_h": 0.018, "line_h": 0.025, "line_gap": 0.01,
                  "char_w": 0.008, "lines": 2}
        self.assertTrue(state.set_items(
            "r1", [{"id": "r1.0", "rect": [0.1, 0.2, 0.3, 0.06],
                    "text": "Olá", "layout": layout}]))
        self.assertEqual(state.items()[0]["layout"], layout)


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


class HelperStartTest(unittest.TestCase):
    """0.8.4: crash do helper vira erro real, nunca "timeout" genérico."""

    def _helper(self, code):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "fake_helper.py")
        with open(path, "w") as fh:
            fh.write(code)
        return overlay.Helper(path, python=sys.executable)

    def test_crash_reports_exit_code_and_stderr(self):
        h = self._helper("import sys; print('STAGE libs', flush=True); "
                         "print('OSError: libX11.so.6 missing', file=sys.stderr, flush=True); sys.exit(3)\n")
        self.assertFalse(h.start())
        self.assertIn("exit 3", h.error)
        self.assertIn("libX11", h.error)
        self.assertNotIn("timeout", h.error)
        self.assertEqual(h.stage, "libs")

    def test_segv_reports_exit_stage_and_line(self):
        # Reproduz o exit -11 da 0.8.4: erro tem que dizer a etapa e a linha.
        h = self._helper("import faulthandler, os, signal, sys\n"
                         "faulthandler.enable(file=sys.stderr)\n"
                         "print('STAGE window/create', flush=True)\n"
                         "os.kill(os.getpid(), signal.SIGSEGV)\n")
        self.assertFalse(h.start())
        self.assertIn("exit -11", h.error)
        self.assertIn("@window/create", h.error)
        self.assertIn("line", h.error)

    def test_err_line_is_reported(self):
        h = self._helper("print('STAGE display :0 auth=no', flush=True); print('ERR no_display', flush=True)\n")
        self.assertFalse(h.start())
        self.assertIn("no_display", h.error)

    def test_hang_reports_stage(self):
        old = overlay.START_WAIT_S
        overlay.START_WAIT_S = 0.6
        try:
            h = self._helper("import time; print('STAGE display :0 auth=no', flush=True); time.sleep(30)\n")
            self.assertFalse(h.start())
        finally:
            overlay.START_WAIT_S = old
        self.assertIn("timeout@display", h.error)
        self.assertFalse(h.running)

    def test_ready_after_stages(self):
        h = self._helper("import sys, time; print('STAGE libs', flush=True); "
                         "print('STAGE display ok :0', flush=True); print('READY', flush=True); "
                         "[print(l, flush=True) for l in sys.stdin]\n")
        self.assertTrue(h.start())
        self.assertEqual(h.stage, "ready")
        h.stop()


class CandidateDisplaysTest(unittest.TestCase):
    def test_steam_display_first_and_only_existing_sockets(self):
        d = tempfile.mkdtemp()
        for n in (2, 0, 1):
            open(os.path.join(d, f"X{n}"), "w").close()
        self.assertEqual(overlay_x11.candidate_displays({"DISPLAY": ":2"}, d), [":0", ":2", ":1"])
        self.assertEqual(overlay_x11.candidate_displays({"DISPLAY": ":9"}, d), [":0", ":1", ":2"])
        self.assertEqual(overlay_x11.candidate_displays({}, tempfile.mkdtemp()), [])

    def test_auths_are_few_and_existing(self):
        d = tempfile.mkdtemp()
        auth = os.path.join(d, ".Xauthority")
        open(auth, "w").close()
        self.assertEqual(overlay_x11.candidate_auths({"XAUTHORITY": "/nope"}, d), ["", auth])
        self.assertEqual(overlay_x11.candidate_auths({"XAUTHORITY": auth}, d), ["", auth])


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



class SlowHelperTest(unittest.TestCase):
    """0.8.8: helper lento/travado não segura ligar/desligar."""

    def test_on_auto_start_and_stop_do_not_block_on_slow_helper(self):
        import threading
        class Slow(FakeHelper):
            def start(self):
                time.sleep(2)
                return super().start()
        h = Slow()
        c, ev = ctl(h)
        t0 = time.monotonic()
        c.on_auto_start(REGS)
        self.assertLess(time.monotonic() - t0, 1.0)  # graça curta, resto em 2º plano
        self.assertEqual(c.phase, "A")
        t0 = time.monotonic()
        c.on_auto_stop()
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertEqual(c.phase, "off")
        time.sleep(2.2)  # boot tardio não religa o overlay desligado
        self.assertEqual(c.phase, "off")
        self.assertFalse(h.alive)


class BoxesRegression089Test(unittest.TestCase):
    """0.8.9: no teste real da 0.8.8 nenhuma box aparecia em configuração
    nenhuma. Causa: o controlador consultava `helper.alive`, que só existia
    no fake — no Helper real era AttributeError ao ligar."""

    BOX = {"id": "r1.0", "rect": [0.2, 0.8, 0.6, 0.04], "text": "JOGAR"}

    def test_real_helper_api_and_start_path(self):
        h = overlay.Helper(os.path.join(ROOT, overlay.HELPER))
        self.assertFalse(h.running)
        self.assertFalse(h.alive)  # alias existe no Helper real
        sent = []
        h.start = lambda: True  # sem spawn: exercita o caminho do controlador
        h.send = lambda items, style=None: sent.append(items) or True
        h.stop = lambda: None
        orig_running = type(h).running
        type(h).running = property(lambda self: True)
        try:
            c, ev = ctl(h)  # composition=False: caminho do aparelho (Fase B)
            c.on_auto_start(REGS)  # não pode levantar AttributeError
            self.assertEqual(c.phase, "B")
            c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
            self.assertEqual(sent[-1], [self.BOX])
            self.assertEqual(c.view()["boxes"], 1)
        finally:
            type(h).running = orig_running

    def test_composition_reported_while_qam_open_still_starts_helper(self):
        h = FakeHelper()
        c, ev = ctl(h, composition=None)  # front ainda não avisou
        c.on_auto_start(REGS)
        self.assertEqual(c.phase, "ui")
        c.set_qam(True)  # painel aberto quando o front avisa que não há hook
        c.set_composition(False)
        self.assertEqual(c.phase, "B")  # helper sobe mesmo oculto
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(h.sent[-1], [])  # oculto com QAM: nada sobre as configs
        c.set_qam(False)  # fechou o QAM: boxes republicadas no helper
        self.assertEqual(h.sent[-1], [self.BOX])
        self.assertTrue(c.view()["visible_without_qam"])

    def test_ui_phase_without_hook_heals_to_helper_on_push(self):
        h = FakeHelper()
        c, ev = ctl(h, composition=None)
        c.on_auto_start(REGS)
        c.composition = False  # aviso perdido/chegou fora de ordem
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(c.phase, "B")
        self.assertEqual(h.sent[-1], [self.BOX])

    def test_event_with_display_off_relights_it(self):
        h = FakeHelper()
        c, ev = ctl(h)
        c.on_auto_start(REGS)
        c.phase = "off"  # exibição caiu com o ciclo ligado
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(c.phase, "B")
        self.assertEqual(h.sent[-1], [self.BOX])

    def test_react_layer_boxes_when_composition_available(self):
        h = FakeHelper()
        c, ev = ctl(h, composition=True)
        c.on_auto_start(REGS)
        c.set_qam(True)
        c.on_event("auto_translation", {"region": "r1", "items": [self.BOX]})
        self.assertEqual(ev[-1][1]["items"], [])  # QAM aberto: oculto
        c.set_qam(False)
        self.assertEqual(c.phase, "ui")
        self.assertEqual(ev[-1][1]["items"], [self.BOX])  # React desenha sem QAM
        self.assertFalse(h.alive)  # sem boxes duplas


if __name__ == "__main__":
    unittest.main()

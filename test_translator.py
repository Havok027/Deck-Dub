import http.server
import json
import os
import shutil
import sys
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import translator as tr  # noqa: E402

KEY = "AIzaFAKEKEY123456"
ORKEY = "sk-or-v1-fakefakefake"


def cfg(**kw):
    c = dict(tr.DEFAULTS)
    c.update(api_key=KEY, fallback_google=False)
    c.update(kw)
    return c


def router(routes):
    """routes: {trecho da URL: resposta | lista de respostas | exceção}. Lista é consumida em ordem."""
    calls = []

    def http(url, data, headers, timeout=8):
        calls.append(url)
        for sub, r in routes.items():
            if sub in url:
                if isinstance(r, list):
                    r = r.pop(0)
                if isinstance(r, Exception):
                    raise r
                return r
        raise AssertionError(f"chamada inesperada: {url}")

    http.calls = calls
    return http


def gem_ok(text):
    return 200, json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]})


def google_ok(text):
    return 200, json.dumps([[[text, "orig"]], None, "en"])


def or_ok(text):
    return 200, json.dumps({"choices": [{"message": {"content": text}}]})


def quota(delay=None, day=False):
    det = []
    if delay:
        det.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": f"{delay}s"})
    if day:
        det.append({"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]})
    return 429, json.dumps({"error": {"message": "quota", "details": det}})


OR_LIST = (200, json.dumps({"data": [
    {"id": "small/model-8b:free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 8000,
     "architecture": {"output_modalities": ["text"]}},
    {"id": "big/model-70b:free", "pricing": {"prompt": "0", "completion": "0"}, "context_length": 32000,
     "architecture": {"output_modalities": ["text"]}},
    {"id": "paid/model-400b", "pricing": {"prompt": "0.001", "completion": "0.002"},
     "architecture": {"output_modalities": ["text"]}},
    {"id": "img/model-90b:free", "pricing": {"prompt": "0", "completion": "0"},
     "architecture": {"output_modalities": ["text", "image"]}},
    {"id": "think/deepseek-r1-600b:free", "pricing": {"prompt": "0", "completion": "0"},
     "architecture": {"output_modalities": ["text"]}},
]}))


class Base(unittest.TestCase):
    def setUp(self):
        tr._COOL.clear()
        tr._OR_CACHE.update(at=0.0, ids=[])
        self.clock = [1000.0]
        tr._now = lambda: self.clock[0]

    def tearDown(self):
        import time
        tr._now = time.monotonic


class GeminiTest(Base):
    def test_ok_key_only_in_header_and_top_model_first(self):
        h = router({"generateContent": [gem_ok("Pressione qualquer botão")]})
        r = tr.translate("Press any button", cfg(), h)
        self.assertTrue(r["ok"])
        self.assertEqual((r["service"], r["model"]), ("gemini", "gemini-3.8-flash"))
        self.assertIn("gemini-3.8-flash", h.calls[0])
        self.assertNotIn(KEY, h.calls[0])

    def test_quota_falls_to_next_model_and_rests(self):
        h = router({"3.8-flash:": [quota(delay=22)], "3.6-flash:": [gem_ok("Oi"), gem_ok("Oi 2")]})
        r = tr.translate("Hi", cfg(), h)
        self.assertEqual(r["model"], "gemini-3.6-flash")
        self.assertGreaterEqual(tr._COOL["gemini:gemini-3.8-flash"] - self.clock[0], 22)
        h.calls.clear()
        r = tr.translate("Hi again", cfg(), h)  # 3.8 ainda descansa: nem é chamado
        self.assertTrue(all("3.8-flash" not in c for c in h.calls))
        self.assertEqual(r["model"], "gemini-3.6-flash")
        self.clock[0] += 30  # passou o descanso: volta a tentar o mais inteligente
        h2 = router({"3.8-flash:": [gem_ok("Volta")]})
        self.assertEqual(tr.translate("Hi", cfg(), h2)["model"], "gemini-3.8-flash")

    def test_daily_quota_rests_long(self):
        h = router({"3.8-flash:": [quota(day=True)], "3.6-flash:": [gem_ok("Oi")]})
        tr.translate("Hi", cfg(), h)
        self.assertGreaterEqual(tr._COOL["gemini:gemini-3.8-flash"] - self.clock[0], 3600)

    def test_missing_model_is_skipped_for_hours(self):
        h = router({"3.8-flash:": [(404, "{}")], "3.6-flash:": [gem_ok("Oi")]})
        self.assertEqual(tr.translate("Hi", cfg(), h)["model"], "gemini-3.6-flash")
        self.assertGreaterEqual(tr._COOL["gemini:gemini-3.8-flash"] - self.clock[0], 21600)

    def test_selected_model_starts_there(self):
        h = router({"generateContent": [gem_ok("Oi")]})
        r = tr.translate("Hi", cfg(gemini_model="gemini-3.5-flash-lite"), h)
        self.assertEqual(r["model"], "gemini-3.5-flash-lite")
        self.assertEqual(tr.gemini_chain("gemini-2.5-flash"), ["gemini-2.5-flash", "gemini-2.5-flash-lite"])
        self.assertEqual(tr.gemini_chain("custom-x"), ["custom-x"])

    def test_invalid_key_skips_provider(self):
        body = json.dumps({"error": {"message": "API key not valid."}})
        h = router({"generateContent": [(400, body)]})
        r = tr.translate("Hi", cfg(), h)
        self.assertEqual(r["error"], "invalid_key")
        self.assertEqual(len(h.calls), 1)

    def test_network_and_ssl_stop_the_chain(self):
        for code in ("network", "ssl"):
            h = router({"generateContent": [tr.TranslateError(code, "x")]})
            r = tr.translate("Hi", cfg(), h)
            self.assertEqual(r["error"], code)
            self.assertEqual(len(h.calls), 1)

    def test_timeout_moves_to_next_model_and_rests(self):
        h = router({"3.8-flash:": [tr.TranslateError("timeout", "read")], "3.6-flash:": [gem_ok("Oi")]})
        r = tr.translate("Hi", cfg(), h)
        self.assertEqual(r["model"], "gemini-3.6-flash")
        self.assertEqual([a["error"] for a in r["attempts"]], ["timeout", ""])
        self.assertGreaterEqual(tr._COOL["gemini:gemini-3.8-flash"] - self.clock[0], 900)

    def test_deadline_stops_new_attempts(self):
        calls = []

        def http(url, data, headers, timeout=5):
            calls.append(url)
            self.clock[0] += 10
            raise tr.TranslateError("timeout", "lento")

        r = tr.translate("Hi", cfg(), http)
        self.assertEqual(len(calls), 2)  # 0 s e 10 s; aos 20 s o prazo já passou
        self.assertEqual(r["error"], "timeout")
        self.assertEqual(len(r["attempts"]), 2)

    def test_urllib_timeout_is_not_network(self):
        import urllib.error
        orig = tr.urllib.request.urlopen
        tr.urllib.request.urlopen = lambda *a, **k: (_ for _ in ()).throw(TimeoutError("The read operation timed out"))
        try:
            with self.assertRaises(tr.TranslateError) as cm:
                tr._urllib("https://x", None, {}, 1)
            self.assertEqual(cm.exception.code, "timeout")
            tr.urllib.request.urlopen = lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError(OSError("Name or service not known")))
            with self.assertRaises(tr.TranslateError) as cm:
                tr._urllib("https://x", None, {}, 1)
            self.assertEqual(cm.exception.code, "network")
        finally:
            tr.urllib.request.urlopen = orig

    def test_thinking_retry(self):
        body = json.dumps({"error": {"message": "Budget 0 is invalid. This model only works in thinking mode."}})
        calls = []

        def http(url, data, headers, timeout=12):
            calls.append(json.loads(data)["generationConfig"])
            return (400, body) if len(calls) == 1 else gem_ok("Oi")

        self.assertTrue(tr.translate("Hi", cfg(), http)["ok"])
        self.assertIn("thinkingConfig", calls[0])
        self.assertNotIn("thinkingConfig", calls[1])

    def test_everything_resting_reports_quota(self):
        for m in tr.GEMINI_MODELS:
            tr._cool(f"gemini:{m}", 100)
        r = tr.translate("Hi", cfg(), router({}))
        self.assertEqual(r["error"], "quota")

    def test_no_keys_no_fallback(self):
        r = tr.translate("Hi", cfg(api_key=""), router({}))
        self.assertEqual(r["error"], "no_key")

    def test_empty_text(self):
        self.assertEqual(tr.translate("  ", cfg(), router({}))["error"], "empty_text")


class ChainTest(Base):
    def test_gemini_exhausted_then_openrouter_then_google(self):
        routes = {"generateContent": [quota(day=True)] * 8, "openrouter.ai/api/v1/models": [OR_LIST],
                  "chat/completions": [(429, json.dumps({"error": {"message": "limit per-day"}}))],
                  "translate_a": [google_ok("Olá")]}
        h = router(routes)
        r = tr.translate("Hello", cfg(openrouter_key=ORKEY, fallback_google=True), h)
        self.assertEqual(r["service"], "google_free")
        self.assertEqual(sum("chat/completions" in c for c in h.calls), 1)  # cota do OpenRouter vale p/ todos

    def test_openrouter_model_list_filter_and_order(self):
        self.assertEqual(tr.openrouter_free_models(router({"models": [OR_LIST]})), ["big/model-70b:free", "small/model-8b:free"])

    def test_openrouter_translates_and_strips_think(self):
        h = router({"generateContent": [quota(day=True)] * 8, "models": [OR_LIST],
                    "chat/completions": [or_ok("<think>hmm</think>Olá, mundo")]})
        r = tr.translate("Hello", cfg(openrouter_key=ORKEY), h)
        self.assertEqual((r["service"], r["model"], r["text"]), ("openrouter", "big/model-70b:free", "Olá, mundo"))

    def test_openrouter_only(self):
        h = router({"models": [OR_LIST], "chat/completions": [or_ok("Oi")]})
        r = tr.translate("Hi", cfg(api_key="", openrouter_key=ORKEY), h)
        self.assertEqual(r["service"], "openrouter")

    def test_google_parse_and_target(self):
        h = router({"translate_a": [google_ok("Olá")]})
        r = tr.translate("Hello", cfg(api_key="", fallback_google=True), h)
        self.assertEqual(r["service"], "google_free")
        self.assertIn("tl=pt-BR", h.calls[0])


class CooldownPersistTest(Base):
    def test_snapshot_and_restore(self):
        tr._cool("gemini:gemini-3.8-flash", 600)
        snap = json.loads(json.dumps(tr.cooldown_snapshot()))
        tr._COOL.clear()
        tr.cooldown_restore(snap)
        self.assertTrue(tr._cooling("gemini:gemini-3.8-flash"))
        tr._COOL.clear()
        tr.cooldown_restore({"x": 1, "y": "z", "gemini:old": 5})  # lixo e vencidos são ignorados
        self.assertEqual(tr._COOL, {})


class SettingsTest(Base):
    def test_sanitize_drops_junk(self):
        s = tr.sanitize({"gemini_model": "../evil?", "api_key": "a b", "target_lang": "pt-BR",
                         "fallback_google": "sim", "extra": 1, "service": "x"})
        self.assertEqual(s, {"target_lang": "pt-BR"})
        self.assertEqual(tr.sanitize({"api_key": ""}), {"api_key": ""})
        self.assertEqual(tr.sanitize({"gemini_model": "auto"}), {"gemini_model": "auto"})
        self.assertEqual(tr.sanitize({"openrouter_key": ORKEY})["openrouter_key"], ORKEY)

    def test_ui_settings_defaults_and_limits(self):
        # 0.8.6: painel do QAM — padrões da foto de referência e faixas limitadas.
        v = tr.public_view({})
        self.assertEqual((v["mode"], v["capture_time"], v["box_opacity"], v["box_text_size"],
                          v["box_text_color"], v["box_margin"]),
                         ("auto", 1.5, 85, 16, "yellow", 12))
        s = tr.sanitize({"mode": "manual", "capture_time": 1.7, "box_opacity": 300,
                         "box_text_size": 2, "box_text_color": "white", "box_margin": 99})
        self.assertEqual(s, {"mode": "manual", "capture_time": 1.5, "box_opacity": 100,
                             "box_text_size": 12, "box_text_color": "white", "box_margin": 24})
        self.assertEqual(tr.sanitize({"mode": "x", "box_text_color": "azul",
                                      "capture_time": True, "box_margin": "12"}), {})

    def test_ocr_language_setting(self):
        # 0.8.7: idioma do jogo no painel, validado contra as famílias do OCR.
        self.assertEqual(tr.public_view({})["ocr_language"], "english")
        self.assertEqual(tr.sanitize({"ocr_language": "korean"}), {"ocr_language": "korean"})
        self.assertEqual(tr.sanitize({"ocr_language": "klingon"}), {})
        self.assertEqual(tr.sanitize({"ocr_language": 7}), {})

    def test_public_view_hides_keys(self):
        v = tr.public_view(cfg(openrouter_key=ORKEY))
        txt = json.dumps(v)
        self.assertNotIn(KEY, txt)
        self.assertNotIn(ORKEY, txt)
        self.assertTrue(v["has_key"] and v["has_or_key"])
        self.assertEqual((v["key_last4"], v["or_key_last4"]), (KEY[-4:], ORKEY[-4:]))


class NetTest(Base):
    def test_ca_candidates_only_existing(self):
        for p in tr._ca_candidates():
            self.assertTrue(os.path.isfile(p))

    def test_ssl_context_loads_system_bundle(self):
        tr._CTX = None
        self.assertIsNotNone(tr._ssl_context())

    @unittest.skipUnless(shutil.which("curl"), "curl ausente")
    def test_curl_fallback_posts_json_and_header(self):
        seen = {}

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen["body"] = self.rfile.read(int(self.headers["Content-Length"])).decode()
                seen["hdr"] = self.headers.get("x-goog-api-key")
                out = b'{"ok": true}'
                self.send_response(201)
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            payload = json.dumps({"t": 'aspas "x" \\ barra\nlinha', "u": "ç"}).encode("utf-8")
            status, body = tr._curl(f"http://127.0.0.1:{srv.server_port}/x", payload, {"x-goog-api-key": KEY}, 5)
        finally:
            srv.shutdown()
        self.assertEqual((status, json.loads(body)), (201, {"ok": True}))
        self.assertEqual(seen["body"].encode("utf-8"), payload)
        self.assertEqual(seen["hdr"], KEY)

    def test_ssl_error_triggers_curl_then_keeps_original_error(self):
        orig_u, orig_c = tr._urllib, tr._curl
        tr._urllib = lambda *a, **k: (_ for _ in ()).throw(tr.TranslateError("ssl", "cert"))
        tr._curl = lambda *a, **k: (200, "via curl")
        try:
            self.assertEqual(tr._http("https://x", None, {}), (200, "via curl"))
            tr._curl = lambda *a, **k: (_ for _ in ()).throw(tr.TranslateError("network", "curl"))
            with self.assertRaises(tr.TranslateError) as cm:
                tr._http("https://x", None, {})
            self.assertEqual(cm.exception.code, "ssl")
        finally:
            tr._urllib, tr._curl = orig_u, orig_c


if __name__ == "__main__":
    unittest.main()

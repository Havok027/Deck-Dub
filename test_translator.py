import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import translator as tr  # noqa: E402

KEY = "AIzaFAKEKEY123456"


def cfg(**kw):
    c = dict(tr.DEFAULTS)
    c["api_key"] = KEY
    c.update(kw)
    return c


def fake(*responses):
    queue = list(responses)
    calls = []

    def http(url, data, headers, timeout=15):
        calls.append((url, data, headers))
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    http.calls = calls
    return http


def gem_ok(text):
    return 200, json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]})


def google_ok(text):
    return 200, json.dumps([[[text, "orig", None, None, 1]], None, "en"])


class TranslatorTest(unittest.TestCase):
    def test_gemini_ok_and_key_only_in_header(self):
        h = fake(gem_ok("Pressione qualquer botão"))
        r = tr.translate("Press any button", cfg(), h)
        self.assertTrue(r["ok"])
        self.assertEqual(r["service"], "gemini")
        url, data, headers = h.calls[0]
        self.assertNotIn(KEY, url)
        self.assertEqual(headers["x-goog-api-key"], KEY)
        self.assertIn("Brazilian Portuguese", json.loads(data)["systemInstruction"]["parts"][0]["text"])

    def test_no_key_falls_back_to_google(self):
        h = fake(google_ok("Olá"))
        r = tr.translate("Hello", cfg(api_key=""), h)
        self.assertTrue(r["ok"])
        self.assertEqual(r["service"], "google_free")
        self.assertIn("tl=pt-BR", h.calls[0][0])

    def test_no_key_without_fallback(self):
        r = tr.translate("Hello", cfg(api_key="", fallback_google=False), fake())
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "no_key")

    def test_invalid_key(self):
        body = json.dumps({"error": {"message": "API key not valid."}})
        r = tr.translate("Hi", cfg(fallback_google=False), fake((400, body)))
        self.assertEqual(r["error"], "invalid_key")

    def test_quota_and_server_and_model(self):
        for status, code in ((429, "quota"), (503, "server"), (404, "model"), (418, "bad_request")):
            r = tr.translate("Hi", cfg(fallback_google=False), fake((status, "{}")))
            self.assertEqual(r["error"], code, status)

    def test_thinking_retry(self):
        body = json.dumps({"error": {"message": "Budget 0 is invalid. This model only works in thinking mode."}})
        h = fake((400, body), gem_ok("Oi"))
        r = tr.translate("Hi", cfg(), h)
        self.assertTrue(r["ok"])
        self.assertIn("thinkingConfig", json.loads(h.calls[0][1])["generationConfig"])
        self.assertNotIn("thinkingConfig", json.loads(h.calls[1][1])["generationConfig"])

    def test_network_error_then_fallback(self):
        h = fake(tr.TranslateError("network", "x"), google_ok("Oi"))
        r = tr.translate("Hi", cfg(), h)
        self.assertEqual(r["service"], "google_free")

    def test_empty_text(self):
        self.assertEqual(tr.translate("   ", cfg(), fake())["error"], "empty_text")

    def test_sanitize_drops_junk(self):
        s = tr.sanitize({"service": "x", "gemini_model": "../evil?", "api_key": "a b", "target_lang": "pt-BR",
                         "fallback_google": "sim", "extra": 1})
        self.assertEqual(s, {"target_lang": "pt-BR"})
        self.assertEqual(tr.sanitize({"api_key": ""}), {"api_key": ""})
        self.assertEqual(tr.sanitize({"api_key": KEY})["api_key"], KEY)

    def test_public_view_hides_key(self):
        v = tr.public_view(cfg())
        self.assertNotIn("api_key", v)
        self.assertNotIn(KEY, json.dumps(v))
        self.assertTrue(v["has_key"])
        self.assertEqual(v["key_last4"], KEY[-4:])


if __name__ == "__main__":
    unittest.main()

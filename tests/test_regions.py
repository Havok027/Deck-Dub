import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import regions as rg  # noqa: E402


def reg(**kw):
    base = {"id": "a", "x": 0.1, "y": 0.8, "w": 0.8, "h": 0.1, "lang": "english", "mode": "manual",
            "interval": 2, "enabled": True}
    base.update(kw)
    return base


class SanitizeTest(unittest.TestCase):
    def test_clamps_and_defaults(self):
        out, w = rg.sanitize([{"x": 5, "y": -1, "w": 9, "h": 0, "lang": "klingon", "mode": "x", "interval": 99,
                               "id": "../x"}])
        r = out[0]
        self.assertEqual(w, [])
        self.assertTrue(0 <= r["x"] <= 1 - rg.LIMITS["min_size"] and 0 <= r["y"] <= 1 - rg.LIMITS["min_size"])
        self.assertLessEqual(r["x"] + r["w"], 1.0001)
        self.assertGreaterEqual(r["h"], rg.LIMITS["min_size"])
        self.assertEqual((r["lang"], r["mode"], r["interval"], r["id"]), ("english", "auto", 10, "r1"))

    def test_garbage_input(self):
        self.assertEqual(rg.sanitize("x"), ([], []))
        out, _ = rg.sanitize([None, 3, "a"])
        self.assertEqual(len(out), 3)

    def test_duplicate_ids_become_unique(self):
        out, _ = rg.sanitize([reg(id="a"), reg(id="a")])
        self.assertEqual(len({r["id"] for r in out}), 2)

    def test_max_regions(self):
        out, w = rg.sanitize([reg(id=f"r{i}", w=0.2, h=0.04, interval=5) for i in range(15)])
        self.assertEqual(len(out), rg.LIMITS["max_regions"])
        self.assertEqual(w, ["max_regions"])

    def test_fullscreen_region_is_disabled_not_manual(self):
        out, w = rg.sanitize([reg(x=0, y=0, w=1, h=1, mode="auto")])
        self.assertEqual((out[0]["mode"], out[0]["enabled"], w), ("auto", False, ["fullscreen_disabled"]))

    def test_old_manual_profile_is_migrated_to_auto(self):
        out, _ = rg.sanitize([reg(mode="manual"), reg(id="b", mode="manual")])
        self.assertEqual([r["mode"] for r in out], ["auto", "auto"])

    def test_seven_tight_regions_all_run(self):
        regs = [reg(id=f"r{i}", y=0.08 + i * 0.12, w=0.6, h=0.04, mode="auto", interval=2) for i in range(7)]
        out, w = rg.sanitize(regs)
        self.assertEqual(len(out), 7)
        self.assertTrue(all(r["mode"] == "auto" and r["enabled"] for r in out))
        self.assertEqual(w, [])

    def test_budget_spaces_out_costliest_first(self):
        # Sem modo manual para rebaixar: o intervalo da região cara cresce até caber.
        regs = [reg(id="big", y=0.1, w=0.7, h=0.5, mode="auto", interval=1),
                reg(id="small", w=0.1, h=0.1, mode="auto", interval=2)]
        out, w = rg.sanitize(regs)
        self.assertTrue(all(r["mode"] == "auto" and r["enabled"] for r in out))
        self.assertGreater(out[0]["interval"], 1)
        self.assertIn("budget", w)
        self.assertLessEqual(sum(rg.cost(r) for r in out), rg.LIMITS["budget"])

    def test_cost_formula(self):
        self.assertEqual(rg.cost(reg(mode="manual", w=0.5, h=0.2, interval=2)), 10)  # modo antigo é ignorado
        self.assertEqual(rg.cost(reg(w=0.5, h=0.2, mode="auto", interval=2)), 10)
        self.assertEqual(rg.cost(reg(w=0.5, h=0.2, mode="auto", interval=1)), 20)
        self.assertEqual(rg.cost(reg(w=0.5, h=0.2, mode="auto", enabled=False)), 0)


class StoreTest(unittest.TestCase):
    def test_roundtrip_per_game(self):
        with tempfile.TemporaryDirectory() as d:
            s = rg.RegionStore(os.path.join(d, "x", "regions.json"))
            self.assertEqual(s.get("123")["regions"], [])
            s.put("123", "Jogo A", [reg(id="a")])
            s.put("default", "", [reg(id="b"), reg(id="c")])
            self.assertEqual([r["id"] for r in s.get("123")["regions"]], ["a"])
            self.assertEqual(s.get("123")["name"], "Jogo A")
            self.assertEqual(len(s.get("default")["regions"]), 2)
            self.assertEqual(len(s.get("../etc/passwd")["regions"]), 2)  # chave inválida cai no padrão
            res = s.put("123", "Jogo A", [reg(x=0, y=0, w=1, h=1, mode="auto")])
            self.assertEqual(res["warnings"], ["fullscreen_disabled"])
            self.assertEqual(res["cost"]["total"], 0)
            self.assertEqual(res["limits"]["budget"], 60)

    def test_corrupt_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "regions.json")
            open(p, "w").write("{não é json")
            self.assertEqual(rg.RegionStore(p).get("1")["regions"], [])


if __name__ == "__main__":
    unittest.main()

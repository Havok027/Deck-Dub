import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class SmokeTest(unittest.TestCase):
    def test_plugin_json(self):
        import json

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "plugin.json"), encoding="utf-8") as fh:
            self.assertTrue(json.load(fh)["name"])


if __name__ == "__main__":
    unittest.main()

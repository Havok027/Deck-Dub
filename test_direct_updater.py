"""0.8.10: pacote/release compatíveis com o Direct Updater."""
import hashlib
import importlib.util
import io
import json
import os
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location(
    "check_direct_updater", os.path.join(ROOT, "tests", "check_direct_updater.py"))
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)

PKG = {"name": "deck-dub", "version": "0.8.10",
       "repository": {"type": "git", "url": "https://github.com/Havok027/Deck-Dub"}}
PLUGIN = {"name": "Deck-Dub", "version": "0.8.10", "author": "Havok027",
          "flags": [], "api_version": 1,
          "publish": {"tags": ["tools"], "description": "Tradução"}}


def make_zip(pkg=None, plugin=None, root="Deck-Dub", extra=None, omit=()):
    files = {
        f"{root}/package.json": json.dumps(pkg or PKG),
        f"{root}/plugin.json": json.dumps(plugin or PLUGIN),
        f"{root}/main.py": "class Plugin:\n    pass\n",
        f"{root}/dist/index.js": "export default {};\n",
    }
    files.update(extra or {})
    for name in omit:
        files.pop(name, None)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buf.getvalue()


class ManifestTest(unittest.TestCase):
    def test_current_manifests_are_synced_semver(self):
        with open(os.path.join(ROOT, "package.json"), encoding="utf-8") as fh:
            pkg = json.load(fh)
        with open(os.path.join(ROOT, "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)
        info = checker.check_manifests(pkg, plugin, expected_version=pkg["version"])
        self.assertEqual(info["name"], "Deck-Dub")
        self.assertEqual(info["repository"], "Havok027/Deck-Dub")

    def test_current_publish_image_is_own_cover(self):
        with open(os.path.join(ROOT, "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)
        image = plugin["publish"]["image"]
        self.assertEqual(
            image,
            "https://raw.githubusercontent.com/Havok027/Deck-Dub/main/capa-deck-dub.webp")
        self.assertNotIn("PluginLoader", image)
        cover = os.path.join(ROOT, "capa-deck-dub.webp")
        self.assertTrue(os.path.isfile(cover))
        self.assertGreater(os.path.getsize(cover), 0)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            self.assertIn("](capa-deck-dub.webp)", fh.read())

    def test_four_part_version_is_rejected(self):
        with self.assertRaises(checker.CheckError):
            checker.check_semver("0.8.9.2")
        with self.assertRaises(checker.CheckError):
            checker.check_manifests({**PKG, "version": "0.8.9.2"}, PLUGIN)

    def test_desynced_versions_and_bad_repository_are_rejected(self):
        with self.assertRaises(checker.CheckError):
            checker.check_manifests(PKG, {**PLUGIN, "version": "0.8.11"})
        with self.assertRaises(checker.CheckError):
            checker.check_manifests(
                {**PKG, "repository": {"url": "https://example.com/repo"}}, PLUGIN)


class ZipTest(unittest.TestCase):
    def test_valid_release_zip(self):
        data = make_zip()
        info = checker.check_zip(data, "Deck-Dub.zip", "0.8.10")
        self.assertEqual(info["root"], "Deck-Dub")
        self.assertEqual(info["sha256"], hashlib.sha256(data).hexdigest())

    def test_wrong_root_missing_required_and_nested_manifest_fail(self):
        with self.assertRaises(checker.CheckError):
            checker.check_zip(make_zip(root="Outro"), "Deck-Dub.zip", "0.8.10")
        with self.assertRaises(checker.CheckError):
            checker.check_zip(make_zip(omit=("Deck-Dub/main.py",)),
                              "Deck-Dub.zip", "0.8.10")
        with self.assertRaises(checker.CheckError):
            checker.check_zip(
                make_zip(extra={"Deck-Dub/py_modules/x/plugin.json": "{}"}),
                "Deck-Dub.zip", "0.8.10")

    def test_tag_version_mismatch_fails(self):
        with self.assertRaises(checker.CheckError):
            checker.check_zip(make_zip(), "Deck-Dub.zip", "0.8.11")


class ReleaseTest(unittest.TestCase):
    def release(self, assets):
        return {"tag_name": "v0.8.10", "draft": False, "assets": assets}

    def asset(self, name="Deck-Dub.zip", digest="sha256:" + "a" * 64):
        return {"name": name, "digest": digest,
                "browser_download_url": "https://example.invalid/Deck-Dub.zip"}

    def test_single_compatible_asset_with_digest(self):
        asset = checker.check_release(self.release([self.asset()]), "0.8.10")
        self.assertEqual(asset["name"], "Deck-Dub.zip")

    def test_multiple_or_missing_digest_assets_fail(self):
        with self.assertRaises(checker.CheckError):
            checker.check_release(
                self.release([self.asset(), self.asset("Deck-Dub-0.8.10.zip")]),
                "0.8.10")
        with self.assertRaises(checker.CheckError):
            checker.check_release(self.release([self.asset(digest="")]), "0.8.10")
        with self.assertRaises(checker.CheckError):
            checker.check_release(
                {"tag_name": "v0.8.11", "assets": [self.asset()]}, "0.8.10")


if __name__ == "__main__":
    unittest.main()
